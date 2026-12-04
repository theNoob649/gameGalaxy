"""Database access (SQLAlchemy Core).

Accounts only exist when there is somewhere durable to keep them:
  * DATABASE_URL is set (Postgres on Render/Railway, or any SQLAlchemy URL), or
  * GG_LOCAL_DB=1 / running `python app.py` locally, which uses game_galaxy.db.

With neither, `enabled()` is False and the site runs guest-only: saves,
settings and achievements stay in the browser, and account UI is hidden.
That avoids the old problem of accounts vanishing on Render's ephemeral disk.
"""

import os
import time

from sqlalchemy import (
    Boolean, Column, Float, ForeignKey, Index, Integer, MetaData, String, Table,
    Text, UniqueConstraint, create_engine, event,
)

metadata = MetaData()

users = Table(
    "users", metadata,
    Column("id", Integer, primary_key=True),
    Column("username", String(20), nullable=False),
    Column("username_lower", String(20), nullable=False, unique=True),
    Column("password_hash", String(255), nullable=False),
    Column("email", String(254)),
    Column("email_lower", String(254), unique=True),
    Column("email_verified", Boolean, nullable=False, default=False),
    Column("avatar", String(32), nullable=False, default="rocket"),
    Column("profile_public", Boolean, nullable=False, default=True),
    Column("settings_json", Text, nullable=False, default="{}"),
    Column("stats_json", Text, nullable=False, default="{}"),
    Column("created_at", Float, nullable=False),
    Column("last_login_at", Float),
    Column("last_hub_view", Float),
)

sessions = Table(
    "sessions", metadata,
    Column("id", Integer, primary_key=True),
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
    Column("token_hash", String(64), nullable=False, unique=True),
    Column("user_agent", String(160)),
    Column("ip_country", String(8)),
    Column("created_at", Float, nullable=False),
    Column("last_used_at", Float, nullable=False),
    Column("expires_at", Float, nullable=False, index=True),
)

password_resets = Table(
    "password_resets", metadata,
    Column("id", Integer, primary_key=True),
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("token_hash", String(64), nullable=False, unique=True),
    Column("created_at", Float, nullable=False),
    Column("expires_at", Float, nullable=False),
    Column("used_at", Float),
)

game_saves = Table(
    "game_saves", metadata,
    Column("id", Integer, primary_key=True),
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("game", String(64), nullable=False),
    Column("slot", String(32), nullable=False, default="auto"),
    Column("version", Integer, nullable=False),
    Column("data", Text, nullable=False),
    Column("size", Integer, nullable=False, default=0),
    Column("updated_at", Float, nullable=False),
    UniqueConstraint("user_id", "game", "slot", name="uq_save_slot"),
)

plays = Table(
    "plays", metadata,
    Column("id", Integer, primary_key=True),
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("game", String(64), nullable=False),
    Column("started_at", Float, nullable=False),
    Column("duration_sec", Integer, nullable=False, default=0),
    Column("outcome", String(8)),
    Column("final_score", Integer),
    Index("ix_plays_user_started", "user_id", "started_at"),
)

user_achievements = Table(
    "user_achievements", metadata,
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("achievement_id", String(96), primary_key=True),
    Column("unlocked_at", Float, nullable=False, index=True),
)

_engine = None
_kind = None


def _url():
    url = os.environ.get("DATABASE_URL", "").strip()
    if url:
        # Render/Heroku hand out postgres:// URLs; SQLAlchemy wants a driver name.
        if url.startswith("postgres://"):
            url = "postgresql+psycopg://" + url[len("postgres://"):]
        elif url.startswith("postgresql://"):
            url = "postgresql+psycopg://" + url[len("postgresql://"):]
        return url, "url"
    if os.environ.get("GG_LOCAL_DB") == "1":
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "game_galaxy.db")
        return f"sqlite:///{path}", "sqlite"
    return None, None


def init():
    global _engine, _kind
    url, kind = _url()
    if not url:
        _engine, _kind = None, None
        return False
    kw = {"pool_pre_ping": True, "future": True}
    if url.startswith("sqlite"):
        kw["connect_args"] = {"check_same_thread": False}
    _engine = create_engine(url, **kw)
    if url.startswith("sqlite"):
        @event.listens_for(_engine, "connect")
        def _fk_on(dbapi_conn, _rec):  # SQLite ignores ON DELETE CASCADE without this
            cur = dbapi_conn.cursor()
            cur.execute("PRAGMA foreign_keys=ON")
            cur.execute("PRAGMA journal_mode=WAL")
            cur.close()
    metadata.create_all(_engine)
    _kind = kind
    return True


def enabled():
    return _engine is not None


def kind():
    return _kind


def engine():
    return _engine


def begin():
    """Transaction context manager: `with db.begin() as c: c.execute(...)`."""
    return _engine.begin()


def now():
    return time.time()


def cleanup():
    """Drop expired sessions and reset tokens. Cheap; called opportunistically."""
    if not enabled():
        return
    t = now()
    with begin() as c:
        c.execute(sessions.delete().where(sessions.c.expires_at < t))
        c.execute(password_resets.delete().where(password_resets.c.expires_at < t - 86400))
