FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /usr/local/bin/uv

COPY pyproject.toml uv.lock ./
COPY apps/api/pyproject.toml apps/api/pyproject.toml
RUN uv sync --frozen --no-dev --package intibak-api --no-install-project

COPY apps/api/intibak_api ./apps/api/intibak_api
COPY apps/api/alembic.ini ./apps/api/alembic.ini
COPY apps/api/alembic ./apps/api/alembic
COPY docs/mevzuat ./docs/mevzuat
COPY docs/urun/multi-agent-sentetik.json ./docs/urun/multi-agent-sentetik.json
RUN uv sync --frozen --no-dev --package intibak-api

RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin apiuser \
    && mkdir -p /app/apps/api/data \
    && chown -R 10001:10001 /app
USER 10001

WORKDIR /app/apps/api
EXPOSE 8000
CMD ["uvicorn", "intibak_api.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-server-header"]
