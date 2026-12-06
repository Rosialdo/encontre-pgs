import os

from cryptography.fernet import Fernet

# Valores só de teste, gerados a cada execução: nenhum segredo versionado.
os.environ.setdefault("SECRET_KEY", Fernet.generate_key().decode() * 2)
os.environ.setdefault("ADMIN_URL", "gestao-teste/")
os.environ.setdefault("DATABASE_URL", "postgis://pgs_app:pgs_app@localhost:5432/pgs")

from .base import *  # noqa: F403
from .base import INSTALLED_APPS

DEBUG = False
ALLOWED_HOSTS = ["testserver", "localhost"]
INSTALLED_APPS = [*INSTALLED_APPS, "tests.apoio"]
FIELD_ENCRYPTION_KEYS = [Fernet.generate_key().decode()]
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
# Sem collectstatic aqui: o runserver/teste usa os finders do staticfiles.
STATIC_ROOT = None
