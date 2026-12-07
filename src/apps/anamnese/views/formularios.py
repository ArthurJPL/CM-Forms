from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.anamnese.models import Campo, EventoAuditoria, Formulario, FormularioVersao
from apps.anamnese.selectors.formularios import listar_formularios
from apps.anamnese.services.auditoria import registrar_evento
from apps.anamnese.services.formularios import (
    atualizar_campo,
    atualizar_formulario,
    criar_campo,
    criar_formulario,
    duplicar_formulario,
    excluir_campo,
    mover_campo,
    obter_versao_em_edicao,
    publicar_versao,
)
from apps.anamnese.services.respostas import gerar_csv_formulario
from apps.anamnese.views._comum import dados_do_campo, erros_da_view
from apps.core.decorators import gestor_requerido


def _primeira_mensagem(erro):
    return erro.messages[0]


@gestor_requerido
def formularios(request):
    busca = request.GET.get("busca", "").strip()
    return render(
        request,
        "anamnese/formularios/lista.html",
        {"formularios": listar_formularios(busca=busca), "busca": busca},
    )


@gestor_requerido
def formulario_criar(request):
    dados = {}
    erros = {}
    if request.method == "POST":
        dados = {
            "nome": request.POST.get("nome", ""),
            "descricao": request.POST.get("descricao", ""),
        }
        try:
            formulario = criar_formulario(
                nome=dados["nome"],
                descricao=dados["descricao"],
                usuario=request.user,
                request=request,
            )
        except ValidationError as erro:
            erros = erros_da_view(erro)
        else:
            messages.success(request, "Formulário criado. Adicione os campos e publique.")
            return redirect("anamnese:formulario_versao", formulario_id=formulario.pk)
    return render(
        request,
        "anamnese/formularios/formulario.html",
        {"dados": dados, "erros": erros, "formulario": None},
    )


@gestor_requerido
def formulario_editar(request, formulario_id):
    formulario = get_object_or_404(Formulario, pk=formulario_id)
    dados = {"nome": formulario.nome, "descricao": formulario.descricao}
    erros = {}
    if request.method == "POST":
        dados = {
            "nome": request.POST.get("nome", ""),
            "descricao": request.POST.get("descricao", ""),
        }
        try:
            atualizar_formulario(
                formulario=formulario,
                nome=dados["nome"],
                descricao=dados["descricao"],
                usuario=request.user,
                request=request,
            )
        except ValidationError as erro:
            erros = erros_da_view(erro)
        else:
            messages.success(request, "Dados do formulário atualizados.")
            return redirect("anamnese:formularios")
    return render(
        request,
        "anamnese/formularios/formulario.html",
        {"dados": dados, "erros": erros, "formulario": formulario},
    )


@gestor_requerido
def formulario_versao(request, formulario_id):
    formulario = get_object_or_404(Formulario, pk=formulario_id)
    versao = obter_versao_em_edicao(formulario=formulario, usuario=request.user)
    return render(
        request,
        "anamnese/formularios/versao.html",
        {
            "formulario": formulario,
            "versao": versao,
            "campos": versao.campos.select_related("campo_condicional").order_by("ordem"),
            "tipos": Campo.Tipo.choices,
            "operadores": Campo.OperadorCondicao.choices,
        },
    )


@gestor_requerido
@require_POST
def campo_criar(request, formulario_id):
    formulario = get_object_or_404(Formulario, pk=formulario_id)
    versao = obter_versao_em_edicao(formulario=formulario, usuario=request.user)
    try:
        criar_campo(versao=versao, dados=dados_do_campo(request), usuario=request.user, request=request)
    except ValidationError as erro:
        messages.error(request, _primeira_mensagem(erro))
    else:
        messages.success(request, "Campo adicionado.")
    return redirect("anamnese:formulario_versao", formulario_id=formulario.pk)


@gestor_requerido
@require_POST
def campo_editar(request, formulario_id, campo_id):
    formulario = get_object_or_404(Formulario, pk=formulario_id)
    campo = get_object_or_404(Campo, pk=campo_id, versao__formulario=formulario)
    try:
        atualizar_campo(campo=campo, dados=dados_do_campo(request), usuario=request.user, request=request)
    except ValidationError as erro:
        messages.error(request, _primeira_mensagem(erro))
    else:
        messages.success(request, "Campo atualizado.")
    return redirect("anamnese:formulario_versao", formulario_id=formulario.pk)


@gestor_requerido
@require_POST
def campo_excluir(request, formulario_id, campo_id):
    formulario = get_object_or_404(Formulario, pk=formulario_id)
    campo = get_object_or_404(Campo, pk=campo_id, versao__formulario=formulario)
    try:
        excluir_campo(campo=campo, usuario=request.user, request=request)
    except ValidationError as erro:
        messages.error(request, _primeira_mensagem(erro))
    else:
        messages.success(request, "Campo excluído.")
    return redirect("anamnese:formulario_versao", formulario_id=formulario.pk)


@gestor_requerido
@require_POST
def campo_mover(request, formulario_id, campo_id, direcao):
    if direcao not in ("cima", "baixo"):
        messages.error(request, "Direção inválida.")
        return redirect("anamnese:formulario_versao", formulario_id=formulario_id)
    formulario = get_object_or_404(Formulario, pk=formulario_id)
    campo = get_object_or_404(Campo, pk=campo_id, versao__formulario=formulario)
    try:
        mover_campo(campo=campo, direcao=direcao, usuario=request.user, request=request)
    except ValidationError as erro:
        messages.error(request, _primeira_mensagem(erro))
    return redirect("anamnese:formulario_versao", formulario_id=formulario.pk)


@gestor_requerido
@require_POST
def formulario_publicar(request, formulario_id):
    formulario = get_object_or_404(Formulario, pk=formulario_id)
    versao = obter_versao_em_edicao(formulario=formulario, usuario=request.user)
    try:
        publicar_versao(versao=versao, usuario=request.user, request=request)
    except ValidationError as erro:
        messages.error(request, _primeira_mensagem(erro))
        return redirect("anamnese:formulario_versao", formulario_id=formulario.pk)
    messages.success(request, f"Versão {versao.numero} publicada.")
    return redirect("anamnese:formularios")


@gestor_requerido
@require_POST
def formulario_duplicar(request, formulario_id):
    formulario = get_object_or_404(Formulario, pk=formulario_id)
    try:
        novo = duplicar_formulario(formulario=formulario, usuario=request.user, request=request)
    except ValidationError as erro:
        messages.error(request, _primeira_mensagem(erro))
        return redirect("anamnese:formularios")
    messages.success(request, "Formulário duplicado como rascunho.")
    return redirect("anamnese:formulario_versao", formulario_id=novo.pk)


@login_required
def formulario_exportar(request, formulario_id):
    formulario = get_object_or_404(Formulario, pk=formulario_id)
    versao = None
    versao_id = request.GET.get("versao")
    if versao_id:
        versao = get_object_or_404(FormularioVersao, pk=versao_id, formulario=formulario)
    conteudo, nome = gerar_csv_formulario(formulario, versao)
    registrar_evento(
        tipo=EventoAuditoria.Tipo.CSV_EXPORTADO,
        usuario=request.user,
        formulario=formulario,
        detalhe=f"{formulario.nome} — v{versao.numero if versao else 'todas'}",
        request=request,
    )
    resposta = HttpResponse(conteudo, content_type="text/csv; charset=utf-8")
    resposta["Content-Disposition"] = f'attachment; filename="{nome}"'
    return resposta
