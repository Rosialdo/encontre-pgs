"""Sinais de autenticação → auditoria [CLAUDE §6.8, SEC-06, LGPD-13].

Nenhum handler registra o e-mail digitado: falhas e bloqueios vão sem ator.
"""

from axes.signals import user_locked_out
from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import Signal, receiver

# Enviado ao desativar um usuário (kwargs: usuario, ator). O M3 pausa os PGs (RN-07).
usuario_desativado = Signal()


@receiver(user_logged_in, dispatch_uid="contas_auditoria_login")
def _login(sender, request, user, **kwargs):
    from apps.auditoria.servicos import registrar

    registrar(user, "login", user, {}, request)


@receiver(user_logged_out, dispatch_uid="contas_auditoria_logout")
def _logout(sender, request, user, **kwargs):
    from apps.auditoria.servicos import registrar

    if user is not None:
        registrar(user, "logout", user, {}, request)


@receiver(user_login_failed, dispatch_uid="contas_auditoria_falha")
def _falha(sender, credentials, request=None, **kwargs):
    from apps.auditoria.servicos import registrar

    if request is not None and getattr(request, "axes_locked_out", False):
        return  # o bloqueio é auditado em _bloqueio
    registrar(None, "login_falha", None, {}, request)


@receiver(user_locked_out, dispatch_uid="contas_axes_bloqueio")
def _bloqueio(sender, request, username, ip_address, **kwargs):
    from apps.auditoria.servicos import registrar
    from apps.contas.axes import registrar_bloqueio

    if registrar_bloqueio(request, username):
        registrar(None, "login_bloqueado", None, {}, request)
