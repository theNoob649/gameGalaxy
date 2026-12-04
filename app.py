"""Game Galaxy - Flask app.

Pages are server-rendered Jinja templates; games are self-contained vanilla
JS pages under static/games/<dir>/ embedded in an iframe on /fun/<slug>.

Guest-first: saves, settings, stats and achievements live in the browser.
Accounts (cloud sync, public profiles) switch on only when a persistent
database is configured; see gg/db.py.
"""

import json
import logging
import os
from datetime import date

if __name__ == "__main__":
    # `python app.py` = local development: keep accounts in game_galaxy.db.
    os.environ.setdefault("GG_LOCAL_DB", "1")

from flask import (
    Flask, Response, abort, g, redirect, render_template, request, url_for,
)
from markupsafe import Markup
from werkzeug.middleware.proxy_fix import ProxyFix

from gg import achievements as ach
from gg import api, auth, db, icons
from gg.catalog import (
    CATEGORIES, CATEGORY_BY_KEY, DAILY_SLUGS, GAMES, GAMES_BY_SLUG, SLUG_ALIASES,
    client_catalog, featured_for, games_in, similar_games,
)
from gg.changelog import CHANGELOG, SITE_VERSION

logging.basicConfig(level=logging.INFO)

# Optional error monitoring: set SENTRY_DSN (sentry-sdk is in requirements.txt).
if os.environ.get("SENTRY_DSN"):
    try:
        import sentry_sdk

        sentry_sdk.init(dsn=os.environ["SENTRY_DSN"], traces_sample_rate=0.0, send_default_pii=False)
    except Exception:  # pragma: no cover
        logging.getLogger("gg").warning("SENTRY_DSN set but sentry-sdk isn't installed")

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 3600
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024
app.register_blueprint(api.bp)

db.init()

icons.SPRITE_URL = f"/icons.svg?v={SITE_VERSION}"
PLAUSIBLE_DOMAIN = os.environ.get("PLAUSIBLE_DOMAIN", "").strip()


# --------------------------------------------------------------------------
# Request plumbing
# --------------------------------------------------------------------------
@app.after_request
def _after(resp):
    auth.apply_cookies(resp)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    resp.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if request.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-store"
    return resp


def _user_payload():
    """Small JSON blob inlined into every page for the front-end."""
    u = auth.current_user()
    payload = {
        "accounts": db.enabled(),
        "csrf": auth.csrf_token(),
        "version": SITE_VERSION,
        "user": None,
    }
    if u:
        payload.update(api.user_bundle(u))
    return payload


@app.template_filter("ts_date")
def ts_date(ts):
    from datetime import datetime, timezone

    try:
        return datetime.fromtimestamp(float(ts), tz=timezone.utc).strftime("%d %b %Y").upper()
    except (TypeError, ValueError):
        return ""


