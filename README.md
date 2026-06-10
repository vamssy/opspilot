# OpsPilot

**OpsPilot** is an AI customer operations agent for SMEs (real-estate brokerages,
clinics, tour operators) backed by a lightweight CRM. Over a messaging channel it
qualifies inbound leads, persists structured records, retrieves answers from a
policy/pricing knowledge base, drafts quotations, schedules follow-ups, and routes
high-stakes actions (large discounts, refunds, contract sends) through a
**human-in-the-loop approval queue**.

This repository is a portfolio implementation built from
[`sme-ai-ops-agent-prd.md`](./sme-ai-ops-agent-prd.md), scoped to the
high-signal core: a **LangGraph agent loop**, **typed (Pydantic) tool-calling**,
**human-in-the-loop**, **structured outputs**, an **evaluation framework**, and
**replayable traces** — on lean local infra.

## What makes this more than a chatbot

- **Typed tool-calling.** Every side effect is a Pydantic-validated function call
  ([`packages/schemas`](./packages/schemas)), not free-form text. Malformed calls
  are rejected at the schema layer and fed back to the model.
- **Human-in-the-loop by design.** Escalation is a deterministic guard, not a
  prompt instruction — the LLM cannot override it.
- **Structured outputs.** Each agent turn is a validated `AgentTurn` object.
- **Provider-agnostic.** Runs on a **mock LLM with no API key** by default;
  switch to Anthropic Claude via one env var.
- **Observable & evaluable.** Every turn carries a trace id; tool calls are logged
  for replay.

## Architecture

```
apps/
  api/        FastAPI backend: agent orchestrator + dashboard API (Python)
  web/        Next.js + Tailwind: messaging-style customer chat + operator console
packages/
  schemas/    Shared Pydantic schemas — single source of truth for tool I/O
```

## Tech stack (portfolio-optimized)

| Layer            | Choice                                             |
| ---------------- | -------------------------------------------------- |
| LLM              | Mock (default) / Anthropic Claude Sonnet (adapter) |
| Orchestration    | LangGraph (Sprint 3)                               |
| Backend          | FastAPI + Pydantic v2 + SQLAlchemy async           |
| Database         | Postgres 16 + pgvector                             |
| Cache / broker   | Redis 7                                            |
| Frontend         | Next.js 14 + Tailwind                              |
| Observability    | Langfuse-ready tracing abstraction (no-op default) |

## Quickstart

Prereqs: Python 3.11+, Node 18+, Docker.

```bash
cp .env.example .env        # defaults work out of the box (LLM_PROVIDER=mock)
make setup                  # create .venv, install schemas + api (editable)
make up                     # start Postgres + Redis
make migrate                # apply DB migrations (CRM tables + pgvector KB)
make seed                   # load demo data (10 customers, 20 conversations, leads…)
make seed-kb                # ingest the policy/pricing knowledge base (RAG)
make api                    # FastAPI on http://localhost:8000
make web                    # Next.js on http://localhost:3000  (separate terminal)
```

Verify:

```bash
curl localhost:8000/health
curl localhost:8000/api/v1/llm/ping     # hello-world LLM call via the mock provider
make test                                # pytest (40 tests)
make eval                                # run the evaluation set + metrics gate
```

Open <http://localhost:3000> for the landing page and `/chat` for the
messaging-style customer chat (wired live to the agent over WebSocket).

### Using a real model

The agent is provider-agnostic. Switch from the mock to a real model with one
env change — no code changes.

**Groq (free, recommended).** Get a key at <https://console.groq.com> (no card):

```
LLM_PROVIDER=groq
LLM_API_KEY=gsk_...
# LLM_MODEL defaults to llama-3.3-70b-versatile
```

**Other providers** use the same OpenAI-compatible adapter:

```
LLM_PROVIDER=gemini   LLM_API_KEY=...   # gemini-2.0-flash  (aistudio.google.com)
LLM_PROVIDER=openai   LLM_API_KEY=...   # gpt-4o-mini
LLM_PROVIDER=anthropic ANTHROPIC_API_KEY=sk-ant-...  # claude-sonnet-4-6
```

Restart the API after changing `.env`. `.env` is gitignored — keys never reach the repo.

## Deployment

Live demo stack: **Neon** (Postgres+pgvector) · **Railway** (backend) · **Vercel**
(frontend), running on the mock LLM. Step-by-step guide: [`DEPLOY.md`](./DEPLOY.md).

## Roadmap

Built sprint-by-sprint (see PRD §12):

1. **Foundations** — monorepo, docker datastores, FastAPI + schemas + LLM adapter ✅
2. **Data model & CRM** — 10 tables + Alembic, async repository layer, CRUD endpoints,
   audit log + soft delete + idempotent upsert, seed script, operator dashboard ✅
3. **Agent loop & tool-calling** — LangGraph state machine, decorator tool registry,
   all 6 tools wired to the CRM, structured-output validation + guard layer (escalation
   as code), WebSocket chat, every tool call logged for replay ✅
4. **Quotes, follow-ups, escalation** — quote approve→send→delivered-card flow with
   PDF (VAT) rendering, in-process follow-up scheduler (DND + supersede-on-reply),
   escalation acknowledge/resolve→return-to-agent, dashboard approval UI ✅
5. **Knowledge base & policy lookup** — pgvector RAG, swappable embeddings (zero-dep
   hashing default / fastembed), seeded policy+pricing KB, grounding node so answers
   cite the KB and never invent prices ✅
6. **Evaluation & hardening** — checked-in eval set with ground-truth labels; eval
   runner scoring tool-call success, escalation precision/recall, intent &
   qualification accuracy, grounding, CSAT proxy; results stored + charted on the
   dashboard; PII masking in logs; GitHub Actions CI gate (`make eval`) ✅
7. Polish, demo, deploy (Railway + Vercel + Neon)
