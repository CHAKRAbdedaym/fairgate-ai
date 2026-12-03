"""Keep Agentforce history accessible across the same Salesforce user's sessions."""

from alembic import op
import sqlalchemy as sa

revision = "0004_conversation_owner"
down_revision = "0003_contact_identity"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "agent_conversations", sa.Column("owner_user_id", sa.String(30), nullable=True)
    )
    # Backfill only where the original authenticated session still exists.
    op.execute(
        "UPDATE agent_conversations SET owner_user_id = (SELECT user_id FROM auth_sessions WHERE auth_sessions.id = agent_conversations.owner_session)"
    )


def downgrade():
    op.drop_column("agent_conversations", "owner_user_id")
