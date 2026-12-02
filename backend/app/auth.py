"""Salesforce user OAuth with PKCE, encrypted server tokens, opaque cookies and CSRF."""

import base64, hashlib, json, os, re, secrets, time
from urllib.parse import urlencode
import httpx
from cryptography.fernet import Fernet, InvalidToken
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse, JSONResponse
from sqlalchemy import select
from .db import get_db
from .models import AuthSession, OAuthState, IntegrationEvent
from .config import mode, sf_domain

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
COOKIE = "fairgate_session"


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def cipher():
    try:
        return Fernet(os.environ["SESSION_ENCRYPTION_KEY"].encode())
    except (KeyError, ValueError):
        raise HTTPException(503, "Server session encryption is not configured.")


def seal(value):
    return cipher().encrypt(json.dumps(value).encode()).decode()


def unseal(value):
    try:
        return json.loads(cipher().decrypt(value.encode()))
    except (InvalidToken, ValueError):
        raise HTTPException(401, "Session is invalid. Sign in again.")


def configured():
    return bool(
        os.getenv("SALESFORCE_CLIENT_ID")
        and os.getenv("SALESFORCE_INSTANCE_URL")
        and os.getenv("SESSION_ENCRYPTION_KEY")
    )


def public_identity(session):
    return {
        "authenticated": True,
        "simulated": False,
        "name": session.display_name,
        "user_id": session.user_id,
        "organization_id": session.organization_id,
        "permissions": session.permissions,
        "csrf_token": session.csrf,
    }


def session_for(request, db):
    raw = request.cookies.get(COOKIE, "")
    session = db.get(AuthSession, digest(raw)) if raw else None
    if not session or session.expires_at < int(time.time()):
        raise HTTPException(403, "Authentication required. Sign in with Salesforce.")
    if session.organization_id != os.getenv("SALESFORCE_ORG_ID"):
        raise HTTPException(403, "Session organization is not authorized.")
    return session


def require_permission(permission):
    def check(request: Request, db=Depends(get_db)):
        if mode() == "demo":
            return None
        session = session_for(request, db)
        if permission in ["review", "sync"] and request.method not in ("GET", "HEAD"):
            # Re-check live permission assignment before privileged human decisions or sync.
            from .salesforce import UserSalesforce

            adapter = UserSalesforce(session, db)
            try:
                adapter.request("GET", f"/services/data/{adapter.version}/limits")
                session.permissions = resolve_permissions(
                    adapter.client, adapter.token, session.user_id
                )
                db.commit()
            finally:
                adapter.close()
        if permission not in session.permissions:
            raise HTTPException(403, f"Permission required: {permission}")
        if request.method not in ("GET", "HEAD") and not secrets.compare_digest(
            request.headers.get("X-CSRF-Token", "").encode(), session.csrf.encode()
        ):
            raise HTTPException(403, "CSRF verification failed.")
        request.state.identity = public_identity(session)
        return session

    return check


@router.get("/session")
def identity(request: Request, db=Depends(get_db)):
    if mode() == "demo":
        return {
            "authenticated": False,
            "simulated": True,
            "name": "Local demo reviewer",
            "permissions": [
                "read",
                "edit",
                "audit",
                "review",
                "import",
                "sync",
                "chat",
            ],
            "csrf_token": None,
            "configured": configured(),
        }
    try:
        return public_identity(session_for(request, db)) | {"configured": configured()}
    except HTTPException:
        return {
            "authenticated": False,
            "simulated": False,
            "permissions": [],
            "configured": configured(),
        }


@router.get("/login")
def login(db=Depends(get_db)):
    if mode() != "connected":
        raise HTTPException(
            403, "Salesforce sign-in is only available in isolated connected mode."
        )
    if not configured():
        raise HTTPException(
            503, "Configure the External Client App and encryption key on the server."
        )
    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(64)
    db.add(
        OAuthState(
            id=digest(state),
            encrypted_verifier=seal(verifier),
            expires_at=int(time.time()) + 600,
        )
    )
    db.commit()
    params = {
        "response_type": "code",
        "client_id": os.environ["SALESFORCE_CLIENT_ID"],
        "redirect_uri": os.getenv(
            "SALESFORCE_REDIRECT_URI", "http://127.0.0.1:3001/api/auth/callback"
        ),
        "scope": "api refresh_token openid chatbot_api sfap_api",
        "state": state,
        "code_challenge": base64.urlsafe_b64encode(
            hashlib.sha256(verifier.encode()).digest()
        )
        .rstrip(b"=")
        .decode(),
        "code_challenge_method": "S256",
    }
    response = RedirectResponse(
        sf_domain() + "/services/oauth2/authorize?" + urlencode(params), status_code=303
    )
    response.set_cookie(
        "fairgate_oauth_state",
        state,
        max_age=600,
        httponly=True,
        samesite="lax",
        secure=os.getenv("COOKIE_SECURE", "false") == "true",
        path="/api/auth",
    )
    return response


