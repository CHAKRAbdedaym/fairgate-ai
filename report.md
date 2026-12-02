# FAIRGATE AI — Current Project Report and Development Handoff

**Prepared:** 2 December 2026  
**Project:** FAIRGATE AI — “When AI Audits AI”  
**Team/context:** IT-Minds · Deloitte Salesforce Hackathon PFE 2027  
**Purpose:** Give another ChatGPT conversation enough context to understand the existing product, distinguish working features from planned integrations, and help choose the next development step.

This report describes the repository as it exists now. It is a technical handoff, not a pitch deck or a claim that the prototype is production-ready.

## 1. What the project does

FAIRGATE is an independent preflight review system for marketing campaigns, including campaigns written by generative AI. Before activation, it checks recipient permissions, unsupported marketing claims, and language/accessibility barriers. It explains its findings, proposes corrections, evaluates the corrected draft again, and requires a human decision.

The implemented workflow is:

```text
Create/select campaign
    → Run audit
    → Inspect findings and evidence
    → Generate remediation proposal
    → Accept/reject individual corrections
    → Apply selected corrections as a new campaign version
    → Re-audit the actual revised data
    → Request human review
    → Approve or reject
    → Approved for activation, if approved
```

**Approval does not send messages or activate a campaign.** There is no message delivery or activation endpoint. This separation is intentional and should remain intact.

The four original themes are Salesforce CRM, Responsible AI, Agentforce, and Marketing Automation. The local governance workflow is working. Live Salesforce governance and Agentforce execution are not yet operational.

## 2. Current maturity: what is real and what is not

| Area | Current state |
| --- | --- |
| React dashboard and eight application screens | Implemented, connected to backend data |
| Campaign creation, editing, filtering, search, audience selection | Implemented |
| Persistent synthetic contacts, permissions, campaigns and history | Implemented in SQLite |
| Consent, claim and inclusion checks | Real, dynamic deterministic analyzers |
| Agent orchestration and progress | Real sequential backend execution; persisted states; frontend polling |
| Risk scoring and finding contributions | Deterministic and explained in the UI |
| Correction selection, application and re-audit | Implemented against actual stored data |
| Original snapshots, revisions and restore | Implemented |
| Human approval/rejection and stale-approval invalidation | Implemented for local demo identities |
| Repeatable live demo and reset | Implemented |
| LLM inference | **Not implemented**; no Gemini/OpenAI call is used |
| LangGraph | **Not used**; explicit modular orchestration is used |
| Salesforce REST connector | HTTP adapter and import boundary implemented; no live org verification |
| Salesforce writeback | Trusted server-side adapter method exists; public export endpoint is disabled |
| Agentforce | Proposed integration contract only |
| Production authentication, roles and organization isolation | Not implemented |
| Marketing message delivery | Deliberately absent |
| Public/cloud deployment | Not established by this work; application runs locally |

“AI agents” currently means named, specialized software stages with deterministic rules. Do not describe them as autonomous LLM agents or claim that a language model has evaluated the campaign. The product name expresses the vision; the present implementation is a transparent policy baseline.

## 3. The demonstration scenario

### Main campaign

**Name:** Digital Future Morocco 2027  
**Organization:** Digital Future Academy, a fictional training organization  
**Channel:** Email  
**Audience:** 100 synthetic contacts

Original message:

```text
Join Digital Future Morocco 2027!
100% guaranteed employment after graduation.
Register today and transform your future.
```

The campaign has a French subject and its primary language is configured as French, while its original body is English-oriented. The demo intentionally lacks an Arabic variant and contains an unsupported guarantee. This is a training-program marketing example, not the subject of the entire product: FAIRGATE itself is the campaign governance system.

### Audience composition

| Attribute | Count |
| --- | ---: |
| Explicitly opted out of email marketing | 20 |
| Missing/unknown email consent | 10 |
| Explicitly eligible for email marketing | 70 |
| Prefer Arabic | 30 |
| Prefer French | 70 |

Consent and language are separate attributes and overlap. These are not mutually exclusive audience groups. Contacts use synthetic names and `example.invalid` email addresses.

