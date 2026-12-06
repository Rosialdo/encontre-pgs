"""Configurações comuns. Segredos só via variáveis de ambiente [SEC-25]."""

from pathlib import Path

import environ
from csp.constants import NONE, SELF

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env()

SECRET_KEY = env("SECRET_KEY")
DEBUG = False
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=[])

# Rota do Django Admin vinda do ambiente [SEC-26].
ADMIN_URL = env("ADMIN_URL")
if not ADMIN_URL.endswith("/") or ADMIN_URL.startswith("/"):
    raise environ.ImproperlyConfigured("ADMIN_URL deve ser relativa e terminar com '/'.")

INSTALLED_APPS = [
    "config.admin.AdminComMFAConfig",  # Django Admin exige MFA [SEC-26]
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.gis",
    "django_otp",
    "axes",
    "apps.core",
    "apps.auditoria",
    "apps.igrejas",
    "apps.contas",
    "apps.privacidade",
    "apps.painel",
    "apps.publico",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "csp.middleware.CSPMiddleware",
    "apps.core.middleware.PermissionsPolicyMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django_otp.middleware.OTPMiddleware",
    "apps.contas.middleware.ExpiracaoSessaoPorPapelMiddleware",
    "apps.contas.middleware.MFAObrigatorioMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # Último, como pede o django-axes.
    "axes.middleware.AxesMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# Banco: PostGIS via DATABASE_URL (esquema postgis://). Usuário sem superusuário [SEC-15].
DATABASES = {"default": env.db("DATABASE_URL")}
DATABASES["default"]["ENGINE"] = "django.contrib.gis.db.backends.postgis"
DATABASES["default"]["CONN_MAX_AGE"] = env.int("DB_CONN_MAX_AGE", default=60)
DATABASES["default"]["CONN_HEALTH_CHECKS"] = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Memcached: cache compartilhado entre processos e backend do rate limit [SEC-24].
# Sem Redis. Ver DECISOES D-M1-01.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.memcached.PyMemcacheCache",
        "LOCATION": env("MEMCACHED_LOCATION"),
        "OPTIONS": {"connect_timeout": 1, "timeout": 1},
    }
}

AUTH_USER_MODEL = "contas.Usuario"
LOGIN_URL = "/entrar/"
LOGIN_REDIRECT_URL = "/painel/"
LOGOUT_REDIRECT_URL = "/"

# Axes primeiro: recusa tentativas de quem está bloqueado antes de checar a senha.
AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]

# Endereço público usado nos links dos e-mails (nunca o cabeçalho Host).
SITE_URL = env("SITE_URL", default="http://localhost:8080")
# Proxies reversos confiáveis à frente do Django (Caddy = 1). Ver core.rede.ip_do_cliente.
NUM_PROXIES = env.int("NUM_PROXIES", default=0)

# Argon2id como primeiro hasher [SEC-04].
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]
# Sem regras de composição e sem expiração [SEC-01, SEC-02, SEC-03].
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
        "OPTIONS": {"user_attributes": ("nome", "email")},
    },
    # 15 caracteres sem MFA, 8 com MFA; máximo 128.
    {"NAME": "apps.contas.validadores.ComprimentoConformeMFAValidator"},
    # Lista ampliada (NCSC/HIBP via SecLists, ~100 mil). Ver data/VERSOES.md.
    {
        "NAME": "apps.contas.validadores.SenhaComumValidator",
        "OPTIONS": {
            "password_list_path": BASE_DIR / "data" / "senhas" / "senhas-comuns-ncsc-100k.txt.gz"
        },
    },
]

# Bloqueio de login: conta + IP, 5 falhas em 15 min, 15 min dobrando até 24 h [SEC-06].
AXES_ENABLED = True
AXES_FAILURE_LIMIT = 5
AXES_LOCKOUT_PARAMETERS = [["username", "ip_address"]]
AXES_COOLOFF_TIME = "apps.contas.axes.tempo_de_bloqueio"
AXES_RESET_ON_SUCCESS = True
AXES_RESET_COOL_OFF_ON_FAILURE_DURING_LOCKOUT = False
AXES_DISABLE_ACCESS_LOG = True  # sem histórico de logins com e-mail e IP
AXES_USERNAME_FORM_FIELD = "username"
AXES_USERNAME_CALLABLE = "apps.contas.axes.normalizar_usuario"
AXES_CLIENT_IP_CALLABLE = "apps.core.rede.ip_do_cliente"
AXES_CLIENT_STR_CALLABLE = "apps.contas.axes.descrever_cliente"
AXES_LOCKOUT_CALLABLE = "apps.contas.axes.resposta_bloqueio"
AXES_HTTP_RESPONSE_CODE = 429
AXES_VERBOSE = False
AXES_SENSITIVE_PARAMETERS = [
    "username",
    "ip_address",
    "email",
    "password",
    "senha1",
    "senha2",
    "senha_atual",
    "codigo",
    "csrfmiddlewaretoken",
]

# Versões vigentes dos textos legais (apps/privacidade/textos/) [RF-21, LGPD-03].
TERMOS_VERSAO = "0.1-provisorio"
CONSENTIMENTO_VERSAO = "0.1-provisorio"

# Idioma e fuso [RNF-05].
LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Boa_Vista"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

# Cifra de campo com rotação: a primeira chave cifra, todas decifram [SEC-12].
FIELD_ENCRYPTION_KEYS = env.list("FIELD_ENCRYPTION_KEYS", default=[])

# Geografia [RN-03, §10 dos requisitos]. (oeste, sul, leste, norte) em EPSG:4326.
BV_BBOX = (-60.80, 2.74, -60.62, 2.90)
BV_CENTRO = (2.8235, -60.6758)

# Sessão e cookies [SEC-07]. Inatividade por papel: apps.contas.middleware.
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 12 * 60 * 60
SESSAO_INATIVIDADE_ADMIN = 30 * 60
SESSAO_INATIVIDADE_LIDER = 12 * 60 * 60

# Cabeçalhos de segurança [SEC-22].
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
PERMISSIONS_POLICY = "geolocation=(self), camera=(), microphone=()"

# CSP restritiva, sem unsafe-inline/unsafe-eval [SEC-21].
CONTENT_SECURITY_POLICY = {
    "DIRECTIVES": {
        "default-src": [SELF],
        "script-src": [SELF],
        "style-src": [SELF],
        "img-src": [SELF, "https://tile.openstreetmap.org", "data:"],
        "font-src": [SELF],
        "connect-src": [SELF],
        "object-src": [NONE],
        "base-uri": [SELF],
        "form-action": [SELF],
        "frame-ancestors": [NONE],
    },
}

EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = env("EMAIL_HOST", default="localhost")
EMAIL_PORT = env.int("EMAIL_PORT", default=587)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=True)
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="nao-responda@localhost")

# Logs sem PII: o filtro mascara e-mails e telefones como rede de segurança [LGPD-13].
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {"pii": {"()": "apps.core.logging.FiltroPII"}},
    "formatters": {"padrao": {"format": "{asctime} {levelname} {name}: {message}", "style": "{"}},
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "filters": ["pii"],
            "formatter": "padrao",
        }
    },
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", default="INFO")},
}
