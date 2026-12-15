"""Popula o banco de desenvolvimento com o cenário completo dos casos de uso documentados:
setores e usuários de exemplo, modelos de anamnese publicados, uma versão em rascunho,
pacientes, links pendente/respondido/revogado/expirado e uma resposta com anexo e assinatura.

Idempotente — registros existentes (por nome/username/CPF) não são alterados. Recusa rodar
com DEBUG desligado.

Uso (no host; o script roda dentro de django-web):
    docker compose -f docker-compose.dev.yml exec django-web python /app/scripts/utils/popular_banco.py
"""
import io
import os
import sys
from collections import defaultdict
from datetime import timedelta

import django
from dotenv import load_dotenv


# SETUP DJANGO
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(os.path.join(BASE_DIR, "src"))

load_dotenv(os.path.join(BASE_DIR, ".env"))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()


from django.conf import settings  # noqa: E402
from django.contrib.auth import get_user_model  # noqa: E402
from django.core.files.uploadedfile import SimpleUploadedFile  # noqa: E402
from django.core.management import call_command  # noqa: E402
from django.db import transaction  # noqa: E402
from django.utils import timezone  # noqa: E402

from apps.anamnese.management.commands.seed_anamnese import MODELOS as MODELOS_BASE  # noqa: E402
from apps.anamnese.models import (  # noqa: E402
    Formulario,
    FormularioVersao,
    LinkFormulario,
    Paciente,
    Resposta,
)
from apps.anamnese.services.formularios import (  # noqa: E402
    criar_campo,
    criar_formulario,
    obter_versao_em_edicao,
    publicar_versao,
)
from apps.anamnese.services.links import criar_link, revogar_link  # noqa: E402
from apps.anamnese.services.pacientes import criar_paciente  # noqa: E402
from apps.anamnese.services.respostas import enviar_resposta  # noqa: E402
from apps.anamnese.utils.cpf import normalizar_cpf  # noqa: E402
from apps.core.models import Cargo, Setor  # noqa: E402


# DADOS
SETORES = [
    # nome (minúsculo, canônico), gestor do sistema
    ("administrativo", True),
    ("operacional", False),
]

USUARIOS = [
    # e-mail (também é o username), nome, sobrenome, setor, nível
    ("gestor@exemplo.com", "Gestor", "Exemplo", "administrativo", "analista"),
    ("usuario@exemplo.com", "Usuário", "Exemplo", "operacional", "analista"),
]

NOME_FORMULARIO_ADULTO = "Anamnese Geral Adulto"
NOME_FORMULARIO_HISTORICO = "Histórico Clínico, Alergias e Medicamentos"
NOME_FORMULARIO_DEMO = "Anamnese de Demonstração"

DESCRICAO_FORMULARIO_DEMO = (
    "Formulário fictício para demonstrar condição de exibição, anexo, assinatura e consentimento."
)

CAMPOS_FORMULARIO_DEMO = [
    {"tipo": "cabecalho", "rotulo": "Identificação"},
    {"tipo": "data", "rotulo": "Data do atendimento", "obrigatorio": True},
    {
        "tipo": "sim_nao",
        "rotulo": "Faz uso contínuo de medicamentos?",
        "obrigatorio": True,
    },
    {
        "tipo": "texto_longo",
        "rotulo": "Quais medicamentos?",
        "obrigatorio": True,
        "condicao": ("Faz uso contínuo de medicamentos?", "igual", "sim"),
    },
    {
        "tipo": "arquivo",
        "rotulo": "Documento clínico",
        "obrigatorio": True,
        "max_arquivos": 1,
    },
    {"tipo": "assinatura", "rotulo": "Assinatura do paciente", "obrigatorio": True},
    {
        "tipo": "consentimento",
        "rotulo": "Autorizo o uso das informações para fins de atendimento clínico.",
        "obrigatorio": True,
    },
]

