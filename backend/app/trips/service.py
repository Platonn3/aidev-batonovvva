"""Application transactions for the agreed MVP operations."""

from app.access import require_user

from .repository import TripRepository, trip_json
from .validation import trip_payload


class TripService:
    def __init__(self, auth):
        self.auth = auth
        self.engine = auth.engine
        self.repository = TripRepository()

    def create(self, token, payload):
        with self.engine.begin() as conn:
            user_id = require_user(conn, self.auth, token, write=True)
            values = trip_payload(payload)
            return {"trip": trip_json(self.repository.create(conn, user_id, values))}

    def list(self, token, payload=None):
        with self.engine.begin() as conn:
            user_id = require_user(conn, self.auth, token)
            return {"items": [trip_json(row) for row in self.repository.list(conn, user_id)]}