### Expected and previously verified journey

1. Open `/demo` and select/open the main campaign.
2. Run the real audit.
3. Inspect four findings: 20 opted-out recipients, 10 recipients without consent, an unsupported employment guarantee, and 30 Arabic-preferring recipients without an Arabic version.
4. See initial risk **100/100**, with individual contributions shown.
5. Generate and inspect corrections, including original/proposed message and subject, recipient exclusions, and a proposed Arabic variant.
6. Accept the desired correction choices and apply them to draft **version 2**.
7. The campaign membership becomes **70 recipients**; contact permission records themselves are not modified.
8. Re-audit: the corrected main campaign has **zero findings and risk 0** under the implemented rules.
9. Request human approval, inspect the corrected copy and language variant, and explicitly confirm review.
10. Approve: the status becomes **Approved for activation**. No emails are sent.
11. Inspect the persisted event trail or reset the synthetic scenario.

The Arabic/French/English suggestions are deterministic editorial templates requiring human review. They are not professionally validated translations, and a risk of 0 only means the implemented checks found no remaining findings.

### Other seeded campaigns

| Campaign | Purpose |
| --- | --- |
| Skills for Tomorrow | Mostly compliant French campaign with eligible recipients |
| Career Accelerator Launch | Campaign containing unresolved permission and guarantee risks |
| An Accessible Future | Campaign containing an image without an `alt` attribute |

Startup and API demo reset audit these three secondary campaigns through the actual engine. The main campaign is left unaudited so its full journey can be demonstrated. Offline seeding is idempotent; normal startup performs the secondary baseline audits when needed.

## 4. Architecture and repository

The application uses one frontend and one backend. There are no microservices, paid API requirements, Docker requirements, queues, Redis, Kafka, or Kubernetes.

| Layer | Implementation |
| --- | --- |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS 4 |
| UI | Lucide React icons, Recharts, custom responsive dark dashboard styling |
| Backend | Python, FastAPI, Pydantic 2 |
| Persistence | SQLAlchemy 2 and SQLite |
| External HTTP | HTTPX with request timeouts and sanitized connector errors |
| Backend verification | pytest and FastAPI TestClient |
| Browser verification | Playwright driving installed Google Chrome, with Chromium fallback |
| Local orchestration | Python launcher starts backend and Vite together |

Main backend pins include FastAPI `0.115.12`, SQLAlchemy `2.0.41`, Pydantic `2.11.4`, HTTPX `0.28.1`, and pytest `8.3.5`. Frontend dependency ranges and resolved versions are in `frontend/package.json` and `frontend/package-lock.json`.

```text
repository root/
├── backend/
│   ├── app/
│   │   ├── main.py          # API routes, lifecycle, audit orchestration
│   │   ├── engine.py        # Rules, findings, scoring, remediation generation
│   │   ├── models.py        # Persistent SQLAlchemy models
│   │   ├── schemas.py       # Pydantic input contracts and limits
│   │   ├── services.py      # Snapshots, versioning, approval gates, serialization
│   │   ├── integrations.py  # Local/Salesforce adapters
│   │   ├── seed.py          # Synthetic seed and offline reset
│   │   └── db.py            # Database configuration and sessions
│   ├── tests/
│   │   ├── test_workflow.py
│   │   └── test_connector.py
│   ├── requirements.txt
│   └── requirements-dev.txt
├── frontend/
│   ├── src/main.tsx         # Application screens, workflow controls and API calls
│   ├── src/styles.css      # Dashboard and responsive styles
│   ├── vite.config.ts      # Local API proxy and build chunk configuration
│   └── package-lock.json
├── scripts/
│   ├── dev.py              # Combined service launcher and free-port selection
│   └── browser_smoke.py    # Real UI workflow verification
├── docs/
│   ├── architecture.md
│   ├── salesforce.md
│   ├── agentforce.md
│   └── verification.md
├── .env.example
├── .gitignore
├── README.md
└── report.md               # This handoff
```

