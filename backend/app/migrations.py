"""Non-destructive upgrade of the known legacy schema, followed by versioned Alembic migrations."""

from pathlib import Path
from sqlalchemy import inspect
from alembic import command
from alembic.config import Config

LEGACY = {
    "campaigns",
    "contacts",
    "campaign_recipients",
    "campaign_revisions",
    "audits",
    "audit_findings",
    "remediation_proposals",
    "approvals",
    "audit_events",
}


def upgrade(engine):
    root = Path(__file__).resolve().parents[2]
    cfg = Config(str(root / "alembic.ini"))
    with engine.connect() as connection:
        sqlite = engine.dialect.name == "sqlite"
        if sqlite:
            connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
            connection.commit()
        try:
            with connection.begin():
                if sqlite:
                    connection.exec_driver_sql("BEGIN IMMEDIATE")
                tables = set(inspect(connection).get_table_names())
                cfg.attributes["connection"] = connection
                if tables and "alembic_version" not in tables:
                    if not LEGACY.issubset(tables):
                        raise RuntimeError(
                            "Unknown legacy schema. Back up data and migrate explicitly; no destructive initialization was performed."
                        )
                    from .db import Base

                    for name in LEGACY:
                        if not {
                            c.name for c in Base.metadata.tables[name].columns
                        }.issubset(
                            {c["name"] for c in inspect(connection).get_columns(name)}
                        ):
                            raise RuntimeError(
                                "Legacy columns differ from baseline. Back up and inspect before migration."
                            )
                    command.stamp(cfg, "0001_legacy")
                command.upgrade(cfg, "head")
                if (
                    sqlite
                    and connection.exec_driver_sql(
                        "PRAGMA foreign_key_check"
                    ).fetchall()
                ):
                    raise RuntimeError(
                        "Migration detected invalid foreign keys; upgrade rolled back."
                    )
        finally:
            if sqlite:
                connection.exec_driver_sql("PRAGMA foreign_keys=ON")
                connection.commit()
