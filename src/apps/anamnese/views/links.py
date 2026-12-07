from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.anamnese.models import FormularioVersao, LinkFormulario, Paciente
from apps.anamnese.selectors.formularios import listar_versoes_publicadas
from apps.anamnese.selectors.links import listar_links
from apps.anamnese.services.links import criar_link, reativar_link, revogar_link
from apps.anamnese.views._comum import paginar, querystring_sem_page


@login_required
def links(request):
    status = request.GET.get("status", "").strip()
    if status not in {escolha for escolha, _ in LinkFormulario.Status.choices}:
        status = ""
    busca = request.GET.get("busca", "").strip()
    pagina = paginar(request, listar_links(status=status or None, busca=busca), 20)
    return render(
        request,
        "anamnese/links/lista.html",
        {
            "pagina": pagina,
            "status": status,
            "status_choices": LinkFormulario.Status.choices,
            "busca": busca,
            "querystring": querystring_sem_page(request),
        },
    )


@login_required
def link_criar(request, paciente_id):
    paciente = get_object_or_404(Paciente, pk=paciente_id)
    versoes = listar_versoes_publicadas()
    erro = ""
    if request.method == "POST":
        versao = get_object_or_404(
            FormularioVersao,
            pk=request.POST.get("versao") or 0,
            status=FormularioVersao.Status.PUBLICADA,
        )
        try:
            link = criar_link(
                paciente=paciente,
                versao=versao,
                usuario=request.user,
                validade_dias=request.POST.get("validade_dias") or 7,
                request=request,
            )
        except ValidationError as exc:
            erro = exc.messages[0]
        else:
            messages.success(request, "Link gerado. Copie e envie ao paciente.")
            return redirect("anamnese:paciente_detalhe", paciente_id=paciente.pk)
    return render(
        request,
        "anamnese/links/formulario.html",
        {"paciente": paciente, "versoes": versoes, "erro": erro},
    )


@login_required
@require_POST
def link_revogar(request, link_id):
    link = get_object_or_404(LinkFormulario, pk=link_id)
    try:
        revogar_link(link=link, usuario=request.user, request=request)
    except ValidationError as erro:
        messages.error(request, erro.messages[0])
    else:
        messages.success(request, "Link revogado.")
    return redirect("anamnese:paciente_detalhe", paciente_id=link.paciente_id)


@login_required
@require_POST
def link_reativar(request, link_id):
    link = get_object_or_404(LinkFormulario, pk=link_id)
    try:
        reativar_link(
            link=link,
            usuario=request.user,
            validade_dias=request.POST.get("validade_dias") or 7,
            request=request,
        )
    except ValidationError as erro:
        messages.error(request, erro.messages[0])
    else:
        messages.success(request, "Link reativado.")
    return redirect("anamnese:paciente_detalhe", paciente_id=link.paciente_id)