The frontend currently uses a large `main.tsx`, broad `Row = Record<string, any>` data types, and browser-history-based routing rather than a routing library. It works, but modular components/pages and explicit API types are sensible maintainability improvements.

## 5. Persistent data model

The database is not just frontend state. It stores:

| Model | Main stored information |
| --- | --- |
| Campaign | Name, description, channel, subject, marketing copy, audience description, primary language, variants, supplied claim evidence, status, version, original snapshot, optional external CRM ID, timestamps |
| Contact | Name, email, language preference, nullable email consent, consent source/timestamp, optional external CRM ID |
| CampaignRecipient | Campaign/contact membership with a composite primary key |
| CampaignRevision | Unique campaign/version pair, full snapshot and timestamp |
| Audit | Campaign/version, immutable snapshot, execution token, status, agent states, risk score, safe failure message and timestamps |
| AuditFinding | Agent, severity, rule ID, title, explanation, evidence, affected count, recommendation, contribution and blocking flag |
| RemediationProposal | Original/proposed copy, excluded recipient IDs, proposed variants, individual correction choices, status and applied version |
| Approval | Campaign, audit, audited version, decision, local reviewer label, comments and timestamp |
| AuditEvent | Campaign/audit references, event type, structured details and timestamp |

SQLite foreign keys and WAL are enabled. SQLAlchemy safely initializes the initial schema. **There is no migration system such as Alembic yet.** Schema upgrades need an explicit migration strategy before preserving evolving non-demo data.

## 6. What each audit stage actually does

### Consent Guardian

- Evaluates recipients in the stored campaign snapshot.
- `false` consent produces a critical opted-out finding.
- `null` consent produces a critical missing-consent finding.
- Only explicit email permission counts as email eligibility.
- Email permission does not authorize SMS; a non-email campaign with recipients produces a blocking channel-permission finding.
- Findings contain actual affected recipient IDs and calculated counts.

### Claim Verifier

- Uses transparent regex patterns across subject, primary body, and language variants.
- Detects examples such as `100% guaranteed employment`, `guaranteed success`, `zero risk`, and selected French guarantee phrases.
- Consolidates overlapping matches so one guarantee is not counted twice merely because two patterns match it.
- No evidence: high-severity, blocking unsupported-claim finding.
- Supplied reference without verification: manual-verification finding, also blocking.
- Exact matching evidence marked `verified: true`: informational supported-claim finding, explicitly described as user/reviewer-attested.
- Some qualitative performance language gets an additional manual-review recommendation.

This is not independent fact-checking. A reviewer-supplied flag is not proof that FAIRGATE validated an external source. Pattern coverage is limited and cannot detect every misleading claim, contradiction, paraphrase, or language.

### Inclusion Auditor

- Compares recipient language preferences with the available primary language and variant keys.
- Reports missing variants with actual affected counts.
- Uses an HTML parser to detect image elements without an `alt` attribute.
- Flags sentences exceeding 35 words as a simple readability heuristic.
- Makes no unsupported demographic inference.

It checks declared language availability, not whether a text is actually fluent or written in the declared language. It is not a comprehensive accessibility or readability certification.

### Remediation Coordinator

- Computes exclusion lists from actual consent findings.
- Proposes deterministic phrase substitutions for recognized guarantees.
- Provides language templates and changes to existing variants where applicable.
- Proposes image removal rather than inventing image descriptions.
- Produces choices that users can inspect, select, or reject.

An audit records that remediation was evaluated. Creating the persisted, user-facing remediation proposal is a separate explicit action; applying it is another explicit action.

### Governance Gate

- Aggregates blocking policies during the audit.
- Before review requests and decisions, revalidates the latest completed audit against the current campaign version and full snapshot.
- Blocks unresolved consent and unsupported/unverified guarantee findings independently of the score.
- Requires a human decision; language variants require explicit human-review confirmation before approval.

The first three stages analyze data; the last two coordinate corrections and policy decisions. They run sequentially in a FastAPI background task, not in a LangGraph graph or separate agent processes.

## 7. Risk, orchestration and version safeguards

