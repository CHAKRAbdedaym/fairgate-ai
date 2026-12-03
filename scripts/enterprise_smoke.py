"""New enterprise screens and honest failure states against running local services.
A controlled HTTP failure is injected for the final error-state check only.
"""

import json, os, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

base = os.getenv("SMOKE_URL", "http://127.0.0.1:3001")
out = Path("artifacts")
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=True,
        executable_path=shutil.which("google-chrome"),
        args=["--no-sandbox"],
    )
    page = browser.new_page(viewport={"width": 1920, "height": 1080})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(base + "/agentforce", wait_until="networkidle")
    expect(
        page.get_by_role("heading", name="Agentforce Workspace", exact=True)
    ).to_be_visible()
    expect(
        page.get_by_role("heading", name="Agentforce is unavailable", exact=True)
    ).to_be_visible()
    expect(
        page.get_by_role("button", name="Start session", exact=True)
    ).to_be_disabled()
    expect(page.get_by_role("button", name="Send", exact=True)).to_be_disabled()
    page.screenshot(path=str(out / "enterprise-agentforce-1920.png"), full_page=True)
    page.goto(base + "/integrations", wait_until="networkidle")
    expect(
        page.get_by_role("button", name="Test Connection", exact=True)
    ).to_be_disabled()
    expect(
        page.get_by_role("button", name="Load authorized campaigns", exact=True)
    ).to_be_disabled()
    page.screenshot(path=str(out / "enterprise-integrations-1920.png"), full_page=True)
    page.goto(base + "/reports", wait_until="networkidle")
    expect(
        page.get_by_role("heading", name="Reports & Evidence", exact=True)
    ).to_be_visible()
    with page.expect_download() as download:
        page.get_by_role("link", name="PDF report", exact=True).first.click()
    artifact = download.value
    artifact.save_as(str(out / "browser-campaign-report.pdf"))
    assert (out / "browser-campaign-report.pdf").read_bytes().startswith(b"%PDF")
    with page.expect_download() as download:
        page.get_by_role("link", name="Full JSON", exact=True).first.click()
    download.value.save_as(str(out / "browser-campaign-evidence.json"))
    assert "audits" in json.loads((out / "browser-campaign-evidence.json").read_text())
    page.goto(base + "/settings", wait_until="networkidle")
    expect(
        page.get_by_role("heading", name="Settings & Diagnostics", exact=True)
    ).to_be_visible()
    assert not page.locator("input[type=password]").count()
    # Mobile app-level overflow check on every enterprise route. Horizontal tables stay internally scrollable.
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
        "/demo",
    ]:
        page.goto(base + route, wait_until="networkidle")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
            route + " overflows the page"
        )
    page.get_by_role("button", name="Toggle navigation", exact=True).click()
    expect(page.get_by_role("navigation", name="Main navigation")).to_be_visible()
    page.get_by_role("button", name="Close navigation", exact=True).click()
    # This error case is explicitly transport-mocked. Other checks use the actual backend.
    page.route(
        "**/api/campaigns",
        lambda r: r.fulfill(
            status=503,
            content_type="application/json",
            body='{"detail":"Controlled browser test: CRM service unavailable"}',
        ),
    )
    page.goto(base + "/campaigns", wait_until="networkidle")
    expect(page.get_by_role("alert")).to_contain_text(
        "Controlled browser test: CRM service unavailable"
    )
    page.unroute("**/api/campaigns")
    page.route(
        "**/api/settings",
        lambda r: r.fulfill(
            status=503,
            content_type="application/json",
            body='{"detail":"Controlled browser test: configuration unavailable"}',
        ),
    )
    page.goto(base + "/", wait_until="networkidle")
    expect(page.get_by_role("heading", name="Workspace unavailable")).to_be_visible()
    expect(page.get_by_role("alert")).to_contain_text("configuration unavailable")
    page.unroute("**/api/settings")
    page.get_by_role("button", name="Retry connection").click()
    expect(page.get_by_role("heading", name="Governance overview")).to_be_visible(
        timeout=15000
    )
    assert not errors, errors
    browser.close()
result = {
    "result": "passed",
    "real_local_backend_checks": [
        "new enterprise navigation",
        "truthful unavailable Agentforce",
        "disabled unconfigured Salesforce operations",
        "PDF and JSON downloads",
        "all 11 routes at 390px",
        "mobile navigation",
    ],
    "controlled_mock_checks": ["HTTP 503 error state"],
    "javascript_errors": errors,
    "live_salesforce": False,
    "live_agentforce": False,
}
(out / "enterprise-browser-results.json").write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2))
