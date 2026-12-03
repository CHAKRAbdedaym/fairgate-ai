# FAIRGATE security boundary

## Two isolated operating modes

Demo mode is local-only, synthetic and intentionally uses a simulated reviewer. Connected mode requires a separately named `fairgate-connected` database, an exact Salesforce organization ID, an approved My Domain, a local encryption key and a real user OAuth session. Startup rejects missing connected configuration and wildcard CORS. There is no multi-tenant service: one authorized org per connected database/deployment.

Connected API reads require a session. Mutations require an opaque HttpOnly SameSite=Lax session cookie, an origin permitted by server configuration and a server-issued CSRF header. Production HTTPS configuration must enable Secure cookies. Use `localhost` consistently in local URLs and the callback; localhost and 127.0.0.1 are different cookie hosts. Connected mode does not silently move ports, because OAuth callbacks and bridge forwarding must remain exact.

OAuth uses authorization code + S256 PKCE, a browser-bound one-time state cookie, ten-minute state expiration, exact org/instance checks, and a server-side userinfo check. Tokens are Fernet-encrypted in SQLite. Only a SHA256 digest of the random session cookie is stored as the session primary key. Sessions expire after eight hours; token renewal uses the refresh token, and logout attempts revocation and always removes the local session. No Salesforce access/refresh token is returned to the browser. The standard short-lived OAuth authorization code necessarily arrives at the callback URL; the launcher disables access logging so the callback query is not logged. Do not enable raw request/body logging around authentication.

## Permissions

- `Fairgate_Reader`: local read access after OAuth; source CRM reads remain subject to Salesforce CRUD/FLS/sharing.
- `Fairgate_Operator`: import/refresh, campaign draft editing, audits, remediation and Agentforce interaction.
- `Fairgate_Reviewer`: operator capabilities plus human review and explicitly enabled evidence writeback.

Permissions are derived from the actual user's Salesforce permission-set assignments. Review and sync re-check assignments through Salesforce before executing privileged operations. Reviewer names supplied by a connected-mode client are ignored; records use the verified Salesforce user ID. Agentforce actions cannot invoke approve/reject or apply corrections. The application does not edit Contact consent or CampaignMember records during remediation.

The application relies on Salesforce to enforce remote object/field/record access, and locally restricts operations by its role map. Once an authorized user has imported a campaign into this single-org workspace, authenticated local readers can inspect the workspace's stored campaigns. Per-campaign local ACLs and multi-team/tenant isolation are not implemented; do not deploy to users who should not share imported workspace data. Review/source access patterns with the actual org before broader use.

## Bridge

Only `scripts.bridge_proxy:app`, bound to loopback, is an approved target for an optional HTTPS development tunnel. It exposes one POST `/actions` route with a 4KB limit and forwards only to `/bridge/actions` on the internal API. All other public paths are 404. The bridge validates a long server-configured bearer token held by a Salesforce Named/External Credential and binds operations to `SALESFORCE_ORG_ID`. Its request enum contains only seven audit/read/recommendation operations. It cannot reset, edit, approve, export or deliver campaigns. Apex additionally checks the real execution user's Campaign access with USER_MODE and the `Fairgate_Agent_Actions` custom permission.

Never tunnel the main API or Vite port. The bridge token is privileged for its restricted action set; rotate it when the tunnel is retired or if exposed. This is a development bridge, not production service-to-service identity federation. Production should replace static credentials with managed short-lived identities, structured rate limits and monitoring.

## Persistence and synchronization

Alembic upgrades preserve the known legacy SQLite schema; a backup is recommended and was taken before the local upgrade. New frozen migrations create enterprise tables without deleting prior campaigns. The process-level lock is designed for one worker. It is not a multi-process lock or a durable distributed task queue. Restarted interrupted audits fail safely and must be requested again.

Writeback requires an authenticated authorized reviewer, a current matching audit and approval, no blocking findings, the original authorized org mapping, a fresh Salesforce source fingerprint, and server write enablement. The operation uses stable external identifiers and an all-or-none Salesforce composite transaction; every result must succeed before success is recorded. Network timeouts can leave an unknown external outcome, so repeat requests use the same identifiers. This is not a distributed transaction across SQLite and Salesforce. Source data may change after the last check; no actual messages or activations occur here. More extensive locking/compensating policies are required before downstream delivery integration.

No secrets belong in Git, browser bundles, reports, screenshots or logs. `.env`, private key files, Salesforce CLI caches, runtime databases and retrieved global ECA OAuth metadata are ignored. `scripts/configure.py` writes local configuration with mode 0600. Rotate/back up the encryption key through a secure channel; losing it invalidates stored sessions.

## Additional limits

History is application history, not cryptographically immutable storage. Evidence exports can contain campaign/contact data and require authenticated reads in connected mode. JSON exports preserve full multilingual source; PDF output does not certify translation quality. Consent, claim and accessibility rules are prototype checks, not legal advice or certification. OAuth, Apex, ECA permissions and the bridge have local/mock tests and live Developer Edition evidence. This is not an independent production security audit; broader deployment still requires security review.

PDF reports currently use standard ReportLab font/layout handling rather than a full Arabic shaping pipeline. The structured JSON export is the canonical full multilingual evidence source; Arabic-heavy PDF presentation needs additional rendering work before publication-quality claims.

Agent message requests persist a sending state and release the governance lock during external calls, so tool callbacks can execute. Concurrent messages and ending an in-flight conversation are rejected. Conversation history is bound to Salesforce user and org, surviving a fresh login without exposing another user's history. Generated answers are explicitly advisory; early incorrect model statements are preserved in history and documented in verification, not silently replaced.
