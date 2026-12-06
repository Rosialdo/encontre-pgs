"""Filtro de log que mascara PII como rede de segurança [LGPD-13, CLAUDE §5.6]."""

import logging

from apps.core.logging import FiltroPII


def _registro(msg, args=()):
    return logging.LogRecord("teste", logging.INFO, __file__, 1, msg, args, None)


def test_filtro_mascara_email_e_telefone_no_log():
    registro = _registro("contato %s tel %s", ("joao.silva@gmail.com", "(95) 99123-4567"))
    assert FiltroPII().filter(registro) is True
    mensagem = registro.getMessage()
    assert "joao.silva" not in mensagem
    assert "99123" not in mensagem
    assert "j***@g***.com" in mensagem


def test_filtro_mantem_mensagem_sem_pii():
    registro = _registro("rotina executada: %d itens", (3,))
    FiltroPII().filter(registro)
    assert registro.getMessage() == "rotina executada: 3 itens"
