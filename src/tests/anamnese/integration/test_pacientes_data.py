from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.anamnese.models import Paciente
from apps.anamnese.utils.datas import limites_nascimento
from tests._apoio import criar_usuario_com_setor, login


class PacienteDataNascimentoTests(TestCase):
    def setUp(self):
        self.colaborador = criar_usuario_com_setor("Recepção", "colaborador")
        self.paciente = Paciente.objects.create(
            nome_completo="Maria das Dores Silva",
            cpf="11144477735",
        )

    def _dados(self, **extras):
        dados = {
            "nome_completo": "Paciente Limite",
            "cpf": "52998224725",
            "data_nascimento": "",
            "telefone": "",
            "email": "",
            "observacoes": "",
        }
        dados.update(extras)
        return dados

    def test_cadastro_aceita_data_no_limite_minimo(self):
        minimo, _ = limites_nascimento()
        resposta = login(self.colaborador).post(
            reverse("anamnese:paciente_criar"),
            self._dados(data_nascimento=minimo.isoformat()),
        )
        self.assertEqual(resposta.status_code, 302)
        self.assertTrue(
            Paciente.objects.filter(cpf="52998224725", data_nascimento=minimo).exists()
        )

    def test_cadastro_rejeita_data_anterior_ao_limite(self):
        minimo, _ = limites_nascimento()
        resposta = login(self.colaborador).post(
            reverse("anamnese:paciente_criar"),
            self._dados(data_nascimento=(minimo - timedelta(days=1)).isoformat()),
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "limite de 115 anos")
        self.assertFalse(Paciente.objects.filter(cpf="52998224725").exists())

    def test_cadastro_rejeita_data_futura(self):
        amanha = timezone.localdate() + timedelta(days=1)
        resposta = login(self.colaborador).post(
            reverse("anamnese:paciente_criar"),
            self._dados(data_nascimento=amanha.isoformat()),
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "não pode estar no futuro")
        self.assertFalse(Paciente.objects.filter(cpf="52998224725").exists())

    def test_cadastro_sem_data_continua_permitido(self):
        resposta = login(self.colaborador).post(
            reverse("anamnese:paciente_criar"),
            self._dados(),
        )
        self.assertEqual(resposta.status_code, 302)
        self.assertTrue(
            Paciente.objects.filter(
                cpf="52998224725", data_nascimento__isnull=True
            ).exists()
        )

    def test_edicao_rejeita_data_anterior_ao_limite(self):
        minimo, _ = limites_nascimento()
        resposta = login(self.colaborador).post(
            reverse("anamnese:paciente_editar", args=[self.paciente.pk]),
            self._dados(
                nome_completo=self.paciente.nome_completo,
                cpf=self.paciente.cpf,
                data_nascimento=(minimo - timedelta(days=1)).isoformat(),
            ),
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "limite de 115 anos")
        self.paciente.refresh_from_db()
        self.assertIsNone(self.paciente.data_nascimento)

    def test_formulario_expoe_limites_no_input(self):
        minimo, maximo = limites_nascimento()
        resposta = login(self.colaborador).get(reverse("anamnese:paciente_criar"))
        self.assertContains(resposta, f'min="{minimo.isoformat()}"')
        self.assertContains(resposta, f'max="{maximo.isoformat()}"')
