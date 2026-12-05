# Brawlogy

Rarity-scored spellcasting trivia. Every answer is a spell; the rarer the answer, the stronger the spell. Solo (7 rounds of Cast or Recast) or multiplayer rooms of 2 to 20 with Brawls.

The same package runs in two places:

| Where | URL | How it's mounted |
|---|---|---|
| Game Galaxy | `/fun/brawlogy` (game frame loads `/brawlogy/play`) | `brawlogy.init_app(app, url_prefix="/brawlogy", embed="gg", ...)` in `app.py` |
| Its own website | `/` (game at `/play`, room links at `/join/ABCD`) | `brawlogy/site.py` (`create_app()`) |

Saves, achievements and settings live in the player's browser. Inside Game Galaxy they go through the game bridge (`GG.save` / `GG.unlock`); on the standalone site they're in `localStorage`.

## Run it locally

```
pip install -r requirements.txt
python -m brawlogy          # standalone site on http://localhost:5001
python app.py               # Game Galaxy (Brawlogy at /fun/brawlogy)
```

Add `?poll=1` to a game URL to force the HTTP polling fallback instead of the WebSocket.

## Deploy the standalone site (Render)

Create a second Web Service from this same repo:

- **Build command:** `pip install -r requirements.txt`
- **Start command:** `gunicorn brawlogy.wsgi:app -c gunicorn.conf.py`
- **Environment:**
  - `BRAWLOGY_SECRET`: any long random string (signs solo round tokens).
  - `DATABASE_URL` (or `BRAWLOGY_DATABASE_URL`): a Postgres URL, so answer counts survive restarts. Without it, counts go to a SQLite file that Render's free tier wipes on every deploy. The game still works; rarity just falls back to the seeded values.
  - Optional: `GAME_GALAXY_URL` for the footer link, `BRAWLOGY_WS_MAX` (default 40 live sockets).

Rooms live in memory, so run **one** worker process (`gunicorn.conf.py` does this, with threads for concurrency). A restart ends any open rooms; players see "room closed".

Game Galaxy's own service uses the same `gunicorn.conf.py` (gunicorn picks it up automatically from the repo root).

## How it fits together

| File | What it does |
|---|---|
| `content.py` | Loads the theme packs in `packs/*.txt` and matches typed answers (case, accents, plurals, small typos). |
| `rarity.py` | Answer counts per prompt and the tier they earn. Seeded from the pack files, replaced gradually by real plays; written in batches by a background thread. |
| `rooms.py` | Multiplayer rooms: lobby, rounds, reveal, Brawls, scores, final podium. |
| `moderation.py` | Room name filter. |
| `web.py` | The blueprint: the game page, solo API, room API, WebSocket, QR codes. |
| `site.py` | The standalone website around the game. |
| `static/js/` | `app.js` (screens and game flow), `net.js` (WebSocket with polling fallback), `sprites.js` (all pixel art, drawn in code), `audio.js` (synthesized sound), `fx.js` (particles). |

### Pack file format

```
name: Animals
color: #4ADE80
icon: paw
blurb: Mammals, birds, reptiles and breeds.

? Name a mammal                 a round prompt
1: dog, cat, horse              tier lines, most common first (1 = what everyone says,
2: ...                          6 = valid but absurdly rare); aliases with "|"
! Name a big cat                a narrower prompt, used only for Brawls
```

The tier lines only seed rarity. Prompts need at least 5 answers.
