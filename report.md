# FAIRGATE AI — engineering handoff

Updated 3 December 2026 · IT-Minds · Deloitte Salesforce Hackathon PFE FY27

Repository: https://github.com/CHAKRAbdedaym/fairgate-ai
Branch: `feature/fairgate-salesforce-agentforce-enterprise`
Draft PR: https://github.com/CHAKRAbdedaym/fairgate-ai/pull/1

## What exists now

FAIRGATE is a runnable React/FastAPI governance application with a real, authorized free Salesforce Developer Edition and a deployed Salesforce Agentforce agent. It audits marketing campaigns, proposes inspectable corrections, creates new versions, re-audits actual data, requires a genuine human decision, and synchronizes approved evidence to Salesforce. It does not activate campaigns or send messages.

The original application was preserved (`c070647` baseline; original report archived in `30f60e6`). This branch extends the original policy/workflow engine rather than replacing it with a UI mockup.

## Executed live workflow

1. The owner created and authorized the free Developer Edition in Salesforce's official browser flow. CLI authorization and actual REST identity/org checks succeeded.
2. Custom objects/fields, permission sets, Apex actions and an External Client App were deployed. The owner completed FAIRGATE's real OAuth/PKCE login as IT MINDS.
3. Salesforce was seeded with an inactive synthetic campaign, 100 Contact/CampaignMember records and explicit custom consent evidence. Counts are calculated from the imported records: 20 denied, 10 unknown, 70 eligible; 30 Arabic and 70 French preferences.
4. The actual Agentforce agent invoked Apex → protected Named Credential → restricted HTTPS bridge → FAIRGATE. The backend persisted the audit; Agentforce retrieved and explained the real findings.
5. An isolated verification campaign was used to exercise corrections without overwriting the owner's presenter draft. Its original risk was 100. Selected corrections excluded 30 ineligible contacts, replaced the unsupported employment guarantee, and added an Arabic editorial variant. Actual re-audit of v2 returned risk 0 and 70 recipients.
6. The owner approved v2 in FAIRGATE using the authenticated Salesforce identity. Approval 1 references audit 8 and exact version 2.
7. Authorized Salesforce writeback saved six real records: one audit, four resolved findings, one approval. A repeated sync returned idempotent success; read-after-write queries confirmed no duplicates. Salesforce Campaign.IsActive remains false.

No paid AI API, card or billable plan was configured. A free development HTTPS tunnel is required only for Salesforce-to-local action calls.

## Actual development identifiers

These identify synthetic development resources, not credentials.

| Resource | Identifier |
| --- | --- |
| My Domain | `https://itminds-dev-ed.develop.my.salesforce.com` |
| Organization | `00DQy000014P0oQMAS` — verified Developer Edition |
| Agent | `FairgateGovernance` / `0XxQy000003IPsfKAG`, active version 2 |
| Presenter Salesforce campaign | `701Qy00002VS8MLIA1`, local campaign 1 |
| Isolated QA Salesforce campaign | `701Qy00002VUxhJIAT`, local campaign 2 |
| Synced audit | `a06Qy00000ZNyIfIAL` |
| Synced approval | `a05Qy00001j90snIAA` |

The presenter campaign's subsequent owner edits are preserved. The QA campaign's approved/synced version is retained as evidence. Restarting the application preserves both.

## Architecture and source locations

Frontend: React 19, TypeScript, Vite, Tailwind, React Router 7, Lucide and Recharts. Light enterprise workspace with blue/teal design tokens and responsive layouts. `frontend/src/main.tsx` bootstraps the application; `App.tsx` handles routes; `api/` contains shared fetch/CSRF contracts; `context/` holds identity/settings/selection; `components/` provides shared UI and audit presentation; `pages/` contains the actual screens. The preserved governance forms still use some broad dynamic row types.

Backend: FastAPI/Pydantic, SQLAlchemy/SQLite, HTTPX, Fernet, Alembic, ReportLab. One process/worker. Important modules:

| Module | Responsibility |
| --- | --- |
| `backend/app/main.py` | Existing campaign/audit/remediation/approval API and orchestration |
| `engine.py` | Deterministic consent, claim, inclusion, risk and remediation logic |
| `services.py` | Snapshots, revisions, serialization and approval gate |
| `models.py` | Original and enterprise persistent entities |
| `auth.py` | Actual Salesforce authorization-code/PKCE login, encrypted sessions, CSRF and permission resolution |
| `salesforce.py` | User-scoped CRM reads/import/refresh, conservative consent mapping and approved writeback |
| `connected.py` | Authenticated integration status/import/sync routes |
| `agentforce.py` | Actual Salesforce Agent API sessions/messages/history; no substitute chatbot |
| `bridge.py` | Seven narrow authenticated audit/read/recommendation operations |
| `evidence.py` | Persisted-record PDF/JSON exports and eligibility |
| `migrations.py`, `backend/alembic/` | Safe legacy adoption and schema revisions 0001–0004 |

