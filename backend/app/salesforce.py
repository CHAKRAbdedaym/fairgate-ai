"""User-bound Salesforce client and explicit content/consent mapping."""

import hashlib, json, os, re, time
from datetime import datetime, timezone
import httpx
from fastapi import HTTPException
from sqlalchemy import select
from .auth import unseal, seal
from .config import sf_domain
from .db import now
from .models import *
from .services import snapshot, revise, gate, latest, record
from .integrations import SalesforceAdapter, ConnectorError


def sf_id(value):
    if not re.fullmatch(r"[A-Za-z0-9]{15,18}", value):
        raise HTTPException(422, "Invalid Salesforce record identifier.")
    return value


class UserSalesforce(SalesforceAdapter):
    def __init__(self, session, db):
        super().__init__()
        self.session = session
        self.db = db
        self.tokens = unseal(session.encrypted_tokens)
        self.token = self.tokens.get("access_token")

    def authenticate(self):
        refresh = self.tokens.get("refresh_token")
        if not refresh:
            self.session.expires_at = 0
            self.session.permissions = []
            self.session.encrypted_tokens = seal({})
            self.db.commit()
            raise HTTPException(401, "Salesforce session expired. Sign in again.")
        form = {
            "grant_type": "refresh_token",
            "client_id": os.environ["SALESFORCE_CLIENT_ID"],
            "refresh_token": refresh,
        }
        if os.getenv("SALESFORCE_CLIENT_SECRET"):
            form["client_secret"] = os.environ["SALESFORCE_CLIENT_SECRET"]
        try:
            response = self.client.post(self.base + "/services/oauth2/token", data=form)
            if response.status_code != 200:
                self.session.expires_at = 0
                self.session.permissions = []
                self.session.encrypted_tokens = seal({})
                self.db.commit()
                raise HTTPException(
                    401, "Salesforce access expired or was revoked. Sign in again."
                )
            data = response.json()
            if (
                data.get("instance_url")
                and sf_domain(data["instance_url"]) != self.base
            ):
                raise HTTPException(403, "Salesforce instance changed. Reconnect.")
            self.tokens = {**self.tokens, **data}
            self.token = data["access_token"]
            self.session.encrypted_tokens = seal(self.tokens)
            self.db.commit()
        except (httpx.HTTPError, KeyError, ValueError):
            raise HTTPException(502, "Salesforce token renewal unavailable.")

    def campaigns(self):
        return self.query(
            "SELECT Id, Name, Description, Type, Status, LastModifiedDate FROM Campaign ORDER BY LastModifiedDate DESC LIMIT 100"
        )

    def campaign(self, id):
        rows = self.query(
            f"SELECT Id, Name, Description, Type, Status, LastModifiedDate FROM Campaign WHERE Id = '{sf_id(id)}'"
        )
        if not rows:
            raise HTTPException(
                404, "Campaign is not accessible to this Salesforce user."
            )
        return rows[0]

    def members(self, id):
        return self.query(
            f"SELECT Contact.Id, Contact.Name, Contact.Email, Contact.HasOptedOutOfEmail, Contact.Fairgate_Language__c FROM CampaignMember WHERE CampaignId = '{sf_id(id)}' AND ContactId != null"
        )

    def content(self, id):
        rows = self.query(
            f"SELECT Id, Subject__c, Body__c, Language__c, Variants_JSON__c, Evidence_JSON__c, Version__c FROM Fairgate_Content__c WHERE Campaign__c = '{sf_id(id)}' ORDER BY Version__c DESC LIMIT 1"
        )
        if not rows:
            raise HTTPException(
                409,
                "This campaign has no versioned Fairgate_Content__c record. Add content before importing.",
            )
        return rows[0]

    def permissions(self, contact_ids):
        if not contact_ids:
            return []
        results = []
        for offset in range(0, len(contact_ids), 150):
            ids = ",".join(
                "'" + sf_id(i) + "'" for i in contact_ids[offset : offset + 150]
            )
            results.extend(
                self.query(
                    f"SELECT Id, Contact__c, Channel__c, State__c, Source__c, Recorded_At__c, Evidence__c FROM Fairgate_Consent__c WHERE Contact__c IN ({ids}) ORDER BY Recorded_At__c DESC, CreatedDate DESC"
                )
            )
        return results

    def check_objects(self):
        result = []
        for obj in [
            "Campaign",
            "Contact",
            "CampaignMember",
            "Fairgate_Content__c",
            "Fairgate_Consent__c",
            "Fairgate_Audit__c",
            "Fairgate_Finding__c",
            "Fairgate_Approval__c",
        ]:
            try:
                d = self.request(
                    "GET", f"/services/data/{self.version}/sobjects/{obj}/describe"
                )
                result.append(
                    {
                        "object": obj,
                        "read": d.get("queryable", False),
                        "create": d.get("createable", False),
                        "update": d.get("updateable", False),
                    }
                )
            except ConnectorError:
                result.append(
                    {"object": obj, "read": False, "create": False, "update": False}
                )
        return result


