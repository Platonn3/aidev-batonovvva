"""Trip storage uses the Connection owned by the application service."""

from uuid import uuid4

from sqlalchemy import text


def trip_json(row):
    return {
        key: str(row[key])
        for key in ["id", "title", "start_date", "end_date", "destination", "organizer_id"]
    }


class TripRepository:
    def create(self, conn, user_id, values):
        trip_id = uuid4()
        row = (
            conn.execute(
                text(
                    "INSERT INTO trips(id,title,start_date,end_date,destination,organizer_id) VALUES(:id,:title,:start_date,:end_date,:destination,:user) RETURNING *"
                ),
                {**values, "id": trip_id, "user": user_id},
            )
            .mappings()
            .one()
        )
        conn.execute(
            text("INSERT INTO memberships(trip_id,user_id,joined_at) VALUES(:trip,:user,now())"),
            {"trip": trip_id, "user": user_id},
        )
        return row

    def list(self, conn, user_id):
        return (
            conn.execute(
                text(
                    "SELECT trips.* FROM trips JOIN memberships ON memberships.trip_id=trips.id WHERE memberships.user_id=:user AND trips.deleted_at IS NULL ORDER BY trips.start_date,trips.id"
                ),
                {"user": user_id},
            )
            .mappings()
            .all()
        )
