import re

from django.core.exceptions import ValidationError


def somente_digitos(valor):
    return re.sub(r"\D", "", valor or "")


def normalizar_cpf(valor):
    """Valida e devolve o CPF apenas com dígitos."""
    digitos = somente_digitos(valor)
    if len(digitos) != 11:
        raise ValidationError("Informe um CPF com 11 dígitos.")
    if len(set(digitos)) == 1:
        raise ValidationError("CPF inválido.")

    for tamanho in (9, 10):
        soma = sum(int(digitos[i]) * (tamanho + 1 - i) for i in range(tamanho))
        digito = (soma * 10) % 11
        if digito == 10:
            digito = 0
        if int(digitos[tamanho]) != digito:
            raise ValidationError("CPF inválido.")

    return digitos


def formatar_cpf(cpf):
    digitos = somente_digitos(cpf)
    if len(digitos) != 11:
        return cpf
    return f"{digitos[:3]}.{digitos[3:6]}.{digitos[6:9]}-{digitos[9:]}"


def mascarar_cpf(cpf):
    digitos = somente_digitos(cpf)
    if len(digitos) != 11:
        return "***.***.***-**"
    return f"***.{digitos[3:6]}.{digitos[6:9]}-**"


def nome_publico(nome_completo):
    partes = (nome_completo or "").split()
    if not partes:
        return ""
    if len(partes) == 1:
        return partes[0]
    return f"{partes[0]} {partes[-1]}"
