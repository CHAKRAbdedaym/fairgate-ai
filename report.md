# FAIRGATE AI — Enterprise Development Handoff

**Updated:** 2 December 2026
**Team:** IT-Minds · Deloitte Salesforce Hackathon PFE FY27
**Repository:** https://github.com/CHAKRAbdedaym/fairgate-ai
**Implementation branch:** `feature/fairgate-salesforce-agentforce-enterprise`

## 1. Executive state

FAIRGATE audits marketing campaigns before activation. The local application and complete deterministic audit/remediation/human-review journey work. This branch adds a light enterprise workspace, authentication and authorization code, CRM import/refresh/writeback services, Agent API proxy/chat UI, Salesforce DX metadata, seven Apex actions, schema migrations and PDF/JSON evidence.

**Important:** the enterprise platform is not yet live-integrated end to end. No authorized Salesforce org is available, no Apex/agent deployment has been successfully executed, and no real Agentforce response or approved evidence writeback has been verified. Those acceptance criteria remain open. Do not equate source files, metadata conversion or mocked tests with a connected Salesforce organization.

The original implementation was commit `c070647`. Its previous detailed report was preserved in commit `30f60e6` before changes. Existing code was retained and refactored rather than replaced with a UI-only rewrite.

## 2. Working product behavior

```text
Campaign → Audit → Explainable findings → Selected corrections
→ New draft version → Re-audit → Human review → Approved for activation
```

Approval does not activate Salesforce Campaigns, send email or invoke Marketing Cloud. No delivery or activation endpoint exists.

The demonstration remains “Digital Future Morocco 2027”, from fictional Digital Future Academy. Its 100 synthetic contacts have 20 email opt-outs, 10 missing-consent records and 70 explicit eligible contacts. Thirty prefer Arabic and seventy French; permission/language groups overlap. The original message contains an unsupported “100% guaranteed employment after graduation” claim and lacks Arabic copy.

Actual stored-data auditing produces four findings and risk 100. Applying the selected exclusions, phrase correction and Arabic editorial template creates v2 with 70 recipients. Re-audit yields risk 0 under the implemented policy rules. A human must inspect and approve the corrected version. All changes, revisions, findings and decisions persist; reset restores the synthetic scenario. Contact permissions are never changed to make a campaign pass.

Secondary synthetic campaigns remain: Skills for Tomorrow, Career Accelerator Launch, and An Accessible Future. Startup/reset actually audit these secondary campaigns while leaving the main campaign ready for demonstration.

## 3. Features and verification levels

| Capability | Implementation state | Verification |
| --- | --- | --- |
| Existing campaign/audit/remediation/review lifecycle | Preserved and working | Backend + real Chrome/local API |
| Light enterprise UI and proper routing | Implemented | Build + desktop/mobile browser |
| Typed API client and modular new screens | Implemented | TypeScript build |
| PDF and structured JSON evidence | Implemented from persisted data | API + actual browser downloads |
| Non-destructive legacy/enterprise migrations | Implemented | Migration regression test and local DB upgrade |
| Salesforce user OAuth + PKCE, encrypted server sessions, CSRF | Implemented | Local/mocked tests; not live OAuth-verified |
| Permission sets and genuine connected reviewer attribution | Implemented | Role/revocation/forgery tests; not live org-verified |
| CRM read/import/refresh/content/consent mapping | Implemented | Mock/service tests; not live org-verified |
| Source-safe, idempotent approved evidence writeback | Implemented | Mocked success/rejection/stale-source tests; no real write verified |
| DX objects, fields, permissions and Apex source | Implemented | XML parsing + CLI source conversion; not org compilation/deployment |
| Seven Agentforce action bridges | Implemented | Local stored-result/enum/security checks; Apex runtime pending |
| Agent Script authoring bundle | Implemented source | Real compiler blocked by missing org authorization |
| Agentforce chat sessions/messages | Real Agent API client and UI implemented | Mocked contracts and honest unavailable UI; no real conversation |
| Public HTTPS development bridge | Restricted proxy implemented | No tunnel or Named Credential connected yet |
| Remote CI | Manual workflow provided | No remote run claimed |

## 4. Technology and structure

React 19, TypeScript, Vite, Tailwind CSS, Lucide, Recharts and React Router on the frontend. Python/FastAPI, Pydantic, SQLAlchemy and SQLite on the backend, with HTTPX, cryptography/Fernet, Alembic and ReportLab. Tests use pytest, FastAPI TestClient, controlled HTTP mocks, Playwright and actual Chrome. No paid AI API, subscription, Docker, Redis, Kafka, Kubernetes or unnecessary microservices are required.

