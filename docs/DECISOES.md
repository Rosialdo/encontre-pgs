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

### D-M0-03 · Igreja obrigatória para Líder e Admin — *aprovada pelo autor*
- **Contexto:** o UML marca `igreja «null p/ Coordenação»`.
- **Decisão:** `CheckConstraint` no banco: `papel = COORDENACAO OR igreja IS NOT NULL`.

### D-M0-04 · Imagem base Debian 13 (trixie) e CI dentro do Docker — *aprovada pelo autor*
- **Contexto:** o Django 5.2 emite `gis.W001` com GDAL < 3.9 (sem bloqueio de acesso a arquivo/rede em referências espaciais maliciosas). O bookworm traz GDAL 3.6; o runner Ubuntu 24.04 traz 3.8. Isso quebraria `check --deploy` sem avisos.
- **Decisão:** `python:3.12-slim-trixie` (GDAL 3.10). O CI roda `make check` dentro da mesma imagem, em vez de instalar GDAL no runner.

### D-M0-05 · HSTS sem *preload* (`security.W021` silenciado) — *aprovada pelo autor*
- **Contexto:** SEC-20 pede HSTS de 1 ano com `includeSubDomains`; não pede *preload*. Entrar na lista de *preload* é difícil de desfazer e afeta o domínio inteiro, que ainda não foi definido (REQUISITOS §15).
- **Decisão:** `SECURE_HSTS_PRELOAD = False` e somente o aviso `security.W021` silenciado em `settings/prod.py`.
- **Revisar** quando o domínio for definido (M7).

### D-M0-06 · Backend do rate limit — *resolvida em D-M1-01 (opção a)*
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

## M1 — Contas e acesso

### D-M1-01 · Memcached para cache e rate limit — *aprovada pelo autor (opção a de D-M0-06)*
- **Contexto:** a `django-ratelimit` precisa de cache compartilhado com incremento atômico; Redis é proibido e `DatabaseCache` é recusado (D-M0-06).
- **Decisão:** serviço `memcached` com imagem oficial fixada (`memcached:1.6.46-alpine3.25`), 64 MB, UDP desligado, sistema de arquivos somente leitura, **sem volume, sem porta publicada, só na rede `interna`**. O cache padrão do Django passa a ser `PyMemcacheCache` (cliente `pymemcache`, Apache-2.0), endereço em `MEMCACHED_LOCATION`, timeouts de 1 s. O CLAUDE.md §2 permite memcached **apenas** para cache e rate limit.
- **Testes:** `settings.test` usa `LocMemCache` (processo único, atômico ali) e silencia `django_ratelimit.E003`/`W001` **só nas settings de teste**. `tests/test_cache.py` garante que os `CACHES` de produção passam nos checks da `django-ratelimit` sem erro nem aviso e que `prod.py` não silencia nenhum deles.
- **Ainda não usado:** `django_ratelimit` continua fixada e entra no `INSTALLED_APPS` só no M5.
- **Consequências:** sem persistência, os contadores zeram se o contêiner reiniciar (aceitável para limites de 1 h/24 h). A tabela `cache_django` deixou de ser usada e o `make migrate` não roda mais `createcachetable`; em bancos de dev antigos ela fica órfã e pode ser apagada. Quem já tem `.env` precisa acrescentar `MEMCACHED_LOCATION=memcached:11211` (o `compose.yaml` já usa esse padrão).
- **Pendente para o M7:** o `compose.prod.yaml` ainda não existe; ele deve nascer com este mesmo serviço `memcached` (mesma imagem e restrições).

### D-M1-02 · MFA com dispositivos próprios sobre o django-otp — *aprovada pelo autor*
- **Contexto:** o `TOTPDevice` do django-otp guarda o segredo em claro e o `StaticDevice` guarda os códigos em claro, o que viola o inventário §7.3 e a SEC-05.
- **Decisão:** `DispositivoTOTP` (segredo de 160 bits no `CampoTextoCifrado`; ±1 intervalo de 30 s; `last_t` recusa qualquer código de um intervalo já aceito; comparação com `hmac.compare_digest`; verificação em transação com `select_for_update`) e `DispositivoRecuperacao` + `CodigoRecuperacao` (10 códigos de 12 caracteres, cerca de 60 bits, gerados com `secrets`, guardados como sha256, uso único, comparação em tempo constante). Os dois usam o `ThrottlingMixin` (espera exponencial depois de cada erro). Gerar novos códigos invalida os anteriores.
- O `is_verified()` e o `OTPMiddleware` do django-otp continuam funcionando. A chave de sessão é trocada depois do segundo fator.
- `mfa_ativo` é uma propriedade (há `DispositivoTOTP` confirmado), não uma coluna.

