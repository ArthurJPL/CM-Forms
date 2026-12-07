from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.anamnese.utils.datas import erro_data_nascimento


class Paciente(models.Model):
    """Pessoa atendida pela clínica, identificada pelo CPF."""

    nome_completo = models.CharField("nome completo", max_length=160)
    cpf = models.CharField("CPF", max_length=11, unique=True)
    data_nascimento = models.DateField("data de nascimento", null=True, blank=True)
    telefone = models.CharField("telefone", max_length=20, blank=True)
    email = models.EmailField("e-mail", blank=True)
    observacoes = models.TextField("observações", blank=True)
    ativo = models.BooleanField("ativo", default=True)
    criado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pacientes_criados",
    )
    criado_em = models.DateTimeField("criado em", auto_now_add=True)
    atualizado_em = models.DateTimeField("atualizado em", auto_now=True)

    class Meta:
        verbose_name = "Paciente"
        verbose_name_plural = "Pacientes"
        ordering = ["nome_completo"]

    def __str__(self):
        return self.nome_completo

    def clean(self):
        super().clean()
        erro = erro_data_nascimento(self.data_nascimento)
        if erro:
            raise ValidationError({"data_nascimento": erro})

    @property
    def primeiro_nome(self):
        partes = self.nome_completo.split()
        return partes[0] if partes else ""

    @property
    def nome_publico(self):
        """Primeiro e último nome, como exibidos no link público."""
        partes = self.nome_completo.split()
        if not partes:
            return ""
        if len(partes) == 1:
            return partes[0]
        return f"{partes[0]} {partes[-1]}"

    @property
    def cpf_formatado(self):
        if len(self.cpf) != 11:
            return self.cpf
        return f"{self.cpf[:3]}.{self.cpf[3:6]}.{self.cpf[6:9]}-{self.cpf[9:]}"

    @property
    def cpf_mascarado(self):
        if len(self.cpf) != 11:
            return "***.***.***-**"
        return f"***.{self.cpf[3:6]}.{self.cpf[6:9]}-**"
