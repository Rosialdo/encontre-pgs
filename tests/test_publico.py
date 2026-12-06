"""Página "Olá" [RNF-05]."""

import pytest
from django.conf import settings

pytestmark = pytest.mark.django_db


def test_pagina_ola_pt_br(client):
    resposta = client.get("/")
    assert resposta.status_code == 200
    html = resposta.content.decode()
    assert '<html lang="pt-BR">' in html
    assert "Olá" in html
    assert settings.TIME_ZONE == "America/Boa_Vista"
    assert settings.LANGUAGE_CODE == "pt-br"
