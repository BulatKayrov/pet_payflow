.PHONY: run alembic downgrade

run:
	cd src && poetry run uvicorn main:main_app --reload

#--log-config ./fastapi_log_config.yaml

alembic:
	@test -n "$(msg)" || (echo "MESSAGE не указан, пример: make alembic msg=\"init\"" && exit 1)
	cd src && poetry run alembic revision --autogenerate -m "$(msg)" && alembic upgrade head && cd ..

downgrade:
	cd src && alembic downgrade -1