Original entities: Campaign, Contact, CampaignRecipient, CampaignRevision, Audit, AuditFinding, RemediationProposal, Approval, AuditEvent. Added: AuthSession, OAuthState, SalesforceMapping, ConsentEvidence, IntegrationEvent, SyncOperation, AgentConversation, AgentMessage.

`docs/architecture.md` describes request boundaries. SQLite remains adequate for this single-worker prototype; no PostgreSQL/Kubernetes/microservices were added.

## Policy behavior

Five deterministic components remain the hard-policy authority: Consent Guardian, Claim Verifier, Inclusion Auditor, Remediation Coordinator and Governance Gate. They are modular analyzers, not five LLM agents. Agentforce supplies the genuine conversational AI layer and invokes these services.

Risk = min(100, sum of finding contributions): critical 35, high 25, medium 10, low 5, informational 0. Consent opt-out and unknown-consent findings are distinct critical findings; an unsupported guarantee is high; a missing language variant is medium. The original four findings total 105, capped at 100. Approval uses explicit blocker/version/snapshot rules rather than a score threshold.

Salesforce HasOptedOutOfEmail=false never establishes permission. Granted consent requires explicit channel-matching state, source, timestamp and evidence; opt-out wins. Consent records and CRM CampaignMember membership are not changed by local remediation. Exclusions affect a traced local campaign draft.

Corrections preserve originals, individual selections and revisions. Re-audits evaluate actual current content/recipients/variants. Edits or a replacement audit invalidate stale pending/approved decisions. Unknown languages are not resolved by placeholder copy. Claim rules distinguish unsupported guarantees from verified/user-attested evidence and manual review; the system does not independently prove a claim true or false.

## Salesforce and Agentforce implementation

Five custom objects: Fairgate_Content__c, Fairgate_Consent__c, Fairgate_Audit__c, Fairgate_Finding__c, Fairgate_Approval__c. The content object holds versioned email copy/variants/evidence; standard Campaign is not represented as Marketing Cloud content or journeys.

Permission sets: Fairgate_Reader, Fairgate_Operator, Fairgate_Reviewer; Fairgate_BridgeAccess grants protected principal access. Reviewer/sync permissions are rechecked against Salesforce before privileged actions. Client-supplied reviewer names are ignored in connected mode.

The real External Client App uses S256 PKCE, JWT-based user tokens and the localhost callback. Access/refresh tokens are encrypted server-side; browser cookies contain opaque random session IDs. The deployment uses a public PKCE client, so a consumer secret is not required. Global OAuth metadata and private configuration are ignored by Git.

Writeback requires current matching audit/approval, no blockers, exact org mapping, unchanged remote source fingerprint, a privileged reviewer and explicit server write enablement. Stable external IDs plus an all-or-none composite transaction prevent ordinary duplicates/partial success. Every Salesforce subresponse is checked; failures remain failures locally. No Campaign activation or delivery fields are written.

The seven deployed Apex invocables support GetCampaign, RunAudit, GetAuditStatus, ExplainFindings, GetRemediation, CompareVersions and CheckEligibility. Apex enforces custom permission and USER_MODE Campaign access. The machine bridge exposes no editing, applying, approval, consent change, export, reset or sending action.

Agent Script plus retrieved Bot/BotVersion/GenAiPlannerBundle metadata is in `salesforce/force-app/main/default`. Actual version-2 conversational checks invoked all five read/recommendation actions; real audit execution/status also have conversational evidence. See `docs/verification.md` and sanitized `docs/evidence/` for exact versions/results.

Live testing found a chat/callback lock conflict and inaccurate model claims. The lock is now released around external calls while a persisted sending state blocks concurrent messages. Agent instructions explicitly require the appropriate data action, prohibit summing overlapping affected counts, and distinguish proposals from applied changes. Actual campaign counts/version context are supplied server-side. The UI warns that generated answers can be mistaken. Hard governance rules never consume generated answers as approval authority.

## Screens and APIs

Screens: overview, searchable campaign management/detail, Audit Center, Remediation, Governance, History, Salesforce Integration Center, Agentforce Workspace, Reports & Evidence, Settings, and isolated `/demo`. Connected mode redirects `/demo` to the workspace; no connected reset is exposed.

New integration endpoints include `/api/auth/*`, `/api/integrations/salesforce/{test,campaigns,import,refresh,export}`, `/api/integrations/events`, `/api/agentforce/sessions` and message/history/end operations, `/api/campaigns/{id}/report.pdf`, `/api/campaigns/{id}/evidence.json`, and `/bridge/actions`. The original governance endpoints remain available; `/docs` generates their exact OpenAPI contract.

All overview metrics, activity, findings, comparison data and reports come from persistence. Status becomes Connected only after an actual authenticated Salesforce API success. Chat replies come from Salesforce, never a local scripted fallback. Conversation history is bound to Salesforce user plus org and survives sign-in changes.

## Start and test on this machine

Private `.env` is already configured for connected mode and is not committed.

```bash
# Frontend + backend, after stopping any existing copies on the same ports
.venv/bin/python scripts/dev.py
# Open http://localhost:3001 and sign in through Salesforce
```

To start services separately:

