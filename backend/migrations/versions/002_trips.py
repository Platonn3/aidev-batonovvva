"""S3: trip and organizer membership are created in one transaction."""

from alembic import op

revision = "002_trips"
down_revision = "001_accounts"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""CREATE TABLE trips (
      id uuid PRIMARY KEY, title text NOT NULL, start_date date NOT NULL,
      end_date date NOT NULL, destination text NOT NULL,
      organizer_id uuid NOT NULL REFERENCES users(id), deleted_at timestamptz,
      next_event_id bigint NOT NULL DEFAULT 1,
      CHECK(end_date >= start_date))""")
    op.execute("""CREATE TABLE memberships (
      trip_id uuid NOT NULL REFERENCES trips(id), user_id uuid NOT NULL REFERENCES users(id),
      joined_at timestamptz NOT NULL, PRIMARY KEY(trip_id,user_id))""")
    op.execute("CREATE INDEX memberships_user_trip ON memberships(user_id,trip_id)")


def downgrade():
    op.drop_table("memberships")
    op.drop_table("trips")
