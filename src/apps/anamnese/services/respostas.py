import base64
import binascii
import csv
import io
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.utils.text import slugify

from apps.anamnese.models import (
    AnexoResposta,
    Campo,
    EventoAuditoria,
    LinkFormulario,
    Resposta,
    RespostaCampo,
)
from apps.anamnese.services.auditoria import registrar_evento
from apps.anamnese.services.condicoes import campos_visiveis, valor_bruto
from apps.anamnese.utils.arquivos import mime_do_arquivo, validar_arquivo
from apps.anamnese.utils.csv import proteger_celula_csv
from apps.anamnese.utils.requisicao import ip_do_request, user_agent_do_request

MAX_TEXTO = 5000
MAX_ASSINATURA_BYTES = 1024 * 1024

META_COLUNAS = [
    "Resposta",
    "Formulário",
    "Versão",
    "Paciente",
    "CPF",
    "Data de nascimento",
    "Telefone",
    "E-mail",
    "Enviada em",
    "Consentimento LGPD",
    "Assinatura",
    "Anexos",
]


def _vazio(campo, valor, uploads):
    if campo.tipo == Campo.Tipo.ARQUIVO:
        return len(uploads) == 0
    if campo.tipo == Campo.Tipo.ASSINATURA:
        return not str(valor or "").strip()
    if campo.tipo == Campo.Tipo.SELECAO_MULTIPLA:
        return len(valor or []) == 0
    if campo.tipo in (Campo.Tipo.SIM_NAO, Campo.Tipo.CONSENTIMENTO):
        return valor in (None, "")
    return not str(valor or "").strip()


def _parsear_data(valor):
    texto = str(valor).strip()
    for formato in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return timezone.datetime.strptime(texto, formato).date()
        except ValueError:
            continue
    return parse_date(texto)


def _decodificar_assinatura(valor, campo):
    texto = str(valor or "").strip()
    if not texto:
        return None
    if not texto.startswith("data:image/png;base64,"):
        raise ValidationError("Assinatura inválida. Desenhe novamente.")
    dados_base64 = texto.split(",", 1)[1]
    try:
        conteudo = base64.b64decode(dados_base64, validate=True)
    except (binascii.Error, ValueError):
        raise ValidationError("Assinatura inválida. Desenhe novamente.")
    if len(conteudo) > MAX_ASSINATURA_BYTES:
        raise ValidationError("A assinatura deve ter no máximo 1 MB.")
    if not conteudo.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValidationError("A assinatura deve ser uma imagem PNG.")
    return ContentFile(conteudo, name=f"assinatura_{campo.pk}.png")


