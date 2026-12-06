"""Smoke tests for Brawlogy inside Game Galaxy (Playwright for Python, Edge).

Brawlogy's own repo has the full browser suite. These only check what
Game Galaxy adds: the game page at /fun/brawlogy hosting Brawlogy in an
iframe, and room links that come back to that page.

The site runs inside the test process on a free port, with a throwaway
Brawlogy database and the AI answer check switched off (no API calls).

Run:  python -m pytest            (from the repo root)
Env:  BRAWLOGY_TEST_BROWSER=chromium to use Playwright's own Chromium
"""
import os
import sys
import tempfile
import threading

_TMP = tempfile.mkdtemp(prefix="gg-tests-")
os.environ["BRAWLOGY_DB_PATH"] = os.path.join(_TMP, "brawlogy.db")
for _k in ("DATABASE_URL", "BRAWLOGY_DATABASE_URL", "ANTHROPIC_API_KEY", "SENTRY_DSN"):
    os.environ.pop(_k, None)
os.environ["BRAWLOGY_JUDGE"] = "off"

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest  # noqa: E402
from playwright.sync_api import TimeoutError as PlaywrightTimeout, sync_playwright  # noqa: E402
from werkzeug.serving import make_server  # noqa: E402

from app import app  # noqa: E402


@pytest.fixture(scope="session")
def base_url():
    srv = make_server("127.0.0.1", 0, app, threaded=True)
    threading.Thread(target=srv.serve_forever, daemon=True, name="gg-test-server").start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


@pytest.fixture(scope="session")
def browser():
    channel = os.environ.get("BRAWLOGY_TEST_BROWSER", "msedge")
    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=True, **({} if channel == "chromium" else {"channel": channel}))
        yield br
        br.close()


@pytest.fixture
def open_game(browser, base_url):
    """open_game(path) -> (page, Brawlogy's frame). Page or console errors fail the test."""
    errors, contexts = [], []

    def opener(path):
        ctx = browser.new_context(viewport={"width": 1280, "height": 860})
        contexts.append(ctx)
        pg = ctx.new_page()
        tag = f"page{len(contexts)}"
        pg.on("pageerror", lambda e: errors.append(f"{tag} pageerror: {e}"))
        pg.on("console", lambda m: errors.append(f"{tag} console: {m.text}") if m.type == "error" else None)
        pg.goto(base_url + path)
        frame = None
        for _ in range(60):
            frame = next((f for f in pg.frames if "/brawlogy/play" in f.url), None)
            if frame:
                break
            pg.wait_for_timeout(250)
        assert frame, "Brawlogy's iframe never loaded"
        frame.wait_for_selector("#app")
        # Game Galaxy's first-run tutorial pauses the game until it's closed.
        try:
            pg.wait_for_selector("#tut-skip", state="visible", timeout=4000)
            pg.click("#tut-skip")
        except PlaywrightTimeout:
            pass
        return pg, frame

    yield opener
    for ctx in contexts:
        ctx.close()
    assert not errors, "browser errors:\n" + "\n".join(errors)
