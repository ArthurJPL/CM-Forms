from django.conf import settings
from django.db import models

from apps.anamnese.models.formulario import Formulario
from apps.anamnese.models.link import LinkFormulario
from apps.anamnese.models.paciente import Paciente
from apps.anamnese.models.resposta import Resposta


class EventoAuditoria(models.Model):
    """Trilha de auditoria das ações sensíveis do módulo de anamnese."""

    class Tipo(models.TextChoices):
        PACIENTE_CRIADO = "paciente_criado", "Paciente criado"
        PACIENTE_ATUALIZADO = "paciente_atualizado", "Paciente atualizado"
        FORMULARIO_CRIADO = "formulario_criado", "Formulário criado"
        FORMULARIO_ATUALIZADO = "formulario_atualizado", "Formulário atualizado"
        FORMULARIO_DUPLICADO = "formulario_duplicado", "Formulário duplicado"
        FORMULARIO_PUBLICADO = "formulario_publicado", "Formulário publicado"
        LINK_CRIADO = "link_criado", "Link criado"
        LINK_REVOGADO = "link_revogado", "Link revogado"
        LINK_REATIVADO = "link_reativado", "Link reativado"
        LINK_ACESSADO = "link_acessado", "Link acessado"
        RESPOSTA_ENVIADA = "resposta_enviada", "Resposta enviada"
        ARQUIVO_BAIXADO = "arquivo_baixado", "Arquivo baixado"
        CSV_EXPORTADO = "csv_exportado", "CSV exportado"

    tipo = models.CharField("tipo", max_length=40, choices=Tipo.choices)
    paciente = models.ForeignKey(
        Paciente,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="eventos",
    )
    formulario = models.ForeignKey(
        Formulario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="eventos",
    )
    link = models.ForeignKey(
        LinkFormulario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="eventos",
    )
    resposta = models.ForeignKey(
        Resposta,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="eventos",
    )
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="eventos_anamnese",
    )
    detalhe = models.CharField("detalhe", max_length=255, blank=True)
    ip = models.GenericIPAddressField("IP", null=True, blank=True)
    user_agent = models.CharField("user agent", max_length=300, blank=True)
    criado_em = models.DateTimeField("criado em", auto_now_add=True)

    class Meta:
        verbose_name = "Evento de auditoria"
        verbose_name_plural = "Eventos de auditoria"
        ordering = ["-criado_em"]

    def __str__(self):
        return f"{self.get_tipo_display()} — {self.criado_em:%d/%m/%Y %H:%M}"