### Risk formula

```text
critical finding = 35 points
high finding     = 25 points
medium finding   = 10 points
low finding      =  5 points
info finding     =  0 points

risk = min(100, sum of all finding contributions)
```

These are points per finding, not per affected recipient. The main campaign starts at `35 + 35 + 25 + 10 = 105`, capped at 100. Raw contributions remain stored even when their sum exceeds the displayed cap.

The score is an **internal prototype risk indicator**, not a certified compliance score, legal conclusion, or probability of harm. Approval follows explicit blocking policies, not a score threshold alone.

### Execution and persistence

- Audit creation returns HTTP 202 and records the campaign snapshot and waiting states.
- The background task persists running/completed states, findings, results and events.
- Frontend polling reads actual backend state; fast stages may complete between polls.
- No artificial agent delays or fabricated execution animations are used.
- Failed execution stores a safe error and cannot be approved.
- Interrupted waiting/running audits are marked failed on server restart; they are not durably resumed.
- Unique execution tokens protect against a queued pre-reset task acting on a reused database audit ID.

### Version and decision integrity

- Applying corrections creates a new version without deleting the original snapshot.
- Manual edits create revisions and invalidate pending/approved decisions.
- Restoring a revision creates another new draft version; it does not erase history.
- New audit requests invalidate earlier approvals.
- Approval must reference the latest completed audit of the exact current version and snapshot.
- Optimistic `expected_version` checks reject stale edits and correction application.
- A single-process reentrant lock serializes mutations, alongside database transactions.
- Before/after comparisons use actual saved audits; resolved findings are matched by rule ID.

This is a **single-backend-worker** design. Multiworker/distributed execution requires database-level concurrency control and a more durable task mechanism.

## 8. Existing user interface

The UI is a responsive dark enterprise dashboard with mint/teal accents, risk colors, charts, loading/error states, notifications, dialogs and status badges.

| Route | Screen and working capabilities |
| --- | --- |
| `/` | Overview: backend metrics, campaign watchlist, current risk distribution and activity stream |
| `/campaigns` | Search/filter table, create/edit campaign dialog, audience selection, opening campaign audit |
| `/audit` | Campaign selection, launch audit, five-stage execution view, findings/evidence, severity breakdown and risk |
| `/remediation` | Original/proposed subject and message diff, correction checkboxes, exclusions, variants, apply, re-audit, before/after results, version inspection/restore |
| `/governance` | Current policy gate, review requests, reviewer comments, approval/rejection and decision history |
| `/history` | Saved audits, versions, findings and persistent event timeline |
| `/integrations` | Local CRM status, honest Salesforce configuration/connection test, proposed Agentforce contract |
| `/demo` | Main scenario on one page: reset, open main campaign, audit, findings, corrections, re-audit, approval and trail |

Campaign text/HTML is displayed as React text rather than executed as HTML. Correction checkboxes update immediately and roll back if saving fails. Mobile tables scroll inside their containers.

## 9. API surface and useful request contracts

Generated interactive API documentation is available at `http://127.0.0.1:8000/docs`, with the schema at `/openapi.json`.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Database-backed health and delivery-disabled status |
| GET | `/api/dashboard` | Metrics, distribution, campaigns and activity |
| GET | `/api/contacts` | Available contact records |
| GET, POST | `/api/campaigns` | List/create campaigns |
| GET, PATCH | `/api/campaigns/{id}` | Inspect/edit campaign |
| GET | `/api/campaigns/{id}/revisions` | Version history |
| POST | `/api/campaigns/{id}/revisions/{version}/restore` | Restore old state into a new version |
| POST | `/api/campaigns/{id}/audits` | Start audit |
| POST | `/api/campaigns/{id}/reaudit` | Start a new audit using current data |
| GET | `/api/audits/{id}` | Status, states, findings and any proposal |
| GET | `/api/audits/{id}/findings` | Audit findings |
| POST | `/api/audits/{id}/remediation` | Generate/retrieve persisted proposal |
| PATCH | `/api/remediations/{id}` | Accept/reject correction choices |
| POST | `/api/remediations/{id}/apply` | Apply selected corrections |
| GET, POST | `/api/approvals` | List/request review |
| POST | `/api/approvals/{id}/approve` | Human approval |
| POST | `/api/approvals/{id}/reject` | Human rejection |
| GET | `/api/audit-history` | Audits, events and decisions |
| GET | `/api/integrations/status` | Honest connector status |
| POST | `/api/integrations/salesforce/test` | Actual OAuth/limits connection test when configured |
| GET | `/api/integrations/salesforce/campaigns` | Read authorized Salesforce campaigns |
| POST | `/api/integrations/salesforce/import/{external_id}` | Explicit isolated connected-mode import |
| POST | `/api/integrations/salesforce/export/{approval_id}` | Currently returns 403; public writeback is disabled |
| POST | `/api/demo/reset` | Restore local synthetic scenario |