PACIENTES = {
    "pendente": {
        "nome_completo": "Mariana Alves de Souza",
        "cpf": "52998224725",
        "data_nascimento": "1990-05-15",
        "telefone": "(11) 99999-0001",
        "email": "mariana@exemplo.com",
        "observacoes": "Paciente fictícia com link pendente de resposta.",
    },
    "respondido": {
        "nome_completo": "João Pedro Martins",
        "cpf": "11144477735",
        "data_nascimento": "1985-09-22",
        "telefone": "(11) 99999-0002",
        "email": "joao@exemplo.com",
        "observacoes": "Paciente fictício com resposta, anexo e assinatura.",
    },
    "revogado": {
        "nome_completo": "Helena Costa Ribeiro",
        "cpf": "39053344705",
        "data_nascimento": "1994-03-10",
        "telefone": "(11) 99999-0003",
        "email": "helena@exemplo.com",
        "observacoes": "Paciente fictícia com link revogado.",
    },
    "expirado": {
        "nome_completo": "Carlos Eduardo Nogueira",
        "cpf": "71428793860",
        "data_nascimento": "1978-11-30",
        "telefone": "(11) 99999-0004",
        "email": "carlos@exemplo.com",
        "observacoes": "Paciente fictício com link expirado.",
    },
}

CENARIOS_LINK = [
    # cenário, paciente, formulário, validade em dias
    ("pendente", "pendente", NOME_FORMULARIO_DEMO, 7),
    ("respondido", "respondido", NOME_FORMULARIO_DEMO, 7),
    ("revogado", "revogado", NOME_FORMULARIO_ADULTO, 7),
    ("expirado", "expirado", NOME_FORMULARIO_HISTORICO, 1),
]

ASSINATURA_PNG = (
    "data:image/png;base64,"
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
)

PDF_DEMO = (
    b"%PDF-1.4\n"
    b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
    b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
    b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] >>\nendobj\n"
    b"trailer\n<< /Root 1 0 R >>\n%%EOF\n"
)


def _registrar(resumo, entidade, criado):
    resumo[entidade][bool(criado)] += 1


def popular_setores_e_usuarios(resumo):
    for nome, gestor_sistema in SETORES:
        _, criado = Setor.objects.get_or_create(
            nome=nome, defaults={"gestor_sistema": gestor_sistema}
        )
        _registrar(resumo, "setores", criado)

    Usuario = get_user_model()
    gestor = None
    for email, nome, sobrenome, nome_setor, nivel in USUARIOS:
        usuario, criado = Usuario.objects.get_or_create(
            username=email,
            defaults={"email": email, "first_name": nome, "last_name": sobrenome},
        )
        if criado:
            usuario.set_unusable_password()
            usuario.save(update_fields=["password"])
        _registrar(resumo, "usuarios", criado)
        Cargo.objects.get_or_create(
            user=usuario,
            setor=Setor.objects.get(nome=nome_setor),
            ativo=True,
            defaults={"nivel": nivel},
        )
        if gestor is None:
            gestor = usuario
    return gestor


def popular_formularios_base(resumo, avisos):
    nomes = [nome for nome, _, _ in MODELOS_BASE]
    existentes_antes = set(
        Formulario.objects.filter(nome__in=nomes).values_list("nome", flat=True)
    )
    call_command("seed_anamnese", stdout=io.StringIO())

    for nome in nomes:
        formulario = Formulario.objects.filter(nome=nome).first()
        if formulario is None:
            avisos.append(f"Formulário base não encontrado após seed: {nome}.")
            continue
        criado = nome not in existentes_antes
        _registrar(resumo, "formularios", criado)
        if formulario.versao_publicada_atual is not None:
            _registrar(resumo, "versoes", criado)
        else:
            avisos.append(f"Formulário sem versão publicada (cenários ignorados): {nome}.")


