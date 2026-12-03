"""Read-only real-org/browser verification. Requires a completed owner OAuth login.
This is a trusted local test runner with server database/key access, not a public
session-creation API. It copies a validated identity into a 30-minute QA session,
excludes refresh tokens and deletes that temporary session on exit.
"""

import sys, time, json, secrets, shutil, argparse

parser = argparse.ArgumentParser(
    description="Read-only live Salesforce/Agentforce Chrome verification. Uses a temporary QA session derived from an existing owner OAuth session; no tokens are printed."
)
parser.add_argument("--campaign-id", type=int, required=True)
parser.add_argument("--confirm-live-dev-org", action="store_true", required=True)
args = parser.parse_args()
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
import os

os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
from backend.app.db import Session
from backend.app.models import AuthSession, Campaign
from backend.app.auth import seal, unseal, digest, resolve_permissions
from backend.app.salesforce import UserSalesforce
from sqlalchemy import select
from playwright.sync_api import sync_playwright, expect

raw = secrets.token_urlsafe(40)
passed = False
expected_subject = ""
expected_count = 0
with Session() as db:
    source = db.scalar(
        select(AuthSession)
        .where(AuthSession.expires_at > int(time.time()))
        .order_by(AuthSession.created_at)
    )
    assert source
    sf = UserSalesforce(source, db)
    assert (
        sf.query("SELECT OrganizationType FROM Organization LIMIT 1")[0][
            "OrganizationType"
        ]
        == "Developer Edition"
    )
    campaign = db.get(Campaign, args.campaign_id)
    assert (
        campaign and campaign.external_id
    ), "Select an imported synthetic development campaign."
    expected_subject = campaign.subject
    expected_count = len(campaign.recipients)
    tokens = unseal(source.encrypted_tokens)
    tokens.pop("refresh_token", None)
    clone = AuthSession(
        id=digest(raw),
        csrf=secrets.token_hex(32),
        organization_id=source.organization_id,
        user_id=source.user_id,
        display_name=source.display_name,
        permissions=resolve_permissions(sf.client, sf.token, source.user_id),
        encrypted_tokens=seal(tokens),
        expires_at=int(time.time()) + 1800,
    )
    db.add(clone)
    db.commit()
    sf.close()
errors = []
results = []
try:
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            executable_path=shutil.which("google-chrome"),
            args=["--no-sandbox"],
        )
        context = browser.new_context(viewport={"width": 1920, "height": 1080})
        context.add_cookies(
            [
                {
                    "name": "fairgate_session",
                    "value": raw,
                    "url": "http://localhost:3001",
                    "httpOnly": True,
                    "sameSite": "Lax",
                }
            ]
        )
        page = context.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        for route in [
            "/",
            "/campaigns",
            f"/campaigns/{args.campaign_id}",
            "/audit",
            "/remediation",
            "/governance",
            "/history",
            "/integrations",
            "/agentforce",
            "/reports",
            "/settings",
        ]:
            page.goto(
                "http://localhost:3001" + route, wait_until="networkidle", timeout=90000
            )
            expect(page.locator("main")).to_be_visible()
            assert page.get_by_text("Local demo reviewer", exact=True).count() == 0
            assert (
                page.get_by_role(
                    "heading", name="Sign in to your Salesforce workspace"
                ).count()
                == 0
            )
            results.append(route)
            page.screenshot(
                path="artifacts/connected-"
                + (route.replace("/", "-").strip("-") or "overview")
                + "-1920.png",
                full_page=True,
            )
        page.goto("http://localhost:3001/agentforce", wait_until="networkidle")
        page.get_by_label("Agent campaign context").select_option(str(args.campaign_id))
        page.get_by_role("button", name="Start session", exact=True).click()
        expect(page.get_by_label("Message Agentforce")).to_be_enabled(timeout=70000)
        page.get_by_label("Message Agentforce").fill(
            "Retrieve the actual campaign subject and total recipient count. Use GetCampaign, do not infer totals from audit finding counts."
        )
        page.get_by_role("button", name="Send", exact=True).click()
        expect(page.locator(".chat-message.assistant")).to_have_count(1, timeout=70000)
        reply = page.locator(".chat-message.assistant p").inner_text()
        print("REAL_BROWSER_AGENT_REPLY", reply, flush=True)
        assert (
            str(expected_count) in reply and expected_subject in reply
        ), "Agent failed requested factual grounding"
        page.screenshot(
            path="artifacts/connected-agentforce-conversation-1920.png", full_page=True
        )
        page.get_by_role("button", name="End session", exact=True).click()
        page.wait_for_timeout(1500)
        page.reload(wait_until="networkidle")
        expect(
            page.get_by_role(
                "button", name=f"Campaign {args.campaign_id}", exact=False
            ).first
        ).to_be_visible(timeout=15000)
        page.set_viewport_size({"width": 390, "height": 844})
        for route in [
            "/",
            "/campaigns",
            "/audit",
            "/remediation",
            "/governance",
            "/history",
            "/integrations",
            "/agentforce",
            "/reports",
            "/settings",
        ]:
            page.goto(
                "http://localhost:3001" + route, wait_until="networkidle", timeout=90000
            )
            assert page.evaluate(
                "document.documentElement.scrollWidth <= window.innerWidth + 2"
            ), route
        assert not errors, errors
        passed = True
        browser.close()
finally:
    Path("artifacts/connected-browser-results.json").write_text(
        json.dumps(
            {
                "routes": results,
                "page_errors": errors,
                "live_salesforce": True,
                "auth": "QA session derived server-side from completed real owner OAuth, live org/permission verified; browser OAuth itself completed manually.",
                "agent_reply": locals().get("reply"),
                "mobile_width": 390,
                "desktop_width": 1920,
                "live_agentforce": passed,
                "passed": passed,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    with Session() as db:
        row = db.get(AuthSession, digest(raw))
        if row:
            db.delete(row)
            db.commit()
