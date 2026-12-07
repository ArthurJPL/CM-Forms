from datetime import timedelta

from django.core.cache import cache
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from apps.anamnese.models import Paciente, Resposta
from apps.anamnese.services.formularios import (
    criar_campo,
    criar_formulario,
    publicar_versao,
)
from apps.anamnese.services.links import criar_link
from tests._apoio import criar_gestor


class LinkPublicoTests(TestCase):
    def setUp(self):
        cache.clear()
        self.gestor = criar_gestor()
        self.paciente = Paciente.objects.create(
            nome_completo="Maria das Dores Silva",
            cpf="11144477735",
        )
        self.formulario = criar_formulario(
            nome="Anamnese Pública",
            descricao="Preencha com atenção.",
            usuario=self.gestor,
        )
        self.versao = self.formulario.versoes.get()
        self.campo = criar_campo(
            versao=self.versao,
            dados={"tipo": "texto_longo", "rotulo": "Queixa principal", "obrigatorio": "on"},
            usuario=self.gestor,
        )
        publicar_versao(versao=self.versao, usuario=self.gestor)
        self.link = criar_link(
            paciente=self.paciente,
            versao=self.versao,
            usuario=self.gestor,
        )
        self.url = reverse("anamnese:formulario_publico", args=[self.link.token])

    def test_exibe_apenas_nome_publico_e_cpf_mascarado(self):
        resposta = self.client.get(self.url)
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Maria Silva")
        self.assertContains(resposta, "***.444.777-**")
        self.assertNotContains(resposta, "Maria das Dores Silva")
        self.assertNotContains(resposta, "111.444.777-35")
        self.assertContains(resposta, "Queixa principal")

    def test_formulario_com_todos_os_tipos_de_campo_renderiza(self):
        formulario = criar_formulario(
            nome="Todos os tipos",
            descricao="",
            usuario=self.gestor,
        )
        versao = formulario.versoes.get()
        tipos = [
            {"tipo": "texto_curto", "rotulo": "Texto curto"},
            {"tipo": "texto_longo", "rotulo": "Texto longo"},
            {"tipo": "numero", "rotulo": "Número"},
            {"tipo": "data", "rotulo": "Data"},
            {"tipo": "selecao_unica", "rotulo": "Seleção única", "opcoes": "A\nB"},
            {"tipo": "selecao_multipla", "rotulo": "Múltipla", "opcoes": "A\nB"},
            {"tipo": "sim_nao", "rotulo": "Sim ou não"},
            {"tipo": "escala", "rotulo": "Escala"},
            {"tipo": "cabecalho", "rotulo": "Cabeçalho"},
            {"tipo": "arquivo", "rotulo": "Arquivo"},
            {"tipo": "assinatura", "rotulo": "Assinatura"},
            {"tipo": "consentimento", "rotulo": "Consentimento"},
        ]
        for dados in tipos:
            criar_campo(versao=versao, dados=dados, usuario=self.gestor)
        publicar_versao(versao=versao, usuario=self.gestor)
        link = criar_link(paciente=self.paciente, versao=versao, usuario=self.gestor)

        resposta = self.client.get(
            reverse("anamnese:formulario_publico", args=[link.token])
        )
        self.assertEqual(resposta.status_code, 200)
        for dados in tipos:
            self.assertContains(resposta, dados["rotulo"])

    def test_cabecalhos_impedem_cache_e_indexacao(self):
        resposta = self.client.get(self.url)
        self.assertIn("no-store", resposta["Cache-Control"])
        self.assertIn("noindex", resposta["X-Robots-Tag"])

    def test_envio_cria_resposta_e_inutiliza_link(self):
        resposta = self.client.post(
            self.url, {f"campo_{self.campo.pk}": "Dor de cabeça"}
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Resposta enviada com sucesso")

        self.link.refresh_from_db()
        self.assertIsNotNone(self.link.respondido_em)
        self.assertTrue(Resposta.objects.filter(link=self.link).exists())

        segundo = self.client.post(
            self.url, {f"campo_{self.campo.pk}": "Outra resposta"}
        )
        self.assertEqual(segundo.status_code, 410)
        self.assertContains(segundo, "já foi respondido", status_code=410)

    def test_campo_obrigatorio_vazio_impede_envio(self):
        resposta = self.client.post(self.url, {})
        self.assertEqual(resposta.status_code, 400)
        self.assertContains(resposta, "Este campo é obrigatório.", status_code=400)
        self.assertFalse(Resposta.objects.filter(link=self.link).exists())

        self.link.refresh_from_db()
        self.assertIsNone(self.link.respondido_em)

    def test_link_expirado_nao_pode_ser_aberto(self):
        self.link.expira_em = timezone.now() - timedelta(minutes=1)
        self.link.save(update_fields=["expira_em"])

        resposta = self.client.get(self.url)
        self.assertEqual(resposta.status_code, 410)
        self.assertContains(resposta, "expirou", status_code=410)

    def test_link_revogado_nao_pode_ser_aberto(self):
        self.link.revogado_em = timezone.now()
        self.link.save(update_fields=["revogado_em"])

        resposta = self.client.get(self.url)
        self.assertEqual(resposta.status_code, 410)
        self.assertContains(resposta, "revogado", status_code=410)

    def test_envio_publico_funciona_com_origem_opaca(self):
        client = Client(enforce_csrf_checks=True)

        resposta = client.post(
            self.url,
            {f"campo_{self.campo.pk}": "Dor de cabeça"},
            HTTP_ORIGIN="null",
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Resposta enviada com sucesso")
        self.link.refresh_from_db()
        self.assertIsNotNone(self.link.respondido_em)

    def test_rotas_internas_continuam_protegidas_por_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.gestor)

        resposta = client.post(
            reverse("anamnese:link_revogar", args=[self.link.pk]),
            HTTP_ORIGIN="null",
        )

        self.assertEqual(resposta.status_code, 403)
        self.link.refresh_from_db()
        self.assertIsNone(self.link.revogado_em)

    def test_token_desconhecido_retorna_404(self):
        resposta = self.client.get(
            reverse("anamnese:formulario_publico", args=["token-inexistente"])
        )
        self.assertEqual(resposta.status_code, 404)
