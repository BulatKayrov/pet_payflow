.PHONY: env up down build test test-db-up test-db-down

TEST_COMPOSE := docker compose -f docker-compose.test.yaml
export TEST_POSTGRES_PORT ?= 55433

env:
	@if [ -f .env ]; then \
		echo ".env уже существует"; \
	else \
		cp .env.example .env && echo ".env создан из .env.example"; \
	fi

build:
	docker compose build

up:
	docker compose up --build -d

down:
	docker compose down

test: test-db-up
	poetry run pytest -v $(args); status=$$?; \
	$(MAKE) --no-print-directory test-db-down; \
	exit $$status

test-db-up:
	$(TEST_COMPOSE) up -d --wait || ($(TEST_COMPOSE) down -v --remove-orphans; exit 1)

test-db-down:
	$(TEST_COMPOSE) down -v --remove-orphans
