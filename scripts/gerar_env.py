"""Gera .env a partir de .env.example com segredos aleatórios (só biblioteca padrão)."""

import base64
import secrets
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / ".env"


def main() -> int:
    if DESTINO.exists():
        print(".env já existe; nada foi alterado.")
        return 0
    senha_app = secrets.token_urlsafe(24)
    valores = {
        "SECRET_KEY": secrets.token_urlsafe(50),
        "ADMIN_URL": f"gestao-{secrets.token_hex(6)}/",
        "APP_DB_PASSWORD": senha_app,
        "DATABASE_URL": f"postgis://pgs_app:{senha_app}@db:5432/pgs",
        "DB_SUPERUSER_PASSWORD": secrets.token_urlsafe(24),
        "FIELD_ENCRYPTION_KEYS": base64.urlsafe_b64encode(secrets.token_bytes(32)).decode(),
    }
    linhas = []
    for linha in (RAIZ / ".env.example").read_text(encoding="utf-8").splitlines():
        chave = linha.split("=", 1)[0]
        linhas.append(f"{chave}={valores[chave]}" if chave in valores else linha)
    DESTINO.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print(".env criado com segredos aleatórios.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
