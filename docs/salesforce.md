# Salesforce Developer Edition integration

## Verified and unverified states

The authorized Developer Edition `00DQy000014P0oQMAS` is connected through official CLI authorization and real user OAuth. Objects, fields, permission sets, Apex and External Client App metadata have deployed successfully. Synthetic CRM import, a real Agentforce agent, owner human approval and actual Salesforce governance writeback have live evidence. See [verification](verification.md); unit HTTP mocks remain a separate test category.

On 2 December 2026 the official [free development environments page](https://developer.salesforce.com/free-trials) offers an ongoing Developer Edition with Agentforce and Data 360. Choose that Developer Edition, not a paid subscription or a time-limited commercial product trial. Salesforce documents a 150 LLM-generation-request/hour Developer Edition limit in [its setup guidance](https://help.salesforce.com/s/articleView?id=xcloud.overview_developer_edition_agentforce_datacloud.htm&language=en_US&type=5). Actual entitlements, API allocations, storage and Agent API availability must be checked inside the newly authorized org; none are assumed unlimited. No billing/card setup is part of this project.

## First-time setup

1. Open https://developer.salesforce.com/signup from the official free Developer Edition link. Complete any CAPTCHA, email verification and password/security setup directly on Salesforce. Never paste passwords or verification codes into chat.
2. After the org opens, authorize it from the repository root:

   ```bash
   scripts/sf.sh org login web --alias fairgate-dev --set-default
   ```

   Use the official browser login/consent page. No password is passed to the CLI. The local wrapper uses Node 22 when available; CLI 2.146.3 was verified under Node 22.22.3. A local CLI can be installed with `npm install --prefix .tools @salesforce/cli`.
3. Confirm the logged-in org is the intended free Developer Edition. Use Setup → My Domain and Setup → Company Information to inspect the domain, organization ID and entitlements.
4. Deploy the reproducible source:

   ```bash
   scripts/deploy_salesforce.sh fairgate-dev
   ```

   The script deploys objects/custom permissions, then Apex and permission sets with tests. It never activates a marketing campaign. The deployment has passed against the authorized live org. It uses RunSpecifiedTests/FairgateActionsTest because unrelated sample-app tests in this org fail to compile. The two FAIRGATE Apex tests pass; the sample app was not changed.
5. Assign the appropriate permission set to the actual human user. For a single-user development demonstration use `Fairgate_Reviewer`:

   ```bash
   scripts/sf.sh org assign permset --name Fairgate_Reviewer --target-org fairgate-dev
   ```

6. Configure an External Client App, then run `.venv/bin/python scripts/configure.py` locally. This writes private `.env` configuration (0600), an encryption key, bridge token, separate database path and fixed callback. It does not ask for a Salesforce password. Start the application and sign in with Salesforce at `/api/auth/login`.

Connected mode uses the `localhost` hostname consistently and does not silently change callback/bridge ports. Free configured ports or explicitly update the ECA/server settings if needed.

## External Client App

Prefer ECA instead of creating a legacy Connected App. In Salesforce Setup → External Client Apps Manager create a local app for FAIRGATE. A secret-free header/settings generator is available:

```bash
.venv/bin/python scripts/generate_eca.py
```

It prompts for an administrator email in the terminal; generated header/OAuth scopes can be deployed after enabling ECA support. The generator also prepares ignored global OAuth settings when absent. Global settings can be deployed alongside header/scopes; an existing retrieved credential file is preserved. The live setup uses public-client PKCE (consumer secret optional and no secret required for refresh), PKCE required, and JWT user tokens. Global ECA metadata can contain secrets and is ignored by Git.

- Callback: `http://localhost:3001/api/auth/callback` for local development; match exactly.
- Authorization code/web server flow with S256 PKCE; keep PKCE enabled. Salesforce rejected an HTTP numeric-loopback callback in live deployment; use `localhost`, not `127.0.0.1`, for this configured callback.
- Scopes: API, refresh/offline, OpenID, chatbot services and Salesforce API Platform.
- Enable JWT-based access tokens for named users for Agent API compatibility.
- Use the human user's permission-aware token; the application uses `bypassUser=false` when starting the agent.
- Enter consumer secret, if required by your ECA flow, only in the local configuration terminal. Never in chat or browser frontend configuration.

Salesforce's [Agent API onboarding](https://developer.salesforce.com/docs/ai/agentforce/guide/agent-api-get-started.html) allows flows producing JWT-based access tokens; its basic example uses client credentials. FAIRGATE uses user authorization for identity and keeps service/client-credentials support in the adapter boundary. Do not disable PKCE for the human login merely to copy a service-flow example.

## Salesforce data mapping

| Object | Mapping |
| --- | --- |
| Campaign | Native identity, name, description, state and modification timestamp |
| Contact | Native ID, name, email, opt-out; custom `Fairgate_Language__c` |
| CampaignMember | Actual Contact campaign membership; Leads are excluded |
| Fairgate_Content__c | Campaign lookup; version; subject; body; primary language; variants/evidence JSON |
| Fairgate_Consent__c | Contact lookup; channel; state; source; recorded time; evidence; external key |
| Fairgate_Audit__c | Campaign/version, risk/policy status, audience/eligibility counts, original risk, exclusions JSON, snapshot hash and evidence JSON |
| Fairgate_Finding__c | Audit lookup; rule; severity; explanation; affected count; evidence JSON; resolved flag |
| Fairgate_Approval__c | Audit lookup; decision; actual reviewer ID; time; comments; version |

All custom objects have auto-number Name fields and unique external keys. Permission sets grant source reads and differentiated governance privileges; the application does not alter CRM contact permission fields during correction. Standard Campaign records are not Marketing Cloud email content or Journeys.

For consent: HasOptedOutOfEmail=true always denies eligibility. False alone is unknown. The latest email consent record grants eligibility only when state=granted and source/time/evidence are present. Explicit denial remains denied; missing or incomplete records remain unknown. Stored local evidence retains the Salesforce consent record identifier. Unsupported channel permissions are never inferred.

## Import, refresh, connection health and writeback

The Integration Center authenticates a user, tests actual API access, inspects object permissions, lists readable campaigns and offers explicit import. Source body/JSON are validated against the same campaign contract as local editing. The mapping retains org/source IDs, content version, source modification time and a canonical fingerprint. Duplicate imports return a conflict. Refresh requires the expected local version and preserves changes in revision history.

Connected campaigns originate in Salesforce imports. Standalone synthetic/local creation remains a demo feature; connected drafts can be edited and corrected after import.

Writeback requires reviewer sync permission, explicit user action, server write enablement, an approved current version, no blockers and unchanged Salesforce source. It includes resolved original findings as evidence even when the final audit is clean. External identifiers make retry idempotent. Composite all-or-none requests are capped at 25 subrequests; larger evidence sets are rejected rather than silently truncated. Never describe a failed/rejected or timed-out composite as synchronized. There is no Campaign activation or messaging update.

## Reproducible synthetic org seed

Only after confirming the authorized org and deployed metadata:

```bash
.venv/bin/python scripts/seed_salesforce.py --target-org fairgate-dev --confirm-synthetic-seed
```

The script checks OrganizationType=Developer Edition and sufficient remaining API allocation, then upserts stable synthetic IDs. It creates 100 contacts, explicit synthetic consent evidence, 30 Arabic/70 French preferences, inactive campaign membership and v1 content with the unsupported guarantee. Twenty recipients are opted out, ten unknown, and seventy explicitly granted. Categories overlap normally. The script prints the Campaign ID and never logs the access token, sends messages or turns on the Campaign. Re-running preserves record identity but intentionally refreshes synthetic permission evidence; any previously imported source must then be refreshed/re-audited before sync.

## Live verification commands

```bash
.venv/bin/python scripts/verify_live.py --target-org fairgate-dev
```

This performs actual read-only describe calls and writes a local evidence artifact. Without CLI authorization it exits with a blocker, not a mocked success. Real agent execution and the full approved-evidence sync must then be demonstrated using the authenticated application; this read-only script does not prove those workflows.
