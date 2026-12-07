from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


@login_required
def home_view(request):
    """Ponto de entrada autenticado: leva ao painel da anamnese."""
    return redirect("anamnese:painel")
