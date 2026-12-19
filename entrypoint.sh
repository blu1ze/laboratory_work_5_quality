#!/bin/sh
# Stop the container with an error if migrations fail.
set -e

# "python -m" puts the working directory on sys.path, so alembic can import the app package.
python -m alembic upgrade head

# exec makes uvicorn PID 1, so it receives SIGTERM from "docker compose down".
exec uvicorn app.api:app --host 0.0.0.0 --port 8000
