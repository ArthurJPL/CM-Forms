from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class HomeViewTests(TestCase):
    def setUp(self):
        self.usuario = User.objects.create_user(
            username="ana", email="ana@exemplo.com", password="123", first_name="Ana"
        )

    def test_pagina_inicial_exige_autenticacao(self):
        response = self.client.get(reverse("home"))
        self.assertRedirects(response, f"{reverse('login')}?next=/")

    def test_usuario_autenticado_vai_para_o_painel(self):
        self.client.force_login(self.usuario)
        response = self.client.get(reverse("home"))
        self.assertRedirects(response, reverse("anamnese:painel"))
