from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.anamnese.models import EventoAuditoria, FormularioVersao, LinkFormulario
from apps.anamnese.services.auditoria import registrar_evento

VALIDADE_PADRAO_DIAS = 7
VALIDADE_MAXIMA_DIAS = 365


def _normalizar_validade(validade_dias):
    try:
        dias = int(validade_dias or VALIDADE_PADRAO_DIAS)
    except (TypeError, ValueError):
        raise ValidationError({"validade_dias": "Informe a validade em dias."})
    if dias < 1 or dias > VALIDADE_MAXIMA_DIAS:
        raise ValidationError(
            {"validade_dias": f"A validade deve ficar entre 1 e {VALIDADE_MAXIMA_DIAS} dias."}
        )
    return dias


@transaction.atomic
def criar_link(*, paciente, versao, usuario, validade_dias=VALIDADE_PADRAO_DIAS, request=None):
    if not paciente.ativo:
        raise ValidationError({"paciente": "Paciente inativo não pode receber links."})
    if versao.status != FormularioVersao.Status.PUBLICADA:
        raise ValidationError({"versao": "Somente versões publicadas podem gerar links."})

    dias = _normalizar_validade(validade_dias)
    link = LinkFormulario.objects.create(
        paciente=paciente,
        versao=versao,
        criado_por=usuario,
        expira_em=timezone.now() + timedelta(days=dias),
    )
    registrar_evento(
        tipo=EventoAuditoria.Tipo.LINK_CRIADO,
        usuario=usuario,
        paciente=paciente,
        link=link,
        detalhe=f"Validade: {dias} dia(s)",
        request=request,
    )
    return link


@transaction.atomic
def revogar_link(*, link, usuario, request=None):
    link = LinkFormulario.objects.select_for_update().get(pk=link.pk)
    if link.respondido_em:
        raise ValidationError({"geral": "Um link já respondido não pode ser revogado."})
    if link.revogado_em:
        raise ValidationError({"geral": "Este link já está revogado."})

    link.revogado_em = timezone.now()
    link.revogado_por = usuario
    link.save(update_fields=["revogado_em", "revogado_por"])
    registrar_evento(
        tipo=EventoAuditoria.Tipo.LINK_REVOGADO,
        usuario=usuario,
        paciente=link.paciente,
        link=link,
        request=request,
    )
    return link


@transaction.atomic
def reativar_link(*, link, usuario, validade_dias=VALIDADE_PADRAO_DIAS, request=None):
    link = LinkFormulario.objects.select_for_update().get(pk=link.pk)
    if link.respondido_em:
        raise ValidationError({"geral": "Um link já respondido não pode ser reativado."})

    dias = _normalizar_validade(validade_dias)
    link.revogado_em = None
    link.revogado_por = None
    link.expira_em = timezone.now() + timedelta(days=dias)
    link.save(update_fields=["revogado_em", "revogado_por", "expira_em"])
    registrar_evento(
        tipo=EventoAuditoria.Tipo.LINK_REATIVADO,
        usuario=usuario,
        paciente=link.paciente,
        link=link,
        detalhe=f"Nova validade: {dias} dia(s)",
        request=request,
    )
    return link
