"""Bloqueio progressivo por conta + IP [SEC-06, SEC-08, LGPD-13]."""

import logging
from datetime import timedelta

import pytest
from axes.models import AccessAttempt, AccessLog
from django.test import Client

from apps.auditoria.models import RegistroAuditoria
from apps.contas.axes import duracao
from apps.contas.models import HistoricoBloqueio
from tests.factories import SENHA_PADRAO

pytestmark = pytest.mark.django_db

ERRADA = "senha errada mas bem comprida"


def _tentar(email, senha=ERRADA, ip="200.129.45.201"):
    return Client(REMOTE_ADDR=ip).post("/entrar/", {"username": email, "password": senha})


def _falhar(email, vezes=5, ip="200.129.45.201"):
    for _ in range(vezes):
        _tentar(email, ip=ip)


def _envelhecer(minutos):
    """Simula a passagem do tempo nas tentativas e no histórico."""
    delta = timedelta(minutes=minutos)
    for tentativa in AccessAttempt.objects.all():
        tentativa.attempt_time -= delta
        tentativa.save(update_fields=["attempt_time"])
    for historico in HistoricoBloqueio.objects.all():
        historico.ultimo_bloqueio_em -= delta
        historico.save(update_fields=["ultimo_bloqueio_em"])


def test_cinco_falhas_bloqueiam_mesmo_com_a_senha_certa(lider):
    _falhar(lider.email, 4)
    assert _tentar(lider.email, SENHA_PADRAO).status_code == 302  # 4 falhas: ainda entra
    _falhar(lider.email, 5)
    resposta = _tentar(lider.email, SENHA_PADRAO)
    assert resposta.status_code == 429
    assert "acesso foi bloqueado temporariamente" in resposta.content.decode()


def test_mensagem_de_bloqueio_nao_revela_se_o_email_existe(lider):
    _falhar(lider.email, 5)
    _falhar("ninguem@exemplo.org", 5)
    existente = _tentar(lider.email)
    inexistente = _tentar("ninguem@exemplo.org")
    assert existente.status_code == inexistente.status_code == 429
    assert lider.email not in existente.content.decode()


def test_bloqueio_e_por_conta_mais_ip(lider):
    _falhar(lider.email, 5, ip="200.129.45.201")
    assert _tentar(lider.email, SENHA_PADRAO, ip="187.10.20.30").status_code == 302
    assert _tentar(lider.email, SENHA_PADRAO, ip="200.129.45.201").status_code == 429


def test_maiusculas_no_email_nao_burlam_o_limite(lider):
    for variante in (
        lider.email,
        lider.email.upper(),
        lider.email.title(),
        lider.email,
        lider.email.upper(),
    ):
        _tentar(variante)
    assert _tentar(lider.email, SENHA_PADRAO).status_code == 429


def test_falhas_espalhadas_alem_de_15_minutos_nao_bloqueiam(lider):
    _falhar(lider.email, 4)
    _envelhecer(16)
    _falhar(lider.email, 1)
    assert _tentar(lider.email, SENHA_PADRAO).status_code == 302


def test_primeiro_bloqueio_dura_15_minutos(lider):
    _falhar(lider.email, 5)
    _envelhecer(14)
    assert _tentar(lider.email, SENHA_PADRAO).status_code == 429
    _envelhecer(2)
    assert _tentar(lider.email, SENHA_PADRAO).status_code == 302


def test_cada_novo_bloqueio_dobra_o_tempo(lider):
    _falhar(lider.email, 5)
    _envelhecer(16)
    _falhar(lider.email, 5)  # segundo bloqueio: 30 min
    assert HistoricoBloqueio.objects.get().bloqueios == 2
    _envelhecer(16)
    assert _tentar(lider.email, SENHA_PADRAO).status_code == 429
    _envelhecer(15)
    assert _tentar(lider.email, SENHA_PADRAO).status_code == 302


def test_tentativas_durante_o_bloqueio_nao_contam_como_novo_bloqueio(lider):
    _falhar(lider.email, 12)
    assert HistoricoBloqueio.objects.get().bloqueios == 1
    assert RegistroAuditoria.objects.filter(acao="login_bloqueado").count() == 1


@pytest.mark.parametrize(
    ("bloqueios", "minutos"),
    [(1, 15), (2, 30), (3, 60), (4, 120), (5, 240), (6, 480), (7, 960), (8, 1440), (12, 1440)],
)
def test_escala_do_bloqueio(bloqueios, minutos):
    assert duracao(bloqueios) == timedelta(minutes=minutos)


def test_sem_historico_de_acessos_do_axes(lider):
    _tentar(lider.email, SENHA_PADRAO)
    assert not AccessLog.objects.exists()


def test_axes_nao_guarda_email_nem_senha_no_post(lider):
    _tentar(lider.email)
    tentativa = AccessAttempt.objects.get()
    assert lider.email not in tentativa.post_data
    assert ERRADA not in tentativa.post_data
    assert tentativa.ip_address == "200.129.45.201"


def test_logs_do_login_nao_levam_email_nem_ip_completo(lider, caplog):
    caplog.set_level(logging.DEBUG)
    _falhar(lider.email, 6)
    texto = "\n".join(r.getMessage() for r in caplog.records)
    assert lider.email not in texto
    assert "200.129.45.201" not in texto


def test_historico_nao_guarda_email_nem_ip(lider):
    _falhar(lider.email, 5)
    historico = HistoricoBloqueio.objects.get()
    assert len(historico.chave) == 64
    assert lider.email not in historico.chave


def test_sucesso_zera_as_falhas(lider):
    _falhar(lider.email, 4)
    _tentar(lider.email, SENHA_PADRAO)
    _falhar(lider.email, 4)
    assert _tentar(lider.email, SENHA_PADRAO).status_code == 302
