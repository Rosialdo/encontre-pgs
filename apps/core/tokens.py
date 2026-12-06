"""Tokens de uso único (convite, recuperação de senha, links de exclusão) [SEC-09].

O token em claro só existe no link enviado; o banco guarda apenas o sha256.
"""

import hashlib
import secrets


def gerar_token() -> tuple[str, str]:
    """Devolve ``(token_em_claro, sha256_hex)``. 32 bytes = 256 bits."""
    token = secrets.token_urlsafe(32)
    return token, hash_token(token)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
