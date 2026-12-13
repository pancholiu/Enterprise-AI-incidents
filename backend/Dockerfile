# syntax=docker/dockerfile:1
# Backend image. Built by compose.yaml; it can also run on its own:
#   docker build -t incidents-backend ./backend
# The default command runs without --reload. Compose overrides it for development.

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Unprivileged runtime user. The source stays owned by root, so the process cannot modify it.
RUN useradd --create-home --uid 10001 app

WORKDIR /app

COPY pyproject.toml README.md alembic.ini ./
COPY alembic ./alembic
COPY app ./app
COPY scripts ./scripts
COPY --chmod=755 docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh

# Editable install: the package metadata (used for the app version) lives in site-packages,
# while imports resolve to /app/app, so a bind mount over it gives hot reload in development.
# The cache mount keeps rebuilds fast without storing the pip cache in the image.
RUN --mount=type=cache,target=/root/.cache/pip pip install -e .

USER app

EXPOSE 8000

ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
