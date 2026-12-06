# Handoff: Game Galaxy and Brawlogy

Written 2026-12-05 at the end of a long Claude Code session. Everything below was true at commit `67bd1e5` (Game Galaxy) and `0e24050` (Brawlogy).

## 1. Project overview

**Game Galaxy** is a Flask website of 54 free browser games (arcade, puzzle, word, skill, idle, strategy, cozy, versus, casino) with no accounts. Saves, settings and achievements live in the player's browser. **Brawlogy** is its flagship game, and almost all of this session's work went into it. It's rarity-scored spellcasting trivia: every answer is a "spell", and the fewer players who have ever given that answer, the more it's worth. You can play solo or in multiplayer rooms of 2 to 20 with three modes (Classic, Council, Combat). Brawlogy also runs on its own as a standalone website.

## 2. Tech stack

- **Server:** Python 3.13 (local), Flask 3, Jinja templates. Gunicorn on Render runs 1 worker with `gthread` and 64 threads (`gunicorn.conf.py`).
- **Brawlogy realtime:** `simple-websocket` WebSockets with an HTTP polling fallback. Rooms live in memory, server-authoritative.
- **Database:** SQLAlchemy 2. It uses SQLite by default (`brawlogy/brawlogy.db`, or `BRAWLOGY_DB_PATH`) and Postgres via `psycopg[binary]` when `DATABASE_URL` / `BRAWLOGY_DATABASE_URL` is set. It stores answer counts (rarity) and AI verdicts (`bl_judged` table). Game Galaxy itself has no database.
- **AI answer check:** the `anthropic` Python SDK (>=1.5), model `claude-haiku-5-5` with a structured JSON output. The SDK is built on **`httpx2`**, not `httpx`.
- **Other libraries:** `segno` (room QR codes), `sentry-sdk[flask]` (optional error reporting).
- **Client:** vanilla JavaScript, no build step and no frameworks. Pixel art is drawn in code (`sprites.js`) and sound is synthesized with WebAudio (`audio.js`).
- **Hosting:** Render, free tier. Both repos are on GitHub:
  - https://github.com/theNoob649/gameGalaxy
  - https://github.com/theNoob649/Brawlogy
- **Testing:** Playwright for Python driving Microsoft Edge (`channel="msedge"`, headless). Node is NOT installed on the dev machine.

## 3. File map

### Two repos, one game

| Path | What it is |
|---|---|
| `C:\Users\evand\game-galaxy` | Game Galaxy repo (this folder). Installs Brawlogy with pip from its GitHub repo, pinned to a commit in `requirements.txt` (since 2026-12-06; before that it carried a copied `brawlogy/` folder). |
| `C:\Users\evand\Brawlogy` | Brawlogy's own repo (the only copy of the code). Has `pyproject.toml` (so pip can install it), `render.yaml`, `Procfile` (`gunicorn brawlogy.wsgi:app -c gunicorn.conf.py`), `gunicorn.conf.py`, `docs/` screenshots, `tools/make_icons.py`, and the same `brawlogy/` package. |

### Game Galaxy (`game-galaxy/`)

| File | What it does |
|---|---|
| `app.py` | The Flask app: hub `/`, `/games`, game pages `/fun/<slug>` (an iframe), `/profile`, `/settings`, `/changelog`, `/about`, `/privacy`, `/terms`, `/sitemap.xml`, `/gg-data.js`, `/icons.svg`. Mounts Brawlogy with `brawlogy.init_app(app, url_prefix="/brawlogy", embed="gg", join_path="/fun/brawlogy?room={code}")`. |
| `gg/catalog.py` | Every game (`GAMES`), `CATEGORIES`, `DAILY_SLUGS` (daily-word, word-wheel, daily-chain), `FEATURED_ROTATION`, and per-game achievements. |
| `gg/achievements.py` | Site-wide and secret achievements. Rules run in the browser (`static/js/gg-core.js`). |
| `gg/changelog.py` | `SITE_VERSION` and `CHANGELOG` (the "What's new" popup). Bump `SITE_VERSION` for every user-visible release. |
| `gg/icons.py` | SVG icon sprite. |
| `static/games/<dir>/` | Each game is a self-contained vanilla JS page. |
| `static/js/gg-core.js` | Client core: storage, achievements (`ach.unlock`), the `GG` bridge games use. |
| `static/js/play.js` | The `/fun/<slug>` page that hosts a game iframe and talks to it with `postMessage`. |
| `tools/bump_brawlogy.py` | Moves the Brawlogy pin in `requirements.txt` to the latest commit on Brawlogy's GitHub `main` (or to a commit you pass). |
| `tools/build_word_list.py`, `build_word_wheel.py`, `check_chain.py`, `make_thumbnails.py` | Content tools for the word games and thumbnails. |
| `Procfile`, `gunicorn.conf.py`, `requirements.txt` | Render deploy: `gunicorn app:app -c gunicorn.conf.py`. |

