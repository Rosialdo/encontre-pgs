# CLAUDE.md — Mapa de PGs BV

Instruções permanentes para o Claude Code neste repositório. **Leia este arquivo inteiro antes de qualquer tarefa.**

## 1. O que é o projeto

Localizador público de **Pequenos Grupos (PGs)** da Igreja Adventista na **área urbana de Boa Vista/RR**, inspirado no localizador de igrejas `igrejas.adventistas.org`, mas com cadastro **restrito por convite** e **privacidade do endereço residencial** como requisito central.

- Visitante: vê mapa/lista, filtra, clica em **"Quero participar"**. Sem conta.
- Líder de PG: cadastra e mantém os próprios PGs, responde às solicitações.
- Admin de Igreja: aprova PGs e convida líderes da sua igreja.
- Coordenação: gerencia igrejas, admins, auditoria e LGPD.

**Não é uma rede social.** Não crie: contas de visitante, comentários, curtidas, chat, feed, perfis públicos ou upload de arquivos.

### Fontes de verdade
- `docs/REQUISITOS.md` → requisitos (RF, RNF, RN, LGPD, SEC). **Cite os IDs nos commits e PRs.**
- `docs/UML.md` → classes, ER, estados, sequências, rotas e contrato do GeoJSON.
- Se algo aqui conflitar com os docs, **pare e pergunte**. Não invente regra de negócio.

## 2. Stack (não troque sem pedir)

- Python 3.12 · **Django 5.2 LTS** · GeoDjango
- **PostgreSQL 16 + PostGIS** (imagem `postgis/postgis:16-3.5`)
- Django Templates + **HTMX** · **Leaflet 1.9** + Leaflet.markercluster (**arquivos locais em `static/vendor/`, nunca CDN**)
- CSS: Pico.css (local)
- Auth: `argon2-cffi`, `django-otp` (TOTP) + `qrcode`, `django-axes`
- Segurança: `django-csp`, `django-ratelimit`, `cryptography` (Fernet/MultiFernet)
- Config: `django-environ` · Arquivos estáticos: `whitenoise` · Servidor: `gunicorn` + **Caddy**
- Rotinas: `manage.py tarefas_diarias` executado por **supercronic** (contêiner `cron`). **Sem Celery/Redis; memcached permitido apenas para cache e rate limit.**
- Testes/qualidade: `pytest`, `pytest-django`, `factory-boy`, `coverage`, `ruff`, `bandit`, `pip-audit`
- Dependências fixadas em `requirements/*.txt` (gerados com `pip-tools`). Só adicione dependência de código aberto, mantida e com justificativa no PR.

## 3. Estrutura

```
.
├── CLAUDE.md
├── docs/ (REQUISITOS.md, UML.md, INCIDENTES.md, DECISOES.md)
├── compose.yaml · compose.prod.yaml · Dockerfile · Caddyfile · crontab
├── .env.example · Makefile · pyproject.toml · requirements/
├── config/
│   ├── settings/ (base.py, dev.py, test.py, prod.py)
│   └── urls.py
├── apps/
│   ├── core/          # mixins de permissão, cifra de campo, mascaramento de PII, utilidades
│   ├── contas/        # Usuario (AUTH_USER_MODEL), Convite, MFA, login, recuperação de senha
│   ├── igrejas/       # Igreja
│   ├── grupos/        # PequenoGrupo, Bairro, AreaUrbana, geoprivacidade.py, máquina de estados
│   ├── solicitacoes/  # SolicitacaoParticipacao
│   ├── moderacao/     # Reporte
│   ├── auditoria/     # RegistroAuditoria (somente inserção) + helper registrar()
│   ├── privacidade/   # páginas legais, SolicitacaoTitular, exportação/exclusão
│   ├── publico/       # mapa, lista, ficha, GeoJSON
│   └── painel/        # views de Líder / Admin / Coordenação
├── templates/ · static/ (css, js, vendor/)
├── data/              # GeoJSON de bairros e área urbana (sem dados pessoais)
└── tests/
```

## 4. Comandos

```bash
make up            # docker compose up -d --build
make migrate       # python manage.py migrate
make superuser EMAIL=x  # convite de COORDENACAO (link só no terminal; criar_coordenacao)
make seed          # dados FICTÍCIOS de desenvolvimento (igrejas, líderes, PGs)
make test          # pytest com coverage (falha se < 80% nos apps de domínio)
make lint          # ruff check + ruff format --check
make security      # bandit -r apps config && pip-audit
make check         # lint + security + test + manage.py check --deploy (com settings.prod)
make tarefas       # roda tarefas_diarias manualmente
```

**Antes de dizer que terminou uma tarefa, rode `make check` e mostre o resultado.**

## 5. Regras invioláveis — Privacidade/LGPD

