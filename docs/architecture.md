# FAIRGATE architecture — enterprise development branch

FAIRGATE retains React, FastAPI, SQLAlchemy and SQLite. It adds Salesforce user OAuth, explicit role checks, versioned CRM mappings, a real Agent API client boundary, restricted Apex actions and exportable evidence. Local behavior is executed and tested; live Salesforce/Agentforce behavior remains unverified until the user authorizes a Developer Edition.

## Application layers

- `frontend/src/App.tsx`: React Router, enterprise shell, navigation and authenticated route boundary.
- `frontend/src/api/`: typed data contracts, a shared fetch client, CSRF headers and timeouts.
- `frontend/src/context/`: authenticated identity, server settings and selected campaign.
- `frontend/src/pages/`: overview, preserved governance workflow, integration center, Agentforce, reports and settings.
- `frontend/src/components/`: reusable UI, focus handling, audit display, source refresh controls.
- `backend/app/main.py`: compatible governance API, background audit pipeline, startup and dependency wiring.
- `engine.py` / `services.py`: preserved deterministic policy logic, remediation, snapshots, versions and gates.
- `auth.py`: code + PKCE OAuth, browser state, encrypted sessions, CSRF and permission-set mapping.
- `salesforce.py` / `connected.py`: user-scoped Salesforce calls, import/refresh, conservative evidence mapping, source integrity and approved-only writeback.
- `agentforce.py`: real Salesforce Agent API sessions/messages with persisted ownership and actual response payloads. No generated fallback responses.
- `bridge.py`: seven restricted machine actions, mounted separately from browser routes. `scripts/bridge_proxy.py` is the only permitted tunnel target.
- `evidence.py`: generated PDF and full structured JSON from stored records.
- `backend/alembic/`: frozen SQLite migrations; safe adoption of the known legacy schema.

The retained workflow component still uses some broad internal row types. New integration pages and API contracts are typed; a complete conversion of legacy form state is future maintenance work, not a claim of full static type coverage.

## Persistence

Original models are preserved: Campaign, Contact, CampaignRecipient, CampaignRevision, Audit, AuditFinding, RemediationProposal, Approval and AuditEvent. Enterprise tables add AuthSession, OAuthState, SalesforceMapping, ConsentEvidence, IntegrationEvent, SyncOperation, AgentConversation and AgentMessage.

Demo seeding/reset remain available only in demo mode. Connected startup requires an explicitly configured connected database and authorized organization; no synthetic records are automatically created there. Explicit Salesforce synthetic seeding is a separate CLI operation against a confirmed Developer Edition.

Migration 0001 freezes the legacy schema; 0002 adds enterprise tables; 0003 permits distinct Salesforce Contacts with the same email without losing campaign membership; 0004 binds conversation history to a Salesforce user across sign-ins. Startup stamps only a recognized, compatible legacy schema and applies migrations without dropping records. Unknown schemas fail closed. SQLite remains the supported runtime. PostgreSQL is not introduced; a move would require dialect-independent migrations, concurrency testing, and adapted deployment settings.

## Pipeline and governance

Audits persist a versioned full data snapshot, return HTTP 202, and run Consent Guardian, Claim Verifier, Inclusion Auditor, Remediation Coordinator and Governance Gate sequentially in a FastAPI background task. Stages are deterministic software components; Agentforce is the separate conversational AI system. Waiting/running/completed/failed states and events are real persisted execution state. Fast executions may finish between polls. Interrupted jobs fail safely on restart.

Risk = min(100, 35×critical + 25×high + 10×medium + 5×low). Informational findings contribute 0. The main baseline is 105 raw points capped at 100. Scores are per finding, not per affected recipient; they are internal indicators, not certifications.

Consent requires explicit affirmative email permission; unknown is never granted. Opt-out wins. Channel mismatch blocks. Claim rules detect supported patterns across subject/copy/variants. Supplied verified evidence is user-attested, not independently fact-checked. Missing/unverified high-risk guarantees block. Inclusion compares recorded language preferences, checks missing image alt attributes and flags long sentences. Unknown languages cannot be cleared by generating placeholder variants.

Corrections are explicit, individually selected, persisted and applied as a new revision. Prior snapshots stay intact. Re-audit evaluates the actual corrected data. Human decisions require the latest completed audit of the exact current snapshot/version and no blockers, independently of numeric risk. Connected reviewers are identified by verified Salesforce IDs, not client-supplied names. Language variants require explicit human-review confirmation.

Edits, restore, re-audit and relevant CRM refreshes invalidate prior decisions. Refreshing shared contact permissions also revises affected local campaigns. External writeback re-reads the original Salesforce bundle; changed content, audience or consent requires refresh, re-audit and reapproval. Governance evidence is upserted with stable external keys in one all-or-none composite request. Rejected/uncertain results never become local successful sync records. This is not a cross-database distributed transaction.

## Integration boundary

Salesforce user OAuth performs human identity and CRUD/FLS/sharing-aware CRM access. Agent API calls use the authorized user token with `bypassUser=false`; JWT-based user tokens and correct ECA scopes must be enabled in the org. Apex actions enforce the custom permission and USER_MODE Campaign access before a callout to the restricted bridge. The bridge has no approval, edit, recipient mutation or delivery action.

The optional bridge edge exposes only POST `/actions` through a secure HTTPS development tunnel, authenticated using a server-side Named/External Credential token. Browser APIs, demo reset, OAuth callbacks and the database are never tunnel targets.

## Reliability limits

One backend worker is required: the mutation lock is process-local. FastAPI background tasks are not a durable job queue. Metadata source conversion and mocked API contracts are locally tested, but Apex execution, agent compilation/publication, quotas and real-org synchronization cannot be called verified before authenticated live tests. Read `security.md` for workspace-level access and production limitations. No message delivery or activation capability exists.
