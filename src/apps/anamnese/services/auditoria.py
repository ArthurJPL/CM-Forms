from apps.anamnese.models import EventoAuditoria
from apps.anamnese.utils.requisicao import ip_do_request, user_agent_do_request


def registrar_evento(
    *,
    tipo,
    usuario=None,
    paciente=None,
    formulario=None,
    link=None,
    resposta=None,
    detalhe="",
    request=None,
):
    """Grava um evento de auditoria sem interromper o fluxo principal."""
    ip = ip_do_request(request) if request is not None else None
    user_agent = user_agent_do_request(request) if request is not None else ""
    if link is not None and formulario is None:
        formulario = link.versao.formulario
    return EventoAuditoria.objects.create(
        tipo=tipo,
        usuario=usuario if getattr(usuario, "is_authenticated", False) else None,
        paciente=paciente,
        formulario=formulario,
        link=link,
        resposta=resposta,
        detalhe=detalhe[:255],
        ip=ip,
        user_agent=user_agent,
    )
