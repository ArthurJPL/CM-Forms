from django import template

register = template.Library()


@register.filter
def get_item(dicionario, chave):
    if not dicionario:
        return ""
    try:
        valor = dicionario.get(chave, "")
    except AttributeError:
        return ""
    return "" if valor is None else valor


@register.filter
def faixa_escala(configuracao):
    configuracao = configuracao or {}
    try:
        minimo = int(configuracao.get("minimo", 1))
        maximo = int(configuracao.get("maximo", 5))
    except (TypeError, ValueError):
        minimo, maximo = 1, 5
    if minimo > maximo:
        minimo, maximo = maximo, minimo
    return range(minimo, maximo + 1)
