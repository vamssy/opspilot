# Backend image for Railway. Build context = repo root (so we can copy the
# shared schemas package alongside the API).
#   docker build -f apps/api/Dockerfile -t sme-api .
FROM python:3.11-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install the shared schemas package and the API (editable so sme_api is importable
# and the alembic prepend_sys_path resolves).
COPY packages/schemas ./packages/schemas
COPY apps/api ./apps/api
RUN pip install -U pip && pip install -e ./packages/schemas -e ./apps/api

# Sensible defaults for a hosted demo; override DATABASE_URL / CORS_ORIGINS on the host.
ENV LLM_PROVIDER=mock \
    SEED_ON_START=true \
    APP_ENV=prod

EXPOSE 8000

# Run migrations, then start the API. SEED_ON_START seeds KB + demo data if empty.
CMD ["sh", "-c", "alembic -c apps/api/alembic.ini upgrade head && uvicorn sme_api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
