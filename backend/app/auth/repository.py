"""SQLAlchemy Core SQL with explicit Connection/transaction ownership."""

from datetime import timedelta
from uuid import uuid4

from sqlalchemy import text


class Repository:
    def create_user(self, conn, email, password_hash):
        return (
            conn.execute(
                text(
                    "INSERT INTO users(id,email,password_hash) VALUES(:id,:email,:hash) RETURNING id,email,display_name"
                ),
                {"id": uuid4(), "email": email, "hash": password_hash},
            )
            .mappings()
            .one()
        )

    def find_user(self, conn, email):
        return (
            conn.execute(
                text("SELECT id,email,display_name,password_hash FROM users WHERE email=:email"),
                {"email": email},
            )
            .mappings()
            .first()
        )

    def find_session(self, conn, digest, now, lock=False):
        suffix = " FOR UPDATE OF sessions" if lock else ""
        return (
            conn.execute(
                text(
                    "SELECT users.id,users.email,users.display_name,sessions.id AS session_id FROM sessions JOIN users ON users.id=sessions.user_id WHERE token_hash=:hash AND revoked_at IS NULL AND expires_at>:now"
                    + suffix
                ),
                {"hash": digest, "now": now},
            )
            .mappings()
            .first()
        )

    def revoke(self, conn, session_id, now):
        conn.execute(
            text("UPDATE sessions SET revoked_at=:now WHERE id=:id"), {"id": session_id, "now": now}
        )

    def create_session(self, conn, user_id, digest, now):
        conn.execute(
            text(
                "INSERT INTO sessions(id,user_id,token_hash,created_at,expires_at) VALUES(:id,:user,:hash,:now,:expires)"
            ),
            {
                "id": uuid4(),
                "user": user_id,
                "hash": digest,
                "now": now,
                "expires": now + timedelta(hours=24),
            },
        )
