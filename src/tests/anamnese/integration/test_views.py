from django.core.cache import cache
from django.http import QueryDict
from django.test import TestCase
from django.urls import reverse

from apps.anamnese.models import Formulario, FormularioVersao, Paciente, Resposta
from apps.anamnese.services.formularios import (
    criar_campo,
    criar_formulario,
    publicar_versao,
)
from apps.anamnese.services.links import criar_link
from apps.anamnese.services.respostas import enviar_resposta
from tests._apoio import criar_gestor, criar_usuario_com_setor, login


class AnamneseViewsTests(TestCase):
    def setUp(self):
        cache.clear()
        self.gestor = criar_gestor()
        self.colaborador = criar_usuario_com_setor("Recepção", "colaborador")
        self.paciente = Paciente.objects.create(
            nome_completo="Maria das Dores Silva",
            cpf="11144477735",
            telefone="(11) 99999-0000",
        )
        self.formulario = criar_formulario(
            nome="Anamnese de Teste",
            descricao="Formulário de teste.",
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

    def test_painel_autenticado(self):
        resposta = login(self.colaborador).get(reverse("anamnese:painel"))
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Painel")
        self.assertContains(resposta, "Maria das Dores Silva")

    def test_lista_e_detalhe_de_pacientes(self):
        client = login(self.colaborador)
        lista = client.get(reverse("anamnese:pacientes"))
        self.assertEqual(lista.status_code, 200)
        self.assertContains(lista, "Maria das Dores Silva")

        detalhe = client.get(reverse("anamnese:paciente_detalhe", args=[self.paciente.pk]))
        self.assertEqual(detalhe.status_code, 200)
        self.assertContains(detalhe, "111.444.777-35")
        self.assertContains(detalhe, self.link.status_atual.label)

    def test_lista_de_links_e_respostas(self):
        client = login(self.colaborador)
        links = client.get(reverse("anamnese:links"))
        self.assertEqual(links.status_code, 200)
        self.assertContains(links, "Anamnese de Teste")

        respostas = client.get(reverse("anamnese:respostas"))
        self.assertEqual(respostas.status_code, 200)

    def test_colaborador_nao_acessa_formularios(self):
        client = login(self.colaborador)
        resposta = client.get(reverse("anamnese:formularios"))
        self.assertEqual(resposta.status_code, 403)

    def test_paginas_de_cadastro_e_do_construtor_renderizam(self):
        client = login(self.gestor)
        urls = [
            reverse("anamnese:formularios"),
            reverse("anamnese:formulario_criar"),
            reverse("anamnese:formulario_editar", args=[self.formulario.pk]),
            reverse("anamnese:formulario_versao", args=[self.formulario.pk]),
            reverse("anamnese:paciente_criar"),
            reverse("anamnese:paciente_editar", args=[self.paciente.pk]),
            reverse("anamnese:link_criar", args=[self.paciente.pk]),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(client.get(url).status_code, 200)

    def test_gestor_cria_formulario_e_campo_pela_view(self):
        client = login(self.gestor)
        criacao = client.post(
            reverse("anamnese:formulario_criar"),
            {"nome": "Novo Formulário", "descricao": "Descrição"},
        )
        novo = Formulario.objects.get(nome="Novo Formulário")
        self.assertRedirects(
            criacao, reverse("anamnese:formulario_versao", args=[novo.pk])
        )

        versao = novo.versoes.get()
        campo = client.post(
            reverse("anamnese:campo_criar", args=[novo.pk]),
            {"tipo": "texto_curto", "rotulo": "Nome social", "obrigatorio": "on"},
        )
        self.assertRedirects(campo, reverse("anamnese:formulario_versao", args=[novo.pk]))
        self.assertTrue(versao.campos.filter(rotulo="Nome social").exists())

        publicar = client.post(reverse("anamnese:formulario_publicar", args=[novo.pk]))
        self.assertRedirects(publicar, reverse("anamnese:formularios"))
        self.assertTrue(FormularioVersao.objects.get(pk=versao.pk).publicada)

    def test_exportacao_csv_de_formulario(self):
        enviar_resposta(
            link=self.link,
            dados=QueryDict(f"campo_{self.campo.pk}=Dor de cabeça"),
            arquivos={},
        )
        client = login(self.colaborador)
        resposta = client.get(reverse("anamnese:formulario_exportar", args=[self.formulario.pk]))
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta["Content-Type"], "text/csv; charset=utf-8")
        self.assertTrue(resposta.content.startswith(b"\xef\xbb\xbf"))
        self.assertIn("Queixa principal", resposta.content.decode("utf-8"))

    def test_detalhe_e_exportacao_de_resposta(self):
        resposta = enviar_resposta(
            link=self.link,
            dados=QueryDict(f"campo_{self.campo.pk}=Dor de cabeça"),
            arquivos={},
        )
        client = login(self.colaborador)
        detalhe = client.get(reverse("anamnese:resposta_detalhe", args=[resposta.pk]))
        self.assertEqual(detalhe.status_code, 200)
        self.assertContains(detalhe, "Dor de cabeça")

        csv = client.get(reverse("anamnese:resposta_exportar", args=[resposta.pk]))
        self.assertEqual(csv.status_code, 200)
        self.assertIn("Dor de cabeça", csv.content.decode("utf-8"))

    def test_resposta_nao_pode_ser_respondida_duas_vezes(self):
        enviar_resposta(
            link=self.link,
            dados=QueryDict(f"campo_{self.campo.pk}=Primeira"),
            arquivos={},
        )
        self.assertEqual(Resposta.objects.filter(link=self.link).count(), 1)
