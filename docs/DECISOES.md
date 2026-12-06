# Registro de decisões técnicas

Decisões tomadas durante a implementação que não estão (ou detalham o que está) em
`REQUISITOS.md` e `UML.md`. Formato: contexto → decisão → consequência.

## M0 — Fundação (06/12/2026)

### D-M0-01 · `contas.Usuario` mínimo já no M0 — *aprovada pelo autor*
- **Contexto:** o Django exige `AUTH_USER_MODEL` definido antes da primeira migration; trocar depois é doloroso.
- **Decisão:** `Usuario` com UUID, e-mail como login, `nome`, `telefone`, `papel`, `igreja` (nula só para Coordenação) e migration `0001`. Convite, MFA, termos, recuperação de senha e `criar_coordenacao` continuam no M1.
- **Consequência:** `is_staff` é derivado do papel (só `COORDENACAO`) [SEC-26]; MFA obrigatório no admin entra no M1.

### D-M0-02 · `igrejas.Igreja` mínima no M0 — *aprovada pelo autor*
- **Contexto:** `Usuario.igreja` é FK; o roteiro só criava `Igreja` no M2.
- **Decisão:** `Igreja(id UUID, nome, slug, ativa)`. `endereco`, `ponto` e `horarios_culto` entram no M2 por nova migration.

### D-M0-03 · Igreja obrigatória para Líder e Admin
- **Contexto:** o UML marca `igreja «null p/ Coordenação»`.
- **Decisão:** `CheckConstraint` no banco: `papel = COORDENACAO OR igreja IS NOT NULL`.

### D-M0-04 · Imagem base Debian 13 (trixie) e CI dentro do Docker
- **Contexto:** o Django 5.2 emite `gis.W001` com GDAL < 3.9 (sem bloqueio de acesso a arquivo/rede em referências espaciais maliciosas). O bookworm traz GDAL 3.6; o runner Ubuntu 24.04 traz 3.8. Isso quebraria `check --deploy` sem avisos.
- **Decisão:** `python:3.12-slim-trixie` (GDAL 3.10). O CI roda `make check` dentro da mesma imagem, em vez de instalar GDAL no runner.

### D-M0-05 · HSTS sem *preload* (`security.W021` silenciado)
- **Contexto:** SEC-20 pede HSTS de 1 ano com `includeSubDomains`; não pede *preload*. Entrar na lista de *preload* é difícil de desfazer e afeta o domínio inteiro, que ainda não foi definido (REQUISITOS §15).
- **Decisão:** `SECURE_HSTS_PRELOAD = False` e somente o aviso `security.W021` silenciado em `settings/prod.py`.
- **Revisar** quando o domínio for definido (M7).

### D-M0-06 · ⚠️ PENDENTE (decidir antes do M5): backend do rate limit
- **Contexto:** a `django-ratelimit` exige cache compartilhado com incremento atômico (memcached ou Redis) e recusa `DatabaseCache` (`django_ratelimit.E003`). O CLAUDE.md proíbe Redis.
- **Estado no M0:** a dependência está fixada, mas `django_ratelimit` **não** está em `INSTALLED_APPS`. O cache padrão é `DatabaseCache`.
- **Opções para o M5:** (a) contêiner `memcached` (sem persistência, leve); (b) limitador próprio sobre o PostgreSQL (tabela com `INSERT … ON CONFLICT`), removendo a `django-ratelimit`; (c) `LocMemCache` com 1 worker (não recomendado: o limite se multiplica por processo).

### D-M0-07 · Campo cifrado (`core.campos.CampoTextoCifrado`)
- Coluna `bytea` (como no ER), token Fernet; `MultiFernet` sobre `FIELD_ENCRYPTION_KEYS` (a primeira chave cifra, todas decifram).
- Não aceita filtros além de `isnull` (o texto cifrado não é determinístico).
- `value_to_string()` devolve vazio: `dumpdata`/fixtures nunca exportam o texto em claro. A exportação LGPD (M6) lê pelo ORM.
- **Rotação:** colocar a chave nova na frente, regravar os registros e só então remover a antiga.

### D-M0-08 · Bibliotecas front-end
- htmx **2.0.11** (linha 2.x estável; a 4.x é recente demais) e Pico.css **2.1.1**, baixados do registro npm com integridade sha512 conferida e servidos de `static/vendor/` (ver `static/vendor/VERSOES.md`).
- HTMX configurado por `<meta name="htmx-config">`: `allowEval=false`, `allowScriptTags=false`, `includeIndicatorStyles=false` (este último evita o `<style>` que o HTMX injeta e que a CSP bloquearia) e `selfRequestsOnly=true`.
- Leaflet 1.9 e markercluster entram no M3, junto com o primeiro mapa.

### D-M0-09 · Banco: papel da aplicação sem superusuário [SEC-15]
- `docker/db/20-papel-app.sh` cria `pgs_app` (`NOSUPERUSER NOCREATEROLE`) e instala o PostGIS no banco e no `template1`.
- `CREATEDB` só em dev/CI (`APP_DB_CREATEDB=1`), para o pytest criar o banco de teste. Em produção (M7), sem `CREATEDB`.
- O banco fica numa rede Docker `internal`, sem porta publicada.

### D-M0-10 · Horário da rotina diária
- O contêiner `cron` roda em UTC: `0 7 * * *` = 03:00 em `America/Boa_Vista` (UTC−4, sem horário de verão).

### D-M0-11 · Alvos do Makefile adiantados
- `make superuser` (`criar_coordenacao`) e `make seed` já existem no Makefile, mas os comandos chegam no M1 e no M3. `make env` gera o `.env` com segredos aleatórios; precisa rodar **antes** do primeiro `make up`, porque a senha do banco é gravada na criação do volume.
