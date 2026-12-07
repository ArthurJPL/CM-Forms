from django.utils import timezone

from apps.anamnese.models import FormularioVersao, LinkFormulario, Paciente, Resposta


def obter_indicadores():
    agora = timezone.now()
    return {
        "total_pacientes": Paciente.objects.filter(ativo=True).count(),
        "total_formularios": FormularioVersao.objects.filter(
            status=FormularioVersao.Status.PUBLICADA
        )
        .values("formulario_id")
        .distinct()
        .count(),
        "links_pendentes": LinkFormulario.objects.filter(
            respondido_em__isnull=True,
            revogado_em__isnull=True,
            expira_em__gt=agora,
        ).count(),
        "total_respostas": Resposta.objects.count(),
    }


def listar_ultimos_links(limite=5):
    return (
        LinkFormulario.objects.select_related("paciente", "versao__formulario")
        .order_by("-criado_em")[:limite]
    )


def listar_ultimas_respostas(limite=5):
    return (
        Resposta.objects.select_related("paciente", "versao__formulario")
        .order_by("-respondido_em")[:limite]
    )
