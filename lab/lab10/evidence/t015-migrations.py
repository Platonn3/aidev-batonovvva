"""Destructive migration probe confined to a dedicated disposable test DB."""
import sys
from pathlib import Path
from uuid import UUID
from datetime import datetime, timezone, timedelta

root = Path.cwd()
sys.path.insert(0, str(root / 'backend'))
from app.db import migrate, validate_test_database, DEV_URL
from app.auth.passwords import Passwords
from sqlalchemy import create_engine, inspect, text

name = 'travelmate_t015_test'
url = f'postgresql+psycopg://postgres@127.0.0.1:55439/{name}'
validate_test_database(url, DEV_URL)
admin = create_engine('postgresql+psycopg://postgres@127.0.0.1:55439/postgres', isolation_level='AUTOCOMMIT')
with admin.connect() as conn:
    if not conn.execute(text('SELECT 1 FROM pg_database WHERE datname=:name'), {'name': name}).scalar():
        conn.execute(text('CREATE DATABASE travelmate_t015_test'))
admin.dispose()
engine = create_engine(url)
migrate(url, 'base')
migrate(url, '001_accounts')
user, session = UUID(int=1015), UUID(int=2015)
now = datetime(2026, 12, 12, tzinfo=timezone.utc)
hashed = Passwords().hash('Example9!')
with engine.begin() as conn:
    conn.execute(text('INSERT INTO users(id,email,password_hash) VALUES(:id,:email,:hashed)'), dict(id=user,email='anna@example.com',hashed=hashed))
    conn.execute(text('INSERT INTO sessions(id,user_id,token_hash,created_at,expires_at) VALUES(:id,:user,:digest,:now,:expires)'),dict(id=session,user=user,digest=b'\x15'*32,now=now,expires=now+timedelta(days=1)))

def snapshot():
    with engine.connect() as conn:
        return {table: conn.execute(text(f'SELECT * FROM {table} ORDER BY id')).fetchall() for table in ('users','sessions')}

before = snapshot()
migrate(url, 'head')
assert snapshot() == before, 'previous users/sessions changed by migration'
assert set(inspect(engine).get_table_names()) == {'alembic_version','users','sessions','trips','memberships','events','invitations'}
migrate(url, 'head')
assert snapshot() == before, 'repeated upgrade changed accepted records'
print('PASS: 001 -> head retains users/sessions byte-for-byte; repeated upgrade is idempotent')
migrate(url, 'base')
assert set(inspect(engine).get_table_names()) == {'alembic_version'}
migrate(url, 'head')
assert set(inspect(engine).get_table_names()) == {'alembic_version','users','sessions','trips','memberships','events','invitations'}
print('PASS: full 004 -> base -> 004 round-trip on dedicated travelmate_t015_test')
engine.dispose()
