from datetime import date

from django.test import SimpleTestCase

from apps.anamnese.utils.datas import erro_data_nascimento, limites_nascimento


class LimitesNascimentoTests(SimpleTestCase):
    def test_limites_para_data_comum(self):
        self.assertEqual(
            limites_nascimento(date(2026, 12, 7)),
            (date(1911, 12, 7), date(2026, 12, 7)),
        )

    def test_limite_em_29_de_fevereiro(self):
        self.assertEqual(
            limites_nascimento(date(2024, 2, 29)),
            (date(1909, 2, 28), date(2024, 2, 29)),
        )


class ErroDataNascimentoTests(SimpleTestCase):
    def test_data_no_limite_minimo(self):
        self.assertIsNone(
            erro_data_nascimento(date(1911, 12, 7), hoje=date(2026, 12, 7))
        )

    def test_data_anterior_ao_limite(self):
        erro = erro_data_nascimento(date(1911, 12, 6), hoje=date(2026, 12, 7))
        self.assertIn("07/12/1911", erro)

    def test_data_de_hoje(self):
        self.assertIsNone(
            erro_data_nascimento(date(2026, 12, 7), hoje=date(2026, 12, 7))
        )

    def test_data_futura(self):
        erro = erro_data_nascimento(date(2026, 12, 8), hoje=date(2026, 12, 7))
        self.assertEqual(erro, "A data de nascimento não pode estar no futuro.")

    def test_data_vazia(self):
        self.assertIsNone(erro_data_nascimento(None, hoje=date(2026, 12, 7)))
