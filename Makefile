# Atalhos do projeto. Tudo roda no contêiner (Python 3.12), nunca no Python local.
DC ?= docker compose
RUN = $(DC) run --rm web
RUN_TEST = $(DC) run --rm -e DJANGO_SETTINGS_MODULE=config.settings.test web
RUN_PROD = $(DC) run --rm --no-deps -e DJANGO_SETTINGS_MODULE=config.settings.prod web

.PHONY: env up down build migrate superuser seed test lint format security deploy-check check tarefas shell logs requirements

env: ## cria .env com segredos aleatórios (não sobrescreve)
	$(DC) run --rm --no-deps web python scripts/gerar_env.py

up:
	$(DC) up -d --build

down:
	$(DC) down

build:
	$(DC) build

migrate:
	$(RUN) python manage.py migrate

superuser: ## convite de Coordenação: make superuser EMAIL=pessoa@exemplo.org [CONFIRMAR=1]
	@test -n "$(EMAIL)" || (echo "Use: make superuser EMAIL=pessoa@exemplo.org" && exit 1)
	$(RUN) python manage.py criar_coordenacao "$(EMAIL)" $(if $(CONFIRMAR),--confirmar,)

seed: ## dados fictícios (comando chega com os PGs, M3)
	$(RUN) python manage.py seed

test:
	$(RUN_TEST) sh -c "coverage run -m pytest && coverage report"

lint:
	$(DC) run --rm --no-deps web sh -c "ruff check . && ruff format --check ."

format:
	$(DC) run --rm --no-deps web sh -c "ruff check --fix . && ruff format ."

security:
	$(DC) run --rm --no-deps web sh -c "bandit -q -c pyproject.toml -r apps config && pip-audit --strict --require-hashes --disable-pip -r requirements/dev.txt"

deploy-check:
	$(RUN_PROD) python manage.py check --deploy --fail-level WARNING

check: lint security test deploy-check

tarefas:
	$(RUN) python manage.py tarefas_diarias

shell:
	$(RUN) python manage.py shell

logs:
	$(DC) logs -f

requirements: ## regenera requirements/*.txt com pip-tools
	$(DC) run --rm --no-deps web sh -c "cd requirements && pip-compile -q --generate-hashes --strip-extras --allow-unsafe -o base.txt base.in && pip-compile -q --generate-hashes --strip-extras --allow-unsafe -o prod.txt prod.in && pip-compile -q --generate-hashes --strip-extras --allow-unsafe -o dev.txt dev.in"
