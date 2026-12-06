"""Desativação de usuário com escopo [RF-26, SEC-10]."""

import pytest
from django.test import Client

from apps.auditoria.models import RegistroAuditoria
from apps.contas.sinais import usuario_desativado
from tests.conftest import entrar
from tests.factories import (
    SENHA_PADRAO,
    AdminIgrejaFactory,
    CoordenacaoFactory,
    IgrejaFactory,
    LiderFactory,
)

pytestmark = pytest.mark.django_db


def _desativar(client, alvo):
    return client.post(f"/painel/usuarios/{alvo.pk}/desativar/")


def test_admin_desativa_lider_da_propria_igreja(client, admin_igreja, lider):
    recebidos = []
    usuario_desativado.connect(lambda **kw: recebidos.append(kw), weak=False, dispatch_uid="t")
    sessao_do_lider = Client()
    entrar(sessao_do_lider, lider)
    entrar(client, admin_igreja)
    assert client.get(f"/painel/usuarios/{lider.pk}/desativar/").status_code == 200
    assert _desativar(client, lider).status_code == 302
    lider.refresh_from_db()
    assert not lider.is_active
    assert lider.desativado_em is not None
    assert sessao_do_lider.get("/painel/").status_code == 302
    resposta = Client().post("/entrar/", {"username": lider.email, "password": SENHA_PADRAO})
    assert "E-mail ou senha incorretos." in resposta.content.decode()
    assert RegistroAuditoria.objects.filter(acao="usuario_desativado", ator=admin_igreja).exists()
    assert recebidos and recebidos[0]["usuario"] == lider
    usuario_desativado.disconnect(dispatch_uid="t")


def test_idor_lider_de_outra_igreja_da_404(client, admin_igreja):
    alheio = LiderFactory(igreja=IgrejaFactory())
    entrar(client, admin_igreja)
    assert client.get(f"/painel/usuarios/{alheio.pk}/desativar/").status_code == 404
    assert _desativar(client, alheio).status_code == 404
    alheio.refresh_from_db()
    assert alheio.is_active
    assert alheio.email not in client.get("/painel/usuarios/").content.decode()


def test_admin_nao_desativa_outro_admin_nem_coordenacao(client, admin_igreja):
    colega = AdminIgrejaFactory(igreja=admin_igreja.igreja)
    coordenacao = CoordenacaoFactory()
    entrar(client, admin_igreja)
    assert _desativar(client, colega).status_code == 404
    assert _desativar(client, coordenacao).status_code == 404
    assert _desativar(client, admin_igreja).status_code == 404


def test_lider_nao_desativa_ninguem(client, lider):
    colega = LiderFactory(igreja=lider.igreja)
    entrar(client, lider)
    assert client.get("/painel/usuarios/").status_code == 404
    assert _desativar(client, colega).status_code == 404
    colega.refresh_from_db()
    assert colega.is_active


def test_coordenacao_desativa_admin_de_qualquer_igreja_mas_nao_a_si(client, coordenacao):
    admin = AdminIgrejaFactory(igreja=IgrejaFactory())
    entrar(client, coordenacao)
    assert _desativar(client, admin).status_code == 302
    admin.refresh_from_db()
    assert not admin.is_active
    assert _desativar(client, coordenacao).status_code == 404
