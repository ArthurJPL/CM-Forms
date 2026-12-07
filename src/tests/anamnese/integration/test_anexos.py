import base64
import shutil
import tempfile

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.anamnese.models import AnexoResposta, Paciente, Resposta
from apps.anamnese.services.formularios import (
    criar_campo,
    criar_formulario,
    publicar_versao,
)
from apps.anamnese.services.links import criar_link
from tests._apoio import criar_gestor, criar_usuario_com_setor, login


class AnexoPublicoTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls._media = tempfile.mkdtemp()
        cls._override = override_settings(MEDIA_ROOT=cls._media)
        cls._override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._override.disable()
        shutil.rmtree(cls._media, ignore_errors=True)

    def setUp(self):
        cache.clear()
        self.gestor = criar_gestor()
        self.colaborador = criar_usuario_com_setor("Recepção", "colaborador")
        self.paciente = Paciente.objects.create(
            nome_completo="Maria das Dores Silva",
            cpf="11144477735",
        )
        self.formulario = criar_formulario(
            nome="Exames",
            descricao="",
            usuario=self.gestor,
        )
        self.versao = self.formulario.versoes.get()
        self.campo = criar_campo(
            versao=self.versao,
            dados={"tipo": "arquivo", "rotulo": "Anexar exame", "max_arquivos": "1"},
            usuario=self.gestor,
        )
        publicar_versao(versao=self.versao, usuario=self.gestor)
        self.link = criar_link(
            paciente=self.paciente,
            versao=self.versao,
            usuario=self.gestor,
        )
        self.url = reverse("anamnese:formulario_publico", args=[self.link.token])

    def test_upload_cria_anexo_privado_e_permite_download_para_gestor(self):
        upload = SimpleUploadedFile(
            "exame.pdf",
            b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n",
            content_type="application/pdf",
        )
        resposta = self.client.post(self.url, {f"campo_{self.campo.pk}": upload})
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Resposta enviada com sucesso")

        anexo = AnexoResposta.objects.get()
        self.assertEqual(anexo.nome_original, "exame.pdf")
        self.assertTrue(anexo.arquivo.name.startswith("privado/"))

        download = login(self.gestor).get(
            reverse("anamnese:anexo_baixar", args=[anexo.pk])
        )
        self.assertEqual(download.status_code, 200)
        self.assertEqual(download["Content-Type"], "application/pdf")
        conteudo = b"".join(download.streaming_content)
        self.assertTrue(conteudo.startswith(b"%PDF"))

    def test_colaborador_nao_baixa_anexo(self):
        upload = SimpleUploadedFile(
            "exame.pdf",
            b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n",
            content_type="application/pdf",
        )
        self.client.post(self.url, {f"campo_{self.campo.pk}": upload})
        anexo = AnexoResposta.objects.get()

        download = login(self.colaborador).get(
            reverse("anamnese:anexo_baixar", args=[anexo.pk])
        )
        self.assertEqual(download.status_code, 403)

    def test_assinatura_e_consentimento_sao_registrados(self):
        formulario = criar_formulario(
            nome="Assinatura",
            descricao="",
            usuario=self.gestor,
        )
        versao = formulario.versoes.get()
        assinatura = criar_campo(
            versao=versao,
            dados={"tipo": "assinatura", "rotulo": "Assine aqui"},
            usuario=self.gestor,
        )
        consentimento = criar_campo(
            versao=versao,
            dados={
                "tipo": "consentimento",
                "rotulo": "Aceito o tratamento dos dados",
                "obrigatorio": "on",
            },
            usuario=self.gestor,
        )
        publicar_versao(versao=versao, usuario=self.gestor)
        link = criar_link(
            paciente=self.paciente,
            versao=versao,
            usuario=self.gestor,
        )
        png = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"canvas").decode()
        resposta = self.client.post(
            reverse("anamnese:formulario_publico", args=[link.token]),
            {
                f"campo_{assinatura.pk}_assinatura": f"data:image/png;base64,{png}",
                f"campo_{consentimento.pk}": "on",
            },
        )
        self.assertEqual(resposta.status_code, 200)

        resposta_bd = Resposta.objects.get()
        self.assertTrue(resposta_bd.consentimento_lgpd)
        anexo = AnexoResposta.objects.get()
        self.assertTrue(anexo.nome_original.startswith("assinatura_"))

    def test_arquivo_invalido_impede_envio(self):
        upload = SimpleUploadedFile(
            "script.exe",
            b"MZ",
            content_type="application/octet-stream",
        )
        resposta = self.client.post(self.url, {f"campo_{self.campo.pk}": upload})
        self.assertEqual(resposta.status_code, 400)
        self.assertContains(resposta, "PDF, JPG, JPEG ou PNG", status_code=400)
        self.assertFalse(AnexoResposta.objects.exists())