Key source organization:

```text
backend/app/
  main.py          Existing governance API, startup, pipeline and dependency wiring
  engine.py        Deterministic findings, scoring and remediation
  services.py      Snapshots, versions, approval gates and serialization
  models.py        Existing and enterprise persistent records
  schemas.py       Validated mutation contracts
  auth.py          User OAuth/PKCE, encrypted sessions, CSRF and roles
  config.py        Connected-mode startup checks and secret-free settings
  salesforce.py    User-scoped CRM client, mappings and writeback
  connected.py     Authenticated integration endpoints
  agentforce.py    Actual Agent API session/message proxy
  bridge.py        Seven restricted machine actions
  evidence.py      Persisted-data PDF/JSON downloads
  migrations.py    Safe legacy adoption and Alembic upgrade
backend/alembic/   Frozen SQLite revisions 0001–0003
frontend/src/
  App.tsx         Enterprise shell, React Router and authenticated route boundary
  api/            Typed DTOs and shared fetch/CSRF client
  context/        Identity, settings and selected campaign
  components/     UI, accessible focus handling, audit displays, CRM refresh
  pages/          Overview, governance workflow, integrations, Agentforce, reports, settings
salesforce/
  sfdx-project.json
  force-app/main/default/
    objects/             Versioned content, consent and governance metadata
    permissionsets/      Reader, Operator and Reviewer
    customPermissions/   Restricted agent-action permission
    classes/             Seven invocables, shared helper and Apex test source
    aiAuthoringBundles/  FAIRGATE Governance Agent source
scripts/
  dev.py                  Combined local launcher
  configure.py            Private local connected configuration
  sf.sh                   CLI wrapper with compatible Node selection
  deploy_salesforce.sh    Reproducible deployment commands
  seed_salesforce.py      Explicit synthetic seed, Developer Edition only
  verify_live.py          Actual read-only org verification; fails if unauthorized
  bridge_proxy.py         Narrow optional HTTPS-edge target
  browser_smoke.py         Complete original workflow browser regression
  enterprise_smoke.py      New screens, exports, responsive and error-state checks
```

The preserved governance component still contains some broad internal row/form types. New pages/API DTOs are typed and presentation helpers are extracted; a total conversion of legacy dynamic form state is not claimed.

## 5. Persistent entities

Original records remain: Campaign, Contact, CampaignRecipient, CampaignRevision, Audit, AuditFinding, RemediationProposal, Approval and AuditEvent. Campaigns retain original snapshots, versions, variants, supplied evidence and optional external IDs. Audits retain the exact data/version snapshot, real stage states, findings and a unique execution token.

New records:

- **AuthSession:** hashed opaque cookie ID, encrypted tokens, org/user identity, permissions, CSRF value and expiry.
- **OAuthState:** encrypted PKCE verifier, one-time state and expiry.
- **SalesforceMapping:** org/campaign IDs, source modification/content version, canonical fingerprint and sync status.
- **ConsentEvidence:** channel/state/source/time/reference and Salesforce record identity.
- **IntegrationEvent:** actual external operations, outcomes and actors.
- **SyncOperation:** stable idempotency identity, approval reference and sync outcome.
- **AgentConversation / AgentMessage:** session ownership, actual external session, consumed sequence and real response history.

Migrations do not delete known legacy records. The original demo DB was backed up before upgrade. Connected mode requires a separate database and one authorized org; no automatic synthetic seeding occurs there. SQLite and a single backend worker remain the supported runtime.

## 6. Governance policy remains deterministic

1. **Consent Guardian:** explicit stored permission is required; denied and unknown states block; email permission never grants SMS authorization.
2. **Claim Verifier:** transparent patterns inspect subject/body/variants. Missing evidence blocks supported guarantee patterns; references without verification require review. Evidence marked verified is user-attested, not independently fact-checked.
3. **Inclusion Auditor:** actual language preferences versus declared copy variants; missing image alt attributes; simple sentence-length heuristic. Unknown language cannot be cleared with a placeholder variant.
4. **Remediation Coordinator:** computed exclusions, phrase substitutions, editorial language templates and explicit accessibility proposals. No silent application.
5. **Governance Gate:** latest completed audit, exact current snapshot/version, no unresolved blocking findings, independent human decision and required language-review confirmation.

Risk = min(100, 35×critical + 25×high + 10×medium + 5×low), with informational findings contributing 0. The main campaign initially contributes 105 raw points, capped at 100. Contributions are per finding, not per contact.

