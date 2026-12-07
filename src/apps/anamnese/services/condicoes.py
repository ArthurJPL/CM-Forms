from decimal import Decimal, InvalidOperation

from apps.anamnese.models import Campo


def valor_bruto(campo, dados, arquivos):
    chave = f"campo_{campo.pk}"
    if campo.tipo == Campo.Tipo.SELECAO_MULTIPLA:
        if hasattr(dados, "getlist"):
            return dados.getlist(chave)
        valor = dados.get(chave, [])
        return valor if isinstance(valor, (list, tuple)) else [valor]
    if campo.tipo == Campo.Tipo.ARQUIVO:
        return arquivos.get(str(campo.pk), [])
    if campo.tipo == Campo.Tipo.ASSINATURA:
        return dados.get(f"{chave}_assinatura", "")
    if campo.tipo == Campo.Tipo.CONSENTIMENTO:
        return "sim" if dados.get(chave) else ""
    return dados.get(chave, "")


def _texto(valor):
    if isinstance(valor, (list, tuple)):
        return ""
    return str(valor or "").strip()


def _lista(valor):
    if isinstance(valor, (list, tuple)):
        return [str(item).strip().lower() for item in valor]
    return []


def _decimal(valor):
    try:
        return Decimal(_texto(valor).replace(",", "."))
    except (InvalidOperation, ValueError):
        return None


def avaliar_condicao(campo, dados, arquivos):
    """Avalia a condição de exibição de `campo` com os valores brutos enviados."""
    if not campo.tem_condicao:
        return True

    origem = campo.campo_condicional
    bruto = valor_bruto(origem, dados, arquivos)
    operador = campo.operador_condicao
    alvo = (campo.valor_condicao or "").strip()
    alvo_normalizado = alvo.lower()

    if operador == Campo.OperadorCondicao.PREENCHIDO:
        if isinstance(bruto, (list, tuple)):
            return len(bruto) > 0
        return bool(_texto(bruto))
    if operador == Campo.OperadorCondicao.NAO_PREENCHIDO:
        if isinstance(bruto, (list, tuple)):
            return len(bruto) == 0
        return not bool(_texto(bruto))

    if isinstance(bruto, (list, tuple)):
        valores = _lista(bruto)
        if operador == Campo.OperadorCondicao.IGUAL:
            return alvo_normalizado in valores
        if operador == Campo.OperadorCondicao.DIFERENTE:
            return alvo_normalizado not in valores
        if operador == Campo.OperadorCondicao.CONTEM:
            return any(alvo_normalizado in item for item in valores)
        if operador == Campo.OperadorCondicao.NAO_CONTEM:
            return not any(alvo_normalizado in item for item in valores)
        return False

    texto = _texto(bruto)
    texto_normalizado = texto.lower()
    if operador == Campo.OperadorCondicao.IGUAL:
        return texto_normalizado == alvo_normalizado
    if operador == Campo.OperadorCondicao.DIFERENTE:
        return texto_normalizado != alvo_normalizado
    if operador == Campo.OperadorCondicao.CONTEM:
        return alvo_normalizado in texto_normalizado
    if operador == Campo.OperadorCondicao.NAO_CONTEM:
        return alvo_normalizado not in texto_normalizado
    if operador in (Campo.OperadorCondicao.MAIOR_QUE, Campo.OperadorCondicao.MENOR_QUE):
        atual = _decimal(texto)
        comparado = _decimal(alvo)
        if atual is None or comparado is None:
            return False
        if operador == Campo.OperadorCondicao.MAIOR_QUE:
            return atual > comparado
        return atual < comparado
    return True


def campos_visiveis(versao, dados, arquivos):
    """Devolve {campo_id: bool} respeitando dependências em cadeia."""
    visiveis = {}
    for campo in versao.campos.order_by("ordem"):
        if not campo.tem_condicao:
            visiveis[campo.pk] = True
            continue
        origem_visivel = visiveis.get(campo.campo_condicional_id, True)
        visiveis[campo.pk] = origem_visivel and avaliar_condicao(campo, dados, arquivos)
    return visiveis
