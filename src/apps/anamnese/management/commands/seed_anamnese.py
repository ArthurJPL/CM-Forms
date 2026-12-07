from django.core.management.base import BaseCommand
from django.db import transaction

from apps.anamnese.models import Formulario
from apps.anamnese.services.formularios import (
    criar_campo,
    criar_formulario,
    publicar_versao,
)


class Command(BaseCommand):
    help = "Cria os modelos de anamnese iniciais (idempotente)."

    @transaction.atomic
    def handle(self, *args, **options):
        criados = 0
        for nome, descricao, campos in MODELOS:
            if Formulario.objects.filter(nome=nome).exists():
                self.stdout.write(f"Ignorado (já existe): {nome}")
                continue
            self._criar_modelo(nome, descricao, campos)
            criados += 1
        self.stdout.write(self.style.SUCCESS(f"{criados} modelo(s) criado(s)."))

    def _criar_modelo(self, nome, descricao, campos):
        formulario = criar_formulario(
            nome=nome,
            descricao=descricao,
            usuario=None,
        )
        versao = formulario.versoes.get()
        referencia = {}

        for campo in campos:
            dados = dict(campo)
            condicao = dados.pop("condicao", None)
            if condicao is not None:
                campo_origem, operador, valor = condicao
                dados["campo_condicional"] = referencia[campo_origem].pk
                dados["operador_condicao"] = operador
                dados["valor_condicao"] = valor
            criado = criar_campo(versao=versao, dados=dados, usuario=None)
            referencia[campo["rotulo"]] = criado

        publicar_versao(versao=versao, usuario=None)
        self.stdout.write(f"Criado: {nome}")


MODELOS = [
    (
        "Anamnese Geral Adulto",
        "Anamnese inicial para pacientes adultos.",
        [
            {"tipo": "cabecalho", "rotulo": "Identificação"},
            {"tipo": "texto_curto", "rotulo": "Profissão", "obrigatorio": False},
            {"tipo": "data", "rotulo": "Data da consulta", "obrigatorio": True},
            {"tipo": "texto_longo", "rotulo": "Queixa principal", "obrigatorio": True},
            {"tipo": "texto_longo", "rotulo": "Histórico da doença atual", "obrigatorio": False},
            {"tipo": "sim_nao", "rotulo": "Faz uso de medicamentos?", "obrigatorio": True},
            {
                "tipo": "texto_longo",
                "rotulo": "Quais medicamentos?",
                "obrigatorio": True,
                "condicao": ("Faz uso de medicamentos?", "igual", "sim"),
            },
            {"tipo": "texto_longo", "rotulo": "Alergias", "obrigatorio": False},
            {
                "tipo": "selecao_multipla",
                "rotulo": "Condições de saúde",
                "obrigatorio": False,
                "opcoes": ["Hipertensão", "Diabetes", "Asma", "Cardiopatia", "Nenhuma"],
            },
            {
                "tipo": "selecao_unica",
                "rotulo": "Pratica atividade física?",
                "obrigatorio": False,
                "opcoes": [
                    "Não",
                    "1 vez por semana",
                    "2 a 3 vezes por semana",
                    "4 ou mais vezes por semana",
                ],
            },
            {"tipo": "sim_nao", "rotulo": "Fuma?", "obrigatorio": False},
            {
                "tipo": "consentimento",
                "rotulo": "Autorizo o uso das informações para fins de atendimento clínico.",
                "obrigatorio": True,
            },
        ],
    ),
    (
        "Anamnese Pediátrica / Responsável",
        "Anamnese para pacientes menores de idade, respondida pelo responsável.",
        [
            {"tipo": "cabecalho", "rotulo": "Paciente e responsável"},
            {"tipo": "texto_curto", "rotulo": "Nome do responsável", "obrigatorio": True},
            {"tipo": "texto_curto", "rotulo": "Grau de parentesco", "obrigatorio": True},
            {"tipo": "texto_longo", "rotulo": "Motivo da consulta", "obrigatorio": True},
            {
                "tipo": "sim_nao",
                "rotulo": "O paciente faz uso de medicamentos?",
                "obrigatorio": True,
            },
            {
                "tipo": "texto_longo",
                "rotulo": "Quais medicamentos?",
                "obrigatorio": True,
                "condicao": ("O paciente faz uso de medicamentos?", "igual", "sim"),
            },
            {"tipo": "texto_longo", "rotulo": "Histórico de alergias", "obrigatorio": False},
            {
                "tipo": "sim_nao",
                "rotulo": "Possui diagnóstico de alguma condição crônica?",
                "obrigatorio": True,
            },
            {
                "tipo": "texto_longo",
                "rotulo": "Qual condição crônica?",
                "obrigatorio": True,
                "condicao": ("Possui diagnóstico de alguma condição crônica?", "igual", "sim"),
            },
            {"tipo": "texto_longo", "rotulo": "Observações adicionais", "obrigatorio": False},
            {
                "tipo": "consentimento",
                "rotulo": "Responsável autoriza o uso das informações para fins de atendimento clínico.",
                "obrigatorio": True,
            },
        ],
    ),
    (
        "Histórico Clínico, Alergias e Medicamentos",
        "Levantamento de histórico clínico, alergias e medicamentos em uso.",
        [
            {"tipo": "cabecalho", "rotulo": "Histórico clínico"},
            {"tipo": "texto_longo", "rotulo": "Doenças prévias", "obrigatorio": False},
            {"tipo": "texto_longo", "rotulo": "Cirurgias realizadas", "obrigatorio": False},
            {
                "tipo": "sim_nao",
                "rotulo": "Possui alergia a medicamentos?",
                "obrigatorio": True,
            },
            {
                "tipo": "texto_longo",
                "rotulo": "Quais medicamentos?",
                "obrigatorio": True,
                "condicao": ("Possui alergia a medicamentos?", "igual", "sim"),
            },
            {
                "tipo": "sim_nao",
                "rotulo": "Possui alergia a alimentos?",
                "obrigatorio": True,
            },
            {
                "tipo": "texto_longo",
                "rotulo": "Quais alimentos?",
                "obrigatorio": True,
                "condicao": ("Possui alergia a alimentos?", "igual", "sim"),
            },
            {"tipo": "texto_longo", "rotulo": "Medicamentos em uso", "obrigatorio": False},
            {"tipo": "texto_longo", "rotulo": "Suplementos e vitaminas", "obrigatorio": False},
            {
                "tipo": "selecao_unica",
                "rotulo": "Frequência de acompanhamento médico",
                "obrigatorio": False,
                "opcoes": ["Nunca", "Anual", "Semestral", "Mensal"],
            },
            {
                "tipo": "consentimento",
                "rotulo": "Autorizo o uso das informações para fins de atendimento clínico.",
                "obrigatorio": True,
            },
        ],
    ),
]
