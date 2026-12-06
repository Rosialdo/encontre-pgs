#!/usr/bin/env bash
# Cria o papel da aplicação SEM superusuário [SEC-15] e deixa o PostGIS no
# template1, para que bancos de teste criados pelo papel herdem a extensão.
# Roda no initdb do contêiner db e também no CI (com PGHOST/PGPASSWORD).
set -euo pipefail

: "${APP_DB_USER:?defina APP_DB_USER}"
: "${APP_DB_PASSWORD:?defina APP_DB_PASSWORD}"
CREATEDB_FLAG="NOCREATEDB"
if [ "${APP_DB_CREATEDB:-0}" = "1" ]; then
  CREATEDB_FLAG="CREATEDB"  # só dev/CI: o pytest cria o banco de teste
fi

psql -v ON_ERROR_STOP=1 \
  --username "${POSTGRES_USER:-postgres}" \
  --dbname "${POSTGRES_DB:-postgres}" \
  -v app_user="$APP_DB_USER" \
  -v app_password="$APP_DB_PASSWORD" \
  -v db_name="${POSTGRES_DB:-postgres}" <<SQL
CREATE ROLE :"app_user" LOGIN PASSWORD :'app_password'
  NOSUPERUSER NOCREATEROLE NOREPLICATION ${CREATEDB_FLAG};
GRANT CONNECT, TEMPORARY ON DATABASE :"db_name" TO :"app_user";
GRANT USAGE, CREATE ON SCHEMA public TO :"app_user";
CREATE EXTENSION IF NOT EXISTS postgis;
\connect template1
CREATE EXTENSION IF NOT EXISTS postgis;
SQL
