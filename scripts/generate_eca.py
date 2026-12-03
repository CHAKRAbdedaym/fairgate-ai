"""Generate a secret-free ECA header and local OAuth settings. Configure global policy in Salesforce Setup."""

from pathlib import Path
from xml.sax.saxutils import escape
import re

email = input(
    "External Client App administrator email (local terminal, not chat): "
).strip()
if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
    raise SystemExit("A valid administrator email is required.")
root = Path(__file__).resolve().parents[1] / "salesforce/force-app/main/default"
ns = "http://soap.sforce.com/2006/04/metadata"
for folder, name, text in [
    (
        "externalClientApps",
        "FairgateClient.eca-meta.xml",
        f'<ExternalClientApplication xmlns="{ns}"><contactEmail>{escape(email)}</contactEmail><description>FAIRGATE governance OAuth client. No campaign delivery.</description><distributionState>Local</distributionState><label>FAIRGATE AI</label></ExternalClientApplication>',
    ),
    (
        "extlClntAppOauthSettings",
        "FairgateClientOauth.ecaOauth-meta.xml",
        f'<ExtlClntAppOauthSettings xmlns="{ns}"><commaSeparatedOauthScopes>Api,RefreshToken,OpenID,Chatbot,SFApiPlatform</commaSeparatedOauthScopes><externalClientApplication>FairgateClient</externalClientApplication><label>FAIRGATE OAuth</label></ExtlClntAppOauthSettings>',
    ),
]:
    directory = root / folder
    directory.mkdir(exist_ok=True)
    (directory / name).write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n' + text + "\n"
    )
# This component is ignored by Git because retrieval may populate consumer credentials.
policy = (
    root / "extlClntAppGlobalOauthSets" / "FairgateClientGlobal.ecaGlblOauth-meta.xml"
)
if not policy.exists():
    policy.parent.mkdir(exist_ok=True)
    policy.write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<ExtlClntAppGlobalOauthSettings xmlns="http://soap.sforce.com/2006/04/metadata">
<callbackUrl>http://localhost:3001/api/auth/callback</callbackUrl>
<externalClientApplication>FairgateClient</externalClientApplication>
<isConsumerSecretOptional>true</isConsumerSecretOptional>
<isIntrospectAllTokens>false</isIntrospectAllTokens>
<isNamedUserJwtEnabled>true</isNamedUserJwtEnabled>
<isPkceRequired>true</isPkceRequired>
<isSecretRequiredForRefreshToken>false</isSecretRequiredForRefreshToken>
<label>FAIRGATE Local OAuth</label>
<shouldRotateConsumerKey>false</shouldRotateConsumerKey>
<shouldRotateConsumerSecret>false</shouldRotateConsumerSecret>
</ExtlClntAppGlobalOauthSettings>
"""
    )
    policy.chmod(0o600)
print(
    "Generated ECA header/scopes and preserved or initialized private global OAuth policy. Deploy all three component types; keep global metadata out of Git. Use public S256 PKCE and JWT user tokens for the local connected workspace."
)