@router.get("/callback")
def callback(
    request: Request,
    code: str = "",
    state: str = "",
    error: str = "",
    db=Depends(get_db),
):
    stored = db.get(OAuthState, digest(state)) if state else None
    if (
        error
        or not code
        or not stored
        or stored.expires_at < int(time.time())
        or not secrets.compare_digest(
            request.cookies.get("fairgate_oauth_state", ""), state
        )
    ):
        raise HTTPException(
            403, "OAuth authorization failed or expired. Restart sign-in."
        )
    verifier = unseal(stored.encrypted_verifier)
    db.delete(stored)
    db.commit()
    form = {
        "grant_type": "authorization_code",
        "client_id": os.environ["SALESFORCE_CLIENT_ID"],
        "redirect_uri": os.getenv(
            "SALESFORCE_REDIRECT_URI", "http://127.0.0.1:3001/api/auth/callback"
        ),
        "code": code,
        "code_verifier": verifier,
    }
    if os.getenv("SALESFORCE_CLIENT_SECRET"):
        form["client_secret"] = os.environ["SALESFORCE_CLIENT_SECRET"]
    try:
        with httpx.Client(timeout=20, follow_redirects=False) as client:
            response = client.post(sf_domain() + "/services/oauth2/token", data=form)
            if response.status_code != 200:
                raise HTTPException(
                    401, "Salesforce rejected the OAuth code exchange. Restart sign-in."
                )
            tokens = response.json()
            if sf_domain(tokens.get("instance_url")) != sf_domain():
                raise HTTPException(
                    403,
                    "OAuth returned an unexpected instance. Configure the exact My Domain.",
                )
            info = client.get(
                sf_domain() + "/services/oauth2/userinfo",
                headers={"Authorization": "Bearer " + tokens["access_token"]},
            )
            if info.status_code != 200:
                raise HTTPException(401, "Salesforce identity verification failed.")
            user = info.json()
            org = user["organization_id"]
            uid = user["user_id"]
            if org != os.getenv("SALESFORCE_ORG_ID") or not re.fullmatch(
                "[A-Za-z0-9]{15,18}", uid
            ):
                raise HTTPException(
                    403, "This Salesforce organization is not authorized."
                )
            permissions = resolve_permissions(client, tokens["access_token"], uid)
    except (httpx.HTTPError, KeyError, ValueError):
        raise HTTPException(
            502, "Salesforce authentication is unavailable. Retry sign-in."
        )
    raw = secrets.token_urlsafe(48)
    session = AuthSession(
        id=digest(raw),
        csrf=secrets.token_urlsafe(32),
        organization_id=org,
        user_id=uid,
        display_name=user.get("name") or user.get("preferred_username") or uid,
        permissions=permissions,
        encrypted_tokens=seal(tokens),
        expires_at=int(time.time()) + 28800,
    )
    db.add(session)
    db.add(
        IntegrationEvent(
            operation="login",
            status="succeeded",
            organization_id=org,
            actor=uid,
            details={"permissions": permissions},
        )
    )
    db.commit()
    response = RedirectResponse(
        os.getenv("FRONTEND_ORIGIN", "http://127.0.0.1:3001") + "/integrations",
        status_code=303,
    )
    response.set_cookie(
        COOKIE,
        raw,
        max_age=28800,
        httponly=True,
        samesite="lax",
        secure=os.getenv("COOKIE_SECURE", "false") == "true",
        path="/",
    )
    response.delete_cookie("fairgate_oauth_state", path="/api/auth")
    return response


def resolve_permissions(client, token, uid):
    q = f"SELECT PermissionSet.Name FROM PermissionSetAssignment WHERE AssigneeId = '{uid}'"
    response = client.get(
        sf_domain()
        + f"/services/data/{os.getenv('SALESFORCE_API_VERSION','v66.0')}/query",
        params={"q": q},
        headers={"Authorization": "Bearer " + token},
    )
    if response.status_code != 200:
        raise HTTPException(403, "Cannot verify FAIRGATE permission-set assignments.")
    names = {r["PermissionSet"]["Name"] for r in response.json()["records"]}
    permissions = set()
    if names & {"Fairgate_Reader", "Fairgate_Operator", "Fairgate_Reviewer"}:
        permissions.add("read")
    if names & {"Fairgate_Operator", "Fairgate_Reviewer"}:
        permissions.update(["audit", "edit", "import", "chat"])
    if "Fairgate_Reviewer" in names:
        permissions.update(["review", "sync"])
    if not permissions:
        raise HTTPException(
            403, "Assign a FAIRGATE permission set to this Salesforce user."
        )
    return sorted(permissions)


@router.post("/logout")
def logout(request: Request, db=Depends(get_db)):
    session = require_permission("read")(request, db)
    if session:
        tokens = unseal(session.encrypted_tokens)
        try:
            with httpx.Client(timeout=10) as client:
                client.post(
                    sf_domain() + "/services/oauth2/revoke",
                    data={
                        "token": tokens.get("refresh_token") or tokens["access_token"]
                    },
                )
        except httpx.HTTPError:
            pass
        db.delete(session)
        db.commit()
    response = JSONResponse({"status": "signed_out"})
    response.delete_cookie(COOKIE, path="/")
    return response