### Brawlogy package (`Brawlogy/brawlogy/`)

| File | What it does |
|---|---|
| `__init__.py`, `__main__.py`, `wsgi.py`, `site.py` | `python -m brawlogy` runs the standalone site on port 5001. `site.create_app()` builds the landing page, `/how-to-play`, `/packs`, `/privacy`. |
| `web.py` | The blueprint: game page `/play`, solo API (`/api/solo/check`, `/api/solo/cast`, `/api/solo/finish`), room API, WebSocket `/ws` (each cast that needs the AI is checked on its own thread, and its reply comes back through a `later` queue), QR codes, `client_config` (sends `councilMin`, `combatSpells`, `combatHp`, tiers and packs to the client). |
| `rooms.py` | Multiplayer rooms (about 975 lines). `Room` with an `RLock`; phases with `ends` in ms; `tick()` leads to `advance()`; `state_for(pid)` builds each player's view; `event(kind, **kw)` appends to the feed. It also holds the Classic, Council (`next_turn`, `end_cast`, `votes_in`, `resolve_vote`, `council_tier`) and Combat (`combat_cast`, `combat_spell`, `combat_fire`, `hurt`, `knock_out`, `end_wave`, `end_combat`, `combat_finish`, `default_target`, `best_attack`) logic. |
| `judge.py` | The AI check for answers that aren't on a prompt's list. Main functions: `check(prompt, text, wait)`, `would_ask`, `reason` (the one-line "why it fizzled"), `ask` (the API call), `_accept` (adds accepted answers to the list), `init` (loads saved verdicts, starts `_warm`). |
| `content.py` | Loads `packs/*.txt` (10 packs, 242 prompts: 176 main, 66 narrow brawl prompts, 37 marked `= complete`). Matches typed answers, forgiving case, accents, plurals and small typos. |
| `rarity.py` | Answer counts and tiers. `TIERS`: Cantrip 100, Minor Hex 300, Enchantment 700, Ritual 1500, Archmagic 3000, One in a Brawlogy 6000. `THRESHOLDS = [0.5, 0.25, 0.10, 0.03, 0.005]`. `rarity.spell(prompt, answer)` returns `(tier, points, share)`. |
| `moderation.py` | Player name filter. |
| `packs/*.txt` | animals, classics, food, geography, minecraft, movies-tv, music, science, sports, video-games. The format is in `brawlogy/README.md`. |
| `static/js/app.js` | All screens and game flow (about 2,500 lines). Key pieces: `SCREENS`, `show()`, `onState` -> `enterPhase` (when `phaseKey` changes) and `renderPhase` (on every state), `onEvent`, `mpFrame`, `castSent` and `onCastReply`, `chkAdd` and `chkDone` (checking pills). Mode sections: solo, lobby, round, council, combat (`setupCombat`, `renderCombat`, `renderPicker`, `cbCast`, `cbHitFx`, `cbBrawlogyFx`, `cbPaint`), brawl (`setupBrawl`, `endBrawl`, `showBrawlAnswers`), scores, final. |
| `static/js/net.js`, `fx.js`, `audio.js`, `sprites.js`, `scene.js` | WebSocket and polling link, particles (`FX.burst`, `ring`, `text`, `projectile`, `bolt`, `shake`, `confetti`), sound (`Sfx.play(name)`), pixel art, animated sky backdrop. |
| `static/css/brawlogy.css` | All styles. Each mode's styles are at the end of the file: Council (`.cn-*`), Combat (`.cb-*`), brawl answers (`.bra-*`), checking pills (`.chk`). |
| `templates/brawlogy/play.html` | The game page with every screen (`s-menu`, `s-solo`, `s-lobby`, `s-mp`, `s-council`, `s-combat`, `s-reveal`, `s-brawl`, `s-scores`, `s-final`) and the help modal. |
| `templates/brawlogy/site_*.html` | Standalone site pages (`site_how.html` is the full rules). |
| `README.md` | Developer docs for Brawlogy: pack format, Council, Combat, AI check, environment variables. Keep it updated. |

## 4. What's done (this session)

