import uuid
from pathlib import Path

from django.db import models
from django.utils import timezone
from django.utils.text import slugify

from apps.anamnese.models.campo import Campo
from apps.anamnese.models.formulario import FormularioVersao
from apps.anamnese.models.link import LinkFormulario
from apps.anamnese.models.paciente import Paciente


def upload_para_privado(instance, filename):
    """Nome de arquivo opaco em diretório privado (sem acesso público por URL)."""
    sufixo = Path(filename).suffix.lower()
    nome = slugify(Path(filename).stem)[:60] or "arquivo"
    return f"privado/{timezone.now():%Y/%m}/{uuid.uuid4().hex}_{nome}{sufixo}"


class Resposta(models.Model):
    """Resposta enviada pelo paciente por meio de um link público."""

    link = models.OneToOneField(
        LinkFormulario,
        on_delete=models.PROTECT,
        related_name="resposta",
        verbose_name="link",
    )
    versao = models.ForeignKey(
        FormularioVersao,
        on_delete=models.PROTECT,
        related_name="respostas",
        verbose_name="versão",
    )
    paciente = models.ForeignKey(
        Paciente,
        on_delete=models.PROTECT,
        related_name="respostas",
        verbose_name="paciente",
    )
    respondido_em = models.DateTimeField("respondido em", auto_now_add=True)
    ip = models.GenericIPAddressField("IP", null=True, blank=True)
    user_agent = models.CharField("user agent", max_length=300, blank=True)
    consentimento_lgpd = models.BooleanField("consentimento LGPD", default=False)
    consentimento_em = models.DateTimeField("consentimento em", null=True, blank=True)

    class Meta:
        verbose_name = "Resposta"
        verbose_name_plural = "Respostas"
        ordering = ["-respondido_em"]

    def __str__(self):
        return f"Resposta de {self.paciente.nome_completo} — {self.versao}"


class RespostaCampo(models.Model):
    """Valor de um campo na resposta. Arquivos ficam em AnexoResposta."""

    resposta = models.ForeignKey(
        Resposta,
        on_delete=models.CASCADE,
        related_name="valores",
    )
    campo = models.ForeignKey(
        Campo,
        on_delete=models.PROTECT,
        related_name="valores",
    )
    valor_texto = models.TextField("valor texto", blank=True)
    valor_numero = models.DecimalField(
        "valor número",
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )
    valor_data = models.DateField("valor data", null=True, blank=True)
    valor_booleano = models.BooleanField("valor booleano", null=True, blank=True)
    opcoes = models.JSONField("opções selecionadas", default=list, blank=True)

    class Meta:
        verbose_name = "Valor de campo"
        verbose_name_plural = "Valores de campo"
        constraints = [
            models.UniqueConstraint(
                fields=["resposta", "campo"],
                name="unique_campo_por_resposta",
            )
        ]

    def __str__(self):
        return f"{self.campo.rotulo}: {self.valor_exibicao}"

    @property
    def valor_exibicao(self):
        tipo = self.campo.tipo
        if tipo == Campo.Tipo.DATA:
            return self.valor_data.strftime("%d/%m/%Y") if self.valor_data else ""
        if tipo in (Campo.Tipo.NUMERO, Campo.Tipo.ESCALA):
            if self.valor_numero is None:
                return ""
            numero = self.valor_numero
            if numero == numero.to_integral_value():
                return str(int(numero))
            return str(numero).replace(".", ",")
        if tipo in (Campo.Tipo.SIM_NAO, Campo.Tipo.CONSENTIMENTO):
            if self.valor_booleano is None:
                return ""
            return "Sim" if self.valor_booleano else "Não"
        if tipo == Campo.Tipo.SELECAO_MULTIPLA:
            return ", ".join(self.opcoes or [])
        if tipo in (Campo.Tipo.ARQUIVO, Campo.Tipo.ASSINATURA):
            nomes = [anexo.nome_original for anexo in self.anexos.all()]
            return ", ".join(nomes)
        return self.valor_texto


class AnexoResposta(models.Model):
    """Arquivo ou assinatura enviados em um campo, armazenados fora do acesso público."""

    resposta_campo = models.ForeignKey(
        RespostaCampo,
        on_delete=models.CASCADE,
        related_name="anexos",
    )
    arquivo = models.FileField("arquivo", upload_to=upload_para_privado)
    nome_original = models.CharField("nome original", max_length=255)
    tipo_mime = models.CharField("tipo MIME", max_length=100, blank=True)
    tamanho = models.PositiveIntegerField("tamanho em bytes", default=0)
    criado_em = models.DateTimeField("criado em", auto_now_add=True)

    class Meta:
        verbose_name = "Anexo"
        verbose_name_plural = "Anexos"
        ordering = ["criado_em"]

    def __str__(self):
        return self.nome_original
