# FAIRGATE AI — When AI Audits AI

IT-Minds · Deloitte Salesforce Hackathon PFE FY27. Independent governance for AI-generated marketing campaigns: consent, claim evidence, inclusion, corrections, re-audit and human review. **Approval never sends messages or activates a campaign.**

The enterprise development branch preserves the original working workflow and adds a light workspace, React Router, typed API client, Salesforce user OAuth/PKCE sessions, permission-aware operations, versioned CRM import/refresh, approved-only writeback, Agent API sessions, restricted Apex actions, migrations and PDF/JSON evidence exports.

**Current verification:** local tests/build/browser checks pass; no authorized Salesforce org or real Agentforce agent has yet been verified. The UI displays unavailable/unconfigured states honestly. Source code or mocked success is not proof of deployment. Read [report.md](report.md) and [verification](docs/verification.md) for exact state.

## Run the free local demo

Use Python 3.11+ and Node 22 LTS (Node 22.22.3 was verified for Salesforce CLI; frontend also runs on the original Node 20 environment). No paid API, Docker, card or hosted subscription is required.

From the repository root:

```bash
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
npm ci --prefix frontend
# Only if you do not already have a private .env:
cp .env.example .env
.venv/bin/python scripts/dev.py
```

Open **http://127.0.0.1:3001/demo**. API docs: **http://127.0.0.1:8000/docs**. The launcher selects nearby free ports in demo mode and prints actual URLs; Ctrl-C stops both services. Connected mode keeps fixed configured ports because OAuth and bridge endpoints must match.

Separate terminals:

```bash
.venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --no-access-log
npm run dev --prefix frontend
```

The local demo is synthetic and its reviewer is simulated. Do not expose the main API or Vite server to the public internet.

## Demo workflow

“Digital Future Morocco 2027” has 100 fictional contacts: 20 opted out, 10 without consent, 70 eligible; 30 prefer Arabic and 70 French. Consent/language groups overlap. The original message includes an unsupported employment guarantee and lacks an Arabic version.

Run audit → inspect four calculated findings → generate/select corrections → apply as v2 → re-audit → risk **100 → 0**, audience **100 → 70** → request/approve human review → inspect persistent history. No messages are sent. Reset restores the scenario. Secondary campaigns are evaluated by the actual deterministic engine during startup/reset.

The engine is deterministic; it is not an LLM. Agentforce is the separate conversational AI boundary, requiring a real configured Salesforce agent. Suggestions use editorial templates and need human review; a score of zero is not a compliance certification.

## Screens

Overview, Campaigns/detail, Audit Center, Remediation, Governance, History, Salesforce Integration Center, Agentforce Workspace, Reports & Evidence, Settings, and Live Demo. All metrics and evidence use persisted records. The Agentforce screen never substitutes a fake reply for an unavailable connection.

## Connect Salesforce and Agentforce

1. Create/reuse the official [free Agentforce-enabled Developer Edition](https://developer.salesforce.com/free-trials). Complete personal signup, CAPTCHA/email verification and password setup directly in Salesforce.
2. Install CLI if needed: `npm install --prefix .tools @salesforce/cli`. Authorize using `scripts/sf.sh org login web --alias fairgate-dev --set-default`.
3. Deploy source: `scripts/deploy_salesforce.sh fairgate-dev`. Assign the appropriate FAIRGATE permission set.
4. Configure the External Client App and run `.venv/bin/python scripts/configure.py` locally; secrets stay in `.env` with 0600 permissions. Use the separate connected database. Start the app and sign in through Salesforce OAuth.
5. Explicitly seed synthetic org data only when desired: `.venv/bin/python scripts/seed_salesforce.py --target-org fairgate-dev --confirm-synthetic-seed`.
6. Import the Salesforce campaign through the authenticated Integration Center. Configure the restricted HTTPS bridge/Named Credential, validate/publish/activate the custom agent, and configure its actual ID.
7. Execute real agent/action calls, human review and explicit evidence sync. These live steps remain pending; never call them complete based on mocks.

Detailed guides: [Salesforce](docs/salesforce.md), [Agentforce](docs/agentforce.md), [security](docs/security.md), [architecture](docs/architecture.md).

## Persistence and tests

SQLite demo data lives in `backend/fairgate.db`; connected mode uses a separate `fairgate-connected.db`. Startup applies non-destructive Alembic migrations to the known legacy schema. Back up databases before schema upgrades. SQLite/one backend worker is the supported deployment; PostgreSQL and multiworker support are not claimed.

```bash
# Idempotent seed; offline reset is for synthetic data only
.venv/bin/python -m backend.app.seed
.venv/bin/python -m backend.app.seed --reset
# Online demo reset
curl -X POST http://127.0.0.1:8000/api/demo/reset
# Explicit schema upgrade
.venv/bin/alembic upgrade head
# Unit/API tests (separate temporary SQLite database; external services mocked)
.venv/bin/python -m pytest backend/tests -q
# TypeScript and production assets
npm run build --prefix frontend
# Browser tests; start services first. Both tests modify/reset synthetic data.
.venv/bin/pip install -r backend/requirements-dev.txt
# Optional if Google Chrome is not installed:
.venv/bin/playwright install chromium
.venv/bin/python scripts/browser_smoke.py
.venv/bin/python scripts/enterprise_smoke.py
# Actual read-only org verification (requires prior official login)
.venv/bin/python scripts/verify_live.py --target-org fairgate-dev
```

Browser screenshots/downloads are in ignored `artifacts/`. A manually triggered GitHub workflow is provided; it does not automatically consume free Actions minutes on every push and is not evidence that remote CI has run.

## Limits that remain

Live org signup/authorization, Apex deployment/tests, Agent Script compilation/publication, ECA/Named Credential permissions, real Agent API sessions and actual Salesforce writeback need authorized live verification. The application is a single-org workspace with shared local read access among its authorized readers; per-campaign local ACLs, multi-tenancy, durable jobs and production hosting are not implemented. Legacy form state still has some broad TypeScript types. Deterministic claim/language/accessibility checks are deliberately limited; supplied evidence is user-attested, not independently fact-checked. No additional paid AI API is used.
