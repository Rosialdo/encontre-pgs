import os

from cryptography.fernet import Fernet

# Valores só de teste, gerados a cada execução: nenhum segredo versionado.
os.environ.setdefault("SECRET_KEY", Fernet.generate_key().decode() * 2)
os.environ.setdefault("ADMIN_URL", "gestao-teste/")
os.environ.setdefault("DATABASE_URL", "postgis://pgs_app:pgs_app@localhost:5432/pgs")
os.environ.setdefault("MEMCACHED_LOCATION", "memcached:11211")

from .base import *  # noqa: F403
from .base import INSTALLED_APPS

DEBUG = False
ALLOWED_HOSTS = ["testserver", "localhost"]
INSTALLED_APPS = [*INSTALLED_APPS, "tests.apoio"]
FIELD_ENCRYPTION_KEYS = [Fernet.generate_key().decode()]
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
# Testes rodam num processo só: LocMemCache tem incremento atômico ali e isola cada
# execução. A django-ratelimit o recusa (E003/W001) por não ser compartilhado entre
# processos; o silêncio vale SÓ aqui. Produção usa memcached e não silencia nada:
# ver tests/test_cache.py e DECISOES D-M1-01.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "testes",
    }
}
SILENCED_SYSTEM_CHECKS = ["django_ratelimit.E003", "django_ratelimit.W001"]
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
# Sem collectstatic aqui: o runserver/teste usa os finders do staticfiles.
STATIC_ROOT = None
