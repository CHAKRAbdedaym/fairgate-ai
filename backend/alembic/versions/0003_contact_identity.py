"""Salesforce Contact identity is its record ID; duplicate email addresses are valid."""

from alembic import op

revision = "0003_contact_identity"
down_revision = "0002_enterprise"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table(
        "contacts", naming_convention={"uq": "uq_%(table_name)s_%(column_0_name)s"}
    ) as batch:
        batch.drop_constraint("uq_contacts_email", type_="unique")


def downgrade():
    # A downgrade cannot safely force legitimate duplicate CRM emails back into a unique field.
    raise RuntimeError(
        "Contact-email uniqueness downgrade is intentionally unsupported; restore a reviewed backup instead."
    )
