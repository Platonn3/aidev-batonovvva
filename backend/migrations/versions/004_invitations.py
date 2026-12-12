"""S5: invitation secrets are stored only as digests."""

from alembic import op

revision = "004_invitations"
down_revision = "003_events"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""CREATE TABLE invitations (
      id uuid PRIMARY KEY, trip_id uuid NOT NULL REFERENCES trips(id),
      token_hash bytea NOT NULL UNIQUE, created_at timestamptz NOT NULL)""")


def downgrade():
    op.drop_table("invitations")
