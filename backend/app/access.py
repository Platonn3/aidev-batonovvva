"""Shared transactional authorization; UI visibility never grants access."""

from uuid import UUID

from sqlalchemy import text

from app.auth.errors import AuthError
from app.auth.service import token_hash
from app.trips.errors import TripError


def require_user(conn, auth, token, write=False):
    if not token:
        raise AuthError("unauthenticated")
    row = auth.repository.find_session(conn, token_hash(token), auth.clock(), lock=write)
    if row is None:
        raise AuthError("unauthenticated")
    return row["id"]


def trip_uuid(trip_id):
    try:
        return UUID(str(trip_id))
    except (ValueError, TypeError, AttributeError):
        raise TripError("not_found") from None


def active_trip(conn, trip_id, lock=False):
    row = (
        conn.execute(
            text(
                "SELECT * FROM trips WHERE id=:id AND deleted_at IS NULL"
                + (" FOR UPDATE" if lock else "")
            ),
            {"id": trip_uuid(trip_id)},
        )
        .mappings()
        .first()
    )
    if row is None:
        raise TripError("not_found")
    return row


def require_member(conn, user_id, trip_id):
    trip = active_trip(conn, trip_id)
    row = (
        conn.execute(
            text("SELECT * FROM memberships WHERE trip_id=:trip AND user_id=:user"),
            {"trip": trip["id"], "user": user_id},
        )
        .mappings()
        .first()
    )
    if row is None:
        raise TripError("forbidden")
    return row


def require_organizer(conn, user_id, trip_id):
    membership = require_member(conn, user_id, trip_id)
    if active_trip(conn, trip_id)["organizer_id"] != user_id:
        raise TripError("forbidden")
    return membership


def require_event_owner(conn, user_id, trip_id, event_id):
    require_member(conn, user_id, trip_id)
    if (
        not isinstance(event_id, str)
        or not event_id.isascii()
        or not event_id.isdigit()
        or event_id.startswith("0")
        or len(event_id) > 19
        or not 1 <= int(event_id) <= 9223372036854775807
    ):
        raise TripError("not_found")
    row = (
        conn.execute(
            text("SELECT * FROM events WHERE trip_id=:trip AND id=:id FOR UPDATE"),
            {"trip": trip_uuid(trip_id), "id": int(event_id)},
        )
        .mappings()
        .first()
    )
    if row is None:
        raise TripError("not_found")
    if row["owner_id"] != user_id:
        raise TripError("forbidden")
    return row
