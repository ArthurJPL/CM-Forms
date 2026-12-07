from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.anamnese.models import Campo, EventoAuditoria, Formulario, FormularioVersao
from apps.anamnese.services.auditoria import registrar_evento


def _parsear_opcoes(texto):
    opcoes = []
    vistos = set()
    if isinstance(texto, (list, tuple)):
        linhas = [str(item) for item in texto]
    else:
        linhas = (texto or "").splitlines()
    for linha in linhas:
        opcao = linha.strip()
        if not opcao or opcao in vistos:
            continue
        if len(opcao) > 100:
            raise ValidationError({"opcoes": "Cada opção deve ter no máximo 100 caracteres."})
        vistos.add(opcao)
        opcoes.append(opcao)
    return opcoes


def _parsear_configuracao(tipo, dados):
    configuracao = {}
    if tipo == Campo.Tipo.ESCALA:
        try:
            minimo = int(dados.get("escala_minimo") or 1)
            maximo = int(dados.get("escala_maximo") or 5)
        except (TypeError, ValueError):
            raise ValidationError({"escala_minimo": "Informe números inteiros para a escala."})
        if minimo >= maximo:
            raise ValidationError({"escala_minimo": "O mínimo deve ser menor que o máximo."})
        if maximo - minimo > 10:
            raise ValidationError({"escala_minimo": "A escala deve ter no máximo 11 pontos."})
        configuracao = {
            "minimo": minimo,
            "maximo": maximo,
            "rotulo_min": (dados.get("escala_rotulo_min") or "").strip()[:100],
            "rotulo_max": (dados.get("escala_rotulo_max") or "").strip()[:100],
        }
    elif tipo == Campo.Tipo.ARQUIVO:
        try:
            max_arquivos = int(dados.get("max_arquivos") or 5)
        except (TypeError, ValueError):
            max_arquivos = 5
        configuracao = {"max_arquivos": max(1, min(5, max_arquivos))}
    return configuracao


def _validar_condicao(versao, dados, *, campo_atual=None):
    campo_id = dados.get("campo_condicional") or ""
    operador = (dados.get("operador_condicao") or "").strip()
    valor = (dados.get("valor_condicao") or "").strip()

    if not campo_id:
        return None, "", ""

    try:
        condicional = versao.campos.get(pk=int(campo_id))
    except (Campo.DoesNotExist, TypeError, ValueError):
        raise ValidationError({"campo_condicional": "Campo condicional inválido."})

    if campo_atual is not None and condicional.pk == campo_atual.pk:
        raise ValidationError({"campo_condicional": "Um campo não pode depender de si mesmo."})
    if condicional.tipo == Campo.Tipo.CABECALHO:
        raise ValidationError({"campo_condicional": "Cabeçalhos não possuem valor para condição."})
    if campo_atual is not None and condicional.ordem >= campo_atual.ordem:
        raise ValidationError({"campo_condicional": "A condição deve usar um campo anterior."})

    operadores_validos = {escolha for escolha, _ in Campo.OperadorCondicao.choices}
    if operador not in operadores_validos:
        raise ValidationError({"operador_condicao": "Selecione um operador válido."})
    if operador not in (Campo.OperadorCondicao.PREENCHIDO, Campo.OperadorCondicao.NAO_PREENCHIDO):
        if not valor:
            raise ValidationError({"valor_condicao": "Informe o valor da condição."})
        if len(valor) > 200:
            raise ValidationError({"valor_condicao": "Use no máximo 200 caracteres."})

    return condicional, operador, valor


