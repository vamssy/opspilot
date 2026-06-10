# OpsPilot — Project Handoff / Context

> **Purpose of this file:** paste it into a fresh chat to fully restore context.
> It captures what the project is, the decisions made, the architecture, current
> state, how to run it, known gotchas, and what's left. Read it top-to-bottom.

---

## 0. TL;DR

**OpsPilot** — an **AI customer operations agent + lightweight CRM for SMEs** (reference
vertical: a Dubai real-estate brokerage, "JLT Brokerage"). A customer messages over a
messaging channel; the agent qualifies the lead, answers from a grounded knowledge base,
drafts quotes, schedules follow-ups, and **routes high-stakes actions (big
discounts, refunds, contract sends) to a human approval queue**. Every action is a
typed tool call, logged and replayable.

- **It's a portfolio project** to land an **AI Engineer** role. Built from a PRD
  (`sme-ai-ops-agent-prd.md` in the repo root).
- **Repo:** https://github.com/vamssy/opspilot (branch `main`, auto-deployable).
- **Owner:** Vamshi (vamshidharraparthi@gmail.com).
- **Status:** Sprints 1–6 of 7 done + full UI redesign. Remaining: **deploy** (Sprint 7).

---

## 1. Build philosophy & key decisions (don't relitigate these)

- **Portfolio-optimized scope**, NOT faithful-to-PRD enterprise infra. Build the
  high-signal core at production quality (LangGraph agent, typed tool-calling,
  HITL, structured outputs, RAG, eval framework, observability) on **lean infra**
  (local Docker Postgres+Redis, in-process scheduling instead of Celery, no
  Grafana/Supabase-Auth/hot-standby).
- **LLM is provider-agnostic** via an adapter. Default **mock** (no key, deterministic,
  runs everything). Real options: **Groq** (free), Gemini, OpenAI, Anthropic.
- **Work style:** sprint-by-sprint, explain decisions, check in before advancing.
- **Honesty matters:** the data is realistic **synthetic** data, not a real
  brokerage's; the console reasoning timeline is partly **reconstructed** (see §7).

---

## 2. Monorepo layout

```
SME_agent/
├── apps/
│   ├── api/                      # FastAPI backend (Python 3.11)
│   │   ├── src/sme_api/
│   │   │   ├── main.py           # app factory + lifespan (scheduler, seed-on-start)
│   │   │   ├── config.py         # pydantic-settings (env)
│   │   │   ├── logging.py        # structlog JSON + PII masking processor
│   │   │   ├── util.py           # normalize_phone, mask_pii
│   │   │   ├── realtime.py       # in-process WebSocket ConnectionManager
│   │   │   ├── db/               # base.py (async engine, prepare_async_dsn), models.py
│   │   │   ├── llm/              # base.py, mock.py, anthropic_client.py, openai_compatible.py, __init__ (factory)
│   │   │   ├── embeddings/       # base.py, hashing.py (default), fastembed_client.py, __init__ (factory)
│   │   │   ├── tools/            # registry.py, impls.py (6 tools), dispatch.py
│   │   │   ├── agent/            # graph.py (LangGraph), guards.py, prompts.py, runner.py, state.py
│   │   │   ├── services/         # kb_ingest.py, scheduler.py, quote_render.py (PDF), seeding.py
│   │   │   ├── eval/             # runner.py (metrics + thresholds)
│   │   │   └── api/              # health, conversations, customers, leads, quotes, followups,
│   │   │                        #   escalations, metrics, console, ws  (routers)
│   │   ├── migrations/           # Alembic (env.py async; versions/)
│   │   ├── scripts/              # seed.py, seed_kb.py, run_eval.py
│   │   ├── tests/                # pytest (40 tests; conftest spins an isolated sme_test DB)
│   │   ├── eval/dataset.json     # 16 labelled eval cases
│   │   ├── Dockerfile            # backend image for Railway
│   │   └── pyproject.toml
│   └── web/                      # Next.js 14 (App Router) + Tailwind + lucide-react
│       ├── app/
│       │   ├── page.tsx          # Landing (uses landing.css, scoped .lp)
│       │   ├── chat/page.tsx     # Customer chat (iOS frame, real WebSocket; chat.css scoped .cp)
│       │   ├── dashboard/page.tsx# Operator Console (the main app; console.css/.app)
│       │   ├── dashboard/conversations/[id]/page.tsx  # legacy detail page (still works, unlinked)
│       │   ├── console.css, console-components.css    # ported design tokens + components (.app)
│       │   ├── landing.css (.lp), chat.css (.cp)      # scoped to avoid .btn/.msg clashes
│       │   └── globals.css, layout.tsx (Inter + console fonts via @import)
│       ├── components/
│       │   ├── console/icons.tsx, IOSDevice.tsx       # console primitives
│       │   ├── ui.tsx, AppShell.tsx                   # legacy (used only by [id] page)
│       │   └── lib/api.ts (typed API client), lib/cn.ts
├── packages/schemas/             # shared Pydantic schemas (single source of truth)
│   └── src/sme_schemas/          # agent.py (AgentTurn, ProposedTurn, ToolInvocation),
│                                 #   tools.py (6 tool I/O schemas), enums.py
├── docker-compose.yml            # Postgres 16 (pgvector) + Redis 7
├── Makefile                      # setup/up/migrate/seed/seed-kb/api/web/test/lint/eval
├── railway.json, .dockerignore   # deploy
├── DEPLOY.md                     # step-by-step deploy guide (Neon + Railway + Vercel)
├── .env.example / .env           # .env is gitignored (holds the Groq key)
├── .github/workflows/ci.yml      # CI: ruff → migrate → seed-kb → pytest → eval gate + web build
└── sme-ai-ops-agent-prd.md       # the original PRD
```