def popular_formulario_demo(resumo, usuario, avisos):
    formulario = Formulario.objects.filter(nome=NOME_FORMULARIO_DEMO).first()
    if formulario is not None:
        _registrar(resumo, "formularios", False)
        versao = formulario.versao_publicada_atual
        if versao is None:
            avisos.append(
                f"Formulário sem versão publicada (cenários ignorados): {NOME_FORMULARIO_DEMO}."
            )
        else:
            _registrar(resumo, "versoes", False)
        return formulario, versao

    formulario = criar_formulario(
        nome=NOME_FORMULARIO_DEMO,
        descricao=DESCRICAO_FORMULARIO_DEMO,
        usuario=usuario,
    )
    versao = formulario.versoes.get()
    referencia = {}
    for campo in CAMPOS_FORMULARIO_DEMO:
        dados = dict(campo)
        condicao = dados.pop("condicao", None)
        if condicao is not None:
            rotulo_origem, operador, valor = condicao
            dados["campo_condicional"] = referencia[rotulo_origem].pk
            dados["operador_condicao"] = operador
            dados["valor_condicao"] = valor
        referencia[campo["rotulo"]] = criar_campo(
            versao=versao,
            dados=dados,
            usuario=usuario,
        )
    publicar_versao(versao=versao, usuario=usuario)
    _registrar(resumo, "formularios", True)
    _registrar(resumo, "versoes", True)
    return formulario, versao


def popular_rascunho(resumo, usuario, avisos):
    formulario = Formulario.objects.filter(nome=NOME_FORMULARIO_ADULTO).first()
    if formulario is None or formulario.versao_publicada_atual is None:
        avisos.append(
            f"Rascunho ignorado: {NOME_FORMULARIO_ADULTO} não possui versão publicada."
        )
        return

    ja_existia = formulario.versoes.filter(
        status=FormularioVersao.Status.RASCUNHO
    ).exists()
    obter_versao_em_edicao(formulario=formulario, usuario=usuario)
    _registrar(resumo, "versoes", not ja_existia)


def _obter_ou_criar_paciente(chave, usuario, resumo, avisos):
    dados = PACIENTES[chave]
    cpf = normalizar_cpf(dados["cpf"])
    paciente = Paciente.objects.filter(cpf=cpf).first()
    if paciente is not None:
        _registrar(resumo, "pacientes", False)
        if not paciente.ativo:
            avisos.append(f"Paciente inativo (cenário ignorado): {paciente.nome_completo}.")
        return paciente

    paciente = criar_paciente(dados=dados, usuario=usuario)
    _registrar(resumo, "pacientes", True)
    return paciente


def _versao_do_formulario(nome, formulario_demo, versao_demo):
    if nome == NOME_FORMULARIO_DEMO:
        return formulario_demo, versao_demo
    formulario = Formulario.objects.filter(nome=nome).first()
    if formulario is None:
        return None, None
    return formulario, formulario.versao_publicada_atual


def _payload_resposta_demo(versao):
    campos = {campo.rotulo: campo for campo in versao.campos.all()}
    rotulos_obrigatorios = [
        "Data do atendimento",
        "Faz uso contínuo de medicamentos?",
        "Quais medicamentos?",
        "Documento clínico",
        "Assinatura do paciente",
        "Autorizo o uso das informações para fins de atendimento clínico.",
    ]
    faltantes = [rotulo for rotulo in rotulos_obrigatorios if rotulo not in campos]
    if faltantes:
        raise LookupError(f"campos ausentes no formulário de demonstração: {', '.join(faltantes)}")

    campo_data = campos["Data do atendimento"]
    campo_medicamentos = campos["Faz uso contínuo de medicamentos?"]
    campo_quais = campos["Quais medicamentos?"]
    campo_arquivo = campos["Documento clínico"]
    campo_assinatura = campos["Assinatura do paciente"]
    campo_consentimento = campos[
        "Autorizo o uso das informações para fins de atendimento clínico."
    ]

    dados = {
        f"campo_{campo_data.pk}": timezone.localdate().isoformat(),
        f"campo_{campo_medicamentos.pk}": "sim",
        f"campo_{campo_quais.pk}": "Losartana 50 mg, uso contínuo.",
        f"campo_{campo_consentimento.pk}": "on",
        f"campo_{campo_assinatura.pk}_assinatura": ASSINATURA_PNG,
    }
    arquivos = {
        str(campo_arquivo.pk): [
            SimpleUploadedFile(
                "documento_clinico.pdf",
                PDF_DEMO,
                content_type="application/pdf",
            )
        ]
    }
    return dados, arquivos