### D-M1-03 · Recuperação de senha com token próprio — *aprovada pelo autor*
- `TokenRecuperacaoSenha` (sha256, 1 h, uso único). Pedir um novo token apaga os anteriores ainda não usados. A resposta é sempre a mesma, exista ou não a conta; conta inativa não recebe e-mail.
- Redefinir a senha incrementa `versao_sessao`: todas as sessões caem.
- Links com token (convite e senha) seguem o padrão do Django: o GET guarda o id na sessão e redireciona para uma URL sem token. As páginas com token, segredo TOTP ou códigos enviam `Referrer-Policy: same-origin` e `Cache-Control: no-store`. **Não** usar `no-referrer`: com ele o navegador manda `Origin: null` no POST e o CSRF do Django recusa o formulário (bug achado na gravação do tutorial; coberto por `tests/test_csrf_navegador.py`).
- Os e-mails são enviados **depois** do bloco atômico que grava o token, nunca dentro dele.

### D-M1-04 · Campos novos de `Usuario` e `Convite` — *aprovada pelo autor*
- `Usuario`: `termos_versao`, `termos_aceitos_em`, `consentimento_versao`, `consentimento_em`, `desativado_em`, `versao_sessao`. A `versao_sessao` entra no hash de sessão (`_get_session_auth_hash`): incrementá-la encerra todas as sessões (RF-24, desativação, redefinição de senha).
- `Convite`: `criado_em`, `revogado_em`; `criado_por` fica nulo quando o convite vem do comando. Restrição única parcial: um único convite **aberto** (não usado e não revogado) por e-mail (RN-12). Ao convidar de novo um e-mail cujo convite aberto já expirou, o antigo é marcado como revogado.
- `docs/UML.md` (classes, ER e rotas) foi atualizado.

### D-M1-05 · Consentimento para todos os papéis e textos legais versionados — *aprovada pelo autor*
- Ao ativar a conta, **todos** os papéis marcam duas caixas separadas e não pré-marcadas: Termos e consentimento (art. 11, I). Revogar o consentimento = desativar a conta.
- Os textos ficam em `apps/privacidade/textos/<tipo>/<versao>.txt` e **não são editados depois de publicados**: mudar o texto = arquivo novo + versão nova em `TERMOS_VERSAO`/`CONSENTIMENTO_VERSAO` (hoje `0.1-provisorio`). O formulário e as páginas `/termos/` e `/consentimento/` leem o arquivo da versão vigente. O M6 publica as versões definitivas.

### D-M1-06 · Regras de senha — *aprovada pelo autor*
- Mínimo de 15 caracteres quando a senha é o único fator; 8 quando há MFA **ou** quando o papel exige MFA (Admin de Igreja e Coordenação, já no aceite do convite: o painel fica bloqueado até ativar). Máximo de 128 (NIST pede aceitar ≥ 64; o teto limita o custo do Argon2). Espaços e Unicode são aceitos; não há regras de composição nem expiração.
- Para desativar o MFA (só o Líder pode), o formulário pede a senha atual e o código TOTP. Se a senha atual tiver menos de 15 caracteres (o tamanho vem da senha digitada, não do hash), é obrigatório definir uma nova com 15 ou mais no mesmo envio. O código só é verificado, e consumido, quando o resto do formulário está correto.
- Lista ampliada de senhas vazadas: NCSC 100 mil (SecLists, MIT), em minúsculas e gzip reprodutível, com origem e SHA-256 em `data/VERSOES.md`. Continuam ativos o `UserAttributeSimilarityValidator` (nome e e-mail) e o validador de tamanho.
- **Não feito:** normalização Unicode (NFKC) da senha, que o NIST recomenda. Exigiria normalizar no login e no cadastro ao mesmo tempo; fica como melhoria.