---

## 3. How to run locally (exact commands)

Prereqs: Docker, Python 3.11, Node 18+. From repo root:

```bash
cp .env.example .env          # then set LLM_PROVIDER + key (see §6)
make setup                    # python venv (.venv) + editable installs (schemas + api)
make up                       # docker: Postgres(pgvector) + Redis
make migrate                  # alembic upgrade head (10 tables)
make seed                     # demo CRM data (customers/leads/quotes/escalations)
make seed-kb                  # ingest the knowledge base (RAG)
make api                      # FastAPI on :8000  (uvicorn)
make web                      # Next.js on :3000  (separate terminal)
make test                     # 40 pytest tests
make eval                     # run the eval set + metrics gate
```

URLs: landing http://localhost:3000 · chat `/chat` · console `/dashboard` ·
API docs http://localhost:8000/docs

**Important env note:** Python deps live in a single repo-root `.venv`. Run python
tools as `.venv/bin/python` / `.venv/bin/pytest` etc. The agent runner reads the
LLM provider from `.env`.

---

## 4. The agent (the core AI-engineering)

**LangGraph state machine** (`apps/api/src/sme_api/agent/graph.py`):
`classify → retrieve → plan → guard → (escalate | tool_dispatch) → finalize`,
with a replan retry edge on schema errors and a recursion-limit backstop.

- **classify**: early-exit on opt-out / spam.
- **retrieve**: embeds the inbound message, pulls top-K KB chunks (pgvector) into the
  plan context (grounding).
- **plan**: LLM emits a **`ProposedTurn`** (intent, confidence, tool_calls, reply) —
  validated by Pydantic. (We split `ProposedTurn` from `AgentTurn` so the model never
  fabricates `conversation_id`/`generated_at`; Groq server-validates the tool schema
  and 400s on a bad uuid otherwise.)
- **guard** (`guards.py`): **escalation as deterministic code** — opt-out, spam,
  explicit-human, refund/legal/medical lexicon, complaint, low-confidence (<0.6). The
  LLM cannot override it.
- **tool_dispatch**: runs tools via the registry; **ambient fields** (ids, phone) are
  injected server-side so the model never has to produce them (reliability + security).
  A `draft_quote` that comes back `pending_approval` also raises an approval handoff —
  but does NOT pause the conversation.
- **escalate**: calls `handoff_to_human`, pauses the conversation, sends a notice.
- **finalize**: persists the outbound message.

**6 typed tools** (`tools/impls.py`, schemas in `packages/schemas`): `create_lead`,
`update_customer`, `draft_quote`, `schedule_followup`, `search_policy`,
`handoff_to_human`. Registered via a decorator registry with per-tool metadata
(schema, approval rule, rate limit). The **dispatcher** (`tools/dispatch.py`) is the
single chokepoint: schema-validate → approval-gate → 8s timeout → one `ToolCallLog`
row per call (replayable). Malformed args are caught at the schema layer and retried.

