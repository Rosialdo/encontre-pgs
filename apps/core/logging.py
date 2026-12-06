"""Filtro de logging que mascara e-mails e telefones [LGPD-13].

É uma rede de segurança: o código continua obrigado a usar ``mascarar()``.
"""

import logging

from apps.core.pii import mascarar_em_texto


class FiltroPII(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        try:
            mensagem = record.getMessage()
        except Exception:  # noqa: BLE001 — log mal formatado não pode derrubar a aplicação
            return True
        record.msg = mascarar_em_texto(mensagem)
        record.args = ()
        return True
