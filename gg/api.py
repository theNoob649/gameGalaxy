"""JSON API (/api/...). Every route returns JSON; non-GET routes need CSRF.

Routes that touch accounts return 404 when accounts are disabled (no DB).
"""

import json
import os
import time

from flask import Blueprint, Response, abort, g, jsonify, request
from sqlalchemy import delete, func, select

from . import auth, db
from .achievements import DEFS_BY_ID, VALID_IDS, client_defs
from .catalog import GAMES, GAMES_BY_SLUG

bp = Blueprint("api", __name__, url_prefix="/api")

GAME_DIRS = {g_["dir"] for g_ in GAMES} | {"_site"}
MAX_SAVE_BYTES = 1024 * 1024
MAX_USER_BYTES = 50 * 1024 * 1024


@bp.before_request
def _guard():
    auth.check_csrf()
    ip = auth.client_ip()
    auth.limited(f"any:{ip}", 300, 60, "Slow down a little.")


def _need_db():
    if not db.enabled():
        resp = jsonify(ok=False, error="Accounts aren't enabled on this server.")
        resp.status_code = 404
        abort(resp)


def _body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def ok(**kw):
    return jsonify(ok=True, **kw)


def err(message, status=400, **kw):
    resp = jsonify(ok=False, error=message, **kw)
    resp.status_code = status
    return resp


def public_user(u):
    return {
        "username": u["username"],
        "avatar": u["avatar"] or "rocket",
        "created_at": u["created_at"],
        "profile_public": bool(u["profile_public"]),
    }


def private_user(u):
    d = public_user(u)
    d.update({"email": u["email"], "has_email": bool(u["email"])})
    return d


def _loads(text, default):
    try:
        v = json.loads(text or "")
        return v if isinstance(v, type(default)) else default
    except Exception:
        return default


# ==========================================================================
# Auth
# ==========================================================================
@bp.post("/auth/signup")
def signup():
    _need_db()
    ip = auth.client_ip()
    auth.limited(f"signup:{ip}", 3, 3600, "Too many new accounts from here. Try again later.")
    b = _body()
    username = (b.get("username") or "").strip()
    password = b.get("password") or ""
    problem = auth.username_problem(username) or auth.password_problem(password)
    if problem:
        return err(problem)
    email, email_problem = auth.normalize_email(b.get("email"))
    if email_problem:
        return err(email_problem)
    if not b.get("agree"):
        return err("Please accept the Terms and Privacy Policy.")
    settings = b.get("settings") if isinstance(b.get("settings"), dict) else {}
    with db.begin() as c:
        exists = c.execute(select(db.users.c.id).where(db.users.c.username_lower == username.lower())).first()
        if exists:
            return err("That username is taken.", 409)
        if email and c.execute(select(db.users.c.id).where(db.users.c.email_lower == email.lower())).first():
            return err("That email is already used by another account.", 409)
        uid = c.execute(db.users.insert().values(
            username=username, username_lower=username.lower(), password_hash=auth.hash_password(password),
            email=email, email_lower=email.lower() if email else None, email_verified=False,
            avatar="rocket", profile_public=True, settings_json=json.dumps(settings)[:20000],
            stats_json="{}", created_at=db.now(),
        )).inserted_primary_key[0]
        auth.start_session(c, uid)
    return ok(user={"username": username})


@bp.post("/auth/login")
def login():
    _need_db()
    b = _body()
    username = (b.get("username") or "").strip()
    password = b.get("password") or ""
    ip = auth.client_ip()
    msg = "Too many tries. Wait 10 minutes."
    auth.limited(f"login-ip:{ip}", 5, 600, msg)
    auth.limited(f"login-user:{username.lower()}", 5, 600, msg)
    with db.begin() as c:
        row = c.execute(select(db.users).where(db.users.c.username_lower == username.lower())).mappings().first()
        if not row:
            auth.burn_time()
            return err("Invalid username or password.", 401)
        if not auth.verify_password(row["password_hash"], password):
            return err("Invalid username or password.", 401)
        auth.start_session(c, row["id"])
    return ok(user={"username": row["username"]})


@bp.post("/auth/logout")
def logout():
    auth.end_session()
    return ok()


@bp.post("/auth/logout-all")
def logout_all():
    _need_db()
    u = auth.require_user()
    keep = bool(_body().get("keep_current", True))
    with db.begin() as c:
        q = delete(db.sessions).where(db.sessions.c.user_id == u["id"])
        if keep:
            q = q.where(db.sessions.c.id != u["session_id"])
        n = c.execute(q).rowcount
    if not keep:
        g.clear_session_cookie = True
    return ok(signed_out=n)


