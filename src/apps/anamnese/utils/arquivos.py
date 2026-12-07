from pathlib import Path

from django.core.exceptions import ValidationError

LIMITE_PADRAO_MB = 10
LIMITE_ASSINATURA_MB = 1
MAXIMO_ARQUIVOS_POR_CAMPO = 5

ASSINATURAS = {
    ".pdf": (b"%PDF",),
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
    ".png": (b"\x89PNG\r\n\x1a\n",),
}

MIMES = {
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
}


def validar_arquivo(arquivo, *, somente_png=False):
    """Valida extensão, tamanho e assinatura binária de um upload."""
    extensao = Path(arquivo.name or "").suffix.lower()
    permitidas = {".png"} if somente_png else set(ASSINATURAS)
    if extensao not in permitidas:
        if somente_png:
            raise ValidationError("A assinatura deve ser um arquivo PNG.")
        raise ValidationError("Envie arquivos PDF, JPG, JPEG ou PNG.")

    limite_mb = LIMITE_ASSINATURA_MB if somente_png else LIMITE_PADRAO_MB
    if arquivo.size > limite_mb * 1024 * 1024:
        raise ValidationError(f"O arquivo deve ter no máximo {limite_mb} MB.")

    arquivo.seek(0)
    cabecalho = arquivo.read(8)
    arquivo.seek(0)
    if not any(cabecalho.startswith(assinatura) for assinatura in ASSINATURAS[extensao]):
        raise ValidationError("O conteúdo do arquivo não corresponde à extensão informada.")

    return extensao


def mime_do_arquivo(nome):
    return MIMES.get(Path(nome or "").suffix.lower(), "application/octet-stream")
