"""Generate reproducible FAIRGATE DX metadata; no org credentials or records are included."""

from pathlib import Path
from xml.sax.saxutils import escape
import json

ROOT = Path(__file__).resolve().parents[1] / "salesforce"
BASE = ROOT / "force-app/main/default"
NS = "http://soap.sforce.com/2006/04/metadata"


def write(path, text):
    path = BASE / path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def xml(root, body):
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<{root} xmlns="{NS}">{body}</{root}>\n'


def field(obj, name, type="Text", length=255, **kwargs):
    bits = f'<fullName>{name}</fullName><label>{escape(name.removesuffix("__c").replace("_"," "))}</label><type>{type}</type>'
    if type == "Text":
        bits += f"<length>{length}</length>"
    if type == "LongTextArea":
        bits += "<length>32768</length><visibleLines>5</visibleLines>"
    if type == "Number":
        bits += "<precision>8</precision><scale>0</scale>"
    if type == "Checkbox":
        bits += "<defaultValue>false</defaultValue>"
    if type == "Lookup":
        bits += f'<referenceTo>{kwargs["reference"]}</referenceTo><relationshipLabel>{kwargs["relationship"]}</relationshipLabel><relationshipName>{kwargs["relationship"]}</relationshipName><deleteConstraint>SetNull</deleteConstraint>'
    if kwargs.get("external"):
        bits += "<externalId>true</externalId><unique>true</unique>"
    write(
        Path("objects") / obj / "fields" / f"{name}.field-meta.xml",
        xml("CustomField", bits),
    )


objects = [
    "Fairgate_Content__c",
    "Fairgate_Consent__c",
    "Fairgate_Audit__c",
    "Fairgate_Finding__c",
    "Fairgate_Approval__c",
]
for obj in objects:
    label = obj.removesuffix("__c").replace("_", " ")
    write(
        Path("objects") / obj / f"{obj}.object-meta.xml",
        xml(
            "CustomObject",
            f"<deploymentStatus>Deployed</deploymentStatus><label>{label}</label><pluralLabel>{label} Records</pluralLabel><nameField><displayFormat>FG-{{000000}}</displayFormat><label>Record Number</label><type>AutoNumber</type></nameField><sharingModel>ReadWrite</sharingModel>",
        ),
    )
    field(obj, "External_Key__c", length=120, external=True)
field("Contact", "Fairgate_Language__c", length=10)
field("Contact", "Fairgate_Demo_Key__c", length=120, external=True)
field("Campaign", "Fairgate_Demo_Key__c", length=120, external=True)
for obj in ["Fairgate_Content__c", "Fairgate_Audit__c"]:
    field(
        obj,
        "Campaign__c",
        "Lookup",
        reference="Campaign",
        relationship="Fairgate_" + ("Contents" if "Content" in obj else "Audits"),
    )
    field(obj, "Version__c", "Number")
for name, type_ in [
    ("Subject__c", "Text"),
    ("Body__c", "LongTextArea"),
    ("Language__c", "Text"),
    ("Variants_JSON__c", "LongTextArea"),
    ("Evidence_JSON__c", "LongTextArea"),
]:
    field("Fairgate_Content__c", name, type_)
field(
    "Fairgate_Consent__c",
    "Contact__c",
    "Lookup",
    reference="Contact",
    relationship="Fairgate_Consents",
)
for name in ["Channel__c", "State__c", "Source__c"]:
    field("Fairgate_Consent__c", name)
field("Fairgate_Consent__c", "Recorded_At__c", "DateTime")
field("Fairgate_Consent__c", "Evidence__c", "LongTextArea")
for name, type_ in [
    ("Risk_Score__c", "Number"),
    ("Eligible_Count__c", "Number"),
    ("Audience_Count__c", "Number"),
    ("Original_Risk__c", "Number"),
    ("Exclusions_JSON__c", "LongTextArea"),
    ("Status__c", "Text"),
    ("Snapshot_Hash__c", "Text"),
    ("Evidence_JSON__c", "LongTextArea"),
]:
    field("Fairgate_Audit__c", name, type_)