def popular_links_e_respostas(
    resumo,
    gestor,
    formulario_demo,
    versao_demo,
    avisos,
):
    pacientes = {
        chave: _obter_ou_criar_paciente(chave, gestor, resumo, avisos)
        for chave in PACIENTES
    }
    link_pendente = None

    for cenario, chave_paciente, nome_formulario, validade_dias in CENARIOS_LINK:
        paciente = pacientes[chave_paciente]
        if not paciente.ativo:
            continue

        _, versao = _versao_do_formulario(
            nome_formulario,
            formulario_demo,
            versao_demo,
        )
        if versao is None:
            avisos.append(
                f"Cenário de link ignorado ({cenario}): sem versão publicada de {nome_formulario}."
            )
            continue

        link = (
            LinkFormulario.objects.filter(paciente=paciente, versao=versao)
            .order_by("criado_em")
            .first()
        )
        criado = link is None
        payload_resposta = None
        if criado and cenario == "respondido":
            try:
                payload_resposta = _payload_resposta_demo(versao)
            except LookupError as erro:
                avisos.append(f"Cenário de resposta ignorado: {erro}.")
                continue

        if criado:
            link = criar_link(
                paciente=paciente,
                versao=versao,
                usuario=gestor,
                validade_dias=validade_dias,
            )
        _registrar(resumo, "links", criado)

        if cenario == "pendente":
            if link.status_atual == LinkFormulario.Status.PENDENTE:
                link_pendente = link
            else:
                avisos.append(
                    f"Link pendente existente está em outro estado: {paciente.nome_completo}."
                )

        elif cenario == "respondido":
            if Resposta.objects.filter(link=link).exists():
                _registrar(resumo, "respostas", False)
            elif not criado or link.status_atual != LinkFormulario.Status.PENDENTE:
                avisos.append(
                    f"Link respondido existente não possui resposta: {paciente.nome_completo}."
                )
            else:
                dados, arquivos = payload_resposta
                enviar_resposta(link=link, dados=dados, arquivos=arquivos)
                _registrar(resumo, "respostas", True)

        elif cenario == "revogado":
            if link.status_atual != LinkFormulario.Status.REVOGADO:
                if criado:
                    revogar_link(link=link, usuario=gestor)
                elif link.status_atual != LinkFormulario.Status.RESPONDIDO:
                    avisos.append(
                        f"Link existente não está revogado: {paciente.nome_completo}."
                    )

        elif cenario == "expirado":
            if criado:
                LinkFormulario.objects.filter(pk=link.pk).update(
                    expira_em=timezone.now() - timedelta(days=1)
                )
            elif link.status_atual != LinkFormulario.Status.EXPIRADO:
                avisos.append(
                    f"Link existente não está expirado: {paciente.nome_completo}."
                )

    return link_pendente


def main():
    if not settings.DEBUG:
        sys.exit("Recusado: este script só roda com DEBUG=True (banco de desenvolvimento).")

    resumo = defaultdict(lambda: {True: 0, False: 0})
    avisos = []
    with transaction.atomic():
        gestor = popular_setores_e_usuarios(resumo)
        popular_formularios_base(resumo, avisos)
        formulario_demo, versao_demo = popular_formulario_demo(resumo, gestor, avisos)
        popular_rascunho(resumo, gestor, avisos)
        link_pendente = popular_links_e_respostas(
            resumo,
            gestor,
            formulario_demo,
            versao_demo,
            avisos,
        )

    for aviso in avisos:
        print(f"Aviso: {aviso}")
    for entidade, contagem in resumo.items():
        print(f"{entidade}: {contagem[True]} criado(s), {contagem[False]} já existente(s)")
    if link_pendente is not None:
        print(f"Link público pendente: {link_pendente.url_publica}")


if __name__ == "__main__":
    main()