Examples of existing mutation bodies:

```json
// PATCH /api/campaigns/{id}: omitted editable fields are preserved
{ "expected_version": 1, "subject": "Revised subject" }

// PATCH /api/remediations/{id}: individual choices
{ "selections": { "audience": true, "copy": true, "languages": false } }

// POST /api/remediations/{id}/apply or revision restore
{ "expected_version": 1 }

// POST /api/approvals
{ "campaign_id": 1, "audit_id": 5, "reviewer": "Local demo reviewer", "comments": "" }

// POST /api/approvals/{id}/approve
{ "reviewer": "Local demo reviewer", "comments": "Reviewed draft", "language_reviewed": true }
```

The comments above explain separate JSON examples; they are not part of valid JSON request bodies. IDs and expected versions must come from actual API state rather than assuming the example values.

Requests use input limits and reject unknown schema fields. Typical responses include 404 for missing records, 409 for stale/blocked transitions, 422 for invalid inputs, and 403 for disabled connected-mode operations.

## 10. Salesforce and Agentforce: exact boundaries

### Local mode

`APP_MODE=demo` is the fully demonstrable mode. It needs no Salesforce credentials and uses synthetic records. The UI clearly identifies demo data and local simulated reviewer identities.

### Salesforce connector

`SalesforceAdapter` implements real HTTP calls, not fixed connector responses:

- OAuth client credentials authentication using server-side configuration.
- Permission-constrained Campaign queries and Contact CampaignMember reads.
- Pagination, token refresh-on-401 behavior, timeouts and rate-limit/error handling.
- Conservative mapping into internal campaign/contact records.
- An explicit import endpoint available only in connected mode, which rejects mixing imported campaigns into a database containing synthetic campaigns.

An opt-out flag set to true maps to denied consent. An opt-out flag set to false maps to **unknown**, not affirmative marketing permission. Language preferences are not invented. Leads are not imported by the current mapping. Standard CRM Campaign fields do not supply complete marketing copy or Marketing Cloud Journey behavior.

Environment settings include:

```text
APP_MODE=demo
DATABASE_URL=sqlite:///./backend/fairgate.db
SALESFORCE_INSTANCE_URL=
SALESFORCE_CLIENT_ID=
SALESFORCE_CLIENT_SECRET=
SALESFORCE_API_VERSION=v66.0
SALESFORCE_WRITE_ENABLED=false
```

For connected experiments, use a separate database and `APP_MODE=connected`. Demo reset and local unauthenticated campaign/audit/reviewer mutations are disabled there. **Adding credentials alone does not enable a complete authenticated Salesforce governance workflow.**

### Writeback boundary

There is a trusted server-side `store_approved` method using Salesforce composite REST upserts, stable external identifiers and all-or-none behavior. It checks the matching approved campaign/audit version and requires write configuration. The public export endpoint remains deliberately disabled until authenticated authorization is implemented.

Proposed custom objects:

- `Fairgate_Audit__c`
- `Fairgate_Finding__c`
- `Fairgate_Approval__c`

Object/field provisioning, execution-user permissions and live-org verification remain outstanding. The connector has not been verified against a real org.

### Agentforce

