# syntax=docker/dockerfile:1
# Imagem única para web e cron. REQUIREMENTS=dev inclui ferramentas de teste/lint.

FROM debian:trixie-slim AS supercronic
ARG TARGETARCH=amd64
ARG SUPERCRONIC_VERSION=v0.2.51
# SHA1 publicados no release oficial (github.com/aptible/supercronic).
ARG SUPERCRONIC_SHA1_amd64=1692066e350a88ff4d7d6474fe3c7a6c41ec5e89
ARG SUPERCRONIC_SHA1_arm64=9d4c2000493215a1898502b2fc2dada3e8ea8c7a
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl \
 && rm -rf /var/lib/apt/lists/*
RUN set -eu; \
    case "$TARGETARCH" in \
      amd64) sha1="$SUPERCRONIC_SHA1_amd64" ;; \
      arm64) sha1="$SUPERCRONIC_SHA1_arm64" ;; \
      *) echo "arquitetura não suportada: $TARGETARCH"; exit 1 ;; \
    esac; \
    curl -fsSL -o /supercronic \
      "https://github.com/aptible/supercronic/releases/download/${SUPERCRONIC_VERSION}/supercronic-linux-${TARGETARCH}"; \
    echo "${sha1}  /supercronic" | sha1sum -c -; \
    chmod +x /supercronic

FROM python:3.12-slim-trixie AS app
ARG REQUIREMENTS=prod
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    XDG_CACHE_HOME=/tmp/.cache \
    COVERAGE_FILE=/tmp/.coverage \
    RUFF_CACHE_DIR=/tmp/.ruff_cache

# GeoDjango: GDAL, GEOS e PROJ.
RUN apt-get update \
 && apt-get install -y --no-install-recommends gdal-bin \
 && rm -rf /var/lib/apt/lists/*

COPY --from=supercronic /supercronic /usr/local/bin/supercronic

WORKDIR /app
COPY requirements/ /tmp/requirements/
RUN pip install --require-hashes --no-deps -r /tmp/requirements/${REQUIREMENTS}.txt

COPY . /app

# collectstatic com valores descartáveis só para o build (nenhum segredo real).
RUN DJANGO_SETTINGS_MODULE=config.settings.prod \
    SECRET_KEY=build-somente-collectstatic \
    ALLOWED_HOSTS=localhost \
    ADMIN_URL=build/ \
    FIELD_ENCRYPTION_KEYS=AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA= \
    DATABASE_URL=postgis://build@localhost/build \
    MEMCACHED_LOCATION=localhost:11211 \
    python manage.py collectstatic --noinput

RUN useradd --system --uid 10001 --home-dir /app app
USER app

EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--access-logfile", "-"]
