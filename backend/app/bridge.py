"""A deliberately narrow service boundary for Apex Agentforce actions.
Only this sub-application may be exposed through an authenticated HTTPS tunnel.
"""

import hashlib, os, secrets
from typing import Literal
from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from .db import get_db
from .models import (
    Campaign,
    Audit,
    CampaignRevision,
    SalesforceMapping,
    IntegrationEvent,
)
from .services import latest, gate, audit_json, serialize
from . import engine

bridge_app = FastAPI(
    title="FAIRGATE restricted Agentforce bridge",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


class Action(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal[
        "get_campaign",
        "run_audit",
        "get_audit_status",
        "explain_findings",
        "get_remediation",
        "compare_versions",
        "check_eligibility",
    ]
    salesforce_campaign_id: str = Field(pattern=r"^[A-Za-z0-9]{15,18}$")


def authorize(request: Request):
    token = os.getenv("AGENT_BRIDGE_TOKEN", "")
    if (
        os.getenv("APP_MODE") != "connected"
        or len(token) < 40
        or not os.getenv("SALESFORCE_ORG_ID")
    ):
        raise HTTPException(503, "Bridge is not enabled.")
    if not secrets.compare_digest(
        request.headers.get("Authorization", "").encode(), ("Bearer " + token).encode()
    ):
        raise HTTPException(403, "Bridge authorization required.")
    return os.environ["SALESFORCE_ORG_ID"]


@bridge_app.post("/actions")
def action(
    data: Action, bg: BackgroundTasks, org=Depends(authorize), db=Depends(get_db)
):
    from .main import start_audit, LOCK

    with LOCK:
        mapping = db.scalar(
            select(SalesforceMapping).where(
                SalesforceMapping.organization_id == org,
                SalesforceMapping.external_id == data.salesforce_campaign_id,
            )
        )
        if not mapping:
            raise HTTPException(
                404,
                "Import this authorized Salesforce campaign into FAIRGATE before invoking its audit actions.",
            )
        c = db.get(Campaign, mapping.campaign_id)
        a = latest(db, c)
        execution_event = IntegrationEvent(
            operation="agent_action",
            status="invoked",
            organization_id=org,
            actor="Agentforce named credential",
            campaign_id=c.id,
            details={"action": data.action},
        )
        db.add(execution_event)
        db.commit()
        try:
            base = {
                "campaign_id": c.id,
                "salesforce_campaign_id": c.external_id,
                "version": c.version,
                "ui_path": f"/campaigns/{c.id}",
                "messages_sent": 0,
            }
            if data.action == "get_campaign":
                result = {
                    "name": c.name,
                    "subject": c.subject,
                    "marketing_content": c.marketing_content,
                    "status": c.status,
                    "recipient_count": len(c.recipients),
                }
            elif data.action == "run_audit":
                result = start_audit(c.id, bg, db)
                result = {
                    k: result[k]
                    for k in ["id", "status", "campaign_version", "agent_states"]
                }
            elif data.action in ["get_audit_status", "explain_findings"]:
                if not a:
                    raise HTTPException(
                        409, "No stored audit. Run the audit action first."
                    )
                result = {
                    "audit_id": a.id,
                    "status": a.status,
                    "risk_score": a.risk_score,
                    "campaign_version": a.campaign_version,
                    "findings": [
                        {
                            "rule_id": f.rule_id,
                            "title": f.title,
                            "explanation": f.explanation,
                            "severity": f.severity,
                            "affected_count": f.affected_count,
                            "evidence": f.evidence,
                            "recommendation": f.recommendation,
                            "blocking": f.blocking,
                        }
                        for f in a.findings
                    ],
                }
            elif data.action == "get_remediation":
                if not a or a.status != "completed" or a.campaign_version != c.version:
                    raise HTTPException(409, "Complete a current audit first.")
                result = engine.remediation(
                    a.snapshot, [serialize(f) for f in a.findings]
                ) | {"applied": False, "human_action_required": True}
            elif data.action == "compare_versions":
                rows = list(
                    db.scalars(
                        select(CampaignRevision)
                        .where(CampaignRevision.campaign_id == c.id)
                        .order_by(CampaignRevision.version)
                    )
                )
                result = {
                    "revisions": [
                        {
                            "version": r.version,
                            "subject": r.snapshot["subject"],
                            "marketing_content": r.snapshot["marketing_content"],
                            "language_variants": r.snapshot["language_variants"],
                            "recipient_count": len(r.snapshot["recipients"]),
                        }
                        for r in rows
                    ]
                }
            else:
                try:
                    if not a:
                        raise HTTPException(409, "Audit required.")
                    gate(db, c, a)
                    result = {"eligible": True, "human_approval_required": True}
                except HTTPException as exc:
                    result = {
                        "eligible": False,
                        "reason": exc.detail,
                        "human_approval_required": True,
                    }
            execution_event.status = "succeeded"
            execution_event.details = {
                **execution_event.details,
                "result_status": result.get("status"),
                "audit_id": result.get("audit_id")
                or (result.get("id") if data.action == "run_audit" else None),
            }
            db.commit()
            return base | {"result": result}
        except HTTPException as exc:
            execution_event.status = "failed"
            execution_event.details = {
                **execution_event.details,
                "http_status": exc.status_code,
            }
            db.commit()
            raise
