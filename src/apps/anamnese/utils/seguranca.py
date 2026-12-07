from django.core.cache import cache


def excedeu_limite(chave, limite, janela_segundos):
    """Limitador simples em cache local contra abuso de links públicos."""
    valor = cache.get(chave, 0)
    if valor >= limite:
        return True
    cache.set(chave, valor + 1, janela_segundos)
    return False


def aplicar_cabecalhos_privados(response):
    """Impede cache, indexação e vazamento de referrer em páginas públicas."""
    response["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response["Pragma"] = "no-cache"
    response["Referrer-Policy"] = "no-referrer"
    response["X-Robots-Tag"] = "noindex, nofollow, noarchive"
    return response
