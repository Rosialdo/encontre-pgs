from django.contrib import admin

from apps.contas.models import Convite, Usuario


@admin.register(Usuario)
class UsuarioAdmin(admin.ModelAdmin):
    """Consulta. Convites e desativação são feitos pelo painel (auditados)."""

    list_display = ("email", "nome", "papel", "igreja", "is_active", "criado_em")
    list_filter = ("papel", "is_active", "igreja")
    search_fields = ("email", "nome")
    fields = (
        "email",
        "nome",
        "telefone",
        "papel",
        "igreja",
        "is_active",
        "criado_em",
        "desativado_em",
        "termos_versao",
        "termos_aceitos_em",
        "consentimento_versao",
        "consentimento_em",
    )
    readonly_fields = fields

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Convite)
class ConviteAdmin(admin.ModelAdmin):
    list_display = ("email", "papel", "igreja", "status", "criado_em", "expira_em")
    list_filter = ("papel", "igreja")
    exclude = ("token_hash",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
