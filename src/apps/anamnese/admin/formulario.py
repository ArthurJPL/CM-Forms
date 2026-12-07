from django.contrib import admin

from apps.anamnese.models import Campo, Formulario, FormularioVersao


class CampoInline(admin.TabularInline):
    model = Campo
    extra = 0
    fields = [
        "ordem",
        "tipo",
        "rotulo",
        "obrigatorio",
        "opcoes",
        "campo_condicional",
        "operador_condicao",
        "valor_condicao",
    ]
    ordering = ["ordem"]


class FormularioVersaoInline(admin.TabularInline):
    model = FormularioVersao
    extra = 0
    fields = ["numero", "status", "publicada_em", "criado_por"]
    readonly_fields = ["publicada_em"]
    ordering = ["-numero"]


@admin.register(Formulario)
class FormularioAdmin(admin.ModelAdmin):
    list_display = ["nome", "ativo", "criado_em", "atualizado_em"]
    list_filter = ["ativo"]
    search_fields = ["nome", "descricao"]
    readonly_fields = ["criado_em", "atualizado_em"]
    inlines = [FormularioVersaoInline]


@admin.register(FormularioVersao)
class FormularioVersaoAdmin(admin.ModelAdmin):
    list_display = ["formulario", "numero", "status", "publicada_em"]
    list_filter = ["status"]
    search_fields = ["formulario__nome"]
    readonly_fields = ["criado_em", "publicada_em"]
    inlines = [CampoInline]
