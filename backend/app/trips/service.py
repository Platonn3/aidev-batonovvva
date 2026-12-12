"""Application transactions for the agreed MVP operations."""

from app.access import (
    active_trip,
    require_event_owner,
    require_member,
    require_organizer,
    require_user,
)
from app.events.repository import EventRepository, event_json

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

    def update(self, token, payload, *, trip_id):
        with self.engine.begin() as conn:
            user_id = require_user(conn, self.auth, token, write=True)
            trip = active_trip(conn, trip_id, lock=True)
            require_organizer(conn, user_id, trip_id)
            values = trip_payload(payload, current=trip_json(trip))
            return {"trip": trip_json(self.repository.update(conn, trip["id"], values))}

    def delete(self, token, payload=None, *, trip_id):
        with self.engine.begin() as conn:
            user_id = require_user(conn, self.auth, token, write=True)
            trip = active_trip(conn, trip_id, lock=True)
            require_organizer(conn, user_id, trip_id)
            self.repository.delete(conn, trip["id"], self.auth.clock())

    def update_event(self, token, payload, *, trip_id, event_id):
        with self.engine.begin() as conn:
            user_id = require_user(conn, self.auth, token, write=True)
            active_trip(conn, trip_id, lock=True)
            event = require_event_owner(conn, user_id, trip_id, event_id)
            values = event_payload(payload, current=event_json(event))
            return {"event": self.events.update(conn, event, values)}

    def delete_event(self, token, payload=None, *, trip_id, event_id):
        with self.engine.begin() as conn:
            user_id = require_user(conn, self.auth, token, write=True)
            active_trip(conn, trip_id, lock=True)
            event = require_event_owner(conn, user_id, trip_id, event_id)
            self.events.delete(conn, event)
