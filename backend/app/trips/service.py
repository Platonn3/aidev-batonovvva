"""Application transactions for the agreed MVP operations."""

from app.access import active_trip, require_member, require_user
from app.events.repository import EventRepository

from .repository import TripRepository, trip_json
from .validation import event_payload, trip_payload


class TripService:
    def __init__(self, auth):
        self.auth = auth
        self.engine = auth.engine
        self.repository = TripRepository()
        self.events = EventRepository()

    def create(self, token, payload):
        with self.engine.begin() as conn:
            user_id = require_user(conn, self.auth, token, write=True)
            values = trip_payload(payload)
            return {"trip": trip_json(self.repository.create(conn, user_id, values))}

    def list(self, token, payload=None):
        with self.engine.begin() as conn:
            user_id = require_user(conn, self.auth, token)
            return {"items": [trip_json(row) for row in self.repository.list(conn, user_id)]}

    def detail(self, token, payload=None, *, trip_id):
        with self.engine.begin() as conn:
            user_id = require_user(conn, self.auth, token)
            require_member(conn, user_id, trip_id)
            trip = active_trip(conn, trip_id)
            return {
                "trip": trip_json(trip),
                "members": self.repository.members(conn, trip),
                "events": self.events.list(conn, trip["id"]),
            }

    def members(self, token, payload=None, *, trip_id):
        with self.engine.begin() as conn:
            user_id = require_user(conn, self.auth, token)
            require_member(conn, user_id, trip_id)
            return {"items": self.repository.members(conn, active_trip(conn, trip_id))}

    def route(self, token, payload=None, *, trip_id):
        with self.engine.begin() as conn:
            user_id = require_user(conn, self.auth, token)
            membership = require_member(conn, user_id, trip_id)
            return {"items": self.events.list(conn, membership["trip_id"])}

    def add_event(self, token, payload, *, trip_id):
        with self.engine.begin() as conn:
            user_id = require_user(conn, self.auth, token, write=True)
            trip = active_trip(conn, trip_id, lock=True)
            require_member(conn, user_id, trip_id)
            return {"event": self.events.create(conn, trip, user_id, event_payload(payload))}
