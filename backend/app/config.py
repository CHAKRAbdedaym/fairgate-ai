"""Validated, secret-free public configuration and protected local secrets."""

import os
from urllib.parse import urlparse
from fastapi import HTTPException


def mode():
    return os.getenv("APP_MODE", "demo")


def sf_domain(value=None):
    value = (value or os.getenv("SALESFORCE_INSTANCE_URL", "")).rstrip("/")
    parsed = urlparse(value)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or not parsed.hostname.endswith((".salesforce.com", ".force.com"))
        or parsed.path
        or parsed.query
        or parsed.fragment
        or parsed.username
        or parsed.port
    ):
        raise HTTPException(
            503, "Configure a trusted HTTPS Salesforce My Domain on the server."
        )
    return value


def validate_startup():
    if mode() not in ("demo", "connected"):
        raise RuntimeError("APP_MODE must be demo or connected.")
    if mode() == "connected":
        sf_domain()
        if "*" in os.getenv("CORS_ORIGINS", ""):
            raise RuntimeError("Wildcard CORS is forbidden in connected mode.")
        if (
            os.getenv("FRONTEND_ORIGIN", "").startswith("https:")
            and os.getenv("COOKIE_SECURE") != "true"
        ):
            raise RuntimeError("HTTPS deployment requires secure cookies.")
        for key in (
            "SESSION_ENCRYPTION_KEY",
            "SALESFORCE_CLIENT_ID",
            "SALESFORCE_ORG_ID",
        ):
            if not os.getenv(key):
                raise RuntimeError(
                    f"{key} is required in connected mode; use scripts/configure.py."
                )
        if "connected" not in os.getenv("DATABASE_URL", ""):
            raise RuntimeError(
                "Connected mode requires an explicitly named connected database, separate from demo data."
            )


def public_settings():
    return {
        "mode": mode(),
        "delivery_enabled": False,
        "authentication": (
            "Salesforce OAuth + PKCE"
            if mode() == "connected"
            else "Local simulated reviewer"
        ),
        "single_worker_required": True,
        "agentforce_configured": bool(os.getenv("AGENTFORCE_AGENT_ID")),
        "salesforce_configured": bool(
            os.getenv("SALESFORCE_INSTANCE_URL") and os.getenv("SALESFORCE_CLIENT_ID")
        ),
        "write_enabled": os.getenv("SALESFORCE_WRITE_ENABLED", "false").lower()
        == "true",
        "policy": {"critical": 35, "high": 25, "medium": 10, "low": 5, "cap": 100},
    }