1. **O ponto exato e o endereço exato de um PG NUNCA aparecem em resposta pública**: nem em HTML, `data-*`, JSON, meta/OG tags, mensagens de erro, logs ou e-mails. Serializadores públicos usam **lista explícita de campos permitidos** (*allowlist*), nunca `fields="__all__"` ou exclusão.
2. `ponto_publico` = centro da célula de 500 m em EPSG:31980 (`apps/grupos/geoprivacidade.py`). **Determinístico**: nunca use deslocamento aleatório. Recalcule sempre que `ponto_exato` mudar.
3. `endereco_exato` é cifrado em repouso (campo custom com MultiFernet, chave `FIELD_ENCRYPTION_KEYS`).
4. Dados de visitantes (`SolicitacaoParticipacao`) são visíveis **somente ao líder do PG**. Admin e Coordenação veem só contagens e status.
5. E-mails de notificação **não** contêm dados do visitante nem endereço.
6. **Nunca** registre e-mail, telefone, endereço, nome de visitante ou mensagem em logs. Use `core.pii.mascarar()`.
7. "Perto de mim" roda **100% no navegador**. Não envie coordenadas do visitante ao servidor.
8. Formulários com dado sensível exigem **consentimento não pré-marcado**; salve `consentimento_versao` e `consentimento_em`.
9. Não adicione campos pessoais além dos do inventário (REQUISITOS §7.3). Proibido: CPF, data de nascimento, foto, gênero, estado civil, endereço do visitante.
10. Proibido: Google Analytics, pixels, fontes/CDN de terceiros, qualquer SDK de rastreamento. Única chamada externa no navegador: tiles do OSM.
11. Retenção (rotina diária): solicitações 30 dias · convites expirados +30 dias · auditoria 6 meses · localização de PG arquivado 30 dias.
12. Seeds e fixtures usam **somente dados fictícios** (Faker `pt_BR`) e pontos aleatórios dentro do bbox de Boa Vista. Nunca dados reais.

## 6. Regras invioláveis — Segurança (NIST SP 800-63B-4 / CSF 2.0 / OWASP ASVS)

1. Cadastro **somente via `Convite`**. Não existe rota pública de cadastro. Teste garantindo isso.
2. Tokens: `secrets.token_urlsafe(32)`; guarde **apenas `sha256`**; uso único; expiração (convite 72 h, senha 1 h).
3. Senhas: Argon2id como primeiro hasher; mínimo **15** caracteres sem MFA e **8** com MFA; máximo ≥ 64; **sem regras de composição** e **sem expiração periódica**; validar contra lista de senhas comuns/vazadas e similaridade com nome/e-mail.
4. **MFA TOTP obrigatório** para `ADMIN_IGREJA` e `COORDENACAO` (middleware bloqueia o painel até ativar). Códigos de recuperação com hash.
5. `django-axes`: 5 falhas em 15 min → bloqueio progressivo. Mensagens de login/recuperação **genéricas**.
6. **Autorização no queryset**: toda view do painel usa `get_queryset()` filtrado pelo escopo do usuário (`PorEscopoMixin` em `core`). Nunca confie em ID vindo da URL sem filtrar. **Cada view nova precisa de teste de IDOR** (usuário de outra igreja → 404).
7. URLs e APIs públicas usam `slug`/UUID, nunca ID sequencial.
8. Toda mudança de estado relevante chama `auditoria.registrar(ator, acao, objeto, detalhes_sem_pii, request)`. IP truncado (/24 IPv4, /48 IPv6).
9. CSP sem `unsafe-inline`/`unsafe-eval`: nada de `<script>` ou `style=""` inline; JS em `static/js/`. HTMX configurado sem `eval` (`htmx.config.allowEval = false`).
10. Rate limit: participar 5/h por IP e 20/dia por PG; reportar 10/h por IP; honeypot + tempo mínimo de 3 s no formulário.
11. Produção: `DEBUG=False`, `SECURE_HSTS_SECONDS=31536000`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_PROXY_SSL_HEADER`, `X_FRAME_OPTIONS=DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: geolocation=(self)`. `manage.py check --deploy` sem avisos.
12. Segredos só em variáveis de ambiente. `.env` no `.gitignore`. Nunca coloque segredo em código, teste, fixture ou commit.
13. Django Admin em `ADMIN_URL` vinda do ambiente, restrito à `COORDENACAO` com MFA.
14. Sem SQL cru concatenado; se precisar de SQL, use parâmetros.

## 7. Domínio — lembretes rápidos

- Estados do PG: `RASCUNHO → PENDENTE → PUBLICADO ↔ PAUSADO`; `PUBLICADO → EXPIRADO` (90 d); `PENDENTE → REJEITADO` (motivo obrigatório); qualquer um → `ARQUIVADO`. Só `PUBLICADO` aparece no mapa. Implemente as transições como **métodos do modelo** que validam o estado atual e levantam `TransicaoInvalida`.
- Alterar endereço/ponto de PG publicado → volta a `PENDENTE` (RN-06).
- Ponto fora de `AreaUrbana` → erro de validação (RN-03). Sem polígono carregado, use o bbox de `settings.BV_BBOX`.
- SRIDs: armazenamento 4326; cálculos métricos 31980.
- Fuso: `TIME_ZONE = "America/Boa_Vista"`; `LANGUAGE_CODE = "pt-br"`.
- Mapa: centro `[2.8235, -60.6758]`, zoom 13, `maxBounds` no bbox com folga; atribuição "© OpenStreetMap contributors"; tiles `https://tile.openstreetmap.org/{z}/{x}/{y}.png`.
- No mapa público, PG = `L.circle(ponto_publico, {radius: 500})`; igreja = marcador.

