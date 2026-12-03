"""Local terminal-only bootstrap. Never enter passwords, private keys or codes into chat."""

from pathlib import Path
import os, secrets, getpass
from cryptography.fernet import Fernet
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
p = ROOT / ".env"
values = dict(dotenv_values(p)) if p.exists() else {}
print(
    "FAIRGATE connected configuration. Values remain in your local .env (0600); never commit it."
)
print(
    "Use a free Developer Edition with Agentforce. No paid service or billing is configured."
)


def ask(key, label, default=""):
    current = values.get(key) or default
    value = input(f"{label} [{current}]: ").strip()
    values[key] = value or current


ask(
    "SALESFORCE_INSTANCE_URL", "Salesforce My Domain URL (https://...my.salesforce.com)"
)
ask("SALESFORCE_ORG_ID", "Authorized Organization ID (00D...)")
ask("SALESFORCE_CLIENT_ID", "External Client App consumer key")
secret = getpass.getpass(
    "ECA secret (optional for a public PKCE client; blank keeps existing): "
)
if secret:
    values["SALESFORCE_CLIENT_SECRET"] = secret
ask("AGENTFORCE_AGENT_ID", "Activated agent ID (optional until published)")
values.setdefault("SESSION_ENCRYPTION_KEY", Fernet.generate_key().decode())
values.setdefault("AGENT_BRIDGE_TOKEN", secrets.token_urlsafe(48))
values.update(
    {
        "APP_MODE": "connected",
        "DATABASE_URL": "sqlite:///./backend/fairgate-connected.db",
        "COOKIE_SECURE": "false",
        "FRONTEND_ORIGIN": "http://localhost:3001",
        "SALESFORCE_REDIRECT_URI": "http://localhost:3001/api/auth/callback",
        "CORS_ORIGINS": "http://127.0.0.1:3001,http://localhost:3001",
        "SALESFORCE_WRITE_ENABLED": "false",
        "SALESFORCE_API_VERSION": "v66.0",
    }
)
# dotenv quoting prevents spaces or special characters changing the configuration meaning.
with p.open("w") as f:
    for k, v in values.items():
        if "\n" in (v or "") or "\r" in (v or ""):
            raise SystemExit("Multiline configuration values are not accepted.")
        f.write(k + "='" + (v or "").replace("\\", "\\\\").replace("'", "\\'") + "'\n")
os.chmod(p, 0o600)
print(
    "Saved local configuration. Review server policy before setting SALESFORCE_WRITE_ENABLED=true. Sign in through /api/auth/login after starting the app. Use localhost consistently so cookies match the callback host."
)
