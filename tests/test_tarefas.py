"""Esqueleto da rotina diária (rotinas reais no M6) [RF-60…65]."""

from io import StringIO

from django.core.management import call_command


def test_tarefas_diarias_executa():
    saida = StringIO()
    call_command("tarefas_diarias", stdout=saida)
    assert "tarefas_diarias" in saida.getvalue()