## 8. Como trabalhar

1. **Planeje antes de codar**: para cada marco, liste os arquivos que vai criar/alterar e os IDs de requisito cobertos. Espere o OK se a mudança for grande ou mexer em segurança/privacidade.
2. **Testes primeiro** para regras de negócio, permissões e privacidade.
3. Commits pequenos, em português, no formato `tipo(escopo): descrição [RF-xx]` (ex.: `feat(grupos): calcula ponto público em grade de 500 m [RN-04, SEC-14]`).
4. Código em inglês ou português? **Português** para nomes de domínio (modelos, campos, views); inglês só para termos técnicos consagrados. Mensagens ao usuário em pt-BR, com acentuação correta.
5. Migrations revisadas a cada mudança de modelo; nunca edite migration já aplicada em produção.
6. Ao terminar: rode `make check`, atualize `docs/DECISOES.md` se tomou alguma decisão, e resuma o que mudou + o que falta.
7. Na dúvida sobre requisito, privacidade ou segurança: **pergunte**. Não "simplifique" uma regra das seções 5 e 6 para fazer algo funcionar.

## 9. Roteiro do MVP (marcos)

Cada marco só termina com `make check` verde.

- **M0 — Fundação**: projeto Django, settings divididos, Docker Compose (web, db, cron, caddy), `.env.example`, Makefile, CI no GitHub Actions (ruff, bandit, pip-audit, pytest), `core` (mixins, mascaramento de PII, campo cifrado), página "Olá" com CSP ativa.
- **M1 — Contas e acesso**: `Usuario` custom com `papel` e `igreja`, `Convite`, ativação, login, recuperação de senha, MFA TOTP obrigatório para admins, axes, auditoria básica, comando `criar_coordenacao`. Testes: sem cadastro público, token de uso único, MFA obrigatório. [RF-20…26, SEC-01…09]
- **M2 — Igrejas e geografia**: `Igreja`, `Bairro`, `AreaUrbana`, comandos `importar_bairros`/`importar_area_urbana` (GeoJSON), `geoprivacidade.py` com testes de propriedade (o ponto público fica a ≤ 354 m do exato e é estável). [RF-50, RF-56, RN-03, RN-04]
- **M3 — PGs e aprovação**: modelo e máquina de estados, CRUD do líder com mapa para posicionar o ponto, fila de aprovação do admin, convites de líder pelo admin, transferência e desativação. Testes de IDOR em todas as views. [RF-30…37, RF-40…42, RN-01…07, RN-11]
- **M4 — Área pública**: mapa + lista + filtros (HTMX), "Perto de mim" no cliente, ficha, `/api/pgs.geojson` com *allowlist* e **teste que procura vazamento** de ponto/endereço em todas as respostas públicas. [RF-01…06, RF-11, SEC-13]
- **M5 — Solicitações e moderação**: "Quero participar" (consentimento, honeypot, rate limit), caixa do líder com botão `wa.me`, e-mail sem PII, link de exclusão; reportes e tratamento. [RF-07…09, RF-34, RF-43, LGPD-02/03/05/12]
- **M6 — LGPD e rotinas**: páginas legais (com versão), Canal do Titular, exportação JSON e exclusão, `tarefas_diarias` (expiração, lembretes, retenção), indicadores agregados. [RF-10, RF-44, RF-53…54, RF-60…65, LGPD-04]
- **M7 — Produção**: `compose.prod.yaml`, Caddy com HSTS, backup `pg_dump` + `age` com script de restauração testado, `docs/INCIDENTES.md`, checklist de implantação, Lighthouse ≥ 90 (acessibilidade e boas práticas). [SEC-20…35, critérios §14]

## 10. Definição de pronto (por tarefa)

- [ ] Requisitos citados cobertos e testados
- [ ] Testes de permissão/IDOR para views novas
- [ ] Nenhum dado privado em resposta pública, log ou e-mail
- [ ] Ações relevantes registradas na auditoria
- [ ] Textos em pt-BR, acessíveis (rótulos, contraste, teclado)
- [ ] `make check` verde
- [ ] Docs atualizados se algo mudou

## 11. Não faça

- Não adicione cadastro aberto, login social, contas de visitante ou recursos sociais.
- Não use Google Maps, Mapbox ou qualquer API paga/proprietária.
- Não carregue JS/CSS/fontes de CDN.
- Não exponha `ponto_exato`/`endereco_exato` "só para depurar".
- Não desative CSRF, CSP, axes ou rate limit para fazer um teste passar.
- Não use dados reais de pessoas em seeds, testes ou exemplos.
- Não faça *commit* de `.env`, chaves, dumps de banco ou arquivos de backup.
