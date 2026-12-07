from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render

from apps.anamnese.models import Paciente
from apps.anamnese.selectors.links import listar_links
from apps.anamnese.selectors.pacientes import listar_pacientes
from apps.anamnese.selectors.respostas import listar_respostas
from apps.anamnese.services.pacientes import atualizar_paciente, criar_paciente
from apps.anamnese.utils.datas import limites_nascimento
from apps.anamnese.views._comum import (
    dados_do_paciente,
    erros_da_view,
    paginar,
    querystring_sem_page,
)


def _contexto_formulario(*, dados, erros, paciente=None):
    minimo, maximo = limites_nascimento()
    return {
        "dados": dados,
        "erros": erros,
        "paciente": paciente,
        "data_nascimento_min": minimo.isoformat(),
        "data_nascimento_max": maximo.isoformat(),
    }


@login_required
def pacientes(request):
    busca = request.GET.get("busca", "").strip()
    pagina = paginar(request, listar_pacientes(busca=busca), 20)
    return render(
        request,
        "anamnese/pacientes/lista.html",
        {
            "pagina": pagina,
            "busca": busca,
            "querystring": querystring_sem_page(request),
        },
    )


@login_required
def paciente_criar(request):
    dados = {}
    erros = {}
    if request.method == "POST":
        dados = dados_do_paciente(request)
        try:
            paciente = criar_paciente(dados=dados, usuario=request.user, request=request)
        except ValidationError as erro:
            erros = erros_da_view(erro)
        else:
            messages.success(request, "Paciente cadastrado.")
            return redirect("anamnese:paciente_detalhe", paciente_id=paciente.pk)
    return render(
        request,
        "anamnese/pacientes/formulario.html",
        _contexto_formulario(dados=dados, erros=erros),
    )


@login_required
def paciente_detalhe(request, paciente_id):
    paciente = get_object_or_404(Paciente, pk=paciente_id)
    links = listar_links(paciente=paciente)
    respostas = listar_respostas(paciente=paciente)
    return render(
        request,
        "anamnese/pacientes/detalhe.html",
        {"paciente": paciente, "links": links, "respostas": respostas},
    )


@login_required
def paciente_editar(request, paciente_id):
    paciente = get_object_or_404(Paciente, pk=paciente_id)
    dados = {
        "nome_completo": paciente.nome_completo,
        "cpf": paciente.cpf_formatado,
        "data_nascimento": paciente.data_nascimento.isoformat() if paciente.data_nascimento else "",
        "telefone": paciente.telefone,
        "email": paciente.email,
        "observacoes": paciente.observacoes,
    }
    erros = {}
    if request.method == "POST":
        dados = dados_do_paciente(request)
        try:
            atualizar_paciente(
                paciente=paciente,
                dados=dados,
                usuario=request.user,
                request=request,
            )
        except ValidationError as erro:
            erros = erros_da_view(erro)
        else:
            messages.success(request, "Paciente atualizado.")
            return redirect("anamnese:paciente_detalhe", paciente_id=paciente.pk)
    return render(
        request,
        "anamnese/pacientes/formulario.html",
        _contexto_formulario(dados=dados, erros=erros, paciente=paciente),
    )
