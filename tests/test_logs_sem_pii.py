"""Fluxos de conta não escrevem e-mail nos logs nem na auditoria [LGPD-13, CLAUDE §5.6]."""

import logging

import pytest
from django.test import Client

from apps.auditoria.models import RegistroAuditoria
from tests.conftest import entrar
from tests.factories import SENHA_PADRAO

pytestmark = pytest.mark.django_db

EMAIL_CONVIDADO = "convidado.secreto@exemplo.org"


def test_convite_recuperacao_e_login_sem_email_em_log_ou_auditoria(
    caplog, client, admin_igreja, lider
):
    caplog.set_level(logging.DEBUG)
    entrar(client, admin_igreja)
    client.post("/painel/convites/novo/", {"email": EMAIL_CONVIDADO, "papel": "LIDER"})
    Client().post("/senha/recuperar/", {"email": lider.email})
    Client().post("/senha/recuperar/", {"email": "ninguem@exemplo.org"})
    Client().post("/entrar/", {"username": lider.email, "password": SENHA_PADRAO})
    Client().post("/entrar/", {"username": lider.email, "password": "errada e comprida"})

    logs = "\n".join(r.getMessage() for r in caplog.records)
    auditoria = " ".join(
        str(v) for v in RegistroAuditoria.objects.values_list("detalhes", "objeto_id")
    )
    for email in (EMAIL_CONVIDADO, lider.email, admin_igreja.email, "ninguem@exemplo.org"):
        assert email not in logs
        assert email not in auditoria
