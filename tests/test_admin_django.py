"""Django Admin só para a Coordenação com MFA verificado [SEC-26]."""

import pytest
from django.conf import settings

from tests.conftest import entrar

pytestmark = pytest.mark.django_db

ADMIN = "/" + settings.ADMIN_URL


def test_anonimo_vai_para_o_login_do_site(client):
    resposta = client.get(ADMIN, follow=True)
    assert resposta.redirect_chain[-1][0].startswith("/entrar/")


def test_coordenacao_sem_mfa_verificado_nao_entra(client, coordenacao):
    entrar(client, coordenacao, verificado=False)
    resposta = client.get(ADMIN)
    assert resposta.status_code == 302
    assert resposta["Location"].startswith("/entrar/verificacao/")


def test_coordenacao_com_mfa_verificado_entra(client, coordenacao):
    entrar(client, coordenacao)
    assert client.get(ADMIN).status_code == 200


def test_admin_de_igreja_nao_entra(client, admin_igreja):
    entrar(client, admin_igreja)
    assert client.get(ADMIN).status_code == 404


def test_lider_nao_entra(client, lider):
    entrar(client, lider)
    assert client.get(ADMIN).status_code == 404
