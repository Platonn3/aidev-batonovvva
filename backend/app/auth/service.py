import secrets
from datetime import UTC, datetime
from hashlib import sha256

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy.exc import IntegrityError

from .errors import AuthError
from .repository import Repository
from .validation import credentials

HASHER = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=4)
DUMMY_HASH = HASHER.hash("not-a-user-password")


def user_json(row):
    return {"id": str(row["id"]), "email": row["email"], "display_name": row["display_name"]}


def token_hash(token):
    return sha256(token.encode("utf-8")).digest()


class AuthService:
    def __init__(self, engine, clock=None, token_factory=None):
        self.engine = engine
        self.clock = clock or (lambda: datetime.now(UTC))
        self.token_factory = token_factory or (lambda: secrets.token_urlsafe(32))
        self.repository = Repository()

    def _issue(self, conn, user, previous_token):
        now = self.clock()
        if previous_token:
            old = self.repository.find_session(conn, token_hash(previous_token), now, lock=True)
            if old:
                self.repository.revoke(conn, old["session_id"], now)
        token = self.token_factory()
        self.repository.create_session(conn, user["id"], token_hash(token), now)
        return user_json(user), token

    def register(self, email, password, previous_token=None):
        email, password = credentials({"email": email, "password": password})
        hashed = HASHER.hash(password)
        try:
            with self.engine.begin() as conn:
                user = self.repository.create_user(conn, email, hashed)
                return self._issue(conn, user, previous_token)
        except IntegrityError as exc:
            if (
                getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
                == "users_email_key"
            ):
                raise AuthError("email_taken") from None
            raise

    def login(self, email, password, previous_token=None):
        email, password = credentials({"email": email, "password": password})
        with self.engine.connect() as conn:
            user = self.repository.find_user(conn, email)
        try:
            HASHER.verify(user["password_hash"] if user else DUMMY_HASH, password)
        except VerifyMismatchError:
            raise AuthError("invalid_credentials") from None
        if not user:
            raise AuthError("invalid_credentials")
        with self.engine.begin() as conn:
            return self._issue(conn, user, previous_token)

    def current(self, token):
        if not token:
            raise AuthError("unauthenticated")
        with self.engine.connect() as conn:
            row = self.repository.find_session(conn, token_hash(token), self.clock())
        if not row:
            raise AuthError("unauthenticated")
        return user_json(row)

    def logout(self, token):
        if not token:
            raise AuthError("unauthenticated")
        now = self.clock()
        with self.engine.begin() as conn:
            row = self.repository.find_session(conn, token_hash(token), now, lock=True)
            if not row:
                raise AuthError("unauthenticated")
            self.repository.revoke(conn, row["session_id"], now)
