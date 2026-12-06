"""Usuário mínimo e ausência de cadastro público [RF-20, SEC-11, CLAUDE §6.1]."""

import uuid

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.urls import URLPattern, URLResolver, get_resolver

from apps.contas.models import Papel
from apps.igrejas.models import Igreja

PALAVRAS_DE_CADASTRO = (
    "cadastr",
    "registr",
    "signup",
    "sign-up",
    "register",
    "criar-conta",
    "inscri",
)


def _rotas(padroes, prefixo=""):
    for padrao in padroes:
        rota = prefixo + str(padrao.pattern)
        if isinstance(padrao, URLResolver):
            yield from _rotas(padrao.url_patterns, rota)
        elif isinstance(padrao, URLPattern):
            yield rota, padrao.name or ""


def test_sem_rota_publica_de_cadastro():
    for rota, nome in _rotas(get_resolver().url_patterns):
        if rota.startswith(settings.ADMIN_URL):
            continue  # Django Admin: só Coordenação com MFA (test_admin_django)
        alvo = f"{rota} {nome}".lower()
        assert not any(p in alvo for p in PALAVRAS_DE_CADASTRO), rota


@pytest.mark.django_db
@pytest.mark.parametrize(
    "caminho",
    ["/cadastro/", "/cadastrar/", "/registrar/", "/signup/", "/accounts/signup/", "/admin/"],
)
def test_caminhos_de_cadastro_dao_404(client, caminho):
    assert client.get(caminho).status_code == 404
    assert client.post(caminho, {"email": "x@exemplo.org"}).status_code in (403, 404)


@pytest.mark.django_db
def test_usuario_login_por_email_e_uuid():
    Usuario = get_user_model()
    assert Usuario.USERNAME_FIELD == "email"
    igreja = Igreja.objects.create(nome="Igreja Fictícia", slug="igreja-ficticia")
    usuario = Usuario.objects.create_user(
        "Lider@Exemplo.org", "uma senha bem longa e fictícia", nome="Líder Fictício", igreja=igreja
    )
    assert isinstance(usuario.pk, uuid.UUID)
    assert usuario.email == "lider@exemplo.org"
    assert usuario.papel == Papel.LIDER
    assert usuario.password.startswith("argon2$argon2id$")
    assert not usuario.is_staff


@pytest.mark.django_db
def test_lider_e_admin_exigem_igreja():
    Usuario = get_user_model()
    with pytest.raises(ValidationError):
        Usuario.objects.create_user("lider@exemplo.org", "x" * 20, nome="Sem Igreja")


@pytest.mark.django_db
def test_coordenacao_sem_igreja_e_staff():
    Usuario = get_user_model()
    coord = Usuario.objects.create_superuser("coord@exemplo.org", "x" * 20, nome="Coordenação")
    assert coord.igreja is None
    assert coord.papel == Papel.COORDENACAO
    assert coord.is_staff
