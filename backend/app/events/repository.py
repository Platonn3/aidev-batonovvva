"""Event SQL executes only inside a service-owned transaction."""

from sqlalchemy import text

from .route import order_route


def event_json(row):
    return {
        "id": str(row["id"]),
        "trip_id": str(row["trip_id"]),
        "owner_id": str(row["owner_id"]),
        "title": row["title"],
        "event_date": row["event_date"].isoformat(),
        "event_time": row["event_time"].strftime("%H:%M"),
        "description": row["description"],
        "location": row["location"],
    }


class EventRepository:
    def list(self, conn, trip_id):
        rows = (
            conn.execute(text("SELECT * FROM events WHERE trip_id=:trip"), {"trip": trip_id})
            .mappings()
            .all()
        )
        return order_route(event_json(row) for row in rows)

    def create(self, conn, trip, user_id, values):
        event_id = trip["next_event_id"]
        conn.execute(
            text("UPDATE trips SET next_event_id=next_event_id+1 WHERE id=:trip"),
            {"trip": trip["id"]},
        )
        row = (
            conn.execute(
                text(
                    "INSERT INTO events(trip_id,id,owner_id,title,event_date,event_time,description,location) VALUES(:trip,:id,:owner,:title,:event_date,:event_time,:description,:location) RETURNING *"
                ),
                {**values, "trip": trip["id"], "id": event_id, "owner": user_id},
            )
            .mappings()
            .one()
        )
        return event_json(row)

    def update(self, conn, event, values):
        row = (
            conn.execute(
                text(
                    "UPDATE events SET title=:title,event_date=:event_date,event_time=:event_time,description=:description,location=:location WHERE trip_id=:trip AND id=:id RETURNING *"
                ),
                {**values, "trip": event["trip_id"], "id": event["id"]},
            )
            .mappings()
            .one()
        )
        return event_json(row)

    def delete(self, conn, event):
        conn.execute(
            text("DELETE FROM events WHERE trip_id=:trip AND id=:id"),
            {"trip": event["trip_id"], "id": event["id"]},
        )