@bp.get("/auth/username-available")
def username_available():
    _need_db()
    name = (request.args.get("u") or "").strip()
    problem = auth.username_problem(name)
    if problem:
        return ok(available=False, reason=problem)
    with db.begin() as c:
        taken = c.execute(select(db.users.c.id).where(db.users.c.username_lower == name.lower())).first()
    return ok(available=not taken, reason="Taken" if taken else "Available")


@bp.post("/auth/forgot-password")
def forgot_password():
    _need_db()
    ip = auth.client_ip()
    auth.limited(f"forgot:{ip}", 3, 3600, "Too many requests. Try again in an hour.")
    username = (_body().get("username") or "").strip()
    generic = ("If this account has an email on file, a recovery link has been sent. "
               "Check your inbox.")
    with db.begin() as c:
        row = c.execute(select(db.users).where(db.users.c.username_lower == username.lower())).mappings().first()
        if not row or not row["email"]:
            return ok(message=generic)
        token = auth.new_reset_token(c, row["id"])
    base = os.environ.get("SITE_URL", request.host_url).rstrip("/")
    auth.send_reset_email(row["email"], row["username"], f"{base}/reset-password?token={token}")
    return ok(message=generic)


@bp.get("/auth/reset-check")
def reset_check():
    _need_db()
    with db.begin() as c:
        row = auth.reset_row(c, request.args.get("token"))
    return ok(valid=bool(row))


@bp.post("/auth/reset-password")
def reset_password():
    _need_db()
    ip = auth.client_ip()
    auth.limited(f"reset:{ip}", 10, 3600)
    b = _body()
    problem = auth.password_problem(b.get("newPassword") or "")
    if problem:
        return err(problem)
    with db.begin() as c:
        row = auth.reset_row(c, b.get("token"))
        if not row:
            return err("That link has expired or was already used. Request a new one.", 410)
        c.execute(db.password_resets.update().where(db.password_resets.c.id == row["id"]).values(used_at=db.now()))
        c.execute(db.users.update().where(db.users.c.id == row["user_id"]).values(
            password_hash=auth.hash_password(b["newPassword"])))
        c.execute(delete(db.sessions).where(db.sessions.c.user_id == row["user_id"]))
        auth.start_session(c, row["user_id"])
        name = c.execute(select(db.users.c.username).where(db.users.c.id == row["user_id"])).scalar()
    return ok(user={"username": name})


@bp.post("/auth/change-password")
def change_password():
    _need_db()
    u = auth.require_user()
    auth.limited(f"chpw:{u['id']}", 5, 600)
    b = _body()
    if not auth.verify_password(u["password_hash"], b.get("currentPassword") or ""):
        return err("Current password is wrong.", 401)
    problem = auth.password_problem(b.get("newPassword") or "")
    if problem:
        return err(problem)
    with db.begin() as c:
        c.execute(db.users.update().where(db.users.c.id == u["id"]).values(
            password_hash=auth.hash_password(b["newPassword"])))
        c.execute(delete(db.sessions).where(db.sessions.c.user_id == u["id"], db.sessions.c.id != u["session_id"]))
    return ok()


@bp.post("/auth/change-email")
def change_email():
    _need_db()
    u = auth.require_user()
    auth.limited(f"chem:{u['id']}", 5, 600)
    b = _body()
    if not auth.verify_password(u["password_hash"], b.get("currentPassword") or ""):
        return err("Current password is wrong.", 401)
    email, problem = auth.normalize_email(b.get("newEmail"))
    if problem:
        return err(problem)
    with db.begin() as c:
        if email:
            other = c.execute(select(db.users.c.id).where(
                db.users.c.email_lower == email.lower(), db.users.c.id != u["id"])).first()
            if other:
                return err("That email is already used by another account.", 409)
        c.execute(db.users.update().where(db.users.c.id == u["id"]).values(
            email=email, email_lower=email.lower() if email else None, email_verified=False))
    return ok(email=email)


# ==========================================================================
# Profile
# ==========================================================================
def _unlocked(c, uid):
    rows = c.execute(select(db.user_achievements.c.achievement_id, db.user_achievements.c.unlocked_at)
                     .where(db.user_achievements.c.user_id == uid)).all()
    return {r[0]: int(r[1] * 1000) for r in rows}


