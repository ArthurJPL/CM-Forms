from django.db.models import Count, Q

from apps.anamnese.models import Formulario, FormularioVersao


def listar_formularios(*, busca=None):
    queryset = Formulario.objects.annotate(
        total_versoes=Count("versoes", distinct=True),
        total_respostas=Count("versoes__respostas", distinct=True),
    )
    if busca:
        queryset = queryset.filter(
            Q(nome__icontains=busca.strip()) | Q(descricao__icontains=busca.strip())
        )
    return queryset.order_by("nome")


def listar_versoes_publicadas(formulario=None):
    queryset = FormularioVersao.objects.filter(
        status=FormularioVersao.Status.PUBLICADA
    ).select_related("formulario")
    if formulario is not None:
        queryset = queryset.filter(formulario=formulario)
    return queryset.order_by("formulario__nome", "-numero")


def listar_versoes_do_formulario(formulario):
    return formulario.versoes.annotate(total_respostas=Count("respostas")).order_by("-numero")