All of these are committed and pushed on `main` in both repos. Game Galaxy commit messages end with "; sync from its own repo".

| Brawlogy | Game Galaxy | Change |
|---|---|---|
| `dbd99fd` | `60f1195` | **Fixed answer grading**: strict lists, `+` includes, smarter matching (a typo only counts when it's close to exactly one answer). |
| `8c82675` | `e02ed22` | **AI answer check** (`judge.py`) plus **110 new prompts**. `Prompt.add` merges the aliases of duplicate answers. |
| `e43a00b` | `15386fe` | **Fizzle reasons**: a one-line "why" when an answer is rejected (`judge.reason`). The AI's reason is stored in the `reason` column of `bl_judged`. |
| `4144028` | `d0689f0` | **AI checks never block typing.** In solo the checks are async (`round.checks`, `round.queue`); in rooms they run on threads and the round holds for in-time casts (`Room.checking`, `CHECK_GRACE_MS`). |
| `6c71403` | `757d9c5` | **Council mode** (3+ mages): one mage casts per turn and the others vote "I know it" / "Never heard of it". The share who never heard of it sets the tier (`council_tier`). |
| `2e10fed` | `850a607` | **Combat mode** (2+ mages): 100 HP, rounds become waves, and each right answer charges a spell of its tier (see the Decisions section). Answers still score rarity points, like Classic. |
| `871a26f` | `ad10f73` | **Slow AI checks keep going instead of fizzling.** The wait went from 4 s to 10 s and a small spinning "checking" pill shows per word. The API connection is kept alive for 300 s. |
| `0e24050` | `67bd1e5` | **Answers shown after brawls**: every duelist's spells plus up to 8 right answers nobody said, with an 8 s end screen and a host NEXT button. Also **fixed sideways scrolling on phones**. |

## 5. Decisions made (and why)

- **Where edits happen:** edit Brawlogy only in `C:\Users\evand\Brawlogy`. Locally, `pip install -e ../Brawlogy` makes Game Galaxy run that folder directly. To ship it on Game Galaxy: push Brawlogy, run `python tools/bump_brawlogy.py` in game-galaxy, then commit and push `requirements.txt`. Render installs the pinned commit on deploy. (Until 2026-12-06 Game Galaxy kept a copied `brawlogy/` folder that was synced by hand; that's gone.)
- **One gunicorn worker:** rooms live in one process's memory. Threads (64) give the concurrency. More workers would split rooms across processes.
- **AI judge design:**
  - `claude-haiku-5-5`, thinking disabled, `effort: low`, JSON schema output `{valid, name, reason}`. The answer is wrapped in `<answer>` tags and the prompt treats it as data, never instructions.
  - Every verdict is cached in memory (`_verdicts`) and in the DB, so each answer is judged once per prompt.
  - Accepted answers join the prompt's list at tier line 5 (rare), then real play counts take over.
  - Prompts marked `= complete` never ask the AI.
  - There's an hourly budget (`BRAWLOGY_JUDGE_PER_HOUR`).
- **Checks must never block input.** The user hated waiting ("i couldnt even input during the check").
  - Rejected: blocking the input during a check.
  - Rejected: failing the answer when the 4 s limit hit. On the hosted server every check took longer than 4 s, so every unlisted answer "fizzled".
  - Now: a cast waits up to `judge.WAIT` (10 s) and is graded when the verdict arrives, while the player keeps casting. Rounds wait up to 8 s past their end for in-time casts (`CHECK_GRACE_MS = min(WAIT, 7.5) + 0.5` s).
- **Round-hold bug:** the `checking` counter must be decremented after `cast()` scores the answer, inside the same lock. Decrementing it before let the round end and a buzzer-beater got "Too late".
- **Keep-alive:** a custom `anthropic.DefaultHttpxClient(limits=httpx2.Limits(keepalive_expiry=300))`, because the default drops idle connections after 5 s and a fresh TLS handshake is slow on Render's small instance. It falls back to the default client if `httpx2` can't be imported.
- **Council:** needs 3+ mages (`COUNCIL_MIN`) and has no brawls. If nobody votes, the usual rarity decides. A caster who leaves loses the turn.
- **Combat (from the user's spec):**
  - Rarer answers do more damage.
  - Green (Minor Hex) heals.
  - You can cast any spell at or below the tier you got.
  - A One in a Brawlogy hit does 50% with a cool animation.
- **Combat spell table (`COMBAT_SPELLS` in `rooms.py`):**

  | Tier | Spell | Effect |
  |---|---|---|
  | 0 | Staff Smack | 6 melee damage; fires at once |
  | 1 | Mend | heal 12 |
  | 2 | Arcane Bolt | 14 damage |
  | 3 | Dark Ritual | 24 damage |
  | 4 | Meteor | 30 damage + 10 splash to everyone else; Claude's choice, since the user didn't name an orange spell |
  | 5 | One in a Brawlogy | 50% of MAX health, so always 50, not half of what's left; Claude's choice, the user didn't object |

- **Combat mechanics:**
  - An unspent charge fires its strongest attack: the client after 3 s, the server after 6 s (`COMBAT_CHARGE_SECS`), and all of them at wave end.
  - The default target is the opponent with the most HP; tap a mage to aim (`{t: "target"}`).
  - Leaving mid-fight counts as a knock-out.
  - The last mage standing wins; if the waves run out, the most HP wins.
  - The final board ranks survival, but the score shown is rarity points (the user said "you should still be graded on your answers"). Ranking by points instead was offered and not yet decided.
- **Brawl answers:** shown to everyone at `brawl_end` (before, each duelist only saw their own). `BRAWL_MISSED = 8` unsaid answers, most common first. `brawl_end` lasts 8 s (was 4.5) and the host can skip.
- **Phone sideways scroll fix:** the casting circle's spinning rune ring (`.circle .runes`) is a square rotated up to 45°, so its box was 1.4x the ring's width. It now spins in a `::before` inside a box the ring's own size with `overflow: hidden`. Also `html { overflow-x: hidden }` plus `body { overflow-x: clip }`, because mobile browsers ignore `overflow-x` on the body alone.

## 6. Current state

**Works (tested in the browser with Playwright this session):**
- Classic solo and multiplayer on both sites, including inside Game Galaxy's iframe at `/fun/brawlogy`.
- Council and Combat on both sites.
- Slow-judge tests with a fake 7 s judge, in solo and rooms, over both WebSocket and polling.
- A phone-width scan (390 px) and a desktop scan (1280 px) of every page and game screen: no overflow, no sideways panning.
- Real AI checks from the dev machine take 0.6 to 3 s.

**Unverified or not working:**
- **AI checks on the hosted Render server are slow.** The user reported every check took longer than 4 s there. This is unmeasured from the dev machine: locally it's 1 to 3 s, so the slowness is the server. The 10 s wait and the keep-alive change are deployed but not yet confirmed on the live site.
- **`/send-to-project` (moving this work into a Claude app Project) failed.** It said "/send-to-project isn't available over Remote Control." and then "Nothing was created or sent: a message Claude drafted is posted only when it is approved on this app's own permission card with the whole message shown, and this approval did not count as that." That's why this file exists.
- **Minor:** on phones, the solo spell name's "pop" zoom-in briefly exceeds the screen width for about 0.3 s. It can't cause scrolling any more.
- **Game Galaxy changelog:** `gg/changelog.py` is at `SITE_VERSION = "2026-12-05.a"` ("Brawlogy, and no more accounts"). It doesn't mention Council, Combat, or the AI check.
- **No open errors right now.** One bug hit and fixed this session: `TypeError: Room.event() got multiple values for argument 'kind'`. The Combat `hit` event had a keyword named `kind`; it's now `sk`.

## 7. Next steps (priority order)

1. **Confirm AI check speed on the live site** after Render redeploys. Look for "Brawlogy judge: warmed up in X s" in Render logs. If checks are still slow, consider a paid Render instance or raising `BRAWLOGY_JUDGE_WAIT`.
2. **Play-test Combat with real people.** Tune `COMBAT_HP`, `COMBAT_SPELLS` and `COMBAT_CHARGE_SECS` in `rooms.py`. Ask the user whether the final ranking should go by survival (current) or by points.
3. **Update Game Galaxy's changelog** (`gg/changelog.py`): add Council, Combat, the AI check, fizzle reasons and brawl answers, and bump `SITE_VERSION`.
4. **GitHub Pages forwarder for Brawlogy:** a page at `theNoob649.github.io/Brawlogy` that forwards to the Render site, keeping the path so `/Brawlogy/join/ABCD` works. Blocked: waiting for the user's Render URL. The drafted `pages_index.html` (with a `__GAME_URL__` placeholder) was in a temporary folder and may be gone; it's easy to rewrite.
5. **Persistent database on Render:** set `DATABASE_URL` to a Postgres URL. Without it, Render's free tier wipes the SQLite file on every deploy, losing real answer counts and cached AI verdicts.
6. **Done (2026-12-06): browser tests are in the repos.** Brawlogy's full suite is `Brawlogy/tests/` (solo, Classic with a Brawl and brawl answers, Council, Combat, site pages); Game Galaxy has a smoke test of Brawlogy inside `/fun/brawlogy` in `game-galaxy/tests/`. Run `python -m pytest` in either repo (`pip install -r requirements-dev.txt` first). Not yet ported: the slow-judge tests (`test_async.py`, `test_mp_async.py`).

## 8. Gotchas

**How the user works (follow these):**
- Do **one task at a time**. When it's done, say so and stop.
- **Only commit and push when asked.** "Commit and push" means commit on `main` and push `main`, in **both** repos. No feature branches.
- Never commit secrets, `.env`, `*.db` files or logs. Never print or commit `ANTHROPIC_API_KEY`; only check whether it's set.
- Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

**Run it locally (Git Bash on Windows):**
```
pip install -r requirements.txt
# Standalone Brawlogy on http://127.0.0.1:5001
BRAWLOGY_JUDGE=off BRAWLOGY_DB_PATH="$TEMP/bl_site.db" python -m brawlogy
# Game Galaxy on http://127.0.0.1:5000 (Brawlogy at /fun/brawlogy, game frame at /brawlogy/play)
BRAWLOGY_JUDGE=off BRAWLOGY_DB_PATH="$TEMP/bl_gg.db" python app.py
# Make Game Galaxy run your Brawlogy folder live (once per machine)
pip install -e ../Brawlogy
# Pin Game Galaxy to Brawlogy's latest pushed commit (run in game-galaxy)
python tools/bump_brawlogy.py
```
- `BRAWLOGY_JUDGE=off` keeps tests from calling the API. A temp `BRAWLOGY_DB_PATH` keeps test plays out of the real rarity DB.
- To stop servers from PowerShell: `Get-NetTCPConnection -LocalPort 5000,5001 -State Listen | % { Stop-Process -Id $_.OwningProcess -Force }`.
- Add `?poll=1` to a game URL to force HTTP polling instead of WebSocket.

**Environment variables (names only):**
- Brawlogy and AI check: `ANTHROPIC_API_KEY`, `BRAWLOGY_JUDGE`, `BRAWLOGY_JUDGE_MODEL`, `BRAWLOGY_JUDGE_PER_HOUR`, `BRAWLOGY_JUDGE_WAIT`, `BRAWLOGY_JUDGE_TIMEOUT`.
- Database: `DATABASE_URL`, `BRAWLOGY_DATABASE_URL`, `BRAWLOGY_DB_PATH`.
- Brawlogy server: `BRAWLOGY_SECRET`, `BRAWLOGY_WS_MAX`, `GAME_GALAXY_URL`.
- Hosting and app: `GUNICORN_THREADS`, `PORT`, `SECRET_KEY`, `SENTRY_DSN`, `PLAUSIBLE_DOMAIN`, `FLASK_DEBUG`.

**Things that will trip you up:**
- **Rooms are in memory:** a deploy or restart ends every room. Room codes made on the standalone site don't work on Game Galaxy and vice versa.
- **`Room.event(kind, **kw)`:** never pass a keyword named `kind` (see the TypeError above). Feed events are dicts with `n` (sequence) and `k` (kind).
- **New screens:** a new screen must be added to `SCREENS` in `app.js`, or `show()` won't display it. Add it to `sceneFor` for the backdrop tint too.
- **`phaseKey`:** in `app.js` it's built from `[games, phase, round, brawl.i, council.turn]`. `enterPhase` only runs when it changes; `renderPhase` runs on every state.
- **The `.t0` to `.t5` CSS classes:** they're global tier text colors, and `.t5` clips its background to the text (rainbow). Don't put them on buttons or boxes (Combat's spell buttons use `.k0` to `.k5`).
- **The SDK uses `httpx2`:** it depends on `httpx2`, not `httpx`. Use `httpx2.Limits` for client settings.
- **No Node.js on the dev machine,** so there's no `node --check`. JS errors show up as `pageerror` in the Playwright tests.
- **Git CRLF warnings** ("LF will be replaced by CRLF") are harmless.
- **The Render free tier is slow:** it sleeps when idle (the first request after sleep is slow) and has very little CPU, which is the likely reason AI checks are slow there.
- **`gg/changelog.py`:** bump `SITE_VERSION` for user-visible releases, or players won't see the "What's new" popup.
