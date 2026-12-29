-include .env
export

GOOSE_VERSION := v3.30.2
GOOSE         := go run github.com/pressly/goose/v3/cmd/goose@$(GOOSE_VERSION)
MIGRATIONS    := internal/platform/database/postgres/migrations
POSTGRES_USER     ?= boolking-user
POSTGRES_PASSWORD ?= boolking-password
POSTGRES_DB       ?= boolking-db
POSTGRES_PORT     ?= 5432
POSTGRES_DSN      ?= postgres://$(POSTGRES_USER):$(POSTGRES_PASSWORD)@localhost:$(POSTGRES_PORT)/$(POSTGRES_DB)?sslmode=disable

.PHONY: up up-api down logs fmt vet test lint check migrate-up migrate-down migrate-status migrate-create swagger test-integration


migrate-up:
	$(GOOSE) -dir $(MIGRATIONS) postgres "$(POSTGRES_DSN)" up

migrate-down:
	$(GOOSE) -dir $(MIGRATIONS) postgres "$(POSTGRES_DSN)" down

migrate-status:
	$(GOOSE) -dir $(MIGRATIONS) postgres "$(POSTGRES_DSN)" status

migrate-create:
	@test -n "$(name)" || (echo "usage: make migrate-create name=create_users" && exit 1)
	$(GOOSE) -dir $(MIGRATIONS) create $(name) sql
