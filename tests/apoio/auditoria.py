"""Cria registros de auditoria com data no passado (só INSERT, que o trigger permite)."""

from datetime import timedelta

from django.db import connection
from django.utils import timezone


def registro_antigo(dias: int, acao: str = "antigo") -> int:
    with connection.cursor() as cursor:
        cursor.execute(
            "INSERT INTO auditoria_registroauditoria "
            "(acao, objeto_tipo, objeto_id, detalhes, ip_truncado, criado_em) "
            "VALUES (%s, '', '', '{}', '', %s) RETURNING id",
            [acao, timezone.now() - timedelta(days=dias)],
        )
        return cursor.fetchone()[0]