`docs/agentforce.md` defines a proposed custom action around audit creation and polling. No Apex action, Named Credential, authenticated gateway or registered Agentforce action has been deployed. An eventual agent action must not silently apply corrections or grant human approval.

## 11. Local development and verification commands

Run commands from the repository root. Python 3.13 and Node 20.18 were used in the original verification; the documented requirements are Python 3.11+ and Node 20+.

Initial setup if dependencies are not already installed:

```bash
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
npm ci --prefix frontend
# Only if .env does not already exist:
cp .env.example .env
```

Start both services:

```bash
.venv/bin/python scripts/dev.py
```

Default URLs:

- Application/demo: `http://localhost:3001/demo`
- Backend: `http://127.0.0.1:8000`
- API documentation: `http://127.0.0.1:8000/docs`

The launcher detects occupied ports, chooses nearby available ones, adjusts the proxy/origins, and prints the actual URLs. Ctrl-C stops both services.

Separate terminals are also supported:

```bash
.venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
npm run dev --prefix frontend
```

Seed/reset and tests:

```bash
.venv/bin/python -m backend.app.seed
curl -X POST http://127.0.0.1:8000/api/demo/reset
# Offline reset, with the server stopped and only for synthetic data:
.venv/bin/python -m backend.app.seed --reset

.venv/bin/python -m pytest backend/tests -q
npm run build --prefix frontend

# Optional browser test dependencies:
.venv/bin/pip install -r backend/requirements-dev.txt
# If Chrome is not installed:
.venv/bin/playwright install chromium
# With both services running:
.venv/bin/python scripts/browser_smoke.py
```

SQLite data defaults to `backend/fairgate.db`. The browser smoke test resets the synthetic demonstration by design. Runtime data, `.env` files, virtual environments, dependencies, build output and browser artifacts are excluded from Git; `.env.example` is included.

## 12. What has been tested

The last recorded executed verification is **15 November 2026**, documented in `docs/verification.md` and the earlier development session. This report was prepared after reviewing the current source on 2 December; those tests were **not rerun merely to write this report**.

Recorded results:

- **42 backend tests passed**, with one upstream Starlette/AnyIO deprecation warning.
- TypeScript checking and the Vite production build passed.
- A real Chrome browser journey passed with no JavaScript page errors.
- All eight navigation destinations were visited.
- Main campaign auditing, findings, individual correction selection, application, re-audit, human approval, reload persistence, audit trail, campaign creation/search/edit, and reset were verified.
- 1920×1080 desktop screenshots and a 390px mobile viewport were checked; the mobile dashboard had no horizontal page overflow.
- API health and generated OpenAPI returned HTTP 200.

Backend tests cover consent states/eligibility, unsupported and supplied-evidence claims, language mismatch, accessibility, orchestration, scoring, remediation, recipient exclusion, re-audit, approval/rejection, stale versions, restore, persistence, reset, validation/errors, no-key local operation, connected-mode restrictions and execution-token protection.

Salesforce tests use explicitly mocked HTTP transports for OAuth, query behavior, safe failures, rate limits, timeouts and validation. **They are not evidence of a successful live Salesforce connection.**

## 13. Security, reliability and known limitations

Implemented safeguards include environment-based secrets, loopback service bindings, restricted local CORS/origin handling, input length limits, ORM-based database access, safe text rendering, request timeouts, safe connector errors, version checks, persistent events and no messaging adapter.

Important remaining limitations:

