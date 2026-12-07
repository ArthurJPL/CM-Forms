from django.core.exceptions import ValidationError
from django.core.paginator import Paginator

from apps.anamnese.models import Campo
from apps.core.utils.formularios import erros_por_campo


def dados_do_paciente(request):
    return {
        "nome_completo": request.POST.get("nome_completo", ""),
        "cpf": request.POST.get("cpf", ""),
        "data_nascimento": request.POST.get("data_nascimento", ""),
        "telefone": request.POST.get("telefone", ""),
        "email": request.POST.get("email", ""),
        "observacoes": request.POST.get("observacoes", ""),
    }


def dados_do_campo(request):
    return {
        "tipo": request.POST.get("tipo", ""),
        "rotulo": request.POST.get("rotulo", ""),
        "texto_ajuda": request.POST.get("texto_ajuda", ""),
        "obrigatorio": request.POST.get("obrigatorio"),
        "opcoes": request.POST.get("opcoes", ""),
        "escala_minimo": request.POST.get("escala_minimo", ""),
        "escala_maximo": request.POST.get("escala_maximo", ""),
        "escala_rotulo_min": request.POST.get("escala_rotulo_min", ""),
        "escala_rotulo_max": request.POST.get("escala_rotulo_max", ""),
        "max_arquivos": request.POST.get("max_arquivos", ""),
        "campo_condicional": request.POST.get("campo_condicional", ""),
        "operador_condicao": request.POST.get("operador_condicao", ""),
        "valor_condicao": request.POST.get("valor_condicao", ""),
    }


def paginar(request, queryset, por_pagina=20):
    paginador = Paginator(queryset, por_pagina)
    return paginador.get_page(request.GET.get("page"))


def querystring_sem_page(request):
    parametros = request.GET.copy()
    parametros.pop("page", None)
    return parametros.urlencode()


def erros_da_view(erro):
    return erros_por_campo(erro)


def erros_do_formulario_publico(erro):
    if not isinstance(erro, ValidationError):
        return {"geral": str(erro)}
    erros = {}
    if hasattr(erro, "error_dict"):
        for chave, mensagens in erro.message_dict.items():
            if chave.startswith("campo_"):
                try:
                    erros[int(chave.split("_", 1)[1])] = mensagens[0]
                except (ValueError, IndexError):
                    erros["geral"] = mensagens[0]
            else:
                erros["geral"] = mensagens[0]
    else:
        erros["geral"] = erro.messages[0]
    return erros


def valores_do_post(request, campos):
    valores = {}
    for campo in campos:
        chave = f"campo_{campo.pk}"
        if campo.tipo == Campo.Tipo.SELECAO_MULTIPLA:
            valores[campo.pk] = request.POST.getlist(chave)
        elif campo.tipo == Campo.Tipo.ASSINATURA:
            valores[campo.pk] = request.POST.get(f"{chave}_assinatura", "")
        else:
            valores[campo.pk] = request.POST.get(chave, "")
    return valores


def arquivos_do_post(request, campos):
    return {
        str(campo.pk): request.FILES.getlist(f"campo_{campo.pk}")
        for campo in campos
        if campo.tipo == Campo.Tipo.ARQUIVO
    }
