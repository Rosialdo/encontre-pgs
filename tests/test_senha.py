"""Política de senha [SEC-01, SEC-02, SEC-03, SEC-04]."""

import gzip
import hashlib
import re

import pytest
from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from apps.contas.models import Papel, Usuario
from apps.contas.validadores import MAXIMO
from tests.factories import ativar_mfa

pytestmark = pytest.mark.django_db

ARQUIVO_LISTA = settings.BASE_DIR / "data" / "senhas" / "senhas-comuns-ncsc-100k.txt.gz"


def _codigos(senha, usuario):
    try:
        validate_password(senha, usuario)
    except ValidationError as erro:
        return {e.code for e in erro.error_list}
    return set()


def _novo(papel=Papel.LIDER, igreja=None):
    return Usuario(nome="Pessoa Fictícia", email="pessoa@exemplo.org", papel=papel, igreja=igreja)


def test_lider_sem_mfa_precisa_de_15(igreja):
    usuario = _novo(igreja=igreja)
    assert "password_too_short" in _codigos("lago azul manh", usuario)  # 14
    assert _codigos("lago azul manha", usuario) == set()  # 15


def test_lider_com_mfa_aceita_8(lider):
    ativar_mfa(lider)
    assert _codigos("trilho7q", lider) == set()
    assert "password_too_short" in _codigos("trilh7q", lider)


@pytest.mark.parametrize("papel", [Papel.ADMIN_IGREJA, Papel.COORDENACAO])
def test_admin_e_coordenacao_minimo_8(papel, igreja):
    usuario = _novo(papel=papel, igreja=igreja if papel == Papel.ADMIN_IGREJA else None)
    assert _codigos("trilho7q", usuario) == set()
    assert "password_too_short" in _codigos("trilh7q", usuario)


def test_aceita_64_caracteres_com_espacos_e_unicode(igreja):
    senha = "Ação no açaí às três: ♥ café, pão e 🙂 na varanda do vizinho!!!"
    senha = (senha * 2)[:64]
    assert len(senha) == 64
    assert _codigos(senha, _novo(igreja=igreja)) == set()


def test_maximo_razoavel(igreja):
    assert MAXIMO >= 64
    assert "password_too_long" in _codigos("palavra " * 20, _novo(igreja=igreja))


def test_sem_regras_de_composicao(igreja):
    assert _codigos("so letras minusculas sem numero", _novo(igreja=igreja)) == set()
    nomes = {v["NAME"].rsplit(".", 1)[-1] for v in settings.AUTH_PASSWORD_VALIDATORS}
    assert "NumericPasswordValidator" not in nomes


def test_sem_expiracao_de_senha():
    campos = {c.name for c in Usuario._meta.get_fields()}
    assert not {c for c in campos if "expira" in c or "senha_trocada" in c}


def test_senha_vazada_da_lista_ampliada_e_recusada(igreja):
    with gzip.open(ARQUIVO_LISTA, "rt", encoding="utf-8") as arquivo:
        senhas = [linha.strip() for linha in arquivo]
    assert len(senhas) > 90_000
    vazada = next(s for s in senhas if len(s) >= 15)
    assert "password_too_common" in _codigos(vazada, _novo(igreja=igreja))
    assert "password_too_common" in _codigos(vazada.upper(), _novo(igreja=igreja))


def test_lista_ampliada_registrada_com_sha256():
    versoes = (settings.BASE_DIR / "data" / "VERSOES.md").read_text(encoding="utf-8")
    digest = hashlib.sha256(ARQUIVO_LISTA.read_bytes()).hexdigest()
    assert digest in versoes
    assert "MIT" in versoes
    assert re.search(r"SecLists", versoes)


def test_senha_parecida_com_email_ou_nome_e_recusada(igreja):
    usuario = Usuario(
        nome="Josefina Aparecida Fictícia",
        email="josefina.aparecida@exemplo.org",
        papel=Papel.LIDER,
        igreja=igreja,
    )
    assert "password_too_similar" in _codigos("josefina.aparecida@exemplo", usuario)
    assert "password_too_similar" in _codigos("Josefina Aparecida Ficticia", usuario)


def test_hash_argon2id(lider):
    assert lider.password.startswith("argon2$argon2id$")
