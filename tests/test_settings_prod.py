"""Configuração de produção [SEC-04, SEC-20, SEC-25, CLAUDE §6.11]."""

import os
import subprocess
import sys
from pathlib import Path

from cryptography.fernet import Fernet

RAIZ = Path(__file__).resolve().parent.parent


def test_check_deploy_sem_avisos():
    """`manage.py check --deploy` com settings.prod não emite nem aviso."""
    env = {
        **os.environ,
        "DJANGO_SETTINGS_MODULE": "config.settings.prod",
        # Valores descartáveis gerados agora; nenhum segredo versionado.
        "SECRET_KEY": Fernet.generate_key().decode() * 2,
        "FIELD_ENCRYPTION_KEYS": Fernet.generate_key().decode(),
        "ALLOWED_HOSTS": "pgs.exemplo.org",
        "ADMIN_URL": "gestao-abc123/",
        "DATABASE_URL": "postgis://usuario:senha@db:5432/pgs",
        "MEMCACHED_LOCATION": "memcached:11211",
    }
    env.pop("DEBUG", None)
    resultado = subprocess.run(
        [sys.executable, "manage.py", "check", "--deploy", "--fail-level", "WARNING"],
        cwd=RAIZ,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    saida = resultado.stdout + resultado.stderr
    assert resultado.returncode == 0, saida
    assert "WARNING" not in saida, saida


def test_argon2_primeiro_hasher():
    from config.settings import base

    assert base.PASSWORD_HASHERS[0] == "django.contrib.auth.hashers.Argon2PasswordHasher"


def test_debug_desligado_em_producao():
    texto = (RAIZ / "config" / "settings" / "prod.py").read_text(encoding="utf-8")
    assert "DEBUG = False" in texto