def _saves_meta(c, uid):
    rows = c.execute(select(db.game_saves.c.game, db.game_saves.c.slot, db.game_saves.c.version,
                            db.game_saves.c.size, db.game_saves.c.updated_at)
                     .where(db.game_saves.c.user_id == uid)).mappings().all()
    return [dict(r) for r in rows]


def _recent_plays(c, uid, n=20):
    rows = c.execute(select(db.plays.c.game, db.plays.c.started_at, db.plays.c.duration_sec,
                            db.plays.c.outcome, db.plays.c.final_score)
                     .where(db.plays.c.user_id == uid)
                     .order_by(db.plays.c.started_at.desc()).limit(n)).mappings().all()
    return [dict(r) for r in rows]


def user_bundle(u):
    """Everything the browser needs about the logged-in user (inlined into pages)."""
    with db.begin() as c:
        return {
            "user": private_user(u),
            "unlocked": _unlocked(c, u["id"]),
            "settings": _loads(u["settings_json"], {}),
            "stats": _loads(u["stats_json"], {}),
        }


@bp.get("/profile/me")
def profile_me():
    _need_db()
    u = auth.require_user()
    bundle = user_bundle(u)
    with db.begin() as c:
        bundle["saves"] = _saves_meta(c, u["id"])
        bundle["recent"] = _recent_plays(c, u["id"])
    return ok(**bundle)


@bp.get("/profile/<username>")
def profile_public(username):
    _need_db()
    with db.begin() as c:
        row = c.execute(select(db.users).where(db.users.c.username_lower == username.lower())).mappings().first()
        if not row or not row["profile_public"]:
            return err("No such player.", 404)
        unlocked = _unlocked(c, row["id"])
    public = {k: v for k, v in unlocked.items() if not DEFS_BY_ID.get(k, {}).get("secret")}
    return ok(user=public_user(row), unlocked=public, secret_count=len(unlocked) - len(public),
              stats=_loads(row["stats_json"], {}))


@bp.post("/profile/update")
def profile_update():
    _need_db()
    u = auth.require_user()
    b = _body()
    vals = {}
    if "avatar" in b:
        from .icons import bitmaps
        if b["avatar"] not in bitmaps():
            return err("Unknown avatar.")
        vals["avatar"] = b["avatar"]
    if "profile_public" in b:
        vals["profile_public"] = bool(b["profile_public"])
    if vals:
        with db.begin() as c:
            c.execute(db.users.update().where(db.users.c.id == u["id"]).values(**vals))
    return ok()


@bp.route("/profile", methods=["DELETE"])
def profile_delete():
    _need_db()
    u = auth.require_user()
    auth.limited(f"del:{u['id']}", 5, 600)
    b = _body()
    if (b.get("username") or "").strip().lower() != u["username_lower"]:
        return err("Type your username exactly to confirm.")
    if not auth.verify_password(u["password_hash"], b.get("password") or ""):
        return err("Password is wrong.", 401)
    with db.begin() as c:
        for t in (db.sessions, db.password_resets, db.game_saves, db.plays, db.user_achievements):
            c.execute(delete(t).where(t.c.user_id == u["id"]))
        c.execute(delete(db.users).where(db.users.c.id == u["id"]))
    g.clear_session_cookie = True
    return ok()


@bp.get("/profile/me/export")
def profile_export():
    _need_db()
    u = auth.require_user()
    with db.begin() as c:
        saves = c.execute(select(db.game_saves).where(db.game_saves.c.user_id == u["id"])).mappings().all()
        plays_ = c.execute(select(db.plays).where(db.plays.c.user_id == u["id"])).mappings().all()
        sess = c.execute(select(db.sessions.c.created_at, db.sessions.c.last_used_at, db.sessions.c.user_agent,
                                db.sessions.c.ip_country).where(db.sessions.c.user_id == u["id"])).mappings().all()
        out = {
            "exported_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "account": private_user(u),
            "settings": _loads(u["settings_json"], {}),
            "stats": _loads(u["stats_json"], {}),
            "achievements": _unlocked(c, u["id"]),
            "saves": [{"game": s["game"], "slot": s["slot"], "version": s["version"],
                       "updated_at": s["updated_at"], "data": _loads(s["data"], None) if s["data"][:1] in "[{" else s["data"]}
                      for s in saves],
            "plays": [{k: p[k] for k in ("game", "started_at", "duration_sec", "outcome", "final_score")} for p in plays_],
            "sessions": [dict(s) for s in sess],
        }
    body = json.dumps(out, indent=2)
    return Response(body, mimetype="application/json", headers={
        "Content-Disposition": f'attachment; filename="game-galaxy-{u["username"]}.json"'})


