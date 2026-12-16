COMPOSE := docker compose -f docker-compose.yaml

.PHONY: up env down ps logs

up: env
	$(COMPOSE) up --build -d --wait --wait-timeout 180

env:
	$(MAKE) --no-print-directory -C payment env
	$(MAKE) --no-print-directory -C analistic env

down:
	$(COMPOSE) down

ps:
	$(COMPOSE) ps

logs:
	$(COMPOSE) logs -f
