"""Actual Salesforce Agent API proxy. Never generates substitute AI responses."""

import os, uuid, json
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy import select, or_
from .auth import require_permission, session_for
from .connected import real_session
from .db import get_db
from .models import AgentConversation, AgentMessage, Campaign
from .services import serialize
from .salesforce import UserSalesforce, event
from .integrations import SalesforceAdapter, ConnectorError

router = APIRouter(prefix="/api/agentforce", tags=["Agentforce"])


class Start(BaseModel):
    model_config = ConfigDict(extra="forbid")
    campaign_id: int | None = None


class Message(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=5000)


class AgentClient:
    base = "https://api.salesforce.com/einstein/ai-agent/v1"

    def __init__(self, session=None, db=None):
        self.sf = UserSalesforce(session, db) if session else SalesforceAdapter()

    def close(self):
        self.sf.close()

    def call(self, method, path, body=None):
        if not self.sf.token:
            self.sf.authenticate()
        headers = {
            "Authorization": "Bearer " + self.sf.token,
            "Content-Type": "application/json",
        }
        if method == "DELETE":
            headers["x-session-end-reason"] = "UserRequest"
        try:
            r = self.sf.client.request(
                method, self.base + path, headers=headers, json=body, timeout=60
            )
            if r.status_code == 401:
                self.sf.authenticate()
                headers["Authorization"] = "Bearer " + self.sf.token
                r = self.sf.client.request(
                    method, self.base + path, headers=headers, json=body, timeout=60
                )
            if r.status_code == 429:
                raise HTTPException(
                    429,
                    "Agentforce quota/rate limit reached. Retry later; no substitute response was generated.",
                )
            if r.status_code >= 400:
                raise HTTPException(
                    502,
                    f"Agentforce returned HTTP {r.status_code}. Verify the activated agent, Agent API entitlement, ECA scopes and run-as permissions.",
                )
            return r.json() if r.content else {}
        except (ValueError, __import__("httpx").HTTPError):
            raise HTTPException(
                502,
                "Agentforce is unavailable or timed out. No fabricated response was generated.",
            )


def owned(db, id, s):
    c = db.get(AgentConversation, id)
    if (
        not c
        or c.organization_id != s.organization_id
        or not (
            c.owner_user_id == s.user_id if c.owner_user_id else c.owner_session == s.id
        )
    ):
        raise HTTPException(404, "Conversation not found.")
    return c


def conversation_json(db, c):
    return {
        k: v
        for k, v in serialize(c).items()
        if k not in ("owner_session", "external_session_id")
    } | {
        "messages": [
            serialize(m)
            for m in db.scalars(
                select(AgentMessage)
                .where(AgentMessage.conversation_id == c.id)
                .order_by(AgentMessage.id)
            )
        ]
    }


@router.post("/sessions", dependencies=[Depends(require_permission("chat"))])
def start(data: Start, request: Request, db=Depends(get_db)):
    s = real_session(request, db)
    agent = os.getenv("AGENTFORCE_AGENT_ID")
    if not agent:
        raise HTTPException(
            503,
            "Agentforce is not configured. Activate FAIRGATE Governance Agent in your org first.",
        )
    if data.campaign_id and not db.get(Campaign, data.campaign_id):
        raise HTTPException(404, "Campaign not found.")
    client = AgentClient(s, db)
    try:
        payload = client.call(
            "POST",
            f"/agents/{agent}/sessions",
            {
                "externalSessionKey": str(uuid.uuid4()),
                "instanceConfig": {"endpoint": client.sf.base},
                "streamingCapabilities": {"chunkTypes": ["Text"]},
                "bypassUser": False,
            },
        )
        if not payload.get("sessionId"):
            raise HTTPException(502, "Agentforce did not return a session identifier.")
        c = AgentConversation(
            id=str(uuid.uuid4()),
            owner_session=s.id,
            owner_user_id=s.user_id,
            organization_id=s.organization_id,
            external_session_id=payload["sessionId"],
            campaign_id=data.campaign_id,
        )
        db.add(c)
        db.commit()
        event(
            db,
            s,
            "agent_session",
            "succeeded",
            data.campaign_id,
            details={"conversation_id": c.id},
        )
        return conversation_json(db, c)
    finally:
        client.close()


