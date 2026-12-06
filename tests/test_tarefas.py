"""Rotina diária: retenção do M1 [CLAUDE §5.11, RF-63]."""

from datetime import timedelta
from io import StringIO

import pytest
from axes.models import AccessAttempt
from django.core.management import call_command
from django.utils import timezone

from apps.auditoria.models import RegistroAuditoria
from apps.contas.models import Convite, HistoricoBloqueio, Papel, TokenRecuperacaoSenha
from tests.apoio.auditoria import registro_antigo
from tests.factories import criar_convite

pytestmark = pytest.mark.django_db


def _rodar():
    saida = StringIO()
    call_command("tarefas_diarias", stdout=saida)
    return saida.getvalue()


def test_apaga_convites_expirados_ha_mais_de_30_dias(igreja):
    agora = timezone.now()
    velho, _ = criar_convite(Papel.LIDER, igreja, expira_em=agora - timedelta(days=31))
    recente, _ = criar_convite(Papel.LIDER, igreja, expira_em=agora - timedelta(days=29))
    _rodar()
    assert list(Convite.objects.values_list("pk", flat=True)) == [recente.pk]
    assert not Convite.objects.filter(pk=velho.pk).exists()


def test_apaga_tokens_de_senha_vencidos(lider):
    agora = timezone.now()
    TokenRecuperacaoSenha.objects.create(
        usuario=lider, token_hash="a" * 64, expira_em=agora - timedelta(minutes=1)
    )
    valido = TokenRecuperacaoSenha.objects.create(
        usuario=lider, token_hash="b" * 64, expira_em=agora + timedelta(minutes=30)
    )
    _rodar()
    assert list(TokenRecuperacaoSenha.objects.values_list("pk", flat=True)) == [valido.pk]


def test_apaga_auditoria_com_mais_de_6_meses(lider):
    antigo = registro_antigo(dias=190)
    recente = registro_antigo(dias=170)
    _rodar()
    assert not RegistroAuditoria.objects.filter(pk=antigo).exists()
    assert RegistroAuditoria.objects.filter(pk=recente).exists()
    assert RegistroAuditoria.objects.filter(acao="rotina_executada").exists()


def _tentativa(email, dias):
    tentativa = AccessAttempt.objects.create(
        username=email,
        ip_address="200.1.2.3",
        user_agent="",
        get_data="",
        post_data="",
        http_accept="",
        path_info="/entrar/",
        failures_since_start=1,
    )
    # attempt_time é auto_now_add: envelhece depois de criar.
    AccessAttempt.objects.filter(pk=tentativa.pk).update(
        attempt_time=timezone.now() - timedelta(days=dias)
    )


def test_apaga_tentativas_de_login_com_mais_de_30_dias():
    agora = timezone.now()
    _tentativa("a@exemplo.org", 31)
    _tentativa("b@exemplo.org", 1)
    HistoricoBloqueio.objects.create(
        chave="c" * 64, bloqueios=1, ultimo_bloqueio_em=agora - timedelta(days=31)
    )
    saida = _rodar()
    assert list(AccessAttempt.objects.values_list("username", flat=True)) == ["b@exemplo.org"]
    assert not HistoricoBloqueio.objects.exists()
    assert "tentativas_login=1" in saida