@app.template_filter("duration")
def duration(sec):
    sec = int(sec or 0)
    h, m = divmod(sec // 60, 60)
    return f"{h}h {m}m" if h else f"{m}m" if m else f"{sec}s"


@app.context_processor
def inject_globals():
    return {
        "site_version": SITE_VERSION,
        "latest_notes": CHANGELOG[0],
        "accounts_enabled": db.enabled(),
        "current_user": auth.current_user(),
        "csrf_token": auth.csrf_token(),
        "icon": lambda name, cls="", label=None, size=None: Markup(icons.icon(name, cls, label, size)),
        "sprite_url": icons.SPRITE_URL,
        "categories": CATEGORIES,
        "category_by_key": CATEGORY_BY_KEY,
        "games": GAMES,
        "game_count": len(GAMES),
        "plausible_domain": PLAUSIBLE_DOMAIN,
        "page_data": lambda: Markup(json.dumps(_user_payload()).replace("</", "<\\/")),
        "today": date.today(),
    }


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------
@app.route("/")
def hub():
    featured, tagline = featured_for()
    shelves = [{"cat": c, "games": games_in(c["key"])} for c in CATEGORIES]
    dailies = [GAMES_BY_SLUG[s] for s in DAILY_SLUGS]
    return render_template("hub.html", page="hub", featured=featured, featured_tagline=tagline,
                           shelves=shelves, dailies=dailies)


@app.route("/games")
def all_games():
    return render_template("games.html", page="games",
                           ordered=sorted(GAMES, key=lambda x: x["rec"]))


@app.route("/fun/<slug>")
def play(slug):
    if slug in SLUG_ALIASES:
        return redirect(url_for("play", slug=SLUG_ALIASES[slug]), code=301)
    game = GAMES_BY_SLUG.get(slug)
    if not game:
        abort(404)
    return render_template("play.html", page="play", game=game, similar=similar_games(game),
                           category=CATEGORY_BY_KEY[game["category"]])


@app.route("/play/<slug>")
def old_play(slug):
    return redirect(url_for("play", slug=SLUG_ALIASES.get(slug, slug)), code=301)


@app.route("/play/")
@app.route("/fun/")
def old_index():
    return redirect(url_for("all_games"), code=301)


@app.route("/settings")
def settings():
    return render_template("settings.html", page="settings")


@app.route("/profile")
def profile():
    return render_template("profile.html", page="profile", public_user=None)


@app.route("/profile/<username>")
def public_profile(username):
    if not db.enabled():
        abort(404)
    from sqlalchemy import select

    with db.begin() as c:
        row = c.execute(select(db.users).where(db.users.c.username_lower == username.lower())).mappings().first()
        if not row:
            abort(404)
        me = auth.current_user()
        if me and me["id"] == row["id"]:
            return redirect(url_for("profile"))
        if not row["profile_public"]:
            return render_template("profile_public.html", page="profile", hidden=True, who=row["username"]), 200
        unlocked = api._unlocked(c, row["id"])
        recent = api._recent_plays(c, row["id"], 10)
    stats = api._loads(row["stats_json"], {})
    shown = {k: v for k, v in unlocked.items() if not ach.DEFS_BY_ID.get(k, {}).get("secret")}
    return render_template(
        "profile_public.html", page="profile", hidden=False, who=row["username"], prof=row,
        unlocked=shown, secret_count=len(unlocked) - len(shown), summary=ach.summarize(unlocked),
        stats=stats, recent=recent, defs=ach.DEFS_BY_ID, site_defs=ach.SITE_DEFS,
    )


def _auth_page(template, **kw):
    if not db.enabled():
        return render_template("accounts_off.html", page="auth"), 200
    if auth.current_user() and template in ("login.html", "signup.html"):
        return redirect(request.args.get("next") or url_for("profile"))
    return render_template(template, page="auth", **kw)


@app.route("/login")
def login():
    return _auth_page("login.html")


@app.route("/signup")
def signup():
    return _auth_page("signup.html")


@app.route("/forgot-password")
def forgot_password():
    return _auth_page("forgot.html")


@app.route("/reset-password")
def reset_password():
    return _auth_page("reset.html", token=request.args.get("token", ""))


@app.route("/about")
def about():
    return render_template("about.html", page="about")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html", page="legal")


@app.route("/terms")
def terms():
    return render_template("terms.html", page="legal")


@app.route("/changelog")
def changelog():
    return render_template("changelog.html", page="changelog", changelog=CHANGELOG)


@app.route("/404")
def page_404():
    return render_template("error.html", page="error", code=404), 404


@app.route("/500")
def page_500():
    return render_template("error.html", page="error", code=500), 500


@app.errorhandler(404)
def not_found(_e):
    if request.path.startswith("/api/"):
        return {"ok": False, "error": "Not found."}, 404
    return render_template("error.html", page="error", code=404), 404


@app.errorhandler(500)
def server_error(_e):
    if request.path.startswith("/api/"):
        return {"ok": False, "error": "Server error."}, 500
    return render_template("error.html", page="error", code=500), 500


# --------------------------------------------------------------------------
# Static-ish generated assets
# --------------------------------------------------------------------------
_DATA_JS = None


@app.route("/gg-data.js")
def gg_data():
    """Catalog + achievement definitions, cached by version query string."""
    global _DATA_JS
    if _DATA_JS is None:
        data = {
            "version": SITE_VERSION,
            "games": client_catalog(),
            "categories": CATEGORIES,
            "achievements": ach.client_defs(),
            "daily": DAILY_SLUGS,
        }
        _DATA_JS = "window.GG_DATA=" + json.dumps(data, separators=(",", ":")) + ";"
    resp = Response(_DATA_JS, mimetype="application/javascript")
    resp.headers["Cache-Control"] = "public, max-age=86400"
    return resp


@app.route("/icons.svg")
def icon_sprite():
    resp = Response(icons.sprite_file(), mimetype="image/svg+xml")
    resp.headers["Cache-Control"] = "public, max-age=604800"
    return resp


@app.route("/favicon.svg")
def favicon_svg():
    resp = Response(icons.favicon_svg(), mimetype="image/svg+xml")
    resp.headers["Cache-Control"] = "public, max-age=604800"
    return resp


@app.route("/robots.txt")
def robots():
    return Response("User-agent: *\nDisallow: /api/\nSitemap: " + request.host_url + "sitemap.xml\n",
                    mimetype="text/plain")


@app.route("/sitemap.xml")
def sitemap():
    base = request.host_url.rstrip("/")
    paths = ["/", "/games", "/about", "/privacy", "/terms", "/changelog"]
    paths += [f"/fun/{x['slug']}" for x in GAMES if x["playable"]]
    body = ['<?xml version="1.0" encoding="UTF-8"?>',
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    body += [f"<url><loc>{base}{p}</loc></url>" for p in paths]
    body.append("</urlset>")
    return Response("\n".join(body), mimetype="application/xml")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