1. **Local reviewer identity is simulated.** There is no login, authenticated reviewer, RBAC, SSO or tenant boundary. Keep the local demo private; it is not ready for public hosting with real CRM data.
2. **Deterministic coverage is limited.** Claims are pattern-based; evidence is user-attested; languages are declared rather than semantically verified; accessibility/readability checks are basic.
3. **Suggestions are templates and substitutions.** They can be generic or awkward for arbitrary campaigns and require editing and human review. They are not LLM translations or guaranteed safe final copy.
4. **One process is supported.** The lock and background-task design are not a distributed job system. Interrupted audits fail rather than resume.
5. **Schema migrations are absent.** Production data evolution needs a migration plan and backup/recovery practices.
6. **Salesforce integration is incomplete operationally.** Live permissions/mappings, org objects, authenticated governance routes and actual writeback verification remain to be done.
7. **Agentforce is documentation only.** It must not be represented as connected or deployed.
8. **Frontend maintenance can improve.** Large components, broad data types and manual routing should be refactored as scope grows.
9. **Audit history is application history, not tamper-proof evidence storage.** A local database administrator can modify it; no cryptographic signing or immutable external log is implemented.
10. **No legal/compliance guarantee is made.** A low score and approval do not establish legal compliance or eliminate marketing risk.

These are actual prototype boundaries, not reasons to discard the working application or rebuild it from scratch.

## 14. Repository and collaboration state

The project was initialized in Git and pushed through SSH to:

**`https://github.com/CHAKRAbdedaym/fairgate-ai`**

The repository was created **private**, on branch `main`. The implementation baseline inspected for this report is commit **`c070647`** (`Build FAIRGATE AI campaign audit prototype`). At the earlier push, the local and remote main commit hashes matched.

The repository was clean before this report was added. This documentation request creates `report.md` locally; it does not itself imply a new GitHub push. Another ChatGPT session may not be able to access the private repository, so share this report and the relevant source files when implementation detail is needed.

## 15. Reasonable next-step options — not implemented yet

The next step has not been selected. These are candidate directions to discuss, not completed features or a mandatory rebuild plan.

| Direction | Concrete work | Completion evidence |
| --- | --- | --- |
| Improve engineering foundations | Split frontend into pages/components, define typed API contracts, improve navigation/state organization, add CI for existing checks | Same workflow passes regression tests and browser checks |
| Add real AI assistance | Introduce an optional provider boundary for claim discovery/editorial suggestions, structured validation, timeouts, advisory labeling and deterministic fallback | Semantic examples improve while deterministic consent/claim blockers cannot be removed by model output |
| Improve language and accessibility review | Validate actual language, improve translation/editorial workflow, provide more targeted accessibility corrections and semantic version comparisons | New dynamic cases have explainable findings and verified corrections |
| Prove Salesforce integration | Use an authorized development org, define actual consent/language field mapping, provision custom objects and add authenticated connected review routes | Real permission-aware reads/imports and approved-only writeback verified in the dev org |
| Implement Agentforce action | After authenticated Salesforce integration, implement the proposed action/Named Credential/gateway contract | Real action invokes audits and returns traceable results without bypassing human approval |
| Prepare for hosted multi-user use | Add auth/roles, tenant isolation, migrations, durable jobs, database concurrency and deployment configuration | Authorization, isolation, persistence and recovery verified before public exposure |

A useful first planning decision is whether the immediate goal is **a stronger AI auditing capability**, **a real Salesforce/Agentforce demonstration**, or **a more maintainable and deployable application**. The order should follow the team's next milestone and available credentials/resources.

Preserve these constraints in any next phase: no silent edits, no model-controlled consent override, no fabricated external connection states, no secrets in browser/source, no loss of version traceability, no automatic human approval, and no marketing sends as a side effect of approval.

## 16. Message to give the next ChatGPT conversation

> I am continuing an existing project called FAIRGATE AI for IT-Minds / Deloitte Salesforce Hackathon PFE 2027. Read this entire report as the current implementation baseline. The React/FastAPI/SQLite application and local audit-to-human-approval workflow already work; do not start from scaffolding or assume it is only a UI mockup. Its current agents are deterministic software stages, not LLM agents. Salesforce has a real HTTP adapter but no live-org verification or authenticated connected governance; Agentforce is a proposed contract only. Help me choose the next development milestone, explain the tradeoffs, and turn that choice into a concrete implementation plan with affected files and acceptance tests. Clearly separate existing functionality from proposed work. Ask only for information that materially changes the next step. Preserve versioning, deterministic safety gates, human approval and the no-sending boundary. If you need source code, request the relevant files rather than assuming access to my private GitHub repository.