**Provider adapter** (`llm/`): `get_llm_client()` resolves `mock` | `anthropic` |
`groq`/`gemini`/`openai` (the last three share one OpenAI-compatible adapter that
strips unsupported enum/format from the schema so strict providers don't 400).

---

## 5. Data model & platform

- **10 tables** (`db/models.py`): customers, conversations, messages, leads, quotes,
  followups, escalation_events, tool_call_logs, audit_logs, users, kb_chunks (pgvector
  `vector(384)` + HNSW cosine index), eval_runs.
- **Repository layer** (`repositories/`): idempotent upsert-by-phone (ON CONFLICT),
  soft-delete with read filtering, same-transaction audit log with before/after diff.
- **Quote lifecycle**: draft → pending_approval → approved → sent; PDF rendering with
  **5% UAE VAT** (`services/quote_render.py`, reportlab).
- **Follow-up scheduler**: in-process asyncio loop (lifespan-managed), DND windows,
  supersede-on-reply.
- **RAG**: swappable embeddings — **hashing** (default, zero-dep, deploy-light) or
  **fastembed** (ONNX). Fixed 384-dim so the pgvector column is provider-stable.
- **Eval framework** (`eval/`): 16 labelled cases → metrics (tool-call success,
  escalation precision/recall, intent & qualification accuracy, grounding, CSAT proxy)
  with baseline thresholds; **gated in GitHub Actions CI** (`make eval`).
- **Observability/safety**: trace id per turn, tool-call logs, audit log, **PII masking
  in logs** (phone→last4, email→first char+domain; structural log keys skipped).

---

## 6. LLM providers & the key

`.env` (gitignored) controls the provider. Current state: **`LLM_PROVIDER=groq`**,
model `llama-3.3-70b-versatile`, key present in `.env` (a Groq free-tier key the user
shared — **should be rotated** before going public; never commit it).

- **mock** — deterministic, no key; the reliable demo/CI/test provider.
- **groq (free)** — real reasoning, but free-tier 70b is **imperfect at typed
  tool-args** (occasional `schema_error`s, handled gracefully by retry/escalate) and
  has a **daily token cap**. `llama-3.1-8b-instant` is higher-quota but too weak.
- For a public deploy, **default to mock** (reliable, no rate limits); show the real
  model in a recorded clip or behind a rate cap.

Tests ALWAYS force `LLM_PROVIDER=mock` (conftest autouse fixture).

---

## 7. The three UI surfaces + design system

Ported from a user-supplied Claude-designed prototype. **Token-based design system**
with **3 themes** (calm/console/editorial) + density, switchable on each page;
fonts: Hanken Grotesk / JetBrains Mono / Newsreader (via @import in console.css).

1. **Landing** (`/`, `app/page.tsx`, `.lp` scope) — hero with product-peek (guard-hold
   moment), agent-loop pipeline, CI eval stats, 6-feature grid, tech stack, CTA.
2. **Customer chat** (`/chat`, `.cp` scope, `IOSDevice` frame) — messaging-style,
   **wired live to the real agent over WebSocket** (the reference was scripted; ours is
   real). quote_card / system_notice messages get dedicated styling.
3. **Operator console** (`/dashboard`, `.app` scope) — the main app. Icon rail
   (inbox/live/evals), metrics strip, **approval inbox** (pending quotes + open
   escalations, deduped), detail pane (lede, VAT quote card, transcript, lead,
   agent-reasoning timeline, typed tool calls, approve/reject).

Backend `api/console.py` provides `/console/inbox`, `/console/live`,
`/console/item/{conversation_id}` (server-side joins).

**✅ Live reasoning timeline (was reconstructed):** the console's per-node LangGraph
timeline is now a **real persisted trace**. Each turn writes an `agent_turns` row
(`db/models.py::AgentTurnLog`) holding the ordered per-node `steps` with measured
durations + the facts each node produced (classify→intent, retrieve→KB cites,
plan→confidence, guard→decision, tool_dispatch→tool statuses). The graph captures it
via a `trace_steps` reducer channel + a `_traced()` node wrapper (`agent/graph.py`);
the runner persists it (`agent/runner.py`); `/console/item/{id}` returns it as `trace`;
the console renders it under a green **"live trace · Nms"** label. The client-side
`deriveTurns()` reconstruction remains only as a labeled fallback for conversations
recorded before this feature (still honestly tagged "reconstructed from trace"). The
seed runs one **flagship conversation through the real agent** so the inbox's headline
item has a genuine live trace.

---

## 8. Known gotchas / lessons (so you don't re-hit them)

- **CSS collisions:** console-components.css uses bare `.btn`/`.msg`; landing/chat CSS
  are scoped under `.lp`/`.cp` to avoid clobbering the console. Keep new surfaces scoped.
- **Next CSS is global:** CSS imported in any page is bundled globally. `console.css`'s
  body rule is scoped to `.app` so it doesn't bleed into landing/chat.
- **Build vs dev server:** running `npm run build` while `next dev` is running corrupts
  `.next` → 500s. Stop dev before building.
- **Bash CWD persists** between tool calls and `cd` can trip permission prompts; prefer
  absolute paths. The `.venv` is at repo root.
- **Pydantic v2:** field validators are skipped on unset defaults → use `model_validator`
  for cross-field checks (AgentTurn escalation_reason).
- **Async lazy-load:** never `model_validate` an ORM object whose relationship you didn't
  load (MissingGreenlet). Build response from explicitly-loaded data.
- **pytest-asyncio:** function-scoped engine fixture (avoid cross-loop asyncpg errors);
  test DB is `sme_test` and needs `CREATE EXTENSION vector`.
- **Alembic + pgvector HNSW index:** declared on the model `__table_args__` so
  autogenerate stops trying to drop it.
- **Neon DSN:** `prepare_async_dsn()` strips `sslmode`/`channel_binding` and enables TLS
  for managed hosts (asyncpg doesn't accept libpq params).
- **Groq strictness:** the OpenAI-compatible adapter loosens the JSON schema; the agent
  retries on invalid output.
- **Preview screenshots** (Claude Preview MCP) sometimes render black/narrow after
  client-side navigation — verify via DOM eval, not just the image.

---

## 9. Current data in the DB (synthetic, realistic)

NOT real brokerage data — hand-authored fixtures grounded in real UAE conventions
(Ejari, DLD, 5% commission, 5% VAT, real Dubai areas). KB = 6 chunks across
policy/faq/pricing/inventory (e.g., Dubai Marina 2BR AED 145,000). Plus seeded
customers/leads/quotes and agent-generated approval items. `make seed` + `make seed-kb`
reproduce it; swapping in a real catalogue = re-run KB ingestion with real CSVs.

---

## 10. What's done vs. what's left

**Done:** Sprints 1–6 (foundations · CRM · agent loop & tools · quotes/follow-ups/
escalation · pgvector RAG · evaluation & hardening) + the full 3-surface UI redesign.
40 tests pass, CI green, all on `main`.

**Left — Sprint 7 (deploy):** repo is deploy-ready (`Dockerfile`, `railway.json`,
`DEPLOY.md`). Plan: **Neon** (Postgres+pgvector, free) + **Railway** (backend, ~$5/mo)
+ **Vercel** (frontend, free); deployed demo defaults to **mock** LLM. The user will
create the accounts; walk them through `DEPLOY.md` step by step (Neon → Railway →
Vercel), and tighten `CORS_ORIGINS` to the Vercel URL at the end.

**Optional next:** ~~persist the real per-node reasoning trace (`agent_turns`)~~ ✅ DONE
(2026-06-10 — `AgentTurnLog` table + live console trace; see §7); load a richer/real
listings catalogue; voice notes / Arabic (PRD v2 stretch).

---

## 11. Conventions

- Commit per logical chunk; messages end with
  `Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>`. Only commit when asked.
- Lint with `ruff` (config in root `ruff.toml` + `apps/api/pyproject.toml`;
  migrations/versions excluded; ignores UP017, B008).
- Memory files for this project live at
  `~/.claude/projects/-Users-Vamshi-Desktop-SME-agent/memory/` (auto-load in this dir).
```
```
