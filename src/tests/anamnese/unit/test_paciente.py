from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from apps.anamnese.models import Paciente
from apps.anamnese.utils.datas import limites_nascimento


class PacienteCleanTests(SimpleTestCase):
    def _paciente(self, data_nascimento):
        return Paciente(
            nome_completo="Paciente Teste",
            cpf="52998224725",
            data_nascimento=data_nascimento,
        )

    def test_clean_aceita_data_no_limite(self):
        minimo, _ = limites_nascimento()
        self._paciente(minimo).clean()

    def test_clean_rejeita_data_anterior_ao_limite(self):
        minimo, _ = limites_nascimento()
        with self.assertRaises(ValidationError) as contexto:
            self._paciente(minimo - timedelta(days=1)).clean()
        self.assertIn("data_nascimento", contexto.exception.message_dict)

    def test_clean_rejeita_data_futura(self):
        _, maximo = limites_nascimento()
        with self.assertRaises(ValidationError) as contexto:
            self._paciente(maximo + timedelta(days=1)).clean()
        self.assertIn("data_nascimento", contexto.exception.message_dict)
