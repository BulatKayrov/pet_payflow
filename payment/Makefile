.PHONY: env run alembic downgrade test test-db-up test-db-down

run:
	cd src && poetry run uvicorn main:main_app --reload

#--log-config ./fastapi_log_config.yaml

alembic:
	@test -n "$(msg)" || (echo "MESSAGE не указан, пример: make alembic msg=\"init\"" && exit 1)
	cd src && poetry run alembic revision --autogenerate -m "$(msg)" && alembic upgrade head && cd ..

downgrade:
	cd src && alembic downgrade -1

TEST_COMPOSE := docker compose -f docker-compose.test.yaml
export TEST_POSTGRES_PORT ?= 55432

test: test-db-up
	poetry run pytest -v $(args); status=$$?; \
	$(MAKE) --no-print-directory test-db-down; \
	exit $$status

test-db-up:
	$(TEST_COMPOSE) up -d --wait || ($(TEST_COMPOSE) down -v --remove-orphans; exit 1)

test-db-down:
	$(TEST_COMPOSE) down -v --remove-orphans


env:
	@if [ -f .env ]; then \
		echo ".env уже существует"; \
	else \
		cp .env.example .env && echo ".env создан из .env.example"; \
	fi
