from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from apps.anamnese.utils.cpf import formatar_cpf, mascarar_cpf, normalizar_cpf, nome_publico


class CPFTests(SimpleTestCase):
    def test_normaliza_cpf_valido(self):
        self.assertEqual(normalizar_cpf("111.444.777-35"), "11144477735")

    def test_rejeita_cpf_curto(self):
        with self.assertRaises(ValidationError):
            normalizar_cpf("123.456.789")

    def test_rejeita_cpf_repetido(self):
        with self.assertRaises(ValidationError):
            normalizar_cpf("111.111.111-11")

    def test_rejeita_digito_verificador_invalido(self):
        with self.assertRaises(ValidationError):
            normalizar_cpf("111.444.777-36")

    def test_formata_cpf(self):
        self.assertEqual(formatar_cpf("11144477735"), "111.444.777-35")

    def test_mascara_cpf_preserva_meio(self):
        self.assertEqual(mascarar_cpf("11144477735"), "***.444.777-**")

    def test_nome_publico_usa_primeiro_e_ultimo_nome(self):
        self.assertEqual(nome_publico("Maria das Dores Silva"), "Maria Silva")

    def test_nome_publico_com_um_nome(self):
        self.assertEqual(nome_publico("Maria"), "Maria")