```bash
.venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --no-access-log
npm run dev --prefix frontend
```

For actual agent action calls, two additional terminals:

```bash
.venv/bin/python -m uvicorn scripts.bridge_proxy:app --host 127.0.0.1 --port 8001 --no-access-log
.tools/bin/cloudflared tunnel --url http://127.0.0.1:8001 --no-autoupdate
# Configure the HTTPS origin printed by the tunnel, once per new hostname:
.venv/bin/python scripts/configure_bridge.py --url https://YOUR-ACTUAL-HOST.trycloudflare.com
```

Only the restricted proxy is exposed. Main API, database, browser UI and administrative endpoints stay local. Cloudflare is a free temporary development tunnel; its hostname changes on restart. A checksum-verified official Linux cloudflared package is installed under ignored `.tools/`. The SSH fallback `scripts/bridge_tunnel.py` verifies localhost.run's published host key and updates the credential after domain rotation.

```bash
# Isolated synthetic demo; stop connected service ports first
APP_MODE=demo DATABASE_URL=sqlite:///./backend/fairgate.db .venv/bin/python scripts/dev.py
# Backend tests use a temporary isolated SQLite database
.venv/bin/python -m pytest backend/tests -q
npm run build --prefix frontend
# Browser tests require the isolated demo, never the connected database
.venv/bin/python scripts/browser_smoke.py
.venv/bin/python scripts/enterprise_smoke.py
# Actual read-only Salesforce object verification
.venv/bin/python scripts/verify_live.py --target-org fairgate-dev
```

For a fresh checkout, install `backend/requirements.txt`, `backend/requirements-dev.txt`, frontend dependencies and Salesforce CLI, then follow `docs/salesforce.md` and `docs/agentforce.md`. The local sf wrapper selects installed Node 22 when needed. Personal Salesforce login, CAPTCHA and MFA remain official browser interactions; never send secrets or codes through chat.

## Verification and evidence

81 backend tests pass; TypeScript/Vite production build passes. Original and enterprise Chrome/demo suites pass without page errors, including all 11 routes at 390px. Actual object describes, metadata deployment, two targeted Apex tests, owner OAuth, CRM import, Agent API sessions/action calls, owner human approval, writeback/idempotency and Salesforce read-after-write have executed successfully.

The org's bundled sample Apex tests have unrelated ExperienceController compilation errors. FAIRGATE uses RunSpecifiedTests/FairgateActionsTest and leaves the sample app unchanged. No remote GitHub Actions run is claimed; the workflow is manually triggered to avoid unnecessary free-minute usage.

Automated connected checks use a temporary server-side QA session derived from the owner's completed real OAuth after live identity/permission validation. They are not proof of automated CAPTCHA/MFA/login. The owner completed OAuth and the final human decision interactively. Temporary QA session cookies/tokens remain in memory and are removed afterward.

## Genuine remaining limitations and sensible next work

- Development runtime: one org, shared local workspace, SQLite and one worker. No per-campaign local sharing model, multi-tenancy or durable worker queue. Imported data should only be shared among authorized workspace readers.
- Free tunnels require this machine/network to remain running, have no production SLA, and need endpoint refresh after restart. No production deployment is claimed.
- Agentforce responses are probabilistic; they can still be inaccurate. Preserve deterministic gates and substantive human review. New responses/versions should be evaluated against actual action events and stored facts.
- No automatic discovery of “latest campaign” without context/ID. Import/select an authorized campaign first.
- Policy analyzers are transparent prototypes, not comprehensive legal, factual or accessibility certification. Arabic editorial variants need fluent review; PDF Arabic shaping is limited and full JSON is the canonical multilingual evidence.
- Legacy form state has broad types. Refactoring it into fully typed feature modules and adding stronger source-data ACL enforcement would be useful next steps.
- Free org quotas/entitlements are observed rather than guaranteed forever. Do not enable paid plans or another AI API without explicit budget authorization.

Further hardening should focus on campaign-level authorization, durable jobs/concurrency, evaluated Agentforce grounding, stronger service identity/rate limits and Arabic PDF rendering. Preserve the functioning Salesforce vertical slice and its version/consent/approval safeguards.

## Builder connection repair and complete launcher (3 December 2026)

The Builder execution user lacked UserExternalCredential read permission even though BridgePrincipal access was assigned. Human-context tests had administrator access and masked this gap. BridgeAccess now grants the supported read permission; the org rejected View All under the free agent license, so that permission is not granted. A real Agent API conversation running as the dedicated agent successfully retrieved the presenter campaign after deployment.

Use `.venv/bin/python scripts/start.py` for the complete connected runtime. It starts app/API/proxy/tunnel, retries and verifies Salesforce configuration, follows free hostname rotation and cleans up service groups on shutdown. It refuses duplicate launchers and unknown occupied ports. Named Credential URL refreshes no longer overwrite the encrypted bearer token; deliberate rotation requires `configure_bridge.py --rotate-token`. Actual runtime health is recorded in `artifacts/runtime/bridge-status.json`. No org, agent, campaigns or approvals were recreated.
