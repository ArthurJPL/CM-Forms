from django.db.models import Q

from apps.anamnese.models import Paciente
from apps.anamnese.utils.cpf import somente_digitos


def listar_pacientes(*, busca=None, incluir_inativos=False):
    queryset = Paciente.objects.all()
    if not incluir_inativos:
        queryset = queryset.filter(ativo=True)
    if busca:
        termo = busca.strip()
        digitos = somente_digitos(termo)
        filtro = Q(nome_completo__icontains=termo) | Q(email__icontains=termo)
        if digitos:
            filtro |= Q(cpf__contains=digitos)
        queryset = queryset.filter(filtro)
    return queryset.order_by("nome_completo")
