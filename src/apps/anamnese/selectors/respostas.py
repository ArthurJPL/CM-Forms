from django.db.models import Q

from apps.anamnese.models import Resposta
from apps.anamnese.utils.cpf import somente_digitos


def listar_respostas(*, formulario=None, versao=None, paciente=None, busca=None):
    queryset = Resposta.objects.select_related(
        "paciente", "versao__formulario", "link"
    ).prefetch_related("valores__campo", "valores__anexos")
    if formulario is not None:
        queryset = queryset.filter(versao__formulario=formulario)
    if versao is not None:
        queryset = queryset.filter(versao=versao)
    if paciente is not None:
        queryset = queryset.filter(paciente=paciente)
    if busca:
        termo = busca.strip()
        digitos = somente_digitos(termo)
        filtro = (
            Q(paciente__nome_completo__icontains=termo)
            | Q(versao__formulario__nome__icontains=termo)
            | Q(paciente__email__icontains=termo)
        )
        if digitos:
            filtro |= Q(paciente__cpf__contains=digitos)
        queryset = queryset.filter(filtro)
    return queryset.order_by("-respondido_em")


def obter_resposta(resposta_id):
    return (
        Resposta.objects.select_related("paciente", "versao__formulario", "link")
        .prefetch_related("valores__campo", "valores__anexos")
        .filter(pk=resposta_id)
        .first()
    )