@bp.get("/account/sessions")
def account_sessions():
    _need_db()
    u = auth.require_user()
    with db.begin() as c:
        rows = c.execute(select(db.sessions.c.id, db.sessions.c.user_agent, db.sessions.c.ip_country,
                                db.sessions.c.last_used_at, db.sessions.c.created_at)
                         .where(db.sessions.c.user_id == u["id"], db.sessions.c.expires_at > db.now())
                         .order_by(db.sessions.c.last_used_at.desc())).mappings().all()
    return ok(sessions=[dict(r, current=(r["id"] == u["session_id"])) for r in rows])


# ==========================================================================
# Saves
# ==========================================================================
def _check_game(game, slot):
    if game not in GAME_DIRS or not slot or len(slot) > 32 or not slot.replace("-", "").isalnum():
        abort(err("Unknown game.", 404))


@bp.get("/saves")
def saves_list():
    _need_db()
    u = auth.require_user()
    with db.begin() as c:
        return ok(saves=_saves_meta(c, u["id"]))


@bp.get("/saves/<game>/<slot>")
def save_get(game, slot):
    _need_db()
    u = auth.require_user()
    _check_game(game, slot)
    with db.begin() as c:
        row = c.execute(select(db.game_saves).where(
            db.game_saves.c.user_id == u["id"], db.game_saves.c.game == game, db.game_saves.c.slot == slot
        )).mappings().first()
    if not row:
        return ok(save=None)
    return ok(save={"version": row["version"], "data": row["data"], "updated_at": row["updated_at"]})


@bp.put("/saves/<game>/<slot>")
def save_put(game, slot):
    _need_db()
    u = auth.require_user()
    _check_game(game, slot)
    auth.limited(f"save:{u['id']}", 60, 60, "Saving too often; your progress is still on this device.")
    b = _body()
    data = b.get("data")
    if not isinstance(data, str):
        return err("Save data must be a string.")
    size = len(data.encode("utf-8"))
    if size > MAX_SAVE_BYTES:
        return err("That save is too big for the cloud (1 MB max).", 413)
    base = b.get("base")
    force = bool(b.get("force"))
    t = db.now()
    with db.begin() as c:
        row = c.execute(select(db.game_saves.c.id, db.game_saves.c.version, db.game_saves.c.data,
                               db.game_saves.c.updated_at, db.game_saves.c.size).where(
            db.game_saves.c.user_id == u["id"], db.game_saves.c.game == game, db.game_saves.c.slot == slot
        )).mappings().first()
        used = c.execute(select(func.coalesce(func.sum(db.game_saves.c.size), 0))
                         .where(db.game_saves.c.user_id == u["id"])).scalar() or 0
        if used - (row["size"] if row else 0) + size > MAX_USER_BYTES:
            return err("Cloud storage is full (50 MB). Delete some cloud saves on your profile.", 413)
        if row:
            if not force and base != row["version"]:
                return err("Cloud save changed on another device.", 409, save={
                    "version": row["version"], "data": row["data"], "updated_at": row["updated_at"]})
            version = row["version"] + 1
            c.execute(db.game_saves.update().where(db.game_saves.c.id == row["id"]).values(
                version=version, data=data, size=size, updated_at=t))
        else:
            version = 1
            c.execute(db.game_saves.insert().values(user_id=u["id"], game=game, slot=slot, version=version,
                                                    data=data, size=size, updated_at=t))
    return ok(version=version, updated_at=t)


@bp.route("/saves/<game>/<slot>", methods=["DELETE"])
def save_delete(game, slot):
    _need_db()
    u = auth.require_user()
    _check_game(game, slot)
    with db.begin() as c:
        c.execute(delete(db.game_saves).where(
            db.game_saves.c.user_id == u["id"], db.game_saves.c.game == game, db.game_saves.c.slot == slot))
    return ok()


# ==========================================================================
# Achievements
# ==========================================================================
@bp.get("/achievements")
def achievements_all():
    return ok(achievements=client_defs())


@bp.get("/achievements/me")
def achievements_me():
    _need_db()
    u = auth.require_user()
    with db.begin() as c:
        return ok(unlocked=_unlocked(c, u["id"]))


