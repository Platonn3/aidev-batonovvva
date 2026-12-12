"""S4: events owned by a member; numeric IDs scoped to a trip."""

from alembic import op

revision = "003_events"
down_revision = "002_trips"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""CREATE TABLE events (
      trip_id uuid NOT NULL REFERENCES trips(id), id bigint NOT NULL CHECK(id>0),
      owner_id uuid NOT NULL, title text NOT NULL CHECK(btrim(title)<>''),
      event_date date NOT NULL, event_time time without time zone NOT NULL,
      description text NOT NULL, location text,
      PRIMARY KEY(trip_id,id),
      FOREIGN KEY(trip_id,owner_id) REFERENCES memberships(trip_id,user_id))""")
    op.execute("CREATE INDEX events_route ON events(trip_id,event_date,event_time,id)")


def downgrade():
    op.drop_table("events")
