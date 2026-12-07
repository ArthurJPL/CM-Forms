from django.utils import timezone

IDADE_MAXIMA_ANOS = 115


def limites_nascimento(hoje=None):
    hoje = hoje or timezone.localdate()
    try:
        minimo = hoje.replace(year=hoje.year - IDADE_MAXIMA_ANOS)
    except ValueError:
        minimo = hoje.replace(year=hoje.year - IDADE_MAXIMA_ANOS, day=28)
    return minimo, hoje


def erro_data_nascimento(data_nascimento, hoje=None):
    if data_nascimento is None:
        return None
    minimo, maximo = limites_nascimento(hoje)
    if data_nascimento < minimo:
        return (
            f"A data de nascimento não pode ser anterior a {minimo:%d/%m/%Y} "
            f"(limite de {IDADE_MAXIMA_ANOS} anos)."
        )
    if data_nascimento > maximo:
        return "A data de nascimento não pode estar no futuro."
    return None
