from django.db import models

from apps.anamnese.models.formulario import FormularioVersao


class Campo(models.Model):
    """Campo de uma versão de formulário, com condição de exibição opcional."""

    class Tipo(models.TextChoices):
        TEXTO_CURTO = "texto_curto", "Texto curto"
        TEXTO_LONGO = "texto_longo", "Texto longo"
        NUMERO = "numero", "Número"
        DATA = "data", "Data"
        SELECAO_UNICA = "selecao_unica", "Seleção única"
        SELECAO_MULTIPLA = "selecao_multipla", "Múltipla escolha"
        SIM_NAO = "sim_nao", "Sim/Não"
        ESCALA = "escala", "Escala"
        CABECALHO = "cabecalho", "Cabeçalho de seção"
        ARQUIVO = "arquivo", "Upload de arquivo"
        ASSINATURA = "assinatura", "Assinatura"
        CONSENTIMENTO = "consentimento", "Consentimento LGPD"

    class OperadorCondicao(models.TextChoices):
        IGUAL = "igual", "igual a"
        DIFERENTE = "diferente", "diferente de"
        CONTEM = "contem", "contém"
        NAO_CONTEM = "nao_contem", "não contém"
        PREENCHIDO = "preenchido", "está preenchido"
        NAO_PREENCHIDO = "nao_preenchido", "não está preenchido"
        MAIOR_QUE = "maior_que", "é maior que"
        MENOR_QUE = "menor_que", "é menor que"

    TIPOS_COM_OPCOES = (Tipo.SELECAO_UNICA, Tipo.SELECAO_MULTIPLA)

    versao = models.ForeignKey(
        FormularioVersao,
        on_delete=models.CASCADE,
        related_name="campos",
    )
    ordem = models.PositiveIntegerField("ordem")
    tipo = models.CharField("tipo", max_length=30, choices=Tipo.choices)
    rotulo = models.CharField("rótulo", max_length=200)
    texto_ajuda = models.TextField("texto de ajuda", blank=True)
    obrigatorio = models.BooleanField("obrigatório", default=False)
    opcoes = models.JSONField("opções", default=list, blank=True)
    configuracao = models.JSONField("configuração", default=dict, blank=True)
    campo_condicional = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="dependentes",
        verbose_name="exibir somente se",
    )
    operador_condicao = models.CharField(
        "operador da condição",
        max_length=20,
        choices=OperadorCondicao.choices,
        blank=True,
    )
    valor_condicao = models.CharField("valor da condição", max_length=200, blank=True)

    class Meta:
        verbose_name = "Campo"
        verbose_name_plural = "Campos"
        ordering = ["versao", "ordem"]
        constraints = [
            models.UniqueConstraint(
                fields=["versao", "ordem"],
                name="unique_campo_por_ordem_na_versao",
            )
        ]

    def __str__(self):
        return f"{self.ordem}. {self.rotulo} ({self.get_tipo_display()})"

    @property
    def tem_condicao(self):
        return bool(self.campo_condicional_id and self.operador_condicao)

    @property
    def exige_opcoes(self):
        return self.tipo in self.TIPOS_COM_OPCOES

    @property
    def eh_cabecalho(self):
        return self.tipo == self.Tipo.CABECALHO

    @property
    def aceita_arquivos(self):
        return self.tipo == self.Tipo.ARQUIVO

    @property
    def eh_assinatura(self):
        return self.tipo == self.Tipo.ASSINATURA

    @property
    def eh_consentimento(self):
        return self.tipo == self.Tipo.CONSENTIMENTO