def _validar_campo(versao, dados, *, campo_atual=None):
    tipo = (dados.get("tipo") or "").strip()
    tipos_validos = {escolha for escolha, _ in Campo.Tipo.choices}
    if tipo not in tipos_validos:
        raise ValidationError({"tipo": "Selecione um tipo de campo válido."})

    rotulo = (dados.get("rotulo") or "").strip()
    if not rotulo:
        raise ValidationError({"rotulo": "Informe o rótulo do campo."})
    if len(rotulo) > 200:
        raise ValidationError({"rotulo": "O rótulo deve ter no máximo 200 caracteres."})

    if campo_atual is not None and campo_atual.versao_id != versao.pk:
        raise ValidationError({"geral": "O campo não pertence a esta versão."})
    if not versao.editavel:
        raise ValidationError({"geral": "Esta versão já foi publicada e não pode ser editada."})

    opcoes = []
    if tipo in Campo.TIPOS_COM_OPCOES:
        opcoes = _parsear_opcoes(dados.get("opcoes"))
        if len(opcoes) < 2:
            raise ValidationError({"opcoes": "Informe pelo menos duas opções."})

    condicional, operador, valor = _validar_condicao(
        versao, dados, campo_atual=campo_atual
    )

    return {
        "tipo": tipo,
        "rotulo": rotulo,
        "texto_ajuda": (dados.get("texto_ajuda") or "").strip(),
        "obrigatorio": bool(dados.get("obrigatorio")) and tipo != Campo.Tipo.CABECALHO,
        "opcoes": opcoes,
        "configuracao": _parsear_configuracao(tipo, dados),
        "campo_condicional": condicional,
        "operador_condicao": operador,
        "valor_condicao": valor,
    }


def _proximo_numero(formulario):
    ultima = formulario.versoes.order_by("-numero").first()
    return (ultima.numero if ultima else 0) + 1


def _criar_versao(formulario, usuario):
    return FormularioVersao.objects.create(
        formulario=formulario,
        numero=_proximo_numero(formulario),
        criado_por=usuario,
    )


def _copiar_campos(origem, destino):
    mapa = {}
    for campo in origem.campos.order_by("ordem"):
        novo = Campo.objects.create(
            versao=destino,
            ordem=campo.ordem,
            tipo=campo.tipo,
            rotulo=campo.rotulo,
            texto_ajuda=campo.texto_ajuda,
            obrigatorio=campo.obrigatorio,
            opcoes=campo.opcoes,
            configuracao=campo.configuracao,
            campo_condicional=mapa.get(campo.campo_condicional_id),
            operador_condicao=campo.operador_condicao,
            valor_condicao=campo.valor_condicao,
        )
        mapa[campo.pk] = novo


@transaction.atomic
def criar_formulario(*, nome, descricao, usuario, request=None):
    nome = (nome or "").strip()
    if not nome:
        raise ValidationError({"nome": "Informe o nome do formulário."})
    if len(nome) > 160:
        raise ValidationError({"nome": "O nome deve ter no máximo 160 caracteres."})

    formulario = Formulario.objects.create(
        nome=nome,
        descricao=(descricao or "").strip(),
        criado_por=usuario,
    )
    versao = _criar_versao(formulario, usuario)
    registrar_evento(
        tipo=EventoAuditoria.Tipo.FORMULARIO_CRIADO,
        usuario=usuario,
        formulario=formulario,
        detalhe=f"{formulario.nome} — v{versao.numero}",
        request=request,
    )
    return formulario


@transaction.atomic
def atualizar_formulario(*, formulario, nome, descricao, usuario, request=None):
    nome = (nome or "").strip()
    if not nome:
        raise ValidationError({"nome": "Informe o nome do formulário."})
    if len(nome) > 160:
        raise ValidationError({"nome": "O nome deve ter no máximo 160 caracteres."})

    formulario.nome = nome
    formulario.descricao = (descricao or "").strip()
    formulario.save(update_fields=["nome", "descricao", "atualizado_em"])
    registrar_evento(
        tipo=EventoAuditoria.Tipo.FORMULARIO_ATUALIZADO,
        usuario=usuario,
        formulario=formulario,
        detalhe=formulario.nome,
        request=request,
    )
    return formulario


@transaction.atomic
def obter_versao_em_edicao(*, formulario, usuario):
    """Devolve o rascunho atual ou cria um novo a partir da última versão publicada."""
    formulario = Formulario.objects.select_for_update().get(pk=formulario.pk)
    ultima = formulario.versoes.order_by("-numero").first()
    if ultima is None:
        return _criar_versao(formulario, usuario)
    if ultima.editavel:
        return ultima

    nova = _criar_versao(formulario, usuario)
    _copiar_campos(ultima, nova)
    return nova


@transaction.atomic
def criar_campo(*, versao, dados, usuario, request=None):
    limpos = _validar_campo(versao, dados)
    ultima_ordem = versao.campos.order_by("-ordem").values_list("ordem", flat=True).first()
    campo = Campo.objects.create(
        versao=versao,
        ordem=(ultima_ordem or 0) + 1,
        **limpos,
    )
    return campo


