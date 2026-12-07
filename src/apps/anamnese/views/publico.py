from django.core.exceptions import ValidationError
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from apps.anamnese.models import EventoAuditoria
from apps.anamnese.selectors.links import obter_link_por_token
from apps.anamnese.services.auditoria import registrar_evento
from apps.anamnese.services.respostas import enviar_resposta
from apps.anamnese.utils.requisicao import ip_do_request
from apps.anamnese.utils.seguranca import aplicar_cabecalhos_privados, excedeu_limite
from apps.anamnese.views._comum import (
    arquivos_do_post,
    erros_do_formulario_publico,
    valores_do_post,
)

MENSAGENS_INVALIDO = {
    "respondido": "Este link já foi respondido. Se precisar reenviar, solicite um novo link à clínica.",
    "revogado": "Este link foi revogado pela clínica.",
    "expirado": "Este link expirou. Solicite um novo link à clínica.",
}


def _responder(request, template, contexto, *, status=200):
    resposta = render(request, template, contexto, status=status)
    return aplicar_cabecalhos_privados(resposta)


def _link_valido(link):
    if link is None:
        return "Link não encontrado. Verifique o endereço recebido."
    status = link.status_atual
    if status == link.Status.PENDENTE:
        return None
    return MENSAGENS_INVALIDO.get(status.value, "Este link não está disponível.")


@csrf_exempt
@require_http_methods(["GET", "POST"])
def formulario_publico(request, token):
    ip = ip_do_request(request) or "sem-ip"

    if request.method == "POST":
        chave = f"anamnese:publico:post:{ip}"
        if excedeu_limite(chave, 10, 60 * 60):
            return _responder(
                request,
                "anamnese/publico/link_invalido.html",
                {
                    "titulo": "Muitas tentativas",
                    "mensagem": "Muitas tentativas em pouco tempo. Aguarde e tente novamente.",
                },
                status=429,
            )
    else:
        chave = f"anamnese:publico:get:{token}:{ip}"
        if excedeu_limite(chave, 60, 60):
            return _responder(
                request,
                "anamnese/publico/link_invalido.html",
                {
                    "titulo": "Muitas tentativas",
                    "mensagem": "Muitas tentativas em pouco tempo. Aguarde e tente novamente.",
                },
                status=429,
            )

    link = obter_link_por_token(token)
    mensagem_invalida = _link_valido(link)
    if mensagem_invalida:
        status = 404 if link is None else 410
        return _responder(
            request,
            "anamnese/publico/link_invalido.html",
            {
                "titulo": "Link indisponível",
                "mensagem": mensagem_invalida,
            },
            status=status,
        )

    campos = list(link.versao.campos.select_related("campo_condicional").order_by("ordem"))

    if request.method == "GET":
        registrar_evento(
            tipo=EventoAuditoria.Tipo.LINK_ACESSADO,
            paciente=link.paciente,
            link=link,
            request=request,
        )
        return _responder(
            request,
            "anamnese/publico/formulario.html",
            {
                "link": link,
                "campos": campos,
                "valores": {},
                "erros": {},
            },
        )

    valores = valores_do_post(request, campos)
    arquivos = arquivos_do_post(request, campos)
    try:
        enviar_resposta(
            link=link,
            dados=request.POST,
            arquivos=arquivos,
            request=request,
        )
    except ValidationError as erro:
        return _responder(
            request,
            "anamnese/publico/formulario.html",
            {
                "link": link,
                "campos": campos,
                "valores": valores,
                "erros": erros_do_formulario_publico(erro),
            },
            status=400,
        )

    return _responder(
        request,
        "anamnese/publico/sucesso.html",
        {"link": link},
    )
