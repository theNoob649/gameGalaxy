"""Password hashing, cookie sessions, CSRF and rate limiting.

Sessions: a random token lives in the HttpOnly `gg_session` cookie; only its
SHA-256 is stored server-side. 30-day expiry, refreshed (sliding) on use.

CSRF: double-submit cookie. `gg_csrf` is readable by our JS, which echoes it
in an X-CSRF-Token header (or a `csrf` form field). Every non-GET /api call
must match.
"""

import hashlib
import hmac
import logging
import os
import re
import secrets
import threading
import time
from collections import defaultdict, deque

from flask import abort, g, jsonify, request
from sqlalchemy import select

from . import db

log = logging.getLogger("gg.auth")

SESSION_COOKIE = "gg_session"
CSRF_COOKIE = "gg_csrf"
SESSION_TTL = 30 * 86400
REFRESH_AFTER = 86400
RESET_TTL = 30 * 60

USERNAME_RE = re.compile(r"^[A-Za-z0-9_-]{3,20}$")
EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$")
RESERVED = {
    "admin", "administrator", "root", "system", "support", "gamegalaxy", "game-galaxy",
    "moderator", "mod", "staff", "null", "undefined", "me", "settings", "login", "signup",
    "api", "help", "official",
}

# --------------------------------------------------------------------------
# Password hashing: argon2id when available, scrypt (stdlib) otherwise.
# --------------------------------------------------------------------------
try:
    from argon2 import PasswordHasher
    from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

    _ph = PasswordHasher()
except Exception:  # pragma: no cover - argon2 not installed
    _ph = None


def hash_password(pw):
    if _ph:
        return _ph.hash(pw)
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(pw.encode(), salt=salt, n=2 ** 14, r=8, p=1, dklen=32)
    return "scrypt$" + salt.hex() + "$" + dk.hex()


def verify_password(stored, pw):
    if not stored:
        return False
    if stored.startswith("scrypt$"):
        try:
            _, salt_hex, dk_hex = stored.split("$")
            dk = hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt_hex), n=2 ** 14, r=8, p=1, dklen=32)
            return hmac.compare_digest(dk.hex(), dk_hex)
        except Exception:
            return False
    if _ph:
        try:
            return _ph.verify(stored, pw)
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            return False
    return False


_DUMMY_HASH = None


def burn_time():
    """Spend the same time as a real verify so missing usernames aren't detectable."""
    global _DUMMY_HASH
    if _DUMMY_HASH is None:
        _DUMMY_HASH = hash_password("not-the-password-1")
    verify_password(_DUMMY_HASH, "still-not-it-2")


def password_problem(pw):
    if not isinstance(pw, str) or len(pw) < 8:
        return "Password needs at least 8 characters."
    if len(pw) > 200:
        return "Password is too long."
    if not re.search(r"[A-Za-z]", pw) or not re.search(r"\d", pw):
        return "Password needs at least one letter and one number."
    return None


def username_problem(name):
    if not isinstance(name, str) or not USERNAME_RE.match(name):
        return "Use 3-20 letters, numbers, _ or -."
    if name.lower() in RESERVED:
        return "That username is reserved."
    return None


def normalize_email(email):
    email = (email or "").strip()
    if not email:
        return None, None
    if len(email) > 254 or not EMAIL_RE.match(email):
        return None, "That email doesn't look right."
    return email, None


def _sha(token):
    return hashlib.sha256(token.encode()).hexdigest()


# --------------------------------------------------------------------------
# Rate limiting (in-memory, per process). Good enough for a single dyno.
# --------------------------------------------------------------------------
_buckets = defaultdict(deque)
_lock = threading.Lock()


def client_ip():
    return request.remote_addr or "?"


def hit(key, limit, window):
    """Record a hit; return True if the caller is over the limit."""
    t = time.time()
    with _lock:
        q = _buckets[key]
        while q and q[0] <= t - window:
            q.popleft()
        if len(q) >= limit:
            return True
        q.append(t)
        if len(_buckets) > 50000:  # crude memory guard
            _buckets.clear()
    return False


def limited(key, limit, window, message="Too many tries. Wait a few minutes."):
    if hit(key, limit, window):
        resp = jsonify(ok=False, error=message)
        resp.status_code = 429
        abort(resp)


# --------------------------------------------------------------------------
# Sessions
# --------------------------------------------------------------------------
def _country():
    c = (request.headers.get("CF-IPCountry") or "").strip().upper()
    return c[:8] if c and c != "XX" else None


def start_session(conn, user_id):
    token = secrets.token_urlsafe(32)
    t = db.now()
    conn.execute(db.sessions.insert().values(
        user_id=user_id, token_hash=_sha(token),
        user_agent=(request.headers.get("User-Agent") or "")[:160],
        ip_country=_country(), created_at=t, last_used_at=t, expires_at=t + SESSION_TTL,
    ))
    conn.execute(db.users.update().where(db.users.c.id == user_id).values(last_login_at=t))
    g.set_session_cookie = token
    g.session_token_hash = _sha(token)
    return token


