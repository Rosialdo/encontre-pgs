from django.contrib import admin

from apps.auditoria.models import RegistroAuditoria


@admin.register(RegistroAuditoria)
class RegistroAuditoriaAdmin(admin.ModelAdmin):
    """Somente leitura: nem a Coordenação altera ou apaga auditoria [SEC-32]."""

    list_display = ("criado_em", "acao", "ator", "objeto_tipo", "objeto_id", "ip_truncado")
    list_filter = ("acao",)
    date_hierarchy = "criado_em"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