def _validar_valor(campo, valor, uploads, dados):
    """Valida um campo visível e devolve os dados prontos para persistir."""
    vazio = _vazio(campo, valor, uploads)
    if campo.obrigatorio and vazio:
        raise ValidationError("Este campo é obrigatório.")
    if vazio and campo.tipo != Campo.Tipo.CONSENTIMENTO:
        return {"escalar": {}, "arquivos": []}

    if campo.tipo == Campo.Tipo.TEXTO_CURTO or campo.tipo == Campo.Tipo.TEXTO_LONGO:
        texto = str(valor).strip()
        if len(texto) > MAX_TEXTO:
            raise ValidationError(f"Use no máximo {MAX_TEXTO} caracteres.")
        return {"escalar": {"valor_texto": texto}, "arquivos": []}

    if campo.tipo == Campo.Tipo.NUMERO:
        try:
            numero = Decimal(str(valor).replace(",", "."))
        except (InvalidOperation, ValueError):
            raise ValidationError("Informe um número válido.")
        return {"escalar": {"valor_numero": numero}, "arquivos": []}

    if campo.tipo == Campo.Tipo.DATA:
        data = _parsear_data(valor)
        if data is None:
            raise ValidationError("Informe uma data válida.")
        return {"escalar": {"valor_data": data}, "arquivos": []}

    if campo.tipo == Campo.Tipo.SELECAO_UNICA:
        opcao = str(valor).strip()
        if opcao not in (campo.opcoes or []):
            raise ValidationError("Selecione uma opção válida.")
        return {"escalar": {"valor_texto": opcao}, "arquivos": []}

    if campo.tipo == Campo.Tipo.SELECAO_MULTIPLA:
        selecionadas = list(dict.fromkeys(str(item).strip() for item in valor if str(item).strip()))
        if any(item not in (campo.opcoes or []) for item in selecionadas):
            raise ValidationError("Selecione apenas opções válidas.")
        return {"escalar": {"opcoes": selecionadas}, "arquivos": []}

    if campo.tipo == Campo.Tipo.SIM_NAO:
        texto = str(valor).strip().lower()
        if texto in ("sim", "s", "1", "true", "on"):
            return {"escalar": {"valor_booleano": True}, "arquivos": []}
        if texto in ("nao", "não", "n", "0", "false"):
            return {"escalar": {"valor_booleano": False}, "arquivos": []}
        raise ValidationError("Selecione Sim ou Não.")

    if campo.tipo == Campo.Tipo.ESCALA:
        try:
            numero = Decimal(str(valor).replace(",", "."))
        except (InvalidOperation, ValueError):
            raise ValidationError("Selecione um valor da escala.")
        minimo = campo.configuracao.get("minimo", 1)
        maximo = campo.configuracao.get("maximo", 5)
        if numero < Decimal(str(minimo)) or numero > Decimal(str(maximo)):
            raise ValidationError("Selecione um valor dentro da escala.")
        return {"escalar": {"valor_numero": numero}, "arquivos": []}

    if campo.tipo == Campo.Tipo.CONSENTIMENTO:
        marcado = str(valor or "").strip().lower() in ("sim", "on", "1", "true")
        if campo.obrigatorio and not marcado:
            raise ValidationError("É necessário aceitar o consentimento para continuar.")
        return {"escalar": {"valor_booleano": marcado}, "arquivos": []}

    if campo.tipo == Campo.Tipo.ARQUIVO:
        maximo_arquivos = int(campo.configuracao.get("max_arquivos", 5))
        if len(uploads) > maximo_arquivos:
            raise ValidationError(f"Envie no máximo {maximo_arquivos} arquivo(s).")
        for upload in uploads:
            validar_arquivo(upload)
        return {"escalar": {}, "arquivos": uploads}

    if campo.tipo == Campo.Tipo.ASSINATURA:
        arquivo = _decodificar_assinatura(valor, campo)
        if arquivo is None:
            return {"escalar": {}, "arquivos": []}
        return {"escalar": {}, "arquivos": [arquivo]}

    return {"escalar": {}, "arquivos": []}


def _normalizar_arquivos(arquivos):
    if arquivos is None:
        return {}
    if hasattr(arquivos, "getlist"):
        normalizados = {}
        for chave in arquivos.keys():
            if chave.startswith("campo_"):
                normalizados[chave.split("_", 1)[1]] = arquivos.getlist(chave)
        return normalizados
    return {
        str(chave): valor if isinstance(valor, (list, tuple)) else [valor]
        for chave, valor in arquivos.items()
    }


@transaction.atomic
def enviar_resposta(*, link, dados, arquivos, request=None):
    link = (
        LinkFormulario.objects.select_for_update()
        .select_related("versao__formulario", "paciente")
        .get(pk=link.pk)
    )
    if link.respondido_em:
        raise ValidationError("Este link já foi respondido.")
    if link.revogado_em:
        raise ValidationError("Este link foi revogado pela clínica.")
    if link.expirado:
        raise ValidationError("Este link expirou. Solicite um novo à clínica.")

    versao = link.versao
    arquivos = _normalizar_arquivos(arquivos)
    campos = list(versao.campos.select_related("campo_condicional").order_by("ordem"))
    visiveis = campos_visiveis(versao, dados, arquivos)

    erros = {}
    payloads = []
    for campo in campos:
        if not visiveis.get(campo.pk) or campo.tipo == Campo.Tipo.CABECALHO:
            continue
        bruto = valor_bruto(campo, dados, arquivos)
        uploads = arquivos.get(str(campo.pk), [])
        try:
            payload = _validar_valor(campo, bruto, uploads, dados)
        except ValidationError as erro:
            erros[f"campo_{campo.pk}"] = erro.messages[0]
            continue
        payloads.append((campo, payload))

    if erros:
        raise ValidationError(erros)

    consentimento = any(
        campo.eh_consentimento
        and payload["escalar"].get("valor_booleano") is True
        for campo, payload in payloads
    )
    resposta = Resposta.objects.create(
        link=link,
        versao=versao,
        paciente=link.paciente,
        ip=ip_do_request(request) if request is not None else None,
        user_agent=user_agent_do_request(request) if request is not None else "",
        consentimento_lgpd=consentimento,
        consentimento_em=timezone.now() if consentimento else None,
    )

    anexos_criados = []
    try:
        for campo, payload in payloads:
            valor = RespostaCampo.objects.create(
                resposta=resposta,
                campo=campo,
                **payload["escalar"],
            )
            for upload in payload["arquivos"]:
                anexo = AnexoResposta.objects.create(
                    resposta_campo=valor,
                    arquivo=upload,
                    nome_original=Path(upload.name).name[:255],
                    tipo_mime=mime_do_arquivo(upload.name),
                    tamanho=getattr(upload, "size", 0),
                )
                anexos_criados.append(anexo)

        link.respondido_em = timezone.now()
        link.save(update_fields=["respondido_em"])
    except Exception:
        for anexo in anexos_criados:
            anexo.arquivo.delete(save=False)
        raise

    registrar_evento(
        tipo=EventoAuditoria.Tipo.RESPOSTA_ENVIADA,
        paciente=link.paciente,
        link=link,
        resposta=resposta,
        detalhe=f"{versao.formulario.nome} — v{versao.numero}",
        request=request,
    )
    return resposta


