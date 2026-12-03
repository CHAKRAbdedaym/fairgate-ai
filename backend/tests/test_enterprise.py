"""Enterprise regression tests. External services are mocked, never live-org proof."""

import json, os, time, hashlib
from types import SimpleNamespace
import httpx, pytest
from cryptography.fernet import Fernet
from sqlalchemy import select, delete, create_engine, inspect
from backend.app.db import Session, Base
from backend.app.models import *
from backend.app.auth import digest, seal, unseal, COOKIE, resolve_permissions
from backend.app.salesforce import (
    consent_map,
    import_campaign,
    writeback,
    UserSalesforce,
)
from backend.app.services import snapshot, latest
from backend.app.integrations import ConnectorError, SalesforceAdapter
from backend.app.migrations import upgrade
from .test_workflow import audited, corrected, requested, main

ORG = "00D000000000001AAA"
USER = "005000000000001AAA"
CRM = "701000000000001AAA"


@pytest.fixture()
def encrypted(monkeypatch):
    monkeypatch.setenv("SESSION_ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setenv("SALESFORCE_ORG_ID", ORG)
    monkeypatch.setenv("SALESFORCE_INSTANCE_URL", "https://synthetic.my.salesforce.com")
    monkeypatch.setenv("SALESFORCE_CLIENT_ID", "synthetic-client")
    return monkeypatch


def login(client, monkeypatch, permissions):
    raw = "opaque-test-session"
    with Session() as db:
        s = AuthSession(
            id=digest(raw),
            csrf="csrf-unit-test",
            organization_id=ORG,
            user_id=USER,
            display_name="Synthetic OAuth User",
            permissions=permissions,
            encrypted_tokens=seal(
                {"access_token": "unit-test-only", "refresh_token": "unit-refresh"}
            ),
            expires_at=int(time.time()) + 600,
        )
        db.merge(s)
        db.commit()
    client.cookies.set(COOKIE, raw)
    client.headers["X-CSRF-Token"] = "csrf-unit-test"
    monkeypatch.setenv("APP_MODE", "connected")
    return digest(raw)


def test_tokens_are_encrypted(encrypted):
    value = seal({"access_token": "synthetic-secret-value"})
    assert (
        "synthetic-secret-value" not in value
        and unseal(value)["access_token"] == "synthetic-secret-value"
    )


def test_connected_reads_require_auth(client, encrypted):
    encrypted.setenv("APP_MODE", "connected")
    assert client.get("/api/campaigns").status_code == 403
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/auth/session").json()["authenticated"] is False


def test_session_and_csrf(client, encrypted):
    login(client, encrypted, ["read", "edit"])
    assert client.get("/api/campaigns").status_code == 200
    assert client.get("/api/auth/session").json()["user_id"] == USER
    client.headers.pop("X-CSRF-Token")
    assert (
        client.patch(
            "/api/campaigns/1", json={"expected_version": 1, "subject": "Bad CSRF"}
        ).status_code
        == 403
    )


def test_reader_cannot_edit_review_or_chat(client, encrypted):
    login(client, encrypted, ["read"])
    assert (
        client.patch(
            "/api/campaigns/1", json={"expected_version": 1, "subject": "Unauthorized"}
        ).status_code
        == 403
    )
    assert client.post("/api/agentforce/sessions", json={}).status_code == 403


def test_expired_session_rejected(client, encrypted):
    sid = login(client, encrypted, ["read"])
    with Session() as db:
        db.get(AuthSession, sid).expires_at = 0
        db.commit()
    assert client.get("/api/campaigns").status_code == 403


def test_wrong_org_session_rejected(client, encrypted):
    login(client, encrypted, ["read"])
    encrypted.setenv("SALESFORCE_ORG_ID", "00D000000000002AAA")
    assert client.get("/api/campaigns").status_code == 403


def test_oauth_pkce_and_state_cookie(client, encrypted):
    encrypted.setenv("APP_MODE", "connected")
    response = client.get("/api/auth/login", follow_redirects=False)
    assert response.status_code == 303
    from urllib.parse import urlparse, parse_qs

    values = parse_qs(urlparse(response.headers["location"]).query)
    assert (
        values["code_challenge_method"] == ["S256"]
        and len(values["code_challenge"][0]) == 43
    )
    assert (
        "HttpOnly" in response.headers["set-cookie"]
        and "SameSite=lax" in response.headers["set-cookie"]
    )
    assert (
        client.get("/api/auth/callback?state=invalid&code=invalid").status_code == 403
    )


def test_oauth_callback_rejects_missing_browser_binding(client, encrypted):
    encrypted.setenv("APP_MODE", "connected")
    assert client.get("/api/auth/callback?code=x&state=x").status_code == 403


def test_demo_cannot_connect_agentforce(client):
    r = client.post("/api/agentforce/sessions", json={})
    assert r.status_code == 403 and "isolated connected" in r.json()["detail"]


def test_agent_not_configured_honest(client, encrypted):
    login(client, encrypted, ["read", "chat"])
    encrypted.delenv("AGENTFORCE_AGENT_ID", raising=False)
    assert client.post("/api/agentforce/sessions", json={}).status_code == 503


def test_actual_agent_http_contract_and_message_persistence(client, encrypted):
    from backend.app import agentforce

    encrypted.setenv("AGENTFORCE_AGENT_ID", "0Xx000000000001AAA")
    login(client, encrypted, ["read", "chat"])
    calls = []

    def call(self, method, path, body=None):
        calls.append((method, path, body))
        if path.endswith("/messages"):
            return {
                "messages": [
                    {
                        "type": "Inform",
                        "message": "Mocked Agent API response for unit test only.",
                    }
                ]
            }
        return {"sessionId": "mock-sf-session"}

    encrypted.setattr(agentforce.AgentClient, "call", call)
    r = client.post("/api/agentforce/sessions", json={})
    assert r.status_code == 200, r.text
    id = r.json()["id"]
    assert calls[0][2]["bypassUser"] is False
    r = client.post(
        "/api/agentforce/sessions/" + id + "/messages", json={"text": "Explain policy"}
    )
    assert r.status_code == 200 and len(r.json()["messages"]) == 2
    assert (
        r.json()["messages"][1]["text"]
        == "Mocked Agent API response for unit test only."
    )
    assert calls[1][2]["message"]["sequenceId"] == 1


def test_agent_message_releases_governance_lock_and_blocks_parallel_send(
    client, encrypted
):
    from backend.app import agentforce
    from backend.app.main import LOCK
    from concurrent.futures import ThreadPoolExecutor

    encrypted.setenv("AGENTFORCE_AGENT_ID", "0Xx000000000001AAA")
    login(client, encrypted, ["read", "chat"])

    def call(self, method, path, body=None):
        if path.endswith("/messages"):

            def bridge_thread():
                acquired = LOCK.acquire(timeout=0.5)
                if acquired:
                    LOCK.release()
                return acquired

            with ThreadPoolExecutor(max_workers=1) as pool:
                assert pool.submit(bridge_thread).result(
                    timeout=2
                ), "Agent action callback deadlocked"
            with Session() as db:
                row = db.scalar(
                    select(AgentConversation).where(
                        AgentConversation.external_session_id == "mock-lock-session"
                    )
                )
                assert row.status == "sending"
                conversation_id = row.id
            assert (
                client.post(
                    f"/api/agentforce/sessions/{conversation_id}/messages",
                    json={"text": "parallel"},
                ).status_code
                == 409
            )
            assert (
                client.delete(f"/api/agentforce/sessions/{conversation_id}").status_code
                == 409
            )
            return {"messages": [{"message": "Controlled regression fixture"}]}
        return {"sessionId": "mock-lock-session"}

    encrypted.setattr(agentforce.AgentClient, "call", call)
    conversation_id = client.post("/api/agentforce/sessions", json={}).json()["id"]
    response = client.post(
        f"/api/agentforce/sessions/{conversation_id}/messages", json={"text": "audit"}
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "active"
    assert response.json()["sequence"] == 1


def test_agent_failures_do_not_fabricate_response(client, encrypted):
    from backend.app import agentforce
    from fastapi import HTTPException

    encrypted.setenv("AGENTFORCE_AGENT_ID", "0Xx000000000001AAA")
    sid = login(client, encrypted, ["read", "chat"])
    with Session() as db:
        db.add(
            AgentConversation(
                id="test-conv",
                owner_session=sid,
                organization_id=ORG,
                external_session_id="sf-conv",
                sequence=0,
                status="active",
            )
        )
        db.commit()

    def unavailable(*args, **kwargs):
        raise HTTPException(429, "Agentforce quota reached")

    encrypted.setattr(agentforce.AgentClient, "call", unavailable)
    r = client.post("/api/agentforce/sessions/test-conv/messages", json={"text": "Hi"})
    assert r.status_code == 429
    with Session() as db:
        assert db.get(AgentConversation, "test-conv").status == "failed"
        assert not db.scalar(
            select(AgentMessage).where(
                AgentMessage.conversation_id == "test-conv",
                AgentMessage.role == "assistant",
            )
        )


def test_conversation_owner_enforced(client, encrypted):
    login(client, encrypted, ["read", "chat"])
    with Session() as db:
        db.add(
            AgentConversation(
                id="foreign", owner_session="someone-else", organization_id=ORG
            )
        )
        db.commit()
    assert client.get("/api/agentforce/sessions/foreign").status_code == 404


def test_consent_mapping_requires_affirmative_evidence():
    raw = {"Id": "003000000000001AAA", "HasOptedOutOfEmail": False}
    record = {
        "Id": "a00000000000001AAA",
        "Contact__c": raw["Id"],
        "Channel__c": "email",
        "State__c": "granted",
        "Source__c": "synthetic source",
        "Recorded_At__c": "2026-12-02T00:00:00Z",
        "Evidence__c": "synthetic reference",
    }
    assert consent_map(raw, [])[0] is None
    assert consent_map(raw, [record])[0] is True
    assert consent_map({**raw, "HasOptedOutOfEmail": True}, [record])[0] is False
    assert consent_map(raw, [{**record, "Evidence__c": None}])[0] is None
    assert consent_map(raw, [{**record, "Channel__c": "sms"}])[0] is None


class Source:
    version = "v66.0"

    def campaign(self, id):
        return {
            "Id": CRM,
            "Name": "Synthetic CRM Campaign",
            "Description": "Fictional",
            "LastModifiedDate": "2026-12-02T00:00:00Z",
        }

    def content(self, id):
        return {
            "Id": "a01000000000001AAA",
            "Subject__c": "Workshop",
            "Body__c": "Learn practical skills.",
            "Language__c": "fr",
            "Variants_JSON__c": "{}",
            "Evidence_JSON__c": "[]",
            "Version__c": 1,
        }

    def members(self, id):
        return [
            {
                "Contact": {
                    "Id": "003000000000001AAA",
                    "Name": "Synthetic Contact",
                    "Email": "test@example.invalid",
                    "HasOptedOutOfEmail": False,
                    "Fairgate_Language__c": "fr",
                }
            }
        ]

    def permissions(self, ids):
        return []


def empty_campaigns(db):
    for cls in [
        SyncOperation,
        SalesforceMapping,
        ConsentEvidence,
        AuditEvent,
        Approval,
        RemediationProposal,
        AuditFinding,
        CampaignRevision,
        Audit,
        CampaignRecipient,
        Campaign,
        Contact,
    ]:
        db.execute(delete(cls))
    db.commit()


def test_crm_import_mapping_and_duplicate_prevention(client):
    from fastapi import HTTPException

    with Session() as db:
        empty_campaigns(db)
        s = SimpleNamespace(organization_id=ORG, user_id=USER)
        c = import_campaign(Source(), db, s, CRM)
        assert (
            c.marketing_content == "Learn practical skills."
            and c.recipients[0].marketing_email_consent is None
        )
        assert db.scalar(select(SalesforceMapping)).external_id == CRM
        with pytest.raises(HTTPException) as error:
            import_campaign(Source(), db, s, CRM)
        assert error.value.status_code == 409


def test_crm_bad_content_is_rejected(client):
    from fastapi import HTTPException

    source = Source()
    source.content = lambda id: {
        "Id": "a01000000000001AAA",
        "Body__c": "",
        "Language__c": "fr",
    }
    with Session() as db:
        empty_campaigns(db)
        with pytest.raises(HTTPException) as error:
            import_campaign(
                source, db, SimpleNamespace(organization_id=ORG, user_id=USER), CRM
            )
        assert error.value.status_code == 422


def test_source_refresh_preserves_versions(client):
    with Session() as db:
        empty_campaigns(db)
        s = SimpleNamespace(organization_id=ORG, user_id=USER)
        source = Source()
        c = import_campaign(source, db, s, CRM)
        source.content = lambda id: {
            "Id": "a01000000000001AAA",
            "Subject__c": "Changed",
            "Body__c": "Updated skills program.",
            "Language__c": "fr",
            "Version__c": 2,
        }
        c = import_campaign(source, db, s, CRM, 1)
        assert (
            c.version == 2
            and "Learn practical" in c.original_snapshot["marketing_content"]
        )


def test_salesforce_pagination_uses_actual_next_url(monkeypatch):
    monkeypatch.setenv("SALESFORCE_INSTANCE_URL", "https://synthetic.my.salesforce.com")
    adapter = SalesforceAdapter()
    adapter.token = "unit-test"

    def handler(r):
        return httpx.Response(
            200,
            json=(
                {"records": [{"Id": "second"}], "done": True}
                if r.url.path.endswith("/next-page")
                else {
                    "records": [{"Id": "first"}],
                    "done": False,
                    "nextRecordsUrl": "/services/data/v66.0/query/next-page",
                }
            ),
        )

    adapter.client.close()
    adapter.client = httpx.Client(transport=httpx.MockTransport(handler))
    assert len(adapter.query("SELECT Id FROM Campaign")) == 2
    adapter.close()


def test_live_reviewer_identity_cannot_be_forged(client, encrypted):
    p = requested(client)
    login(client, encrypted, ["read", "review", "sync", "audit"])
    encrypted.setattr(UserSalesforce, "request", lambda *args, **kwargs: {})
    from backend.app import auth

    encrypted.setattr(
        auth, "resolve_permissions", lambda *args: ["read", "review", "sync", "audit"]
    )
    r = client.post(
        f"/api/approvals/{p['id']}/approve",
        json={"reviewer": "FORGED NAME", "language_reviewed": True},
    )
    assert r.status_code == 200 and r.json()["reviewer"] == USER


def test_permission_revocation_blocks_review(client, encrypted):
    p = requested(client)
    login(client, encrypted, ["read", "review"])
    encrypted.setattr(UserSalesforce, "request", lambda *args, **kwargs: {})
    from backend.app import auth

    encrypted.setattr(auth, "resolve_permissions", lambda *args: ["read"])
    assert (
        client.post(
            f"/api/approvals/{p['id']}/approve", json={"language_reviewed": True}
        ).status_code
        == 403
    )


def approved_mapping(client, db):
    p = requested(client)
    client.post(f"/api/approvals/{p['id']}/approve", json={"language_reviewed": True})
    db.expire_all()
    c = db.get(Campaign, p["campaign_id"])
    c.external_id = CRM
    import backend.app.salesforce as sf

    _, fingerprint = sf.source_bundle(Source(), CRM)
    db.add(
        SalesforceMapping(
            campaign_id=c.id,
            organization_id=ORG,
            external_id=CRM,
            source_fingerprint=fingerprint,
        )
    )
    db.commit()
    return p


def test_writeback_is_idempotent_and_includes_resolved_findings(client, monkeypatch):
    monkeypatch.setenv("SALESFORCE_WRITE_ENABLED", "true")
    with Session() as db:
        p = approved_mapping(client, db)
        source = Source()
        calls = []

        def request(*args, **kwargs):
            calls.append(kwargs["json"])
            return {
                "compositeResponse": [
                    {"httpStatusCode": 201} for _ in kwargs["json"]["compositeRequest"]
                ]
            }

        source.request = request
        s = SimpleNamespace(organization_id=ORG, user_id=USER)
        r = writeback(source, db, s, p["id"])
        assert r["stored"] and r["records"] == 6
        assert calls[0]["allOrNone"] and "Resolved__c" in json.dumps(calls)
        assert calls[0]["compositeRequest"][-1]["body"]["Reviewed_At__c"].endswith("Z")
        assert writeback(source, db, s, p["id"])["idempotent"] and len(calls) == 1


def test_rejected_composite_never_records_success(client, monkeypatch):
    monkeypatch.setenv("SALESFORCE_WRITE_ENABLED", "true")
    with Session() as db:
        p = approved_mapping(client, db)
        source = Source()
        source.request = lambda *args, **kwargs: {
            "compositeResponse": [{"httpStatusCode": 400}]
        }
        with pytest.raises(ConnectorError):
            writeback(
                source, db, SimpleNamespace(organization_id=ORG, user_id=USER), p["id"]
            )
        assert db.scalar(select(SyncOperation)).status == "failed"
        assert not db.scalar(
            select(IntegrationEvent).where(
                IntegrationEvent.operation == "writeback",
                IntegrationEvent.status == "succeeded",
            )
        )


def test_changed_crm_consent_blocks_writeback(client, monkeypatch):
    from fastapi import HTTPException

    monkeypatch.setenv("SALESFORCE_WRITE_ENABLED", "true")
    with Session() as db:
        p = approved_mapping(client, db)
        source = Source()
        source.permissions = lambda ids: [{"State__c": "denied"}]
        with pytest.raises(HTTPException) as error:
            writeback(
                source, db, SimpleNamespace(organization_id=ORG, user_id=USER), p["id"]
            )
        assert error.value.status_code == 409


def test_bridge_cannot_expose_approval_or_reset(client, encrypted):
    encrypted.setenv("APP_MODE", "connected")
    encrypted.setenv("AGENT_BRIDGE_TOKEN", "x" * 50)
    body = {"action": "approve", "salesforce_campaign_id": CRM}
    assert (
        client.post(
            "/bridge/actions",
            json=body,
            headers={"Authorization": "Bearer " + "x" * 50},
        ).status_code
        == 422
    )
    assert client.post("/bridge/api/demo/reset").status_code == 404
    assert (
        client.post(
            "/bridge/actions", json={**body, "action": "get_campaign"}
        ).status_code
        == 403
    )


def test_bridge_reads_real_saved_findings(client, encrypted):
    a = audited(client)
    with Session() as db:
        db.add(SalesforceMapping(campaign_id=1, organization_id=ORG, external_id=CRM))
        db.commit()
    encrypted.setenv("APP_MODE", "connected")
    encrypted.setenv("AGENT_BRIDGE_TOKEN", "x" * 50)
    r = client.post(
        "/bridge/actions",
        json={"action": "explain_findings", "salesforce_campaign_id": CRM},
        headers={"Authorization": "Bearer " + "x" * 50},
    )
    assert (
        r.status_code == 200
        and r.json()["result"]["audit_id"] == a["id"]
        and len(r.json()["result"]["findings"]) == 4
    )


def test_evidence_pdf_and_json_use_persisted_results(client):
    a = corrected(client)
    r = client.get("/api/campaigns/1/report.pdf")
    assert r.status_code == 200 and r.content.startswith(b"%PDF")
    data = client.get("/api/campaigns/1/evidence.json").json()
    assert data["audits"][-1]["risk_score"] == 0 and len(data["revisions"]) == 2


def test_non_destructive_migration_from_legacy(tmp_path):
    from alembic import command
    from alembic.config import Config

    engine = create_engine("sqlite:///" + str(tmp_path / "migration.db"))
    cfg = Config("alembic.ini")
    with engine.begin() as connection:
        cfg.attributes["connection"] = connection
        command.upgrade(cfg, "0001_legacy")
        connection.exec_driver_sql(
            "INSERT INTO contacts (id,name,email) VALUES (1,'Preserved synthetic contact','preserved@example.invalid')"
        )
    upgrade(engine)
    with engine.connect() as connection:
        assert (
            connection.exec_driver_sql("SELECT name FROM contacts WHERE id=1").scalar()
            == "Preserved synthetic contact"
        )
    assert "auth_sessions" in inspect(engine).get_table_names()


def test_unknown_language_cannot_be_resolved_by_placeholder(client):
    from backend.app import engine as rules

    c = main(client)
    snap = c["original_snapshot"]
    snap["recipients"] = [
        {**r, "preferred_language": "unknown"} for r in snap["recipients"]
    ]
    findings = rules.inclusion(snap)
    proposal = rules.remediation(snap, findings)
    assert "unknown" not in proposal["proposed_language_variants"]
    assert any(
        f["rule_id"] == "LANG_unknown"
        for f in rules.inclusion(
            {**snap, "language_variants": proposal["proposed_language_variants"]}
        )
    )


def test_refreshing_shared_contact_invalidates_other_campaign(client):
    from backend.app.services import revise

    with Session() as db:
        empty_campaigns(db)
        s = SimpleNamespace(organization_id=ORG, user_id=USER)
        source = Source()
        c = import_campaign(source, db, s, CRM)
        other = Campaign(
            name="Other authorized campaign",
            description="",
            channel="email",
            subject="Skills",
            marketing_content="Learn.",
            target_audience="CRM",
            language="fr",
            language_variants={},
            supporting_evidence=[],
            external_id="701000000000002AAA",
            recipients=list(c.recipients),
        )
        db.add(other)
        db.flush()
        other.original_snapshot = snapshot(other)
        db.add(
            CampaignRevision(campaign_id=other.id, version=1, snapshot=snapshot(other))
        )
        db.commit()
        source.members = lambda id: [
            {
                "Contact": {
                    "Id": "003000000000001AAA",
                    "Name": "Synthetic Contact",
                    "Email": "test@example.invalid",
                    "HasOptedOutOfEmail": True,
                    "Fairgate_Language__c": "fr",
                }
            }
        ]
        import_campaign(source, db, s, CRM, 1)
        db.refresh(other)
        assert (
            other.version == 2 and other.recipients[0].marketing_email_consent is False
        )


def test_user_oauth_refresh_updates_encrypted_tokens(client, encrypted):
    sid = login(client, encrypted, ["read"])
    calls = []
    with Session() as db:
        adapter = UserSalesforce(db.get(AuthSession, sid), db)

        def handle(request):
            calls.append(request)
            if request.url.path.endswith("/token"):
                assert "grant_type=refresh_token" in request.content.decode()
                return httpx.Response(
                    200,
                    json={
                        "access_token": "renewed-unit-token",
                        "instance_url": "https://synthetic.my.salesforce.com",
                    },
                )
            return (
                httpx.Response(200, json={"DailyApiRequests": {"Remaining": 100}})
                if request.headers.get("Authorization") == "Bearer renewed-unit-token"
                else httpx.Response(401, json={})
            )

        adapter.client.close()
        adapter.client = httpx.Client(transport=httpx.MockTransport(handle))
        assert (
            adapter.request("GET", "/services/data/v66.0/limits")["DailyApiRequests"][
                "Remaining"
            ]
            == 100
        )
        assert (
            unseal(db.get(AuthSession, sid).encrypted_tokens)["access_token"]
            == "renewed-unit-token"
        )
        assert len(calls) == 3
        adapter.close()


def test_revoked_oauth_expires_local_session(client, encrypted):
    from fastapi import HTTPException

    sid = login(client, encrypted, ["read"])
    with Session() as db:
        adapter = UserSalesforce(db.get(AuthSession, sid), db)
        adapter.client.close()
        adapter.client = httpx.Client(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(400, json={"error": "invalid_grant"})
            )
        )
        with pytest.raises(HTTPException) as error:
            adapter.authenticate()
        assert (
            error.value.status_code == 401 and db.get(AuthSession, sid).expires_at == 0
        )
        assert unseal(db.get(AuthSession, sid).encrypted_tokens) == {}
        adapter.close()
    assert client.get("/api/campaigns").status_code == 403


def test_import_preserves_distinct_crm_contacts_with_same_email(client):
    source = Source()
    source.members = lambda id: [
        {
            "Contact": {
                "Id": f"00300000000000{i}AAA",
                "Name": f"Synthetic Contact {i}",
                "Email": "shared@example.invalid",
                "HasOptedOutOfEmail": False,
                "Fairgate_Language__c": "fr",
            }
        }
        for i in [1, 2]
    ]
    with Session() as db:
        empty_campaigns(db)
        c = import_campaign(
            source, db, SimpleNamespace(organization_id=ORG, user_id=USER), CRM
        )
        assert (
            len(c.recipients) == 2 and len({r.external_id for r in c.recipients}) == 2
        )


def test_contact_migration_preserves_campaign_membership(tmp_path):
    from alembic import command
    from alembic.config import Config

    engine = create_engine("sqlite:///" + str(tmp_path / "members.db"))
    cfg = Config("alembic.ini")
    with engine.begin() as connection:
        cfg.attributes["connection"] = connection
        command.upgrade(cfg, "0002_enterprise")
        connection.exec_driver_sql(
            "INSERT INTO contacts (id,name,email) VALUES (1,'Preserved','preserve@example.invalid')"
        )
        connection.exec_driver_sql(
            "INSERT INTO campaigns (id,name) VALUES (1,'Preserved campaign')"
        )
        connection.exec_driver_sql(
            "INSERT INTO campaign_recipients (campaign_id,contact_id) VALUES (1,1)"
        )
    with engine.connect() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=ON")
        connection.commit()
    upgrade(engine)
    with engine.connect() as connection:
        assert (
            connection.exec_driver_sql(
                "SELECT count(*) FROM campaign_recipients"
            ).scalar()
            == 1
        )
        assert not connection.exec_driver_sql("PRAGMA foreign_key_check").fetchall()
        connection.exec_driver_sql(
            "INSERT INTO contacts (id,name,email) VALUES (2,'Another','preserve@example.invalid')"
        )
        connection.commit()


def test_offline_seed_uses_migrations_and_is_idempotent(tmp_path):
    import subprocess, sys

    path = tmp_path / "offline-seed.db"
    env = {**os.environ, "APP_MODE": "demo", "DATABASE_URL": "sqlite:///" + str(path)}
    for _ in range(2):
        run = subprocess.run(
            [sys.executable, "-m", "backend.app.seed"],
            env=env,
            capture_output=True,
            text=True,
        )
        assert run.returncode == 0, run.stderr
    engine = create_engine("sqlite:///" + str(path))
    with engine.connect() as db:
        assert db.exec_driver_sql("SELECT count(*) FROM contacts").scalar() == 100
        assert (
            db.exec_driver_sql("SELECT version_num FROM alembic_version").scalar()
            == "0004_conversation_owner"
        )


def test_agent_end_uses_salesforce_required_header(encrypted):
    from backend.app.agentforce import AgentClient

    adapter = AgentClient()
    adapter.sf.token = "unit-agent-token"

    def handle(request):
        assert request.method == "DELETE"
        assert request.headers["x-session-end-reason"] == "UserRequest"
        assert not request.content
        return httpx.Response(200, json={"messages": [{"type": "SessionEnded"}]})

    adapter.sf.client.close()
    adapter.sf.client = httpx.Client(transport=httpx.MockTransport(handle))
    assert (
        adapter.call("DELETE", "/sessions/unit-session")["messages"][0]["type"]
        == "SessionEnded"
    )
    adapter.close()


def test_connection_status_uses_authenticated_api_and_reports_failure(
    client, encrypted
):
    login(client, encrypted, ["read"])
    encrypted.setattr(UserSalesforce, "request", lambda *a, **k: {})
    response = client.get("/api/integrations/status")
    assert response.json()["salesforce"]["state"] == "connected"
    assert response.json()["salesforce"]["connected"] is True

    def unavailable(*a, **k):
        raise ConnectorError("Salesforce request timed out")

    encrypted.setattr(UserSalesforce, "request", unavailable)
    response = client.get("/api/integrations/status")
    assert response.json()["salesforce"]["state"] == "connection_error"
    assert response.json()["salesforce"]["connected"] is False


def test_conversation_history_survives_login_without_cross_user_access(
    client, encrypted
):
    login(client, encrypted, ["read", "chat"])
    with Session() as db:
        db.add(
            AgentConversation(
                id="owned-history",
                owner_session="expired-owner-session",
                owner_user_id=USER,
                organization_id=ORG,
                external_session_id="synthetic-session",
                status="ended",
            )
        )
        db.add(
            AgentConversation(
                id="another-users-history",
                owner_session="different-session",
                owner_user_id="005000000000999AAA",
                organization_id=ORG,
                external_session_id="other-synthetic-session",
                status="ended",
            )
        )
        db.commit()
    response = client.get("/api/agentforce/sessions")
    assert response.status_code == 200
    assert [c["id"] for c in response.json()] == ["owned-history"]
    response = client.get("/api/agentforce/sessions/owned-history")
    assert response.status_code == 200
    assert "owner_session" not in response.json()
    assert "external_session_id" not in response.json()
    assert (
        client.get("/api/agentforce/sessions/another-users-history").status_code == 404
    )


def test_agent_context_uses_actual_recipient_totals(client, encrypted):
    from backend.app import agentforce

    login(client, encrypted, ["read", "chat"])
    encrypted.setenv("AGENTFORCE_AGENT_ID", "0Xx000000000001AAA")
    encrypted.setattr(UserSalesforce, "campaign", lambda self, id: {"Id": id})
    with Session() as db:
        campaign = db.get(Campaign, 1)
        campaign.external_id = CRM
        db.commit()
    payloads = []

    def call(self, method, path, body=None):
        if path.endswith("/messages"):
            payloads.append(body["message"]["text"])
            return {"messages": [{"message": "Unit fixture; not an AI response"}]}
        return {"sessionId": "context-unit-test"}

    encrypted.setattr(agentforce.AgentClient, "call", call)
    conversation = client.post(
        "/api/agentforce/sessions", json={"campaign_id": 1}
    ).json()
    response = client.post(
        f"/api/agentforce/sessions/{conversation['id']}/messages",
        json={"text": "Show audience"},
    )
    assert response.status_code == 200, response.text
    assert '"recipient_count": 100' in payloads[0]
    assert '"eligible_count": 70' in payloads[0]
    assert "Never infer totals from overlapping findings" in payloads[0]
