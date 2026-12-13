#!/bin/sh
# Apply pending migrations, then hand PID 1 over to the container command (uvicorn by default).
# Compose starts this container only after PostgreSQL is healthy, so no wait loop is needed.
set -eu

alembic upgrade head

exec "$@"
