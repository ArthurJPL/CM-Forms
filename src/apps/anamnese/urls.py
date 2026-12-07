from django.urls import path

from apps.anamnese import views

app_name = "anamnese"

urlpatterns = [
    path("painel/", views.painel, name="painel"),
    path("pacientes/", views.pacientes, name="pacientes"),
    path("pacientes/novo/", views.paciente_criar, name="paciente_criar"),
    path("pacientes/<int:paciente_id>/", views.paciente_detalhe, name="paciente_detalhe"),
    path("pacientes/<int:paciente_id>/editar/", views.paciente_editar, name="paciente_editar"),
    path("pacientes/<int:paciente_id>/links/novo/", views.link_criar, name="link_criar"),
    path("links/", views.links, name="links"),
    path("links/<int:link_id>/revogar/", views.link_revogar, name="link_revogar"),
    path("links/<int:link_id>/reativar/", views.link_reativar, name="link_reativar"),
    path("formularios/", views.formularios, name="formularios"),
    path("formularios/novo/", views.formulario_criar, name="formulario_criar"),
    path("formularios/<int:formulario_id>/editar/", views.formulario_editar, name="formulario_editar"),
    path("formularios/<int:formulario_id>/versao/", views.formulario_versao, name="formulario_versao"),
    path(
        "formularios/<int:formulario_id>/versao/publicar/",
        views.formulario_publicar,
        name="formulario_publicar",
    ),
    path(
        "formularios/<int:formulario_id>/versao/campos/novo/",
        views.campo_criar,
        name="campo_criar",
    ),
    path(
        "formularios/<int:formulario_id>/versao/campos/<int:campo_id>/editar/",
        views.campo_editar,
        name="campo_editar",
    ),
    path(
        "formularios/<int:formulario_id>/versao/campos/<int:campo_id>/excluir/",
        views.campo_excluir,
        name="campo_excluir",
    ),
    path(
        "formularios/<int:formulario_id>/versao/campos/<int:campo_id>/mover/<str:direcao>/",
        views.campo_mover,
        name="campo_mover",
    ),
    path(
        "formularios/<int:formulario_id>/duplicar/",
        views.formulario_duplicar,
        name="formulario_duplicar",
    ),
    path(
        "formularios/<int:formulario_id>/exportar/",
        views.formulario_exportar,
        name="formulario_exportar",
    ),
    path("respostas/", views.respostas, name="respostas"),
    path("respostas/<int:resposta_id>/", views.resposta_detalhe, name="resposta_detalhe"),
    path(
        "respostas/<int:resposta_id>/exportar/",
        views.resposta_exportar,
        name="resposta_exportar",
    ),
    path("anexos/<int:anexo_id>/", views.anexo_baixar, name="anexo_baixar"),
    path("f/<str:token>/", views.formulario_publico, name="formulario_publico"),
]
