#!/usr/bin/env bash

cd src/
uvicorn mock_provider:app --host 0.0.0.0 --port 9999