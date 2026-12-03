"""Frozen SQLite schema migration. New schema changes require new revisions."""

from alembic import op

revision = "0002_enterprise"
down_revision = "0001_legacy"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        "CREATE TABLE agent_conversations (\n\tid VARCHAR(40) NOT NULL, \n\towner_session VARCHAR(64), \n\torganization_id VARCHAR(30), \n\texternal_session_id VARCHAR(120), \n\tcampaign_id INTEGER, \n\tsequence INTEGER, \n\tstatus VARCHAR(20), \n\tcreated_at VARCHAR(40), \n\tPRIMARY KEY (id)\n)"
    )
    op.execute(
        "CREATE TABLE auth_sessions (\n\tid VARCHAR(64) NOT NULL, \n\tcsrf VARCHAR(64), \n\torganization_id VARCHAR(30), \n\tuser_id VARCHAR(30), \n\tdisplay_name VARCHAR(160), \n\tpermissions JSON, \n\tencrypted_tokens TEXT, \n\texpires_at INTEGER, \n\tcreated_at VARCHAR(40), \n\tPRIMARY KEY (id)\n)"
    )
    op.execute(
        "CREATE TABLE integration_events (\n\tid INTEGER NOT NULL, \n\toperation VARCHAR(50), \n\tstatus VARCHAR(30), \n\tcampaign_id INTEGER, \n\torganization_id VARCHAR(30), \n\tactor VARCHAR(160), \n\texternal_id VARCHAR(30), \n\tdetails JSON, \n\ttimestamp VARCHAR(40), \n\tPRIMARY KEY (id)\n)"
    )
    op.execute(
        "CREATE TABLE oauth_states (\n\tid VARCHAR(64) NOT NULL, \n\tencrypted_verifier TEXT, \n\texpires_at INTEGER, \n\tPRIMARY KEY (id)\n)"
    )
    op.execute(
        "CREATE TABLE agent_messages (\n\tid INTEGER NOT NULL, \n\tconversation_id VARCHAR(40), \n\trole VARCHAR(20), \n\ttext TEXT, \n\tresponse_payload JSON, \n\ttimestamp VARCHAR(40), \n\tPRIMARY KEY (id), \n\tFOREIGN KEY(conversation_id) REFERENCES agent_conversations (id) ON DELETE CASCADE\n)"
    )
    op.execute(
        "CREATE TABLE consent_evidence (\n\tid INTEGER NOT NULL, \n\tcontact_id INTEGER, \n\tchannel VARCHAR(20), \n\tstate VARCHAR(20), \n\tsource VARCHAR(250), \n\ttimestamp VARCHAR(50), \n\treference TEXT, \n\texternal_id VARCHAR(30), \n\torganization_id VARCHAR(30), \n\tPRIMARY KEY (id), \n\tUNIQUE (organization_id, external_id), \n\tFOREIGN KEY(contact_id) REFERENCES contacts (id) ON DELETE CASCADE\n)"
    )
    op.execute(
        "CREATE TABLE salesforce_mappings (\n\tid INTEGER NOT NULL, \n\torganization_id VARCHAR(30) NOT NULL, \n\texternal_id VARCHAR(30) NOT NULL, \n\tcampaign_id INTEGER, \n\tsource_modified_at VARCHAR(50), \n\tcontent_external_id VARCHAR(30), \n\tcontent_version INTEGER, \n\tsource_fingerprint VARCHAR(64), \n\timported_at VARCHAR(40), \n\tlast_synced_at VARCHAR(40), \n\tsync_status VARCHAR(30), \n\tPRIMARY KEY (id), \n\tUNIQUE (organization_id, external_id), \n\tUNIQUE (campaign_id), \n\tFOREIGN KEY(campaign_id) REFERENCES campaigns (id) ON DELETE CASCADE\n)"
    )
    op.execute(
        "CREATE TABLE sync_operations (\n\tid INTEGER NOT NULL, \n\tapproval_id INTEGER, \n\torganization_id VARCHAR(30), \n\texternal_key VARCHAR(120), \n\tstatus VARCHAR(30), \n\tresult JSON, \n\tupdated_at VARCHAR(40), \n\tPRIMARY KEY (id), \n\tUNIQUE (approval_id), \n\tFOREIGN KEY(approval_id) REFERENCES approvals (id) ON DELETE CASCADE, \n\tUNIQUE (external_key)\n)"
    )


def downgrade():
    op.drop_table("sync_operations")
    op.drop_table("salesforce_mappings")
    op.drop_table("consent_evidence")
    op.drop_table("agent_messages")
    op.drop_table("oauth_states")
    op.drop_table("integration_events")
    op.drop_table("auth_sessions")
    op.drop_table("agent_conversations")
