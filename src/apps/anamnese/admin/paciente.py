from django.contrib import admin

from apps.anamnese.models import Paciente


@admin.register(Paciente)
class PacienteAdmin(admin.ModelAdmin):
    list_display = ["nome_completo", "cpf_formatado", "telefone", "email", "ativo", "criado_em"]
    list_filter = ["ativo"]
    search_fields = ["nome_completo", "cpf", "email", "telefone"]
    readonly_fields = ["criado_em", "atualizado_em"]

    @admin.display(description="CPF")
    def cpf_formatado(self, obj):
        return obj.cpf_formatado
