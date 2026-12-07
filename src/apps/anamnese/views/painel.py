from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from apps.anamnese.selectors.painel import (
    listar_ultimas_respostas,
    listar_ultimos_links,
    obter_indicadores,
)


@login_required
def painel(request):
    contexto = obter_indicadores()
    contexto["ultimos_links"] = listar_ultimos_links()
    contexto["ultimas_respostas"] = listar_ultimas_respostas()
    return render(request, "anamnese/painel.html", contexto)
