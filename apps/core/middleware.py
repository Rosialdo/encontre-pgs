"""Cabeçalhos de segurança que o Django não envia nativamente [SEC-22]."""

from django.conf import settings


class PermissionsPolicyMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.valor = settings.PERMISSIONS_POLICY

    def __call__(self, request):
        resposta = self.get_response(request)
        resposta.headers.setdefault("Permissions-Policy", self.valor)
        return resposta
