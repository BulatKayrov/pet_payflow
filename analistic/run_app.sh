#!/usr/bin/env bash
set -e

cd src/
#alembic upgrade head
#exec uvicorn main:app --host 0.0.0.0 --port 8000 --reload
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
