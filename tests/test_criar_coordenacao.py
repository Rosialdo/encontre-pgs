"""Comando criar_coordenacao: convite com link só no terminal [RF-20]."""

import logging
import re
from io import StringIO

import pytest
from django.core import mail
from django.core.management import CommandError, call_command

from apps.auditoria.models import RegistroAuditoria
from apps.contas.models import Convite, Papel

pytestmark = pytest.mark.django_db


def _rodar(*args):
    saida = StringIO()
    call_command("criar_coordenacao", *args, stdout=saida)
    return saida.getvalue()


def test_gera_convite_e_mostra_o_link_so_no_terminal(caplog):
    caplog.set_level(logging.DEBUG)
    saida = _rodar("Coord@Exemplo.org")
    token = re.search(r"/convite/([\w-]+)/", saida).group(1)
    convite = Convite.buscar_valido(token)
    assert convite.papel == Papel.COORDENACAO
    assert convite.email == "coord@exemplo.org"
    assert convite.igreja is None
    assert not mail.outbox
    assert token not in "\n".join(r.getMessage() for r in caplog.records)
    registro = RegistroAuditoria.objects.get(acao="convite_criado")
    assert registro.ator is None
    assert registro.detalhes == {"papel": "COORDENACAO", "igreja": "", "origem": "comando"}
    assert token not in str(registro.detalhes)


def test_com_coordenacao_ativa_exige_confirmar(coordenacao):
    with pytest.raises(CommandError, match="--confirmar"):
        _rodar("outra@exemplo.org")
    assert not Convite.objects.exists()
    assert "Convite de Coordenação criado" in _rodar("outra@exemplo.org", "--confirmar")


def test_email_invalido():
    with pytest.raises(CommandError, match="E-mail inválido"):
        _rodar("nao-e-email")


def test_convite_pendente_para_o_mesmo_email():
    _rodar("coord@exemplo.org")
    with pytest.raises(CommandError, match="convite pendente"):
        _rodar("coord@exemplo.org")
