"""Cabeçalhos de segurança e CSP na página "Olá" [SEC-21, SEC-22, RNF-09]."""

import re

import pytest

pytestmark = pytest.mark.django_db


@pytest.fixture
def resposta(client):
    resposta = client.get("/")
    assert resposta.status_code == 200
    return resposta


def _diretivas(csp: str) -> dict[str, list[str]]:
    diretivas = {}
    for parte in csp.split(";"):
        nome, *valores = parte.strip().split()
        diretivas[nome] = valores
    return diretivas


def test_csp_sem_unsafe(resposta):
    csp = resposta.headers["Content-Security-Policy"]
    assert "unsafe-inline" not in csp
    assert "unsafe-eval" not in csp
    diretivas = _diretivas(csp)
    assert diretivas["default-src"] == ["'self'"]
    assert diretivas["script-src"] == ["'self'"]
    assert diretivas["style-src"] == ["'self'"]
    assert diretivas["object-src"] == ["'none'"]
    assert diretivas["frame-ancestors"] == ["'none'"]
    assert set(diretivas["img-src"]) == {"'self'", "https://tile.openstreetmap.org", "data:"}


def test_permissions_policy(resposta):
    assert resposta.headers["Permissions-Policy"] == "geolocation=(self), camera=(), microphone=()"


def test_x_frame_options_deny(resposta):
    assert resposta.headers["X-Frame-Options"] == "DENY"


def test_nosniff_e_referrer_policy(resposta):
    assert resposta.headers["X-Content-Type-Options"] == "nosniff"
    assert resposta.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"


def test_html_sem_script_ou_style_inline_e_sem_origem_externa(resposta):
    html = resposta.content.decode()
    # <script> só com src local; nada de bloco inline.
    for tag in re.findall(r"<script\b[^>]*>", html, flags=re.I):
        assert 'src="/static/' in tag, tag
    assert not re.search(r"<script\b[^>]*>\s*[^<\s]", html, flags=re.I)
    assert not re.search(r"<style\b", html, flags=re.I)
    assert not re.search(r"\sstyle\s*=", html, flags=re.I)
    assert not re.search(r"\son[a-z]+\s*=", html, flags=re.I)  # onclick= etc.
    # Nenhum recurso de terceiros (CDN, fontes, rastreadores).
    assert not re.search(r"""(?:src|href)\s*=\s*["']?(?:https?:)?//""", html, flags=re.I)
