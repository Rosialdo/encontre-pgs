"""E-mails de contas: só o link e o mínimo de contexto, sem dados de terceiros [LGPD-12]."""

from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse


def url_absoluta(caminho: str) -> str:
    # SITE_URL fixo evita links forjados via cabeçalho Host.
    return settings.SITE_URL.rstrip("/") + caminho


def link_convite(token: str) -> str:
    return url_absoluta(reverse("contas:convite", args=[token]))


def link_recuperacao(token: str) -> str:
    return url_absoluta(reverse("contas:redefinir_senha_token", args=[token]))


def enviar_convite(convite, token: str) -> None:
    contexto = {
        "link": link_convite(token),
        "papel": convite.get_papel_display(),
        "igreja": convite.igreja.nome if convite.igreja else "",
        "validade_horas": int(convite.VALIDADE.total_seconds() // 3600),
    }
    send_mail(
        "Convite para o Mapa de PGs BV",
        render_to_string("emails/convite.txt", contexto),
        None,
        [convite.email],
    )


def enviar_recuperacao(usuario, token: str) -> None:
    send_mail(
        "Redefinição de senha · Mapa de PGs BV",
        render_to_string("emails/recuperacao_senha.txt", {"link": link_recuperacao(token)}),
        None,
        [usuario.email],
    )
