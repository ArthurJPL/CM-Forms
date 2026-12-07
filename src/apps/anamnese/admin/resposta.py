from django.contrib import admin

from apps.anamnese.models import AnexoResposta, EventoAuditoria, Resposta, RespostaCampo


class RespostaCampoInline(admin.TabularInline):
    model = RespostaCampo
    extra = 0
    fields = ["campo", "valor_texto", "valor_numero", "valor_data", "valor_booleano", "opcoes"]
    readonly_fields = fields
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Resposta)
class RespostaAdmin(admin.ModelAdmin):
    list_display = ["paciente", "versao", "respondido_em", "consentimento_lgpd"]
    list_filter = ["consentimento_lgpd", "versao__formulario"]
    search_fields = ["paciente__nome_completo", "paciente__cpf"]
    readonly_fields = [
        "link",
        "versao",
        "paciente",
        "respondido_em",
        "ip",
        "user_agent",
        "consentimento_lgpd",
        "consentimento_em",
    ]
    inlines = [RespostaCampoInline]

    def has_add_permission(self, request):
        return False


@admin.register(AnexoResposta)
class AnexoRespostaAdmin(admin.ModelAdmin):
    list_display = ["nome_original", "resposta_campo", "tipo_mime", "tamanho", "criado_em"]
    search_fields = ["nome_original", "resposta_campo__campo__rotulo"]
    readonly_fields = ["criado_em"]


@admin.register(EventoAuditoria)
class EventoAuditoriaAdmin(admin.ModelAdmin):
    list_display = ["tipo", "usuario", "paciente", "link", "criado_em"]
    list_filter = ["tipo"]
    search_fields = ["detalhe", "paciente__nome_completo", "usuario__username"]
    readonly_fields = [
        "tipo",
        "paciente",
        "formulario",
        "link",
        "resposta",
        "usuario",
        "detalhe",
        "ip",
        "user_agent",
        "criado_em",
    ]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
