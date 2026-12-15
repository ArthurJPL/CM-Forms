from django.test import TestCase
from django.urls import reverse


class HealthViewTests(TestCase):
    def test_get_retorna_200_sem_corpo_e_sem_consultar_banco(self):
        with self.assertNumQueries(0):
            response = self.client.get(reverse("health"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"")

    def test_head_retorna_200_sem_corpo_e_sem_consultar_banco(self):
        with self.assertNumQueries(0):
            response = self.client.head(reverse("health"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"")

    def test_nao_exige_autenticacao(self):
        response = self.client.get(reverse("health"))

        self.assertEqual(response.status_code, 200)

    def test_post_retorna_405(self):
        response = self.client.post(reverse("health"))

        self.assertEqual(response.status_code, 405)