@bp.post("/achievements/unlock")
def achievements_unlock():
    _need_db()
    u = auth.require_user()
    b = _body()
    items = b.get("unlocked")
    if not isinstance(items, dict):
        aid = b.get("achievementId")
        items = {aid: int(time.time() * 1000)} if aid else {}
    now_ms = time.time() * 1000
    clean = {}
    for aid, at in list(items.items())[:500]:
        if aid in VALID_IDS:
            try:
                at = float(at)
            except (TypeError, ValueError):
                at = now_ms
            # No unlocks from the future or from before the site existed.
            clean[aid] = min(max(at, 1.6e12), now_ms) / 1000.0
    if not clean:
        return ok(added=0)
    with db.begin() as c:
        have = set(_unlocked(c, u["id"]))
        rows = [{"user_id": u["id"], "achievement_id": k, "unlocked_at": v} for k, v in clean.items() if k not in have]
        if rows:
            c.execute(db.user_achievements.insert(), rows)
    return ok(added=len(rows))


# ==========================================================================
# Stats & plays
# ==========================================================================
def merge_stats(old, new):
    """Idempotent max-merge so retries and multiple devices never double count."""
    out = dict(old) if isinstance(old, dict) else {}
    if not isinstance(new, dict):
        return out
    games_old = out.get("games") if isinstance(out.get("games"), dict) else {}
    games_new = new.get("games") if isinstance(new.get("games"), dict) else {}
    merged = {}
    for slug in set(games_old) | set(games_new):
        if slug not in GAMES_BY_SLUG:
            continue
        a, b = games_old.get(slug) or {}, games_new.get(slug) or {}
        m = {}
        for k in ("plays", "seconds", "wins", "losses", "first", "last", "best"):
            va, vb = a.get(k), b.get(k)
            nums = [v for v in (va, vb) if isinstance(v, (int, float))]
            if nums:
                m[k] = min(nums) if k == "first" else max(nums)
        merged[slug] = m
    out["games"] = merged
    days = set(out.get("days") or []) | set(new.get("days") or [])
    out["days"] = sorted(d for d in days if isinstance(d, str) and len(d) == 10)[-400:]
    for k in ("longestSession", "longestStreak", "sessions"):
        nums = [v for v in (out.get(k), new.get(k)) if isinstance(v, (int, float))]
        if nums:
            out[k] = max(nums)
    return out


@bp.get("/stats/me")
def stats_me():
    _need_db()
    u = auth.require_user()
    return ok(stats=_loads(u["stats_json"], {}))


@bp.put("/stats")
def stats_put():
    _need_db()
    u = auth.require_user()
    b = _body()
    merged = merge_stats(_loads(u["stats_json"], {}), b.get("stats"))
    text = json.dumps(merged, separators=(",", ":"))
    if len(text) > 200_000:
        return err("Stats blob too large.", 413)
    with db.begin() as c:
        c.execute(db.users.update().where(db.users.c.id == u["id"]).values(stats_json=text))
    return ok(stats=merged)


@bp.post("/plays")
def plays_post():
    _need_db()
    u = auth.require_user()
    b = _body()
    slug = b.get("gameSlug")
    if slug not in GAMES_BY_SLUG:
        return err("Unknown game.")
    try:
        started = float(b.get("startedAt")) / 1000.0
        ended = float(b.get("endedAt")) / 1000.0
    except (TypeError, ValueError):
        return err("Bad timestamps.")
    dur = int(max(0, min(ended - started, 86400)))
    score = b.get("finalScore")
    score = int(score) if isinstance(score, (int, float)) and abs(score) < 2 ** 31 else None
    outcome = b.get("outcome") if b.get("outcome") in ("win", "lose") else None
    with db.begin() as c:
        c.execute(db.plays.insert().values(user_id=u["id"], game=slug, started_at=started,
                                           duration_sec=dur, outcome=outcome, final_score=score))
    return ok()


# ==========================================================================
# Settings
# ==========================================================================
@bp.route("/settings", methods=["PATCH", "PUT"])
def settings_patch():
    _need_db()
    u = auth.require_user()
    b = _body()
    patch = b.get("settings") if isinstance(b.get("settings"), dict) else b
    cur = _loads(u["settings_json"], {})
    if request.method == "PUT":
        cur = {}
    cur.update({k: v for k, v in patch.items() if isinstance(k, str) and len(k) < 40})
    text = json.dumps(cur, separators=(",", ":"))
    if len(text) > 20000:
        return err("Settings too large.", 413)
    with db.begin() as c:
        c.execute(db.users.update().where(db.users.c.id == u["id"]).values(settings_json=text))
    return ok(settings=cur)


@bp.post("/hub-view")
def hub_view():
    if not db.enabled():
        return ok()
    u = auth.current_user()
    if u:
        with db.begin() as c:
            c.execute(db.users.update().where(db.users.c.id == u["id"]).values(last_hub_view=db.now()))
    return ok()