A score is an internal prototype indicator, not a compliance certification or proof that text is true. Agentforce cannot override these rules. The core stages are software functions, not five LLM agents. Optional semantic analysis beyond Agentforce is not added.

Edits, restoring revisions, new audits and relevant CRM changes invalidate previous approval. Shared-contact permission refreshes also revise affected local campaigns. Approval is attributed to the actual Salesforce user ID in connected mode; client-supplied names are ignored. Application history is not cryptographically immutable.

## 7. Authentication and security model

Connected mode implements user authorization-code OAuth with S256 PKCE, browser-bound one-time state, verified Salesforce userinfo, exact domain/org matching, server-side encrypted tokens, opaque HttpOnly/SameSite cookies, CSRF/origin checks and eight-hour local sessions. Refresh tokens renew API access. Logout attempts revocation and removes the session. HTTPS deployment requires Secure cookies. Expired session/state data is pruned at startup.

The application resolves explicit permission-set assignments:

- Reader: local reads.
- Operator: audit, edit imported drafts, import/refresh and Agentforce interaction.
- Reviewer: operator capabilities plus human decisions and approved evidence sync.

Review/sync re-check remote permission assignments before executing. Salesforce still enforces remote object/field/record access. This is a single-org shared workspace: authorized local readers can inspect previously imported workspace data. Per-campaign local ACLs and multi-tenant isolation are not implemented. Read `docs/security.md` before any broader deployment.

The optional tunnel edge exposes only POST `/actions` through a narrow proxy, not the main API. Its long protected token is stored in Salesforce Named/External Credentials and local private server configuration. Apex checks the real execution user's Campaign access and agent-action permission. Administrative, reset, review, edit and export routes are absent from the bridge.

## 8. Salesforce mapping and writeback

Standard Campaign records supply identity/context, not complete marketing content or Marketing Cloud Journeys. Versioned copy comes from `Fairgate_Content__c`; source consent comes from `Fairgate_Consent__c` plus Contact opt-out. An opt-out always wins. False opt-out alone is unknown. Affirmative permission requires a current granted email record with source/time/evidence. Leads and unconfigured language data are not invented.

The Integration Center supports actual API health/permissions checks, readable campaign selection, explicit import and expected-version refresh. Duplicate imports are prevented. Connected campaigns originate in CRM; standalone local campaign creation remains a demo feature. Refresh keeps earlier local versions and invalidates stale review.

Writeback requires authorized human sync, server write enablement, current matching audit/approval, no blockers, correct org mapping and a fresh unchanged CRM source fingerprint. Stable external IDs and all-or-none composite requests prevent ordinary duplicates and partial success. Rejected/uncertain operations never become local successful sync records. Resolved original findings remain exportable even if the approved audit is clean.

Governance objects:

- `Fairgate_Audit__c`: campaign/version, final/original risk, audience and eligible counts, exclusions, policy status, snapshot hash, evidence.
- `Fairgate_Finding__c`: rule/severity, explanation, affected count, evidence and resolved state.
- `Fairgate_Approval__c`: decision, actual reviewer, timestamp, comments and version.

The source supports 25 composite subrequests; larger evidence transactions fail clearly instead of truncating. No Contact permission updates, Campaign activation or Marketing Cloud sends are performed.

## 9. Agentforce architecture and current limit

The intended custom agent is **FAIRGATE Governance Agent**. Its authoring bundle and instructions are in DX source. Seven Apex invocables cover campaign retrieval, audit execution, status, explanation, remediation recommendation, revision comparison and eligibility. They call actual backend actions and return actual stored data. No approve/apply/send tool exists. A missing campaign ID/context prompts for an ID; automatic latest-campaign discovery is not implemented.

The frontend uses the actual Salesforce Agent API through the server. It can start owned sessions, send synchronous messages, persist real responses, show recorded action events and end sessions. User-bound JWT access with `bypassUser=false` is used, subject to ECA setup. Missing configuration, quotas and failures are surfaced honestly; no synthetic fallback reply is generated.

Live Agent Script compilation/publication, active agent identity, ECA scopes, Named Credentials, HTTPS edge and a successful real conversation remain unverified. The installed CLI reports missing org authorization when asked to compile the bundle. This is an authorization/setup blocker, not proven evidence that the free edition cannot support it.

## 10. Screens and API

Screens: Overview; Campaigns and details; AI Audit Center; Remediation; Governance; History with event filtering; Salesforce Integration Center; Agentforce Workspace; Reports & Evidence; Settings; Live Demo. All metric values, histories and downloads come from backend state. The demo preserves the tested correction and approval flow.

