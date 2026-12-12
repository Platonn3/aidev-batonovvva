"""Invitation/member writes share the service's transaction and trip lock."""

from uuid import uuid4

from sqlalchemy import text

from app.trips.errors import TripError


class InvitationRepository:
    def create(self, conn, trip_id, digest, now):
        conn.execute(
            text(
                "INSERT INTO invitations(id,trip_id,token_hash,created_at) VALUES(:id,:trip,:digest,:now)"
            ),
            {"id": uuid4(), "trip": trip_id, "digest": digest, "now": now},
        )

    def find(self, conn, digest):
        row = (
            conn.execute(
                text(
                    "SELECT invitations.trip_id FROM invitations JOIN trips ON trips.id=invitations.trip_id WHERE token_hash=:digest AND trips.deleted_at IS NULL"
                ),
                {"digest": digest},
            )
            .mappings()
            .first()
        )
        if row is None:
            raise TripError("not_found")
        return row["trip_id"]

    def join(self, conn, trip_id, user_id, now):
        row = conn.execute(
            text(
                "INSERT INTO memberships(trip_id,user_id,joined_at) VALUES(:trip,:user,:now) ON CONFLICT DO NOTHING RETURNING user_id"
            ),
            {"trip": trip_id, "user": user_id, "now": now},
        ).first()
        return row is None