@router.get("/sessions", dependencies=[Depends(require_permission("chat"))])
def list_conversations(request: Request, db=Depends(get_db)):
    s = real_session(request, db)
    rows = db.scalars(
        select(AgentConversation)
        .where(
            AgentConversation.organization_id == s.organization_id,
            or_(
                AgentConversation.owner_user_id == s.user_id,
                (AgentConversation.owner_user_id.is_(None))
                & (AgentConversation.owner_session == s.id),
            ),
        )
        .order_by(AgentConversation.created_at.desc())
        .limit(50)
    )
    return [
        {
            k: v
            for k, v in serialize(c).items()
            if k not in ("owner_session", "external_session_id")
        }
        for c in rows
    ]


@router.get("/sessions/{id}", dependencies=[Depends(require_permission("chat"))])
def get_conversation(id: str, request: Request, db=Depends(get_db)):
    return conversation_json(db, owned(db, id, real_session(request, db)))


@router.post(
    "/sessions/{id}/messages", dependencies=[Depends(require_permission("chat"))]
)
def send(id: str, data: Message, request: Request, db=Depends(get_db)):
    from .main import LOCK

    s = real_session(request, db)
    with LOCK:
        c = owned(db, id, s)
        if c.status != "active":
            raise HTTPException(409, "Start a new Agentforce session.")
        # Check CRM access with the real human token before supplying any context to the agent-assigned user.
        context = ""
        if c.campaign_id:
            campaign = db.get(Campaign, c.campaign_id)
            if campaign and campaign.external_id:
                sf = UserSalesforce(s, db)
                try:
                    sf.campaign(campaign.external_id)
                finally:
                    sf.close()
                from .services import latest

                audited = latest(db, campaign)
                facts = {
                    "salesforce_campaign_id": campaign.external_id,
                    "local_campaign_id": campaign.id,
                    "version": campaign.version,
                    "recipient_count": len(campaign.recipients),
                    "eligible_count": sum(
                        r.marketing_email_consent is True for r in campaign.recipients
                    ),
                    "campaign_status": campaign.status,
                    "current_audit_id": audited.id if audited else None,
                    "audit_version": audited.campaign_version if audited else None,
                    "risk_score": (
                        audited.risk_score
                        if audited
                        and audited.status == "completed"
                        and audited.campaign_version == campaign.version
                        else None
                    ),
                }
                context = (
                    "[Authorized persisted context facts: "
                    + json.dumps(facts)
                    + "]\nUse the appropriate real action for requested details. Never infer totals from overlapping findings or call proposed changes applied.\n"
                )
        # Persist a consumed sequence before the network call; uncertain requests are not retried blindly.
        c.sequence += 1
        c.status = "sending"
        db.add(AgentMessage(conversation_id=id, role="user", text=data.text))
        db.commit()
    client = AgentClient(s, db)
    try:
        result = client.call(
            "POST",
            f"/sessions/{c.external_session_id}/messages",
            {
                "message": {
                    "sequenceId": c.sequence,
                    "type": "Text",
                    "text": context + data.text,
                }
            },
        )
        messages = result.get("messages", [])
        if not messages:
            raise HTTPException(502, "Agentforce returned no messages.")
        for m in messages:
            text = m.get("message") or m.get("text") or ""
            if text:
                db.add(
                    AgentMessage(
                        conversation_id=id,
                        role="assistant",
                        text=text,
                        response_payload=m,
                    )
                )
        c.status = "active"
        db.commit()
        event(
            db,
            s,
            "agent_message",
            "succeeded",
            c.campaign_id,
            details={"conversation_id": id, "sequence": c.sequence},
        )
        return conversation_json(db, c)
    except (HTTPException, ConnectorError):
        c.status = "failed"
        db.commit()
        event(
            db,
            s,
            "agent_message",
            "failed",
            c.campaign_id,
            details={
                "conversation_id": id,
                "message": "Agentforce request failed; start a new session.",
            },
        )
        raise
    finally:
        client.close()


@router.delete("/sessions/{id}", dependencies=[Depends(require_permission("chat"))])
def end(id: str, request: Request, db=Depends(get_db)):
    from .main import LOCK

    s = real_session(request, db)
    with LOCK:
        c = owned(db, id, s)
        if c.status in ("sending", "ending"):
            raise HTTPException(
                409, "Wait for the current Agentforce request to finish."
            )
        c.status = "ending"
        db.commit()
    client = AgentClient(s, db)
    try:
        client.call("DELETE", f"/sessions/{c.external_session_id}")
        c.status = "ended"
        db.commit()
        return {"status": "ended"}
    except (HTTPException, ConnectorError):
        c.status = "failed"
        db.commit()
        raise
    finally:
        client.close()