def _anexos_texto(resposta):
    partes = []
    for valor in resposta.valores.all():
        for anexo in valor.anexos.all():
            rotulo = "Assinatura" if valor.campo.eh_assinatura else valor.campo.rotulo
            partes.append(f"{rotulo}: {anexo.nome_original}")
    return "; ".join(partes)


def _tem_assinatura(resposta):
    return any(
        valor.campo.eh_assinatura and valor.anexos.exists()
        for valor in resposta.valores.all()
    )


def _linha_meta(resposta):
    paciente = resposta.paciente
    return [
        resposta.pk,
        resposta.versao.formulario.nome,
        resposta.versao.numero,
        paciente.nome_completo,
        paciente.cpf_formatado,
        paciente.data_nascimento.strftime("%d/%m/%Y") if paciente.data_nascimento else "",
        paciente.telefone,
        paciente.email,
        timezone.localtime(resposta.respondido_em).strftime("%d/%m/%Y %H:%M"),
        "Sim" if resposta.consentimento_lgpd else "Não",
        "Sim" if _tem_assinatura(resposta) else "Não",
        _anexos_texto(resposta),
    ]


def gerar_csv_respostas(respostas, *, prefixo="respostas"):
    """Gera CSV consolidado (UTF-8 com BOM, separador ';') e devolve (texto, nome)."""
    respostas = list(
        respostas.select_related("paciente", "versao__formulario").prefetch_related(
            "valores__campo", "valores__anexos"
        )
    )
    versoes = sorted(
        {resposta.versao for resposta in respostas},
        key=lambda versao: (versao.formulario.nome, versao.numero),
    )

    colunas = []
    for versao in versoes:
        for campo in versao.campos.exclude(tipo=Campo.Tipo.CABECALHO).order_by("ordem"):
            colunas.append((campo.pk, f"V{versao.numero} — {campo.rotulo}"))

    valores_por_resposta = {}
    for resposta in respostas:
        for valor in resposta.valores.all():
            valores_por_resposta[(resposta.pk, valor.campo_id)] = valor

    saida = io.StringIO()
    escritor = csv.writer(saida, delimiter=";", quoting=csv.QUOTE_MINIMAL, lineterminator="\r\n")
    escritor.writerow([proteger_celula_csv(coluna) for coluna in META_COLUNAS + [c[1] for c in colunas]])

    for resposta in respostas:
        linha = _linha_meta(resposta)
        for campo_id, _rotulo in colunas:
            valor = valores_por_resposta.get((resposta.pk, campo_id))
            if valor is None:
                linha.append("")
            elif valor.campo.tipo in (Campo.Tipo.ARQUIVO, Campo.Tipo.ASSINATURA):
                linha.append("; ".join(anexo.nome_original for anexo in valor.anexos.all()))
            else:
                linha.append(valor.valor_exibicao)
        escritor.writerow([proteger_celula_csv(celula) for celula in linha])

    nome = f"{slugify(prefixo) or 'respostas'}-{timezone.localdate():%Y-%m-%d}.csv"
    return "\ufeff" + saida.getvalue(), nome


def gerar_csv_resposta(resposta):
    return gerar_csv_respostas(
        Resposta.objects.filter(pk=resposta.pk),
        prefixo=f"resposta-{resposta.pk}",
    )


def gerar_csv_formulario(formulario, versao=None):
    respostas = Resposta.objects.filter(versao__formulario=formulario)
    if versao is not None:
        respostas = respostas.filter(versao=versao)
    sufixo = f"v{versao.numero}" if versao is not None else "completo"
    return gerar_csv_respostas(respostas, prefixo=f"{formulario.nome}-{sufixo}")
