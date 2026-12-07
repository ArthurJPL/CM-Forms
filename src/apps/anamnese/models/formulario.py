from django.conf import settings
from django.db import models


class Formulario(models.Model):
    """Modelo de anamnese mantido pela equipe gestora."""

    nome = models.CharField("nome", max_length=160)
    descricao = models.TextField("descrição", blank=True)
    ativo = models.BooleanField("ativo", default=True)
    criado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="formularios_criados",
    )
    criado_em = models.DateTimeField("criado em", auto_now_add=True)
    atualizado_em = models.DateTimeField("atualizado em", auto_now=True)

    class Meta:
        verbose_name = "Formulário"
        verbose_name_plural = "Formulários"
        ordering = ["nome"]

    def __str__(self):
        return self.nome

    @property
    def ultima_versao(self):
        return self.versoes.order_by("-numero").first()

    @property
    def versao_publicada_atual(self):
        return (
            self.versoes.filter(status=FormularioVersao.Status.PUBLICADA)
            .order_by("-numero")
            .first()
        )


class FormularioVersao(models.Model):
    """Versão imutável do formulário. Editar publicada cria uma nova versão."""

    class Status(models.TextChoices):
        RASCUNHO = "rascunho", "Rascunho"
        PUBLICADA = "publicada", "Publicada"

    formulario = models.ForeignKey(
        Formulario,
        on_delete=models.CASCADE,
        related_name="versoes",
    )
    numero = models.PositiveIntegerField("número")
    status = models.CharField(
        "status",
        max_length=20,
        choices=Status.choices,
        default=Status.RASCUNHO,
    )
    criado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="versoes_criadas",
    )
    criado_em = models.DateTimeField("criado em", auto_now_add=True)
    publicada_em = models.DateTimeField("publicada em", null=True, blank=True)

    class Meta:
        verbose_name = "Versão do formulário"
        verbose_name_plural = "Versões do formulário"
        ordering = ["formulario", "-numero"]
        constraints = [
            models.UniqueConstraint(
                fields=["formulario", "numero"],
                name="unique_versao_por_formulario",
            )
        ]

    def __str__(self):
        return f"{self.formulario.nome} — v{self.numero}"

    @property
    def editavel(self):
        return self.status == self.Status.RASCUNHO

    @property
    def publicada(self):
        return self.status == self.Status.PUBLICADA
