from django.db.models import Q
from django.utils import timezone

from apps.anamnese.models import LinkFormulario
from apps.anamnese.utils.cpf import somente_digitos


def listar_links(*, status=None, busca=None, paciente=None):
    queryset = LinkFormulario.objects.select_related(
        "paciente", "versao__formulario", "criado_por", "resposta"
    )
    if paciente is not None:
        queryset = queryset.filter(paciente=paciente)
    if busca:
        termo = busca.strip()
        digitos = somente_digitos(termo)
        filtro = (
            Q(paciente__nome_completo__icontains=termo)
            | Q(versao__formulario__nome__icontains=termo)
            | Q(token__icontains=termo)
        )
        if digitos:
            filtro |= Q(paciente__cpf__contains=digitos)
        queryset = queryset.filter(filtro)

    agora = timezone.now()
    if status == LinkFormulario.Status.PENDENTE:
        queryset = queryset.filter(
            respondido_em__isnull=True,
            revogado_em__isnull=True,
            expira_em__gt=agora,
        )
    elif status == LinkFormulario.Status.RESPONDIDO:
        queryset = queryset.filter(respondido_em__isnull=False)
    elif status == LinkFormulario.Status.REVOGADO:
        queryset = queryset.filter(revogado_em__isnull=False)
    elif status == LinkFormulario.Status.EXPIRADO:
        queryset = queryset.filter(
            respondido_em__isnull=True,
            revogado_em__isnull=True,
            expira_em__lte=agora,
        )
    return queryset.order_by("-criado_em")


def obter_link_por_token(token):
    return (
        LinkFormulario.objects.select_related("paciente", "versao__formulario")
        .filter(token=token)
        .first()
    )
