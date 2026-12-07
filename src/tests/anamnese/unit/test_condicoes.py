from types import SimpleNamespace

from django.http import QueryDict
from django.test import SimpleTestCase

from apps.anamnese.models import Campo
from apps.anamnese.services.condicoes import avaliar_condicao


def campo_condicional(*, tipo=Campo.Tipo.SIM_NAO, operador="igual", valor="sim"):
    origem = SimpleNamespace(pk=1, tipo=tipo)
    return SimpleNamespace(
        tem_condicao=True,
        campo_condicional=origem,
        operador_condicao=operador,
        valor_condicao=valor,
    )


class CondicoesTests(SimpleTestCase):
    def test_igual_sim(self):
        dados = QueryDict("campo_1=sim")
        self.assertTrue(avaliar_condicao(campo_condicional(), dados, {}))
        self.assertFalse(avaliar_condicao(campo_condicional(valor="nao"), dados, {}))

    def test_preenchido(self):
        campo = campo_condicional(tipo=Campo.Tipo.TEXTO_CURTO, operador="preenchido", valor="")
        self.assertTrue(avaliar_condicao(campo, QueryDict("campo_1=algo"), {}))
        self.assertFalse(avaliar_condicao(campo, QueryDict(""), {}))

    def test_contem_em_selecao_multipla(self):
        campo = campo_condicional(
            tipo=Campo.Tipo.SELECAO_MULTIPLA, operador="contem", valor="Diabetes"
        )
        dados = QueryDict("campo_1=Hipertensao&campo_1=Diabetes")
        self.assertTrue(avaliar_condicao(campo, dados, {}))
        self.assertTrue(
            avaliar_condicao(campo, {"campo_1": ["Hipertensao", "Diabetes"]}, {})
        )

    def test_maior_que(self):
        campo = campo_condicional(tipo=Campo.Tipo.NUMERO, operador="maior_que", valor="10")
        self.assertTrue(avaliar_condicao(campo, QueryDict("campo_1=11"), {}))
        self.assertFalse(avaliar_condicao(campo, QueryDict("campo_1=9"), {}))
