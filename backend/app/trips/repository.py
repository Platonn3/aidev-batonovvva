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

    def members(self, conn, trip):
        rows = (
            conn.execute(
                text(
                    "SELECT users.id,users.email,users.display_name FROM memberships JOIN users ON users.id=memberships.user_id WHERE memberships.trip_id=:trip ORDER BY memberships.joined_at,users.id"
                ),
                {"trip": trip["id"]},
            )
            .mappings()
            .all()
        )
        return [
            {
                "user": {
                    "id": str(row["id"]),
                    "email": row["email"],
                    "display_name": row["display_name"],
                },
                "role": "organizer" if row["id"] == trip["organizer_id"] else "participant",
            }
            for row in rows
        ]

    def update(self, conn, trip_id, values):
        return (
            conn.execute(
                text(
                    "UPDATE trips SET title=:title,start_date=:start_date,end_date=:end_date,destination=:destination WHERE id=:id RETURNING *"
                ),
                {**values, "id": trip_id},
            )
            .mappings()
            .one()
        )

    def delete(self, conn, trip_id, now):
        conn.execute(
            text("UPDATE trips SET deleted_at=:now WHERE id=:id"), {"id": trip_id, "now": now}
        )
