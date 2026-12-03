"""Authenticated CRM routes. Demo inspection is possible; CRM writes need real identities."""

import os
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from .auth import require_permission, session_for
from .config import public_settings, mode
from .db import get_db
from .models import IntegrationEvent, SalesforceMapping
from .integrations import status, ConnectorError
from .salesforce import UserSalesforce, import_campaign, writeback, event
from .services import serialize, campaign_json

router = APIRouter(prefix="/api", tags=["Salesforce integration"])


def real_session(request, db):
    if mode() != "connected":
        raise HTTPException(
            403,
            "Real CRM operations require isolated connected mode and Salesforce sign-in.",
        )
    return session_for(request, db)


@router.get("/settings")
def settings():
    return public_settings()


@router.get("/integrations/status")
def connection_status(request: Request, db=Depends(get_db)):
    result = status()
    result["settings"] = public_settings()
    result["salesforce"]["state"] = (
        "not_configured"
        if not result["settings"]["salesforce_configured"]
        else "authentication_required"
    )
    result["agentforce"] = {
        "configured": bool(os.getenv("AGENTFORCE_AGENT_ID")),
        "status": (
            "Not configured"
            if not os.getenv("AGENTFORCE_AGENT_ID")
            else "Configured — session not verified"
        ),
        "connected": False,
    }
    if mode() == "connected":
        try:
            s = session_for(request, db)
            result["salesforce"].update(
                {"organization_id": s.organization_id, "identity": s.display_name}
            )
            adapter = UserSalesforce(s, db)
            try:
                adapter.request("GET", f"/services/data/{adapter.version}/limits")
                result["salesforce"].update(
                    {
                        "connected": True,
                        "state": "connected",
                        "status": "Connected — authenticated API verified",
                    }
                )
            except HTTPException as error:
                result["salesforce"].update(
                    {
                        "connected": False,
                        "state": (
                            "expired_revoked"
                            if error.status_code == 401
                            else "permission_denied"
                        ),
                        "status": str(error.detail),
                    }
                )
            except ConnectorError as error:
                result["salesforce"].update(
                    {
                        "connected": False,
                        "state": (
                            "permission_denied"
                            if "403" in str(error)
                            else "connection_error"
                        ),
                        "status": str(error),
                    }
                )
            finally:
                adapter.close()
        except HTTPException:
            pass
    return result


@router.post(
    "/integrations/salesforce/test", dependencies=[Depends(require_permission("read"))]
)
def test_connection(request: Request, db=Depends(get_db)):
    s = real_session(request, db)
    adapter = UserSalesforce(s, db)
    try:
        identity = adapter.request(
            "GET",
            f"/services/data/{adapter.version}/query",
            params={"q": "SELECT Id, Name, OrganizationType FROM Organization LIMIT 1"},
        )
        limits = adapter.request("GET", f"/services/data/{adapter.version}/limits")
        objects = adapter.check_objects()
        result = {
            "connected": True,
            "state": "connected",
            "organization": identity["records"][0],
            "identity": s.display_name,
            "permissions": objects,
            "limits": limits,
            "checked_at": __import__("datetime")
            .datetime.now(__import__("datetime").timezone.utc)
            .isoformat(),
        }
        event(
            db,
            s,
            "connection_test",
            "succeeded",
            details={"organization_id": s.organization_id},
        )
        return result
    except HTTPException as e:
        return {
            "connected": False,
            "state": "expired_revoked" if e.status_code == 401 else "permission_denied",
            "message": e.detail,
        }
    except ConnectorError as e:
        event(db, s, "connection_test", "failed", details={"message": str(e)})
        return {
            "connected": False,
            "state": "permission_denied" if "403" in str(e) else "connection_error",
            "message": str(e),
        }
    finally:
        adapter.close()


@router.get(
    "/integrations/salesforce/campaigns",
    dependencies=[Depends(require_permission("import"))],
)
def crm_campaigns(request: Request, db=Depends(get_db)):
    s = real_session(request, db)
    adapter = UserSalesforce(s, db)
    try:
        return adapter.campaigns()
    finally:
        adapter.close()


@router.post(
    "/integrations/salesforce/import/{external_id}",
    dependencies=[Depends(require_permission("import"))],
)
def import_record(external_id: str, request: Request, db=Depends(get_db)):
    from .main import LOCK

    s = real_session(request, db)
    adapter = UserSalesforce(s, db)
    try:
        with LOCK:
            return campaign_json(db, import_campaign(adapter, db, s, external_id))
    finally:
        adapter.close()


@router.post(
    "/integrations/salesforce/refresh/{external_id}",
    dependencies=[Depends(require_permission("import"))],
)
def refresh_record(
    external_id: str, request: Request, expected_version: int, db=Depends(get_db)
):
    from .main import LOCK

    s = real_session(request, db)
    adapter = UserSalesforce(s, db)
    try:
        with LOCK:
            return campaign_json(
                db, import_campaign(adapter, db, s, external_id, expected_version)
            )
    finally:
        adapter.close()


@router.post(
    "/integrations/salesforce/export/{approval_id}",
    dependencies=[Depends(require_permission("sync"))],
)
def export_record(approval_id: int, request: Request, db=Depends(get_db)):
    from .main import LOCK

    s = real_session(request, db)
    adapter = UserSalesforce(s, db)
    try:
        with LOCK:
            return writeback(adapter, db, s, approval_id)
    finally:
        adapter.close()


@router.get("/integrations/events", dependencies=[Depends(require_permission("read"))])
def events(db=Depends(get_db)):
    return {
        "events": [
            serialize(e)
            for e in db.scalars(
                select(IntegrationEvent).order_by(IntegrationEvent.id.desc()).limit(100)
            )
        ],
        "mappings": [serialize(e) for e in db.scalars(select(SalesforceMapping))],
    }