Original API contracts remain, including campaigns, audits, remediation, approvals, revisions, history and reset. Added routes include:

```text
GET  /api/auth/session
GET  /api/auth/login
GET  /api/auth/callback
POST /api/auth/logout
GET  /api/settings
GET  /api/integrations/status
POST /api/integrations/salesforce/test
GET  /api/integrations/salesforce/campaigns
POST /api/integrations/salesforce/import/{external_id}
POST /api/integrations/salesforce/refresh/{external_id}?expected_version=...
POST /api/integrations/salesforce/export/{approval_id}
GET  /api/integrations/events
POST /api/agentforce/sessions
GET  /api/agentforce/sessions/{id}
POST /api/agentforce/sessions/{id}/messages
DELETE /api/agentforce/sessions/{id}
GET  /api/campaigns/{id}/eligibility
GET  /api/campaigns/{id}/report.pdf
GET  /api/campaigns/{id}/evidence.json
POST /bridge/actions                 # separately authenticated machine scope
```

Connected reads and mutations are protected server-side. Demo reset is forbidden in connected mode. Generated OpenAPI is available locally at `/docs` and `/openapi.json`.

## 11. Commands

```bash
# Existing local environment:
.venv/bin/python scripts/dev.py
# Fresh dependencies if needed:
.venv/bin/pip install -r backend/requirements.txt
npm ci --prefix frontend
# Unit/API and frontend checks:
.venv/bin/python -m pytest backend/tests -q
npm run build --prefix frontend
# Start services before real local browser checks:
.venv/bin/python scripts/browser_smoke.py
.venv/bin/python scripts/enterprise_smoke.py
# CLI authorization (official browser login; never chat secrets):
scripts/sf.sh org login web --alias fairgate-dev --set-default
# Reproducible DX deployment and explicit synthetic dev-org seed:
scripts/deploy_salesforce.sh fairgate-dev
.venv/bin/python scripts/seed_salesforce.py --target-org fairgate-dev --confirm-synthetic-seed
# Private connected setup and real read-only org evidence:
.venv/bin/python scripts/configure.py
.venv/bin/python scripts/verify_live.py --target-org fairgate-dev
```

Demo URL: `http://127.0.0.1:3001/demo`; API: `http://127.0.0.1:8000`; docs: `/docs`. The combined launcher picks available ports in demo mode, but connected ports must match OAuth/tunnel configuration. No server is assumed to remain running after a verification session.

## 12. Executed checks and outstanding work

Baseline: 42 tests, build and original Chrome journey passed before major changes. Enterprise checks currently record **77 passing backend tests**, production build and two passing real-Chrome/local-service journeys. Enterprise browser tests cover all 11 routes at 390px, truthful unavailable integrations, evidence downloads and an explicitly injected HTTP error. CLI 2.146.3 works under Node 22.22.3; source-to-metadata conversion and XML parsing pass. The router was upgraded to patched 7.18.7; the production dependency audit reports zero vulnerabilities.

External integrations in tests are clearly mocked; no mocked result proves a live org. See `docs/verification.md` and tracked evidence for current test results and exact blockers.

Remaining live acceptance work:

1. Confirm that the user’s reported new account includes a Developer Edition org, identify its domain, and complete CLI authorization.
2. Check actual free entitlements, API usage, Agent API availability and user permissions.
3. Deploy/compile/test the Apex/DX source; resolve actual org validation output.
4. Configure ECA, local secrets, human OAuth, Named/External Credential and restricted HTTPS edge.
5. Validate/publish/activate the custom agent and set its real ID.
6. Seed/import the actual synthetic Salesforce campaign, invoke the real agent/actions, manually correct/re-audit/approve, sync evidence and inspect Salesforce records.
7. Record real sanitized verification evidence before closing those criteria.

No paid subscription, card, paid external model or billable hosting is authorized. No free-tier inability is claimed without inspecting the actual org.

## 13. Context for the next assistant

Continue from this implementation branch; preserve the working local workflow and tests. Read `README.md`, `docs/security.md`, `docs/salesforce.md`, `docs/agentforce.md` and `docs/verification.md`. Do not rebuild from scratch or describe an unconnected adapter as a live integration. Account signup/authorization is the current external dependency; handle all implementable code and metadata work automatically, while leaving passwords, verification codes, CAPTCHA, MFA and personal consent in the user's official browser flow. Preserve deterministic gates, real reviewer identity, version integrity, clear uncertainty and the no-message-sending invariant. Private GitHub access may be unavailable in another ChatGPT session; request relevant source files when needed rather than inventing them.
