"""Recuperação de senha [RF-23, SEC-08, SEC-09, LGPD-12]."""

import hashlib
import re
from datetime import timedelta

import pytest
from django.core import mail
from django.test import Client
from django.utils import timezone

from apps.auditoria.models import RegistroAuditoria
from apps.contas.models import TokenRecuperacaoSenha
from tests.conftest import entrar
from tests.factories import LiderFactory

pytestmark = pytest.mark.django_db

NOVA = "uma senha nova bem comprida"


def _pedir(client, email):
    return client.post("/senha/recuperar/", {"email": email})


def _token_do_email(indice=-1):
    return re.search(r"/senha/redefinir/([\w-]+)/", mail.outbox[indice].body).group(1)


def _redefinir(client, token, senha=NOVA):
    client.get(f"/senha/redefinir/{token}/")
    return client.post("/senha/redefinir/", {"senha1": senha, "senha2": senha})


def test_resposta_igual_exista_ou_nao_o_email(lider):
    existente = _pedir(Client(), lider.email)
    inexistente = _pedir(Client(), "ninguem@exemplo.org")
    assert existente.status_code == inexistente.status_code == 200
    assert existente.content == inexistente.content
    assert "Se o e-mail informado estiver cadastrado" in existente.content.decode()
    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == [lider.email]


def test_conta_inativa_nao_recebe_email():
    inativo = LiderFactory(is_active=False)
    _pedir(Client(), inativo.email)
    assert not mail.outbox


def test_token_so_como_hash_e_valido_por_1_hora(client, lider):
    antes = timezone.now()
    _pedir(client, lider.email)
    token = _token_do_email()
    registro = TokenRecuperacaoSenha.objects.get()
    assert len(token) >= 43
    assert registro.token_hash == hashlib.sha256(token.encode()).hexdigest()
    assert all(token not in str(v) for v in TokenRecuperacaoSenha.objects.values().get().values())
    assert antes + timedelta(hours=1) <= registro.expira_em <= timezone.now() + timedelta(hours=1)


def test_redefine_a_senha_e_o_token_e_de_uso_unico(lider):
    _pedir(Client(), lider.email)
    token = _token_do_email()
    resposta = _redefinir(Client(), token)
    assert resposta.status_code == 302
    lider.refresh_from_db()
    assert lider.check_password(NOVA)
    resposta = _redefinir(Client(), token, "mais uma senha bem comprida")
    assert "Link inválido ou expirado" in resposta.content.decode()
    lider.refresh_from_db()
    assert lider.check_password(NOVA)
    assert RegistroAuditoria.objects.filter(acao="senha_redefinida").exists()


def test_token_nao_fica_na_url_do_formulario(client, lider):
    _pedir(client, lider.email)
    resposta = client.get(f"/senha/redefinir/{_token_do_email()}/")
    assert resposta.status_code == 302
    assert resposta["Location"] == "/senha/redefinir/"
    assert resposta["Referrer-Policy"] == "same-origin"


def test_token_expirado_nao_funciona(lider):
    _pedir(Client(), lider.email)
    TokenRecuperacaoSenha.objects.update(expira_em=timezone.now() - timedelta(seconds=1))
    resposta = _redefinir(Client(), _token_do_email())
    assert "Link inválido ou expirado" in resposta.content.decode()


def test_novo_pedido_invalida_o_anterior(lider):
    _pedir(Client(), lider.email)
    primeiro = _token_do_email()
    _pedir(Client(), lider.email)
    segundo = _token_do_email()
    assert TokenRecuperacaoSenha.buscar_valido(primeiro) is None
    assert TokenRecuperacaoSenha.buscar_valido(segundo) is not None


def test_redefinir_derruba_todas_as_sessoes(lider):
    sessao = Client()
    entrar(sessao, lider)
    _pedir(Client(), lider.email)
    _redefinir(Client(), _token_do_email())
    assert sessao.get("/painel/").status_code == 302


def test_email_tem_so_o_link(lider):
    _pedir(Client(), lider.email)
    corpo = mail.outbox[0].body
    assert "/senha/redefinir/" in corpo
    assert lider.nome not in corpo
    assert lider.igreja.nome not in corpo
