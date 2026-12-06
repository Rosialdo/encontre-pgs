"""MFA obrigatório e tempo de sessão por papel [RF-22, SEC-05, SEC-07, SEC-26].

Fica depois de ``AuthenticationMiddleware`` e ``OTPMiddleware``.
"""

from urllib.parse import urlencode

from django.conf import settings
from django.shortcuts import redirect
from django.urls import reverse


class MFAObrigatorioMiddleware:
    """Protege o painel e o Django Admin.

    - Com MFA ativo e sessão ainda não verificada → pede o código.
    - Admin de Igreja / Coordenação sem MFA → só a tela de ativação.
    """

    def __init__(self, get_response):
        self.get_response = get_response
        self.prefixos = ("/painel/", "/" + settings.ADMIN_URL)

    def __call__(self, request):
        usuario = request.user
        if usuario.is_authenticated and request.path.startswith(self.prefixos):
            ativar = reverse("contas:mfa_ativar")
            if usuario.mfa_ativo:
                if not usuario.is_verified():
                    destino = reverse("contas:mfa_verificar")
                    return redirect(f"{destino}?{urlencode({'next': request.get_full_path()})}")
            elif usuario.mfa_obrigatorio and request.path != ativar:
                return redirect(ativar)
        return self.get_response(request)


class ExpiracaoSessaoPorPapelMiddleware:
    """Expira por inatividade: 30 min para Admin/Coordenação, 12 h para Líder."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        usuario = request.user
        if usuario.is_authenticated:
            if usuario.mfa_obrigatorio:
                request.session.set_expiry(settings.SESSAO_INATIVIDADE_ADMIN)
            else:
                request.session.set_expiry(settings.SESSAO_INATIVIDADE_LIDER)
        return self.get_response(request)
