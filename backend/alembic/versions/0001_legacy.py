"""Frozen SQLite schema migration. New schema changes require new revisions."""

from alembic import op

revision = "0001_legacy"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        "CREATE TABLE campaigns (\n\tid INTEGER NOT NULL, \n\tname VARCHAR(160), \n\tdescription TEXT, \n\tchannel VARCHAR(20), \n\tsubject VARCHAR(250), \n\tmarketing_content TEXT, \n\ttarget_audience VARCHAR(500), \n\tlanguage VARCHAR(10), \n\tstatus VARCHAR(40), \n\tlanguage_variants JSON, \n\tsupporting_evidence JSON, \n\tversion INTEGER, \n\toriginal_snapshot JSON, \n\texternal_id VARCHAR(30), \n\tcreated_at VARCHAR(40), \n\tupdated_at VARCHAR(40), \n\tPRIMARY KEY (id), \n\tUNIQUE (external_id)\n)"
    )
    op.execute(
        "CREATE TABLE contacts (\n\tid INTEGER NOT NULL, \n\tname VARCHAR(160), \n\temail VARCHAR(250), \n\tpreferred_language VARCHAR(10), \n\tmarketing_email_consent BOOLEAN, \n\tconsent_source VARCHAR(160), \n\tconsent_timestamp VARCHAR(40), \n\texternal_id VARCHAR(30), \n\tPRIMARY KEY (id), \n\tUNIQUE (email), \n\tUNIQUE (external_id)\n)"
    )
    op.execute(
        "CREATE TABLE audits (\n\tid INTEGER NOT NULL, \n\tcampaign_id INTEGER, \n\texecution_token VARCHAR(40), \n\tstatus VARCHAR(20), \n\trisk_score INTEGER, \n\tcampaign_version INTEGER, \n\tsnapshot JSON, \n\tagent_states JSON, \n\terror VARCHAR(500), \n\tcreated_at VARCHAR(40), \n\tcompleted_at VARCHAR(40), \n\tPRIMARY KEY (id), \n\tFOREIGN KEY(campaign_id) REFERENCES campaigns (id) ON DELETE CASCADE, \n\tUNIQUE (execution_token)\n)"
    )
    op.execute(
        "CREATE TABLE campaign_recipients (\n\tcampaign_id INTEGER NOT NULL, \n\tcontact_id INTEGER NOT NULL, \n\tPRIMARY KEY (campaign_id, contact_id), \n\tFOREIGN KEY(campaign_id) REFERENCES campaigns (id) ON DELETE CASCADE, \n\tFOREIGN KEY(contact_id) REFERENCES contacts (id) ON DELETE CASCADE\n)"
    )
    op.execute(
        "CREATE TABLE campaign_revisions (\n\tid INTEGER NOT NULL, \n\tcampaign_id INTEGER, \n\tversion INTEGER, \n\tsnapshot JSON, \n\tcreated_at VARCHAR(40), \n\tPRIMARY KEY (id), \n\tUNIQUE (campaign_id, version), \n\tFOREIGN KEY(campaign_id) REFERENCES campaigns (id) ON DELETE CASCADE\n)"
    )
    op.execute(
        "CREATE TABLE approvals (\n\tid INTEGER NOT NULL, \n\tcampaign_id INTEGER, \n\taudit_id INTEGER, \n\tcampaign_version INTEGER, \n\tdecision VARCHAR(20), \n\treviewer VARCHAR(120), \n\tcomments TEXT, \n\ttimestamp VARCHAR(40), \n\tPRIMARY KEY (id), \n\tFOREIGN KEY(campaign_id) REFERENCES campaigns (id) ON DELETE CASCADE, \n\tFOREIGN KEY(audit_id) REFERENCES audits (id) ON DELETE CASCADE\n)"
    )
    op.execute(
        "CREATE TABLE audit_events (\n\tid INTEGER NOT NULL, \n\tcampaign_id INTEGER, \n\taudit_id INTEGER, \n\tevent_type VARCHAR(80), \n\tdetails JSON, \n\ttimestamp VARCHAR(40), \n\tPRIMARY KEY (id), \n\tFOREIGN KEY(campaign_id) REFERENCES campaigns (id) ON DELETE CASCADE, \n\tFOREIGN KEY(audit_id) REFERENCES audits (id) ON DELETE CASCADE\n)"
    )
    op.execute(
        "CREATE TABLE audit_findings (\n\tid INTEGER NOT NULL, \n\taudit_id INTEGER, \n\tagent_type VARCHAR(60), \n\tseverity VARCHAR(20), \n\trule_id VARCHAR(60), \n\ttitle VARCHAR(250), \n\texplanation TEXT, \n\tevidence JSON, \n\taffected_count INTEGER, \n\trecommendation TEXT, \n\trisk_contribution INTEGER, \n\tblocking BOOLEAN, \n\tPRIMARY KEY (id), \n\tFOREIGN KEY(audit_id) REFERENCES audits (id) ON DELETE CASCADE\n)"
    )
    op.execute(
        "CREATE TABLE remediation_proposals (\n\tid INTEGER NOT NULL, \n\taudit_id INTEGER, \n\toriginal_content TEXT, \n\tproposed_content TEXT, \n\texcluded_recipients JSON, \n\tproposed_language_variants JSON, \n\tcorrections JSON, \n\tstatus VARCHAR(20), \n\tapplied_version INTEGER, \n\tPRIMARY KEY (id), \n\tUNIQUE (audit_id), \n\tFOREIGN KEY(audit_id) REFERENCES audits (id) ON DELETE CASCADE\n)"
    )


def downgrade():
    op.drop_table("remediation_proposals")
    op.drop_table("audit_findings")
    op.drop_table("audit_events")
    op.drop_table("approvals")
    op.drop_table("campaign_revisions")
    op.drop_table("campaign_recipients")
    op.drop_table("audits")
    op.drop_table("contacts")
    op.drop_table("campaigns")