@transaction.atomic
def atualizar_campo(*, campo, dados, usuario, request=None):
    limpos = _validar_campo(campo.versao, dados, campo_atual=campo)
    for atributo, valor in limpos.items():
        setattr(campo, atributo, valor)
    campo.save()
    return campo


@transaction.atomic
def excluir_campo(*, campo, usuario, request=None):
    if not campo.versao.editavel:
        raise ValidationError({"geral": "Esta versão já foi publicada e não pode ser editada."})
    if campo.dependentes.exists():
        raise ValidationError(
            {"geral": "Remova a condição dos campos dependentes antes de excluir este campo."}
        )
    versao = campo.versao
    campo.delete()
    for ordem, restante in enumerate(versao.campos.order_by("ordem"), start=1):
        if restante.ordem != ordem:
            Campo.objects.filter(pk=restante.pk).update(ordem=ordem)


@transaction.atomic
def mover_campo(*, campo, direcao, usuario, request=None):
    if not campo.versao.editavel:
        raise ValidationError({"geral": "Esta versão já foi publicada e não pode ser editada."})
    versao = campo.versao
    if direcao == "cima":
        vizinho = versao.campos.filter(ordem__lt=campo.ordem).order_by("-ordem").first()
    else:
        vizinho = versao.campos.filter(ordem__gt=campo.ordem).order_by("ordem").first()
    if vizinho is None:
        return

    ordem_campo = campo.ordem
    ordem_vizinho = vizinho.ordem
    Campo.objects.filter(pk=campo.pk).update(ordem=0)
    Campo.objects.filter(pk=vizinho.pk).update(ordem=ordem_campo)
    Campo.objects.filter(pk=campo.pk).update(ordem=ordem_vizinho)

    for item in versao.campos.order_by("ordem"):
        if item.tem_condicao and item.campo_condicional.ordem >= item.ordem:
            raise ValidationError(
                {"geral": "A ordem moveria um campo para antes da condição que o exibe."}
            )


@transaction.atomic
def publicar_versao(*, versao, usuario, request=None):
    if not versao.editavel:
        raise ValidationError({"geral": "Esta versão já foi publicada."})

    campos = list(versao.campos.order_by("ordem"))
    if not any(campo.tipo != Campo.Tipo.CABECALHO for campo in campos):
        raise ValidationError({"geral": "Inclua pelo menos um campo antes de publicar."})

    for campo in campos:
        if campo.exige_opcoes and len(campo.opcoes or []) < 2:
            raise ValidationError(
                {"geral": f"O campo “{campo.rotulo}” precisa de pelo menos duas opções."}
            )
        if campo.tem_condicao:
            if campo.campo_condicional.versao_id != versao.pk:
                raise ValidationError({"geral": "Condição aponta para outro formulário."})
            if campo.campo_condicional.ordem >= campo.ordem:
                raise ValidationError(
                    {"geral": f"A condição do campo “{campo.rotulo}” deve usar um campo anterior."}
                )

    versao.status = FormularioVersao.Status.PUBLICADA
    versao.publicada_em = timezone.now()
    versao.save(update_fields=["status", "publicada_em"])
    registrar_evento(
        tipo=EventoAuditoria.Tipo.FORMULARIO_PUBLICADO,
        usuario=usuario,
        formulario=versao.formulario,
        detalhe=f"{versao.formulario.nome} — v{versao.numero}",
        request=request,
    )
    return versao


@transaction.atomic
def duplicar_formulario(*, formulario, usuario, request=None):
    ultima = formulario.versoes.order_by("-numero").first()
    if ultima is None:
        raise ValidationError({"geral": "O formulário não possui versões."})

    novo = Formulario.objects.create(
        nome=f"Cópia de {formulario.nome}"[:160],
        descricao=formulario.descricao,
        criado_por=usuario,
    )
    versao = _criar_versao(novo, usuario)
    _copiar_campos(ultima, versao)
    registrar_evento(
        tipo=EventoAuditoria.Tipo.FORMULARIO_DUPLICADO,
        usuario=usuario,
        formulario=novo,
        detalhe=f"Origem: {formulario.nome}",
        request=request,
    )
    return novo
