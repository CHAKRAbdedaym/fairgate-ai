# Verification ledger

Updated 3 December 2026. External success below comes from the authorized free Developer Edition, not HTTP mocks. Original baseline: `c070647`; preserved handoff: `30f60e6`.

## Local automated checks

- Original baseline: 42 backend tests, production build, and original Chrome workflow passed before major changes.
- Current backend suite: **81 passed**, one upstream Starlette/AnyIO deprecation warning. Coverage includes consent, claims, inclusion, scoring, remediation, versions, approval/rejection, stale data, OAuth/PKCE/state, encrypted sessions, CSRF, role revocation, forged reviewer prevention, Salesforce pagination/errors/writeback, source fingerprints, bridge restrictions, Agent API contracts, PDF/JSON, migrations and offline reset.
- Added regression coverage for the live-discovered chat/action lock conflict, parallel-send rejection, conversation ownership across sign-ins, real stored context totals, and connection-health failures.
- TypeScript and Vite production build: passed. React Router 7.18.7; production dependency audit previously found zero vulnerabilities.
- Original real Chrome workflow: passed against an isolated demo backend on ports 3002/8002. Covers 100→70 recipients, risk 100→0, correction selection, re-audit, approval, persistence, CRUD/search, reset, and 390px layout. No page errors.
- Enterprise Chrome checks: passed against the isolated demo. All 11 routes at 390px, mobile navigation, actual PDF/JSON downloads, unavailable integrations, controlled HTTP 503 failures and startup retry. No page errors.
- Tests requiring reset run against a separate synthetic database. The connected database and owner's main draft are preserved.
- CLI 2.146.3 runs using Node 22.22.3. Metadata conversion passed. SQLite is migrated through `0004_conversation_owner`.

## Real Salesforce verification

| Check | Executed result |
| --- | --- |
| Organization | `00DQy000014P0oQMAS`, OrganizationType **Developer Edition**, My Domain `itminds-dev-ed.develop.my.salesforce.com` |
| Authentication | Official CLI browser authorization and owner-completed FAIRGATE OAuth/PKCE login; userinfo/permission-set queries succeeded |
| Objects | Campaign, Contact, CampaignMember and all five FAIRGATE custom objects returned HTTP 200 describes |
| Metadata | Objects/fields/custom permission deployed; Apex and FAIRGATE permission sets deployed |
| Apex tests | `FairgateActionsTest`: 2 passed. Initial RunLocalTests exposed unrelated bundled ExperienceController compilation failures; targeted FAIRGATE tests passed without changing the sample app |
| OAuth application | External Client App deployed with S256 PKCE, JWT user access tokens and public-client settings; callback `http://localhost:3001/api/auth/callback` |
| Human permissions | Real owner assigned FAIRGATE Reviewer; dedicated agent user assigned Operator and restricted credential principal access |
| Synthetic CRM seed | 100 real synthetic Contact, consent and CampaignMember records. 20 denied, 10 unknown, 70 granted; 30 Arabic and 70 French |
| Presenter campaign | Salesforce `701Qy00002VS8MLIA1`, imported as local campaign 1 |
| Isolated live QA campaign | Salesforce `701Qy00002VUxhJIAT`, imported as local campaign 2; uses the same synthetic contacts |
| Actual audit/remediation | Audit 7 risk 100; selected corrections create v2 with 70 recipients; audit 8 risk 0; initial approval attempt correctly blocked |
| Human decision | Owner approved v2 through the application as verified Salesforce user `005Qy00001j8cdZIAQ`; approval 1 references audit 8 |
| Writeback | Actual all-or-none composite saved 6 records: audit, four resolved findings, approval. Repeated request returned idempotent success and did not create duplicates |
| Read-after-write | Salesforce audit `a06Qy00000ZNyIfIAL`, approval `a05Qy00001j90snIAA`, four resolved finding records queried successfully; risk 0, original risk 100, audience 70, version 2 |
| No activation | QA Campaign.IsActive remains **false**; no delivery operation exists |

The org reported 15,000 daily API requests with 14,960 remaining before synthetic seeding. This is an observed org quota, not a promise of future entitlement. No credit card, subscription or paid API was configured.

## Real Agentforce verification