for obj, rel in [
    ("Fairgate_Finding__c", "Fairgate_Findings"),
    ("Fairgate_Approval__c", "Fairgate_Approvals"),
]:
    field(obj, "Audit__c", "Lookup", reference="Fairgate_Audit__c", relationship=rel)
for name, type_ in [
    ("Rule__c", "Text"),
    ("Severity__c", "Text"),
    ("Explanation__c", "LongTextArea"),
    ("Affected_Count__c", "Number"),
    ("Evidence_JSON__c", "LongTextArea"),
    ("Resolved__c", "Checkbox"),
]:
    field("Fairgate_Finding__c", name, type_)
for name, type_ in [
    ("Decision__c", "Text"),
    ("Reviewer__c", "Text"),
    ("Reviewed_At__c", "DateTime"),
    ("Comments__c", "LongTextArea"),
    ("Version__c", "Number"),
]:
    field("Fairgate_Approval__c", name, type_)
write(
    Path("customPermissions/Fairgate_Agent_Actions.customPermission-meta.xml"),
    xml(
        "CustomPermission",
        "<label>Invoke FAIRGATE Agent Actions</label><description>Allows the seven restricted governance actions, never approval or delivery.</description>",
    ),
)
classes = [
    "FairgateBridge",
    "FairgateActionResult",
    "FairgateGetCampaign",
    "FairgateRunAudit",
    "FairgateGetAuditStatus",
    "FairgateExplainFindings",
    "FairgateGetRemediation",
    "FairgateCompareVersions",
    "FairgateCheckEligibility",
]
for role in ["Reader", "Operator", "Reviewer"]:
    full = "Fairgate_" + role
    body = f"<label>FAIRGATE {role}</label><description>Explicit FAIRGATE {role.lower()} permissions; assign only to authorized users.</description><hasActivationRequired>false</hasActivationRequired>"
    if role != "Reader":
        body += "<customPermissions><enabled>true</enabled><name>Fairgate_Agent_Actions</name></customPermissions>"
        for cls in classes:
            body += f"<classAccesses><apexClass>{cls}</apexClass><enabled>true</enabled></classAccesses>"
    for obj in ["Campaign", "Contact", "CampaignMember"] + objects:
        writable = role == "Reviewer" and obj in [
            "Fairgate_Audit__c",
            "Fairgate_Finding__c",
            "Fairgate_Approval__c",
        ]
        # Standard CRM records are read-only from the application; synthetic seed uses an explicitly authorized CLI admin.
        body += f"<objectPermissions><allowCreate>{str(writable).lower()}</allowCreate><allowDelete>false</allowDelete><allowEdit>{str(writable).lower()}</allowEdit><allowRead>true</allowRead><modifyAllRecords>false</modifyAllRecords><object>{obj}</object><viewAllRecords>false</viewAllRecords></objectPermissions>"
    for objfolder in (BASE / "objects").iterdir():
        for f in (objfolder / "fields").glob("*.field-meta.xml"):
            fname = f.name.removesuffix(".field-meta.xml")
            writable = role == "Reviewer" and objfolder.name in [
                "Fairgate_Audit__c",
                "Fairgate_Finding__c",
                "Fairgate_Approval__c",
            ]
            body += f"<fieldPermissions><editable>{str(writable).lower()}</editable><field>{objfolder.name}.{fname}</field><readable>true</readable></fieldPermissions>"
    # Querying opt-out is mandatory; never infer consent if the field is unavailable.
    for name in ["Contact.Email", "Contact.HasOptedOutOfEmail"]:
        body += f"<fieldPermissions><editable>false</editable><field>{name}</field><readable>true</readable></fieldPermissions>"
    write(
        Path("permissionsets") / (full + ".permissionset-meta.xml"),
        xml("PermissionSet", body),
    )
(ROOT / "sfdx-project.json").write_text(
    json.dumps(
        {
            "packageDirectories": [{"path": "force-app", "default": True}],
            "name": "fairgate-governance",
            "namespace": "",
            "sfdcLoginUrl": "https://login.salesforce.com",
            "sourceApiVersion": "66.0",
        },
        indent=2,
    )
    + "\n"
)
print("Generated DX objects, fields and three least-privilege permission sets.")
