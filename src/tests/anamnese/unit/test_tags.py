from django.test import SimpleTestCase

from apps.anamnese.templatetags.anamnese_tags import get_item


class GetItemTests(SimpleTestCase):
    def test_retorna_vazio_quando_chave_ausente(self):
        self.assertEqual(get_item({}, 1), "")

    def test_retorna_vazio_quando_dicionario_ausente(self):
        self.assertEqual(get_item(None, 1), "")

    def test_retorna_valor_existente(self):
        self.assertEqual(get_item({1: "Ana"}, 1), "Ana")

    def test_normaliza_valor_none(self):
        self.assertEqual(get_item({1: None}, 1), "")
