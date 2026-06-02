# SME AI Operations Agent — dev commands.
# Python deps live in a single repo-root virtualenv (.venv) shared by the
# schemas package and the API.

VENV := .venv
PY := $(VENV)/bin/python
PIP := $(VENV)/bin/pip

.PHONY: help setup install api web test lint up down fmt clean migrate revision seed

help:
	@echo "make setup    - create venv + install api & schemas (editable)"
	@echo "make up        - start Postgres + Redis (docker compose)"
	@echo "make down      - stop datastores"
	@echo "make api       - run FastAPI dev server on :8000"
	@echo "make web       - run Next.js dev server on :3000"
	@echo "make migrate   - apply DB migrations (alembic upgrade head)"
	@echo "make revision  - autogenerate a migration (M=\"message\")"
	@echo "make seed      - load demo data into the CRM"
	@echo "make test      - run pytest"
	@echo "make lint      - ruff check"
	@echo "make fmt       - ruff format"

$(VENV):
	python3 -m venv $(VENV)
	$(PIP) install -U pip

setup: install
install: $(VENV)
	$(PIP) install -e ./packages/schemas -e "./apps/api[dev]"

up:
	docker compose up -d

down:
	docker compose down

api:
	$(VENV)/bin/uvicorn sme_api.main:app --reload --port 8000 --app-dir apps/api/src

web:
	cd apps/web && npm install && npm run dev

migrate:
	$(VENV)/bin/alembic -c apps/api/alembic.ini upgrade head

revision:
	$(VENV)/bin/alembic -c apps/api/alembic.ini revision --autogenerate -m "$(M)"

seed:
	PYTHONPATH=apps/api/src $(VENV)/bin/python apps/api/scripts/seed.py

seed-kb:
	PYTHONPATH=apps/api/src $(VENV)/bin/python apps/api/scripts/seed_kb.py

eval:
	PYTHONPATH=apps/api/src $(VENV)/bin/python apps/api/scripts/run_eval.py

test:
	$(VENV)/bin/pytest apps/api -q

lint:
	$(VENV)/bin/ruff check apps/api packages/schemas

fmt:
	$(VENV)/bin/ruff format apps/api packages/schemas

clean:
	rm -rf $(VENV) apps/web/node_modules apps/web/.next
