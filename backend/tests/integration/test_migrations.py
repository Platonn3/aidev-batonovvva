import os
import pytest
from sqlalchemy import create_engine, inspect, text
from app.db import migrate, validate_test_database

URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://postgres@127.0.0.1:55439/travelmate_test"
)
DEV = os.environ.get("DATABASE_URL", "postgresql+psycopg://postgres@127.0.0.1:55439/travelmate_dev")


def test_upgrade_constraints_downgrade_and_reupgrade():
    validate_test_database(URL, DEV)
    migrate(URL, "base")
    migrate(URL, "001_accounts")
    engine = create_engine(URL)
    try:
        inspector = inspect(engine)
        assert set(inspector.get_table_names()) == {"users", "sessions", "alembic_version"}
        assert inspector.get_pk_constraint("users")["constrained_columns"] == ["id"]
        assert inspector.get_pk_constraint("sessions")["constrained_columns"] == ["id"]
        assert any(
            c["column_names"] == ["email"] for c in inspector.get_unique_constraints("users")
        )
        assert any(
            c["column_names"] == ["token_hash"]
            for c in inspector.get_unique_constraints("sessions")
        )
        assert any(
            c["constrained_columns"] == ["user_id"] and c["referred_table"] == "users"
            for c in inspector.get_foreign_keys("sessions")
        )
        checks = " ".join(c["sqltext"] for c in inspector.get_check_constraints("sessions"))
        assert "expires_at > created_at" in checks
        assert "octet_length(token_hash) = 32" in checks
        with engine.begin() as conn:
            with pytest.raises(Exception):
                conn.execute(
                    text(
                        "INSERT INTO sessions(id,user_id,token_hash,created_at,expires_at) VALUES(gen_random_uuid(),gen_random_uuid(),decode('00','hex'),now(),now())"
                    )
                )
        migrate(URL, "base")
        assert set(inspect(engine).get_table_names()) == {"alembic_version"}
        migrate(URL, "001_accounts")
        assert {"users", "sessions"} <= set(inspect(engine).get_table_names())
    finally:
        engine.dispose()
