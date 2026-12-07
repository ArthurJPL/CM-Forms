from django.contrib import admin

from apps.anamnese.models import LinkFormulario


@admin.register(LinkFormulario)
class LinkFormularioAdmin(admin.ModelAdmin):
    list_display = ["paciente", "versao", "status_exibicao", "criado_em", "expira_em"]
    list_filter = ["versao__formulario"]
    search_fields = ["paciente__nome_completo", "paciente__cpf", "token"]
    readonly_fields = ["token", "criado_em", "respondido_em"]

    @admin.display(description="Status")
    def status_exibicao(self, obj):
        status = obj.status_atual
        return status.label if hasattr(status, "label") else str(status)
