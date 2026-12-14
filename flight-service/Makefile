COMPOSE := docker compose -f deployment/docker/docker-compose.yml
UNITTEST := uv run python -m unittest discover -t .

.DEFAULT_GOAL := help
.PHONY: help install db-up db-down db-logs migrate migration run start test test-unit test-integration up lint lint-fix

help: ## Lista os comandos
	@awk -F':.*## ' '/^[a-z-]+:.*## / {printf "  %-18s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## Instala as dependências
	uv sync

db-up: ## Sobe o Postgres e espera ficar saudável
	$(COMPOSE) up -d --wait postgres

db-down: ## Para os containers (os dados são mantidos)
	$(COMPOSE) down

up: ## Constrói a imagem e sobe a API com o Postgres em containers
	$(COMPOSE) up -d --build

db-logs: ## Acompanha os logs do Postgres
	$(COMPOSE) logs -f postgres

migrate: ## Aplica as migrations
	uv run alembic upgrade head

migration: ## Gera uma migration: make migration m="descrição"
	@test -n "$(m)" || { echo 'uso: make migration m="descrição"'; exit 1; }
	uv run alembic revision --autogenerate -m "$(m)"

run: ## Sobe a API na porta 8000
	uv run python -m app.main

start: db-up migrate run ## Sobe o banco, aplica as migrations e inicia a API

lint: ## Checa o código com o ruff
	uv run ruff check .

lint-fix: ## Corrige o que o ruff consegue corrigir sozinho
	uv run ruff check . --fix

test: db-up ## Roda todos os testes
	$(UNITTEST) -s test

test-unit: ## Roda só os testes unitários
	$(UNITTEST) -s test/unit

test-integration: db-up ## Roda só os testes de integração
	$(UNITTEST) -s test/integration
