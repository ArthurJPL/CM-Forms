from importlib import import_module

from django.test import TestCase

from apps.anamnese.models import Campo, Formulario

migracao_climaterio = import_module(
    "apps.anamnese.migrations.0002_formulario_nevoa_mental_climaterio"
)


class FormularioNevoaMentalClimaterioTests(TestCase):
    def test_formulario_criado_publicado_pela_migration(self):
        formulario = Formulario.objects.get(
            nome=migracao_climaterio.NOME_FORMULARIO
        )
        versao = formulario.versao_publicada_atual
        self.assertIsNotNone(versao)
        self.assertIsNotNone(versao.publicada_em)

        campos = list(versao.campos.order_by("ordem"))
        cabecalhos = [campo for campo in campos if campo.tipo == Campo.Tipo.CABECALHO]
        selecoes = [
            campo
            for campo in campos
            if campo.tipo == Campo.Tipo.SELECAO_MULTIPLA
        ]
        consentimentos = [
            campo for campo in campos if campo.tipo == Campo.Tipo.CONSENTIMENTO
        ]

        self.assertEqual(len(cabecalhos), 6)
        self.assertEqual(len(selecoes), 6)
        self.assertEqual(len(consentimentos), 1)
        self.assertTrue(consentimentos[0].obrigatorio)

        for (titulo, opcoes), cabecalho, selecao in zip(
            migracao_climaterio.SECOES, cabecalhos, selecoes
        ):
            self.assertEqual(cabecalho.rotulo, titulo)
            self.assertEqual(selecao.opcoes, opcoes)
            self.assertFalse(selecao.obrigatorio)