def event(
    db, session, operation, status, campaign_id=None, external_id=None, details=None
):
    e = IntegrationEvent(
        operation=operation,
        status=status,
        campaign_id=campaign_id,
        organization_id=session.organization_id,
        actor=session.user_id,
        external_id=external_id,
        details=details or {},
    )
    db.add(e)
    db.commit()
    return e


def parse_json(value, expected, label):
    try:
        obj = json.loads(value) if value else expected()
    except (ValueError, TypeError):
        raise HTTPException(422, f"Invalid Salesforce {label} JSON.")
    if not isinstance(obj, expected):
        raise HTTPException(422, f"Salesforce {label} must be {expected.__name__}.")
    return obj


def consent_map(contact, records):
    # Denial in the standard CRM field always wins. The latest explicit email record
    # is granted only with a source, timestamp and evidence reference.
    entry = next(
        (
            r
            for r in records
            if r["Contact__c"] == contact["Id"] and r.get("Channel__c") == "email"
        ),
        None,
    )
    if contact.get("HasOptedOutOfEmail"):
        state = False
    elif (
        entry
        and entry.get("State__c") == "granted"
        and all(entry.get(k) for k in ["Source__c", "Recorded_At__c", "Evidence__c"])
    ):
        state = True
    elif entry and entry.get("State__c") == "denied":
        state = False
    else:
        state = None
    return state, entry


