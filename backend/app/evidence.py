"""Downloadable evidence derives only from stored campaign/audit/decision records."""

import io, json
from html import escape
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy import select
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)
from .auth import require_permission
from .db import get_db
from .models import Campaign, Audit, Approval, CampaignRevision
from .services import require, latest, audit_json, serialize

router = APIRouter(
    prefix="/api", tags=["Evidence"], dependencies=[Depends(require_permission("read"))]
)


def evidence_data(id, db):
    c = require(db, Campaign, id)
    audits = list(
        db.scalars(select(Audit).where(Audit.campaign_id == id).order_by(Audit.id))
    )
    return {
        "campaign": {
            "id": c.id,
            "name": c.name,
            "version": c.version,
            "status": c.status,
            "external_id": c.external_id,
        },
        "audits": [audit_json(db, a) for a in audits],
        "revisions": [
            serialize(r)
            for r in db.scalars(
                select(CampaignRevision)
                .where(CampaignRevision.campaign_id == id)
                .order_by(CampaignRevision.version)
            )
        ],
        "approvals": [
            serialize(p)
            for p in db.scalars(select(Approval).where(Approval.campaign_id == id))
        ],
        "disclaimer": "Internal prototype risk indicator. Not a compliance certification. No messages have been sent.",
    }


@router.get("/campaigns/{id}/eligibility")
def eligibility(id: int, db=Depends(get_db)):
    from .services import gate

    c = require(db, Campaign, id)
    a = latest(db, c)
    try:
        if not a:
            raise HTTPException(409, "A current completed audit is required.")
        gate(db, c, a)
        return {
            "eligible": True,
            "campaign_version": c.version,
            "audit_id": a.id,
            "human_approval_required": True,
        }
    except HTTPException as exc:
        return {
            "eligible": False,
            "campaign_version": c.version,
            "audit_id": a.id if a else None,
            "reason": exc.detail,
            "human_approval_required": True,
        }


@router.get("/campaigns/{id}/evidence.json")
def json_report(id: int, db=Depends(get_db)):
    return Response(
        json.dumps(evidence_data(id, db), ensure_ascii=False, indent=2),
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="fairgate-campaign-{id}.json"'
        },
    )


@router.get("/campaigns/{id}/report.pdf")
def pdf_report(id: int, db=Depends(get_db)):
    data = evidence_data(id, db)
    buffer = io.BytesIO()
    styles = getSampleStyleSheet()
    story = []

    def para(text, style="BodyText"):
        return Paragraph(escape(str(text)).replace("\n", "<br/>"), styles[style])

    story.extend(
        [
            para("FAIRGATE AI — Governance Evidence", "Title"),
            para(data["campaign"]["name"], "Heading1"),
            para(
                f"Campaign #{id} · Version {data['campaign']['version']} · {data['campaign']['status']}"
            ),
            Spacer(1, 15),
            para(data["disclaimer"]),
            Spacer(1, 16),
        ]
    )
    rows = [["Audit", "Version", "Status", "Risk", "Findings"]] + [
        [
            str(a["id"]),
            str(a["campaign_version"]),
            a["status"],
            str(a["risk_score"]),
            str(len(a["findings"])),
        ]
        for a in data["audits"]
    ]
    table = Table(rows, colWidths=[65, 65, 140, 65, 65])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#173b69")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#d8e1ed")),
                ("PADDING", (0, 0), (-1, -1), 9),
            ]
        )
    )
    story.append(table)
    for a in data["audits"]:
        story.extend(
            [
                Spacer(1, 18),
                para(
                    f"Audit #{a['id']} — v{a['campaign_version']} — Risk {a['risk_score']}/100",
                    "Heading2",
                ),
                para(
                    f"Created {a['created_at']} · Completed {a['completed_at'] or 'not completed'}"
                ),
            ]
        )
        for f in a["findings"]:
            story.extend(
                [
                    para(f"{f['severity'].upper()} · {f['title']}", "Heading3"),
                    para(f["explanation"]),
                    para("Evidence: " + json.dumps(f["evidence"], ensure_ascii=False)),
                    para(
                        f"Affected: {f['affected_count']} · Contribution: {f['risk_contribution']} · Blocking: {f['blocking']}"
                    ),
                    para("Recommendation: " + f["recommendation"]),
                ]
            )
        if a.get("remediation"):
            story.extend(
                [
                    para("Remediation proposal", "Heading3"),
                    para(a["remediation"]["proposed_content"]),
                    para(
                        "Selected choices: "
                        + ", ".join(
                            x["title"]
                            for x in a["remediation"]["corrections"]
                            if x["selected"]
                        )
                    ),
                ]
            )
    story.extend([Spacer(1, 18), para("Versions and comparison", "Heading2")])
    for r in data["revisions"]:
        story.extend(
            [
                para(
                    f"Version {r['version']} · Audience {len(r['snapshot']['recipients'])}",
                    "Heading3",
                ),
                para("Subject: " + r["snapshot"]["subject"]),
                para(r["snapshot"]["marketing_content"]),
            ]
        )
    story.append(para("Human decisions", "Heading2"))
    for p in data["approvals"]:
        story.extend(
            [
                para(
                    f"{p['decision']} · {p['reviewer']} · v{p['campaign_version']} · Audit #{p['audit_id']}"
                ),
                para(p["timestamp"] + " · " + (p["comments"] or "No comments")),
            ]
        )
    story.append(
        para(
            "Full multilingual source and structured evidence are available in the companion JSON export."
        )
    )
    SimpleDocTemplate(
        buffer, pagesize=A4, title="FAIRGATE Governance Evidence", author="FAIRGATE AI"
    ).build(story)
    return Response(
        buffer.getvalue(),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="fairgate-campaign-{id}.pdf"'
        },
    )
