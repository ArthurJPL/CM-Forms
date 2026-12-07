from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, render

from apps.anamnese.models import AnexoResposta, EventoAuditoria, Formulario, FormularioVersao
from apps.anamnese.selectors.formularios import listar_formularios
from apps.anamnese.selectors.respostas import listar_respostas, obter_resposta
from apps.anamnese.services.auditoria import registrar_evento
from apps.anamnese.services.respostas import gerar_csv_resposta
from apps.anamnese.utils.arquivos import mime_do_arquivo
from apps.anamnese.views._comum import paginar, querystring_sem_page
from apps.core.decorators import gestor_requerido


def _filtros(request):
    formulario = None
    versao = None
    formulario_id = request.GET.get("formulario")
    versao_id = request.GET.get("versao")
    if formulario_id:
        formulario = get_object_or_404(Formulario, pk=formulario_id)
    if versao_id:
        versao = get_object_or_404(FormularioVersao, pk=versao_id)
        if formulario is not None and versao.formulario_id != formulario.pk:
            raise Http404
        formulario = versao.formulario
    return formulario, versao


@login_required
def respostas(request):
    formulario, versao = _filtros(request)
    busca = request.GET.get("busca", "").strip()
    pagina = paginar(
        request,
        listar_respostas(formulario=formulario, versao=versao, busca=busca),
        20,
    )
    return render(
        request,
        "anamnese/respostas/lista.html",
        {
            "pagina": pagina,
            "formularios": listar_formularios(),
            "formulario": formulario,
            "versao": versao,
            "busca": busca,
            "querystring": querystring_sem_page(request),
        },
    )


@login_required
def resposta_detalhe(request, resposta_id):
    resposta = obter_resposta(resposta_id)
    if resposta is None:
        raise Http404
    valores = {valor.campo_id: valor for valor in resposta.valores.all()}
    linhas = [
        (campo, valores.get(campo.pk))
        for campo in resposta.versao.campos.order_by("ordem")
    ]
    return render(
        request,
        "anamnese/respostas/detalhe.html",
        {"resposta": resposta, "linhas": linhas},
    )


@login_required
def resposta_exportar(request, resposta_id):
    resposta = obter_resposta(resposta_id)
    if resposta is None:
        raise Http404
    conteudo, nome = gerar_csv_resposta(resposta)
    registrar_evento(
        tipo=EventoAuditoria.Tipo.CSV_EXPORTADO,
        usuario=request.user,
        paciente=resposta.paciente,
        formulario=resposta.versao.formulario,
        resposta=resposta,
        detalhe=f"Resposta {resposta.pk}",
        request=request,
    )
    retorno = HttpResponse(conteudo, content_type="text/csv; charset=utf-8")
    retorno["Content-Disposition"] = f'attachment; filename="{nome}"'
    return retorno


@gestor_requerido
def anexo_baixar(request, anexo_id):
    anexo = get_object_or_404(
        AnexoResposta.objects.select_related(
            "resposta_campo__resposta__paciente",
            "resposta_campo__campo",
        ),
        pk=anexo_id,
    )
    try:
        arquivo = anexo.arquivo.open("rb")
    except FileNotFoundError:
        raise Http404
    registrar_evento(
        tipo=EventoAuditoria.Tipo.ARQUIVO_BAIXADO,
        usuario=request.user,
        paciente=anexo.resposta_campo.resposta.paciente,
        formulario=anexo.resposta_campo.resposta.versao.formulario,
        resposta=anexo.resposta_campo.resposta,
        detalhe=anexo.nome_original,
        request=request,
    )
    return FileResponse(
        arquivo,
        as_attachment=True,
        filename=anexo.nome_original,
        content_type=mime_do_arquivo(anexo.arquivo.name),
    )