### D-M1-07 · Bloqueio progressivo no django-axes — *aprovada pelo autor*
- **Contexto:** o axes 9.1 tem `AXES_LOCKOUT_TIERS`, mas ele usa o próprio tempo de bloqueio como janela de contagem e limpa as tentativas com base nela. O resultado não dá "15 min que dobra a cada novo bloqueio" de forma previsível.
- **Decisão:** `AXES_COOLOFF_TIME` aponta para `apps.contas.axes.tempo_de_bloqueio`, que lê um `HistoricoBloqueio` por chave `sha256(e-mail|ip)` (sem e-mail ou IP em claro). O primeiro bloqueio dura 15 min; cada novo bloqueio da mesma combinação dobra o tempo (30 min, 1 h, … até 24 h). O histórico zera 24 h depois do fim do último bloqueio. Falhas durante um bloqueio não contam como novo bloqueio nem estendem o atual (`AXES_RESET_COOL_OFF_ON_FAILURE_DURING_LOCKOUT=False`).
- **Efeito colateral aceito:** enquanto o histórico estiver vivo, a janela de contagem acompanha a duração do bloqueio (ex.: depois do 1º bloqueio, 5 falhas em 30 min disparam o 2º). Isso só é mais rígido que "5 em 15 min".
- Outras configurações: parâmetros conta + IP; e-mail normalizado em minúsculas; `AXES_DISABLE_ACCESS_LOG=True`; o texto de log do axes mascara o e-mail e trunca o IP (`AXES_CLIENT_STR_CALLABLE`); e-mail, senha e código são mascarados no `post_data`. Resposta 429 com mensagem genérica, igual para e-mail existente ou não.
- O IP vem de `core.rede.ip_do_cliente`, que confia em `NUM_PROXIES` proxies (`X-Forwarded-For` lido da direita). O `.env.example` usa `NUM_PROXIES=1` (Caddy).
- Retenção: a rotina diária apaga as tentativas e os históricos com mais de 30 dias (REQUISITOS §7.3 atualizado).

### D-M1-08 · Convites e desativação no M1; `criar_coordenacao` — *aprovada pelo autor*
- **Quem convida quem:** a Coordenação convida Admin de Igreja e Líder de qualquer igreja ativa; o Admin de Igreja convida só Líder da própria igreja (o campo igreja nem aparece para ele). Coordenação **não** é convidada pelo painel.
- **Quem desativa quem:** a Coordenação desativa qualquer pessoa, exceto a si mesma; o Admin de Igreja desativa só líderes da própria igreja. Fora do escopo dá 404.
- **Reenviar convite:** gera um token novo (o antigo deixa de valer) e renova as 72 h.
- **RF-26 parcial:** a desativação envia o sinal `contas.sinais.usuario_desativado`. O M3 vai ouvi-lo para pausar os PGs (RN-07).
- **`criar_coordenacao EMAIL [--confirmar]`:** cria um convite COORDENACAO e mostra o link só no terminal (nada de e-mail, log ou auditoria com o link). Se já houver uma Coordenação ativa, exige `--confirmar`. A auditoria registra `convite_criado` com `origem=comando`. Uso: `make superuser EMAIL=... [CONFIRMAR=1]`.

### D-M1-09 · Auditoria somente inserção
- **Três camadas:** o modelo recusa `save()` de registro existente e `delete()`; o queryset recusa `update()` e `delete()`; um trigger PostgreSQL recusa `UPDATE`. O `DELETE` só acontece pela retenção (`apagar_anteriores_a`, 6 meses).
- `ator` usa `PROTECT`, porque o `SET_NULL` seria um `UPDATE`. Usuários não são apagados, e sim anonimizados (M6).
- **Barreira de PII em `registrar()`:** detalhes com chaves pessoais (`email`, `nome`, `telefone`, `token`…) ou com algum e-mail no valor levantam `DetalhesComPII`. Falhas de login e bloqueios entram sem ator e sem o e-mail digitado.

### D-M1-10 · Django Admin com MFA
- O `AdminSite` próprio (`config/admin.py`) exige `is_verified()`. O login do admin redireciona para `/entrar/` (um único fluxo, com axes e MFA). Quem está logado sem permissão recebe 404.
- `Usuario`, `Convite` e auditoria ficam somente leitura no admin: as mudanças passam pelo painel, que audita.

### D-M1-11 · `SITE_URL` nos e-mails
- Os links de convite e de senha usam `SITE_URL` (variável de ambiente), e não o cabeçalho `Host`, para evitar links forjados.

### Pendências observadas no M1
- **Rate limit na recuperação de senha** (envio de e-mails em massa para uma conta): entra no M5, junto com a `django-ratelimit`.
- O `FiltroPII` do M0 mascara como "telefone" trechos de data/hora nos logs (ex.: `2026-12-06 20:39:12` vira `********20:39:12`). Não vaza dado, mas atrapalha a leitura dos logs; corrigir o padrão de telefone.
