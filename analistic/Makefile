.PHONY: env up down build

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
