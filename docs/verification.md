# Verification ledger — enterprise development branch

Date: 2 December 2026. These categories distinguish executed local checks from external work that is still blocked. Baseline implementation was commit `c070647`; preserved handoff baseline is `30f60e6`.

## Original baseline, executed before implementation

- Backend: **42 passed**, one upstream Starlette/AnyIO deprecation warning.
- TypeScript + Vite build: **passed**.
- Original real Chrome/local-backend workflow: **passed**, no JavaScript page errors.
- No Salesforce authorization or configured credentials were found. Initial CLI was absent; the installed CLI later confirmed zero authenticated orgs.

## Enterprise implementation, executed locally

- Backend: **77 passed**, one upstream Starlette/AnyIO warning. Includes original policy/version/remediation workflow and new encrypted sessions, PKCE/state binding, CSRF, role denial, revoked review permission, forged reviewer rejection, consent mapping, CRM import/refresh, pagination, source-change sync blocking, idempotent and rejected writeback, bridge restrictions, actual saved bridge findings, mocked Agent API contract/history/failure behavior, PDF/JSON evidence, non-destructive migrations, unknown-language placeholder prevention, and shared-contact invalidation.
- TypeScript + Vite production build: **passed** after frontend refactor. React Router was upgraded to patched 7.18.7; production dependency audit reports zero vulnerabilities. Relevant checks were repeated after the change.
- Original full Chrome journey against the changed UI and actual local backend: **passed** after updating the overview/integration selectors for the new UI. Calculated audience 100→70, score 100→0, human approval, reload persistence, campaign creation/edit/search and reset all work.
- Enterprise Chrome checks against the actual local backend: **passed**. Agentforce unavailable state is truthful; unconfigured CRM operations are disabled; PDF and JSON downloads contain real persisted data; all 11 routes fit a 390px viewport; mobile navigation works. One explicit HTTP 503 transport injection verifies the UI error state. No uncaught JavaScript errors.
- SQLite: existing database backed up to ignored `artifacts/backups/pre-enterprise.db`; startup migration preserved the known legacy schema and created enterprise tables. A dedicated regression test verifies preserved legacy data.
- Salesforce CLI **2.146.3**, Node **22.22.3**: version and org-list commands executed. Node 20 failed on a CLI dependency; the wrapper now selects the installed Node 22 binary.
- Salesforce DX source-to-metadata conversion: **passed**, no warnings. XML files parsed successfully. This is packaging validation only, not Apex compilation or org deployment.

Ignored artifacts: `artifacts/browser-results.json`, `artifacts/enterprise-browser-results.json`, screenshots, browser PDF/JSON downloads and database backups. Baseline facts are tracked in `docs/evidence/baseline-2026-12-02.json`.

## Mocked external integration tests

Salesforce/Agentforce transports in unit tests are explicitly mocked. They verify request/response contracts, authorization boundaries and safe failure behavior, not a real connection. Locally generated data remains synthetic.

## Live Salesforce and Agentforce: not verified

| Check | State | Evidence/blocker |
| --- | --- | --- |
| Free Developer Edition account | Pending signup/verification | User reports account creation in regular Chrome; Developer Edition org/domain and authorization still require verification |
| Authenticated org access | Blocked | CLI org list returned zero authenticated organizations; first official browser login attempt ended with SOCKET_TIMEOUT |
| Live Apex deployment/tests | Not executed | Requires authorized development org |
| Agent Script compilation | Blocked | CLI returns `NamedOrgNotFoundError`: no authorization information for `fairgate-dev` |
| Agent publication/activation | Not executed | Needs successful compile, permissions and org entitlements |
| Actual Agent API session/reply | Not executed | No activated configured agent or authorized user token |
| HTTPS bridge + Named Credential | Not connected | Requires org and protected credential setup |
| Real CRM import and approved writeback | Not executed | Needs authorized org, metadata and human OAuth session |
| Free quotas/Agent API entitlement in this org | Unknown | No org is accessible; do not mislabel this as a verified free-tier restriction |
| Remote CI | Not executed | Manually triggered workflow added; no Actions run claimed |

The read-only `scripts/verify_live.py` exits with a clear blocker when authorization is absent. No external integration is marked complete from source or mocks. No marketing messages have been sent and no delivery adapter exists.

## Conditions for closing live acceptance criteria

Complete official account verification and CLI authorization, deploy and test metadata, configure ECA/Named Credentials and the restricted HTTPS edge, import the synthetic actual CRM records, execute the seven required actions through the real activated agent, approve under a real reviewer identity, synchronize evidence, and inspect resulting Salesforce records. Record sanitized actual IDs/timestamps/results only; do not capture passwords, tokens or verification codes.