`FAIRGATE Governance Agent`, API name `FairgateGovernance`, ID `0XxQy000003IPsfKAG`, compiled and published in Salesforce. Version 2 activated successfully. A dedicated agent user was provisioned with the required Salesforce agent permission sets.

Actual Agent API sessions, messages and session termination succeeded with `bypassUser=false`. The real agent invoked RunAudit and GetAuditStatus through Apex → protected Named Credential → HTTPS bridge → actual persisted backend audit. Its response identified the calculated 20 opt-outs, 10 missing consent records, unsupported guarantee and 30 missing Arabic preferences, with the persisted audit ID.

The seven invocable actions were also exercised through Salesforce's actual custom-Apex action REST API. This proves their live API/callout boundary; it is separately recorded from conversational selection of each action. The final per-action conversational ledger is in `docs/evidence/live-enterprise-2026-12-03.json` when available.

Early live testing exposed two issues which were corrected: holding the governance lock across an Agent API call caused callback starvation; a free localhost.run tunnel rotated its hostname. The lock is now released during external calls, with a persisted sending state rejecting parallel requests. A verified official Cloudflare quick tunnel now targets only port 8001. Named Credential values are stored encrypted in Salesforce. An SSH fallback supervisor can update the endpoint after rotation.

A model reply also incorrectly inferred audience size and described proposed changes as applied. Version 2 adds explicit action-routing/grounding instructions, and the backend supplies real counts/version context. Agent replies remain generated assistance, with an explicit UI notice. Deterministic policy gates remain authoritative; model text is never used to approve or modify campaigns.

## Browser/auth evidence boundary

Owner OAuth and human approval were completed interactively by the owner. Automated connected API/browser verification uses a short-lived local QA session derived server-side from that completed OAuth identity after fresh real org/permission checks. Tokens/cookies stay in memory, the QA session is removed afterward, and refresh tokens are excluded. This is not a claim that CAPTCHA/MFA/OAuth interaction was browser-automated. No application authentication bypass endpoint exists.

Ignored artifacts include actual API receipts, agent messages/events, screenshots, PDF/JSON exports, database backups and browser result JSON. Sanitized evidence is tracked in `docs/evidence/`. No remote GitHub Actions run is claimed.

## Remaining limits

Free tunnels are temporary development infrastructure, require a running machine/network, and have no production SLA. Full-org sample tests remain broken independently of FAIRGATE. Agent responses can be inaccurate; local policy checks, a genuine human decision and version-safe writeback are the authority. Single-org/shared-workspace access, SQLite/one worker and process-local jobs are prototype constraints. No claim of production security certification or legal compliance is made.

## Resume check on 3 December

After an interrupted runtime stopped the services, the frontend/backend/proxy were restarted. API health returned HTTP 200 in connected mode with delivery disabled. The backend suite again passed 81 tests and the production build passed after bounding the activity list. Cloudflare quick-tunnel provisioning then returned HTTP 429; the free SSH fallback was attempted. Earlier successful live receipts remain evidence of executed functionality, not a guarantee of present tunnel availability. Owner OAuth sessions expire after eight hours and may require signing in again.

The resumed SSH fallback successfully updated the Salesforce Named Credential. An actual FairgateGetCampaign call through Salesforce → Named Credential → SSH bridge → persisted backend returned HTTP 200 and success=true. All three local services are running; a new owner browser sign-in may be required after session expiration.

## Agentforce Builder repair — 3 December 2026

Reproduced an action failure under the dedicated agent execution identity while human-admin Get Campaign succeeded. The agent had zero UserExternalCredential object grants. Deployed Read access in the existing Fairgate_BridgeAccess permission set (View All was rejected by the free license and is not granted). A real Agent API session with bypassUser=true then returned the presenter's actual subject and 70 recipients. No org or agent was recreated.

All seven existing Apex invocables subsequently passed against campaign 701Qy00002VS8MLIA1, including an actual persisted audit. Approved QA campaign v2 and approval 1 were preserved. Backend: 81 passed; frontend production build passed. New complete launcher passed full stop/restart, automatically configured a new public hostname and verified Salesforce Get Campaign. Duplicate launch rejection was exercised. Sanitized receipts: docs/evidence/builder-repair-2026-12-03.json. Free tunnels remain temporary infrastructure, with network outages and brief rotation cutovers possible; the supervisor retries and reports actual readiness.
