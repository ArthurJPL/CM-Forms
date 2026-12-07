import secrets

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone

from apps.anamnese.models.formulario import FormularioVersao
from apps.anamnese.models.paciente import Paciente


def gerar_token_link():
    return secrets.token_urlsafe(32)


class LinkFormulario(models.Model):
    """Link público e de uso único que associa paciente e versão do formulário."""

    class Status(models.TextChoices):
        PENDENTE = "pendente", "Pendente"
        RESPONDIDO = "respondido", "Respondido"
        REVOGADO = "revogado", "Revogado"
        EXPIRADO = "expirado", "Expirado"

    token = models.CharField("token", max_length=64, unique=True, default=gerar_token_link)
    paciente = models.ForeignKey(
        Paciente,
        on_delete=models.CASCADE,
        related_name="links",
        verbose_name="paciente",
    )
    versao = models.ForeignKey(
        FormularioVersao,
        on_delete=models.PROTECT,
        related_name="links",
        verbose_name="versão",
    )
    criado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="links_criados",
    )
    criado_em = models.DateTimeField("criado em", auto_now_add=True)
    expira_em = models.DateTimeField("expira em")
    revogado_em = models.DateTimeField("revogado em", null=True, blank=True)
    revogado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="links_revogados",
    )
    respondido_em = models.DateTimeField("respondido em", null=True, blank=True)

    class Meta:
        verbose_name = "Link de formulário"
        verbose_name_plural = "Links de formulário"
        ordering = ["-criado_em"]

    def __str__(self):
        return f"{self.paciente.nome_completo} — {self.versao}"

    @property
    def expirado(self):
        return timezone.now() >= self.expira_em

    @property
    def status_atual(self):
        if self.respondido_em:
            return self.Status.RESPONDIDO
        if self.revogado_em:
            return self.Status.REVOGADO
        if self.expirado:
            return self.Status.EXPIRADO
        return self.Status.PENDENTE

    @property
    def pode_responder(self):
        return self.status_atual == self.Status.PENDENTE

    @property
    def url_publica(self):
        return reverse("anamnese:formulario_publico", kwargs={"token": self.token})
