from django.test import SimpleTestCase

from apps.anamnese.utils.csv import proteger_celula_csv


class ProtecaoCsvTests(SimpleTestCase):
    def test_neutraliza_formulas(self):
        self.assertEqual(proteger_celula_csv("=1+1"), "'=1+1")
        self.assertEqual(proteger_celula_csv("+55"), "'+55")
        self.assertEqual(proteger_celula_csv("-1"), "'-1")
        self.assertEqual(proteger_celula_csv("@cmd"), "'@cmd")

    def test_preserva_texto_comum(self):
        self.assertEqual(proteger_celula_csv("Maria"), "Maria")
        self.assertEqual(proteger_celula_csv(None), "")
        self.assertEqual(proteger_celula_csv(""), "")
