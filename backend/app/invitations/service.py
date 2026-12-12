"""Invitations reveal no trip data until membership has been committed."""

import secrets
from hashlib import sha256

from app.access import active_trip, require_organizer, require_user
from app.auth.errors import AuthError

from .repository import InvitationRepository


class InvitationService:
    def __init__(self, auth, public_origin):
        self.auth = auth
        self.engine = auth.engine
        self.origin = public_origin
        self.repository = InvitationRepository()

    def create(self, token, payload=None, *, trip_id):
        with self.engine.begin() as conn:
            user_id = require_user(conn, self.auth, token, write=True)
            trip = active_trip(conn, trip_id, lock=True)
            require_organizer(conn, user_id, trip_id)
            secret = secrets.token_urlsafe(32)
            self.repository.create(
                conn, trip["id"], sha256(secret.encode()).digest(), self.auth.clock()
            )
            return {"url": self.origin + "/join/" + secret}

    def preview(self, token, payload=None, *, invitation_token):
        with self.engine.begin() as conn:
            self.repository.find(conn, sha256(invitation_token.encode()).digest())
            try:
                require_user(conn, self.auth, token)
                requires_auth = False
            except AuthError:
                requires_auth = True
            return {"valid": True, "requires_auth": requires_auth}

    def join(self, token, payload=None, *, invitation_token):
        with self.engine.begin() as conn:
            user_id = require_user(conn, self.auth, token, write=True)
            trip_id = self.repository.find(conn, sha256(invitation_token.encode()).digest())
            active_trip(conn, trip_id, lock=True)
            already = self.repository.join(conn, trip_id, user_id, self.auth.clock())
            return {"trip_id": str(trip_id), "already_member": already}
