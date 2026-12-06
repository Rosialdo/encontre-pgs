# encontre-pgs — Mapa de PGs BV

Localizador público de Pequenos Grupos (PGs) da área urbana de Boa Vista/RR,
com cadastro restrito por convite e privacidade do endereço residencial.

- Requisitos: [`docs/REQUISITOS.md`](docs/REQUISITOS.md)
- Modelagem UML: [`docs/UML.md`](docs/UML.md)
- Decisões técnicas: [`docs/DECISOES.md`](docs/DECISOES.md)
- Instruções para o agente: [`CLAUDE.md`](CLAUDE.md)

## Rodando localmente

Requisitos: Docker (com Compose) e `make`. Tudo roda em contêiner com Python 3.12;
o Python da máquina não é usado.

```bash
make env        # gera .env com segredos aleatórios (antes do primeiro up!)
make up         # sobe db, memcached, web, cron e caddy
make migrate
make superuser EMAIL=voce@exemplo.org   # mostra o link de ativação da Coordenação
# http://localhost:8080 (abra o link, crie a senha e ative a verificação em duas etapas)
make check      # lint + segurança + testes + check --deploy
```
