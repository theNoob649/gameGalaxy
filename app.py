"""Game Galaxy - Flask app.

Pages are server-rendered Jinja templates; games are self-contained vanilla
JS pages under static/games/<dir>/ embedded in an iframe on /fun/<slug>.

There are no accounts: the player's name, saves, settings, stats and
achievements all live in the browser (localStorage).

Brawlogy is mounted at /brawlogy: its game client, answer checking, rarity
counts and multiplayer rooms. It's its own project
(https://github.com/theNoob649/Brawlogy), installed with pip at the commit
pinned in requirements.txt, and also runs on its own as a separate website.
"""

import json
import logging
import os
from datetime import date

from flask import (
    Flask, Response, abort, g, redirect, render_template, request, send_from_directory, url_for,
)
from markupsafe import Markup
from werkzeug.middleware.proxy_fix import ProxyFix

# Brawlogy's SQLite file (used when no DATABASE_URL is set) lives in this
# folder, not inside the installed package.
os.environ.setdefault("BRAWLOGY_DB_PATH", os.path.join(os.path.dirname(os.path.abspath(__file__)), "brawlogy.db"))

import brawlogy  # noqa: E402
from gg import achievements as ach
from gg import icons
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
brawlogy.init_app(app, url_prefix="/brawlogy", embed="gg", join_path="/fun/brawlogy?room={code}")

icons.SPRITE_URL = f"/icons.svg?v={SITE_VERSION}"
# Plausible analytics (off unless one is set). PLAUSIBLE_SCRIPT is the site's own script URL from
# Plausible's Site Installation page (https://plausible.io/js/pa-....js); PLAUSIBLE_DOMAIN uses the
# older shared script.js with data-domain instead.
PLAUSIBLE_SCRIPT = os.environ.get("PLAUSIBLE_SCRIPT", "").strip()
if PLAUSIBLE_SCRIPT and not PLAUSIBLE_SCRIPT.startswith("https://"):
    logging.getLogger("gg").warning("PLAUSIBLE_SCRIPT must be an https:// URL; ignoring it")
    PLAUSIBLE_SCRIPT = ""
PLAUSIBLE_DOMAIN = os.environ.get("PLAUSIBLE_DOMAIN", "").strip()


# --------------------------------------------------------------------------
# Request plumbing
# --------------------------------------------------------------------------
@app.after_request
def _after(resp):
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    resp.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if "/api/" in request.path:
        resp.headers["Cache-Control"] = "no-store"
    return resp


def _page_payload():
    """Small JSON blob inlined into every page for the front-end."""
    return {"version": SITE_VERSION}


@app.context_processor
def inject_globals():
    return {
        "site_version": SITE_VERSION,
        "latest_notes": CHANGELOG[0],
        "icon": lambda name, cls="", label=None, size=None: Markup(icons.icon(name, cls, label, size)),
        "sprite_url": icons.SPRITE_URL,
        "categories": CATEGORIES,
        "category_by_key": CATEGORY_BY_KEY,
        "games": GAMES,
        "game_count": len(GAMES),
        "plausible_domain": PLAUSIBLE_DOMAIN,
        "plausible_script": PLAUSIBLE_SCRIPT,
        "page_data": lambda: Markup(json.dumps(_page_payload()).replace("</", "<\\/")),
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
                           shelves=shelves, dailies=dailies, mp_game=GAMES_BY_SLUG.get("brawlogy"))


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


# Accounts were removed; old links land on the profile page.
@app.route("/profile/<username>")
@app.route("/login")
@app.route("/signup")
@app.route("/forgot-password")
@app.route("/reset-password")
def old_account_pages(username=None):
    return redirect(url_for("profile"), code=301)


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
    if "/api/" in request.path:
        return {"ok": False, "error": "Not found."}, 404
    return render_template("error.html", page="error", code=404), 404


@app.errorhandler(500)
def server_error(_e):
    if "/api/" in request.path:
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


@app.route("/favicon.ico")
def favicon_ico():
    return send_from_directory(app.static_folder, "favicon.ico", mimetype="image/vnd.microsoft.icon",
                               max_age=604800)


@app.route("/robots.txt")
def robots():
    return Response("User-agent: *\nDisallow: /brawlogy/api/\nSitemap: " + request.host_url + "sitemap.xml\n",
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
