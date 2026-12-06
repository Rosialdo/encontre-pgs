"""Cache e backend do rate limit: memcached em produção [SEC-24, DECISOES D-M1-01]."""

import os
from pathlib import Path

from django.test import override_settings
from django_ratelimit.checks import check_caches

from config.settings import base

RAIZ = Path(__file__).resolve().parent.parent


def test_cache_de_producao_e_memcached_com_endereco_do_ambiente():
    padrao = base.CACHES["default"]
    assert padrao["BACKEND"] == "django.core.cache.backends.memcached.PyMemcacheCache"
    assert padrao["LOCATION"] == os.environ["MEMCACHED_LOCATION"]


def test_cache_de_producao_passa_nos_checks_da_ratelimit():
    """Sem erro nem aviso da django-ratelimit com os CACHES de base/prod."""
    with override_settings(CACHES=base.CACHES):
        assert check_caches(None) == []


def test_producao_nao_silencia_checks_da_ratelimit():
    texto = (RAIZ / "config" / "settings" / "prod.py").read_text(encoding="utf-8")
    assert "django_ratelimit" not in texto