def source_bundle(adapter, id):
    row = adapter.campaign(id)
    content = adapter.content(id)
    members = adapter.members(id)
    contacts = {x["Contact"]["Id"]: x["Contact"] for x in members if x.get("Contact")}
    permissions = adapter.permissions(list(contacts))
    bundle = {
        "campaign": row,
        "content": content,
        "contacts": sorted(contacts.values(), key=lambda r: r["Id"]),
        "permissions": permissions,
    }
    canonical = {
        **bundle,
        "permissions": sorted(permissions, key=lambda r: r.get("Id", "")),
    }
    fingerprint = hashlib.sha256(
        json.dumps(canonical, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()
    return bundle, fingerprint


def import_campaign(adapter, db, session, id, expected_version=None):
    if db.scalar(select(Campaign.id).where(Campaign.external_id.is_(None)).limit(1)):
        raise HTTPException(
            409,
            "Use an isolated connected database; synthetic demo campaigns cannot be mixed with CRM imports.",
        )
    bundle, fingerprint = source_bundle(adapter, id)
    row = bundle["campaign"]
    content = bundle["content"]
    mapping = db.scalar(
        select(SalesforceMapping).where(
            SalesforceMapping.organization_id == session.organization_id,
            SalesforceMapping.external_id == id,
        )
    )
    c = db.get(Campaign, mapping.campaign_id) if mapping else None
    if c and expected_version is None:
        raise HTTPException(
            409,
            "Already imported. Use explicit refresh with the current expected version; local edits will be replaced in a new revision.",
        )
    if c and c.version != expected_version:
        raise HTTPException(
            409, "Local draft changed. Reload before refreshing CRM data."
        )
    if c and mapping.source_fingerprint == fingerprint:
        return c
    variants = parse_json(content.get("Variants_JSON__c"), dict, "language variants")
    evidence = parse_json(content.get("Evidence_JSON__c"), list, "claim evidence")
    # Apply the same validation to CRM text as to local editor inputs.
    from .schemas import CampaignCreate

    try:
        validated = CampaignCreate(
            name=row["Name"],
            description=row.get("Description") or "",
            channel="email",
            subject=content.get("Subject__c") or "",
            marketing_content=content.get("Body__c") or "",
            target_audience="Authorized Salesforce CampaignMember contacts",
            language=content.get("Language__c") or "fr",
            language_variants=variants,
            supporting_evidence=evidence,
        )
    except ValueError:
        raise HTTPException(
            422,
            "Salesforce content does not satisfy the campaign input contract. Check body, language, and evidence fields.",
        )
    if not c:
        c = Campaign(external_id=id)
        db.add(c)
    for k, v in validated.model_dump(exclude={"recipient_ids"}).items():
        setattr(c, k, v)
    related_snapshots = [
        (other, snapshot(other))
        for other in db.scalars(select(Campaign))
        if other.id != c.id
    ]
    audience = []
    for raw in bundle["contacts"]:
        contact = db.scalar(select(Contact).where(Contact.external_id == raw["Id"]))
        if not contact:
            contact = Contact(external_id=raw["Id"])
            db.add(contact)
        value, entry = consent_map(raw, bundle["permissions"])
        contact.name = raw["Name"]
        contact.email = raw.get("Email")
        contact.preferred_language = raw.get("Fairgate_Language__c") or "unknown"
        contact.marketing_email_consent = value
        contact.consent_source = (
            entry.get("Source__c")
            if entry
            else "Salesforce opt-out field; affirmative permission unavailable"
        )
        contact.consent_timestamp = entry.get("Recorded_At__c") if entry else None
        db.flush()
        audience.append(contact)
        if entry:
            existing = db.scalar(
                select(ConsentEvidence).where(
                    ConsentEvidence.organization_id == session.organization_id,
                    ConsentEvidence.external_id == entry["Id"],
                )
            )
            if not existing:
                existing = ConsentEvidence(
                    contact_id=contact.id,
                    external_id=entry["Id"],
                    organization_id=session.organization_id,
                )
                db.add(existing)
            existing.channel = "email"
            existing.state = (
                "granted"
                if value is True
                else ("denied" if value is False else "unknown")
            )
            existing.source = entry.get("Source__c")
            existing.timestamp = entry.get("Recorded_At__c")
            existing.reference = entry.get("Evidence__c")
    c.recipients = audience
    db.flush()
    for other, before in related_snapshots:
        if snapshot(other) != before:
            revise(db, other, "crm_permission_refreshed")
    if mapping:
        revise(db, c, "salesforce_refreshed")
    else:
        c.original_snapshot = snapshot(c)
        db.add(CampaignRevision(campaign_id=c.id, version=1, snapshot=snapshot(c)))
        mapping = SalesforceMapping(
            campaign_id=c.id, organization_id=session.organization_id, external_id=id
        )
        db.add(mapping)
    mapping.source_modified_at = row["LastModifiedDate"]
    mapping.content_external_id = content["Id"]
    mapping.content_version = int(content.get("Version__c") or 1)
    mapping.source_fingerprint = fingerprint
    mapping.sync_status = "imported"
    record(
        db,
        c.id,
        "salesforce_imported",
        {"external_id": id, "version": c.version, "actor": session.user_id},
    )
    db.commit()
    event(
        db,
        session,
        "import",
        "succeeded",
        c.id,
        id,
        {"recipient_count": len(audience), "version": c.version},
    )
    return c


def writeback(adapter, db, session, approval_id):
    p = db.get(Approval, approval_id)
    if not p:
        raise HTTPException(404, "Approval not found.")
    c = db.get(Campaign, p.campaign_id)
    a = db.get(Audit, p.audit_id)
    gate(db, c, a)
    if p.decision != "approved" or p.campaign_version != c.version:
        raise HTTPException(409, "A current human approval is required.")
    mapping = db.scalar(
        select(SalesforceMapping).where(
            SalesforceMapping.campaign_id == c.id,
            SalesforceMapping.organization_id == session.organization_id,
        )
    )
    if not mapping:
        raise HTTPException(409, "No campaign mapping for this organization.")
    # Re-read authorized CRM source: changed source consent/content requires explicit refresh and re-audit.
    _, fingerprint = source_bundle(adapter, c.external_id)
    if fingerprint != mapping.source_fingerprint:
        raise HTTPException(
            409,
            "Salesforce source content or consent changed. Refresh, re-audit, and obtain a new approval before sync.",
        )
    if os.getenv("SALESFORCE_WRITE_ENABLED", "false") != "true":
        raise HTTPException(403, "Salesforce writeback is disabled by server policy.")
    key = f"fg-{session.organization_id}-{c.external_id}-{a.execution_token}"
    op = db.scalar(select(SyncOperation).where(SyncOperation.approval_id == p.id))
    if op and op.status == "succeeded":
        return {"stored": True, "idempotent": True, "operation_id": op.id, **op.result}
    if not op:
        op = SyncOperation(
            approval_id=p.id, organization_id=session.organization_id, external_key=key
        )
        db.add(op)
    op.status = "pending"
    db.commit()
    original_audit = db.scalar(
        select(Audit)
        .where(Audit.campaign_id == c.id, Audit.status == "completed")
        .order_by(Audit.id)
    )
    original_ids = (
        {r["id"] for r in original_audit.snapshot["recipients"]}
        if original_audit
        else set()
    )
    excluded = sorted(original_ids - {r.id for r in c.recipients})
    requests = []

    def upsert(obj, key_, body):
        requests.append(
            {
                "method": "PATCH",
                "url": f"/services/data/{adapter.version}/sobjects/{obj}/External_Key__c/{key_}",
                "referenceId": "row" + str(len(requests)),
                "body": body,
            }
        )

    upsert(
        "Fairgate_Audit__c",
        key,
        {
            "Campaign__c": c.external_id,
            "Version__c": a.campaign_version,
            "Risk_Score__c": a.risk_score,
            "Audience_Count__c": len(c.recipients),
            "Eligible_Count__c": sum(
                r.marketing_email_consent is True for r in c.recipients
            ),
            "Original_Risk__c": (
                original_audit.risk_score if original_audit else a.risk_score
            ),
            "Exclusions_JSON__c": json.dumps(excluded),
            "Status__c": "Approved",
            "Snapshot_Hash__c": hashlib.sha256(
                json.dumps(a.snapshot, sort_keys=True).encode()
            ).hexdigest(),
            "Evidence_JSON__c": json.dumps(
                {
                    "content": c.marketing_content,
                    "subject": c.subject,
                    "variants": c.language_variants,
                    "original_audit_id": original_audit.id if original_audit else a.id,
                    "approved_audit_id": a.id,
                },
                ensure_ascii=False,
            ),
        },
    )
    # Include initial findings as resolved evidence, even if the approved re-audit is clean.
    all_audits = list(
        db.scalars(
            select(Audit)
            .where(Audit.campaign_id == c.id, Audit.status == "completed")
            .order_by(Audit.id)
        )
    )
    findings = {f.rule_id: f for old in all_audits for f in old.findings}
    current_rules = {f.rule_id for f in a.findings}
    for f in findings.values():
        upsert(
            "Fairgate_Finding__c",
            key + "-f" + str(f.id),
            {
                "Audit__r": {"External_Key__c": key},
                "Rule__c": f.rule_id,
                "Severity__c": f.severity,
                "Explanation__c": f.explanation,
                "Affected_Count__c": f.affected_count,
                "Evidence_JSON__c": json.dumps(f.evidence, ensure_ascii=False),
                "Resolved__c": f.rule_id not in current_rules,
            },
        )
    upsert(
        "Fairgate_Approval__c",
        key + "-p" + str(p.id),
        {
            "Audit__r": {"External_Key__c": key},
            "Decision__c": p.decision,
            "Reviewer__c": p.reviewer,
            "Reviewed_At__c": datetime.fromisoformat(p.timestamp)
            .astimezone(timezone.utc)
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z"),
            "Comments__c": p.comments,
            "Version__c": p.campaign_version,
        },
    )
    if len(requests) > 25:
        raise HTTPException(
            422,
            "Evidence exceeds the composite transaction limit of 25 records. Split/report externally before sync.",
        )
    try:
        result = adapter.request(
            "POST",
            f"/services/data/{adapter.version}/composite",
            json={"allOrNone": True, "compositeRequest": requests},
        )
        rows = result.get("compositeResponse", [])
        if len(rows) != len(requests) or any(
            r.get("httpStatusCode", 500) >= 400 for r in rows
        ):
            raise ConnectorError(
                "Salesforce rejected the governance transaction. No successful sync is recorded; retry after checking permissions and mappings."
            )
        op.status = "succeeded"
        op.result = {"records": len(rows)}
        op.updated_at = now()
        mapping.sync_status = "synced"
        mapping.last_synced_at = now()
        db.commit()
        event(
            db,
            session,
            "writeback",
            "succeeded",
            c.id,
            c.external_id,
            {"records": len(rows), "approval_id": p.id},
        )
        record(
            db,
            c.id,
            "salesforce_synced",
            {"actor": session.user_id, "approval_id": p.id},
            a.id,
        )
        db.commit()
        return {"stored": True, "operation_id": op.id, "records": len(rows)}
    except (ConnectorError, HTTPException):
        op.status = "failed"
        op.updated_at = now()
        mapping.sync_status = "failed"
        db.commit()
        event(
            db,
            session,
            "writeback",
            "failed",
            c.id,
            c.external_id,
            {"message": "Salesforce governance write failed; no success recorded."},
        )
        raise