def end_session():
    token = request.cookies.get(SESSION_COOKIE)
    if token and db.enabled():
        with db.begin() as c:
            c.execute(db.sessions.delete().where(db.sessions.c.token_hash == _sha(token)))
    g.clear_session_cookie = True


def current_user():
    """The logged-in user row as a dict, or None. Cached per request."""
    if "user" in g:
        return g.user
    g.user = None
    if not db.enabled():
        return None
    token = request.cookies.get(SESSION_COOKIE)
    if not token or len(token) > 100:
        return None
    th = _sha(token)
    t = db.now()
    with db.begin() as c:
        row = c.execute(
            select(db.sessions.c.id.label("s_id"), db.sessions.c.last_used_at.label("s_last"), db.users)
            .join(db.users, db.users.c.id == db.sessions.c.user_id)
            .where(db.sessions.c.token_hash == th, db.sessions.c.expires_at > t)
        ).mappings().first()
        if not row:
            g.clear_session_cookie = True
            return None
        if t - row["s_last"] > REFRESH_AFTER:
            c.execute(db.sessions.update().where(db.sessions.c.id == row["s_id"]).values(
                last_used_at=t, expires_at=t + SESSION_TTL))
            g.set_session_cookie = token
    user = dict(row)
    user["session_id"] = user.pop("s_id")
    user.pop("s_last", None)
    g.session_token_hash = th
    g.user = user
    return user


def require_user():
    u = current_user()
    if not u:
        resp = jsonify(ok=False, error="Please log in first.")
        resp.status_code = 401
        abort(resp)
    return u


# --------------------------------------------------------------------------
# CSRF
# --------------------------------------------------------------------------
def csrf_token():
    tok = request.cookies.get(CSRF_COOKIE)
    if not tok or len(tok) < 20 or len(tok) > 100:
        tok = g.get("new_csrf") or secrets.token_urlsafe(24)
        g.new_csrf = tok
    return tok


def check_csrf():
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    cookie = request.cookies.get(CSRF_COOKIE) or ""
    sent = request.headers.get("X-CSRF-Token") or (request.form.get("csrf") if request.form else "") or ""
    if not cookie or not sent or not hmac.compare_digest(cookie, sent):
        resp = jsonify(ok=False, error="Your session expired. Reload the page and try again.")
        resp.status_code = 403
        abort(resp)


def apply_cookies(resp):
    secure = request.is_secure or os.environ.get("GG_SECURE_COOKIES") == "1"
    if g.get("new_csrf"):
        resp.set_cookie(CSRF_COOKIE, g.new_csrf, max_age=365 * 86400, secure=secure,
                        httponly=False, samesite="Lax", path="/")
    if g.get("set_session_cookie"):
        resp.set_cookie(SESSION_COOKIE, g.set_session_cookie, max_age=SESSION_TTL, secure=secure,
                        httponly=True, samesite="Lax", path="/")
    elif g.get("clear_session_cookie") and request.cookies.get(SESSION_COOKIE):
        resp.delete_cookie(SESSION_COOKIE, path="/")
    return resp


# --------------------------------------------------------------------------
# Password reset tokens
# --------------------------------------------------------------------------
def new_reset_token(conn, user_id):
    token = secrets.token_urlsafe(32)
    t = db.now()
    conn.execute(db.password_resets.insert().values(
        user_id=user_id, token_hash=_sha(token), created_at=t, expires_at=t + RESET_TTL))
    return token


def reset_row(conn, token):
    if not token or len(token) > 100:
        return None
    return conn.execute(select(db.password_resets).where(
        db.password_resets.c.token_hash == _sha(token),
        db.password_resets.c.expires_at > db.now(),
        db.password_resets.c.used_at.is_(None),
    )).mappings().first()


def send_reset_email(to_addr, username, link):
    host = os.environ.get("SMTP_HOST")
    if not host:
        if os.environ.get("GG_LOCAL_DB") == "1":
            log.warning("Password reset link for %s (SMTP not configured): %s", username, link)
        else:
            log.warning("Password reset requested but SMTP_HOST is not set; no email sent.")
        return False
    import smtplib
    from email.message import EmailMessage

    msg = EmailMessage()
    msg["Subject"] = "Reset your Game Galaxy password"
    msg["From"] = os.environ.get("SMTP_FROM", os.environ.get("SMTP_USER", "no-reply@localhost"))
    msg["To"] = to_addr
    msg.set_content(
        f"Hi {username},\n\nSomeone (hopefully you) asked to reset your Game Galaxy password.\n"
        f"Open this link within 30 minutes to choose a new one:\n\n{link}\n\n"
        "If it wasn't you, ignore this email and nothing will change.\n"
    )
    try:
        port = int(os.environ.get("SMTP_PORT", "587"))
        with smtplib.SMTP(host, port, timeout=10) as s:
            s.starttls()
            if os.environ.get("SMTP_USER"):
                s.login(os.environ["SMTP_USER"], os.environ.get("SMTP_PASS", ""))
            s.send_message(msg)
        return True
    except Exception:
        log.exception("Sending password reset email failed")
        return False
