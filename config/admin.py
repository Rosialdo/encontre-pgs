"""Django Admin restrito à Coordenação com MFA verificado [SEC-26]."""

from functools import update_wrapper
from urllib.parse import urlencode

from django.contrib import admin
from django.contrib.admin.apps import AdminConfig
from django.http import Http404
from django.shortcuts import redirect
from django.urls import reverse


class SiteAdminComMFA(admin.AdminSite):
    site_header = "Mapa de PGs BV · Gestão"
    site_title = "Gestão"

    def has_permission(self, request):
        usuario = request.user
        return (
            super().has_permission(request)
            and hasattr(usuario, "is_verified")
            and usuario.is_verified()
        )

    def admin_view(self, view, cacheable=False):
        interna = super().admin_view(view, cacheable)

        def com_mfa(request, *args, **kwargs):
            # Logado e sem permissão (ex.: Admin de Igreja): o admin "não existe".
            if request.user.is_authenticated and not self.has_permission(request):
                raise Http404
            return interna(request, *args, **kwargs)

        return update_wrapper(com_mfa, interna)

    def login(self, request, extra_context=None):
        # Logado e sem permissão (ex.: Admin de Igreja): o admin "não existe".
        if request.user.is_authenticated:
            raise Http404
        # Um único fluxo de login (com axes e MFA): o do site.
        destino = request.GET.get("next") or reverse("admin:index", current_app=self.name)
        return redirect(f"{reverse('contas:entrar')}?{urlencode({'next': destino})}")


class AdminComMFAConfig(AdminConfig):
    default_site = "config.admin.SiteAdminComMFA"
