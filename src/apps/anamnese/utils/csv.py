def proteger_celula_csv(valor):
    """Neutraliza fórmulas ao abrir o CSV no Excel/LibreOffice (CSV injection)."""
    texto = "" if valor is None else str(valor)
    if texto and texto[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + texto
    return texto
