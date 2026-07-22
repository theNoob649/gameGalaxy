"""Game Galaxy - Flask backend.

Serves the game catalog and the static game assets. All saves live in the
visitor's browser via localStorage; there is no database and no accounts.
"""

import os

from flask import Flask, abort, render_template


app = Flask(__name__)


GAMES = [
    {
        "slug": "memory-match",
        "title": "Memory Match",
        "category": "Casual",
        "blurb": "Flip cards two at a time. Match every pair to win.",
        "color": "#ff6b9d",
    },
    {
        "slug": "tic-tac-toe",
        "title": "Tic Tac Toe",
        "category": "Strategy",
        "blurb": "Three in a row. Play a friend or beat the computer.",
        "color": "#4ecdc4",
    },
    {
        "slug": "snake",
        "title": "Snake",
        "category": "Arcade",
        "blurb": "Eat, grow, and don't hit yourself.",
        "color": "#a8e6cf",
    },
    {
        "slug": "twenty-forty-eight",
        "title": "2048",
        "category": "Puzzle",
        "blurb": "Slide and merge tiles to reach 2048.",
        "color": "#ffd166",
    },
    {
        "slug": "minesweeper",
        "title": "Minesweeper",
        "category": "Puzzle",
        "blurb": "Reveal the grid without clicking a mine.",
        "color": "#7dd3fc",
    },
    {
        "slug": "flap",
        "title": "Flappy Bird",
        "category": "Reflex",
        "blurb": "Tap to fly. Don't hit the pipes.",
        "color": "#fcd34d",
    },
    {
        "slug": "word-guess",
        "title": "Wordle",
        "category": "Word",
        "blurb": "Guess today's 5-letter word in 6 tries.",
        "color": "#fb7185",
    },
    {
        "slug": "coal-clicker",
        "title": "Coal Clicker",
        "category": "Idle",
        "blurb": "Click coal. Buy upgrades. Watch the numbers go up forever.",
        "color": "#f97316",
    },
    {
        "slug": "lockpick",
        "title": "Lockpick",
        "category": "Timing",
        "blurb": "Time the spinning pin. Crack lock after lock.",
        "color": "#fbbf24",
    },
    {
        "slug": "color-switch",
        "title": "Color Switch",
        "category": "Reflex",
        "blurb": "Bounce upward. Match the ball's color through every obstacle.",
        "color": "#a78bfa",
    },
    {
        "slug": "stack-tower",
        "title": "Stack Tower",
        "category": "Reflex",
        "blurb": "Stack falling blocks. Land perfectly to keep going.",
        "color": "#60a5fa",
    },
    {
        "slug": "draw-guess",
        "title": "Draw Something",
        "category": "Creative",
        "blurb": "Get a prompt. Draw it. Save it. No judging, just fun.",
        "color": "#34d399",
    },
    {
        "slug": "trivia",
        "title": "Trivia",
        "category": "Knowledge",
        "blurb": "Open Trivia DB questions across a dozen categories.",
        "color": "#fb923c",
    },
    {
        "slug": "whack-a-mole",
        "title": "Whack-a-Mole",
        "category": "Reflex",
        "blurb": "Hit the moles, miss the bombs. Gold ones are worth +5.",
        "color": "#a3e635",
    },
    {
        "slug": "color-echo",
        "title": "Simon",
        "category": "Memory",
        "blurb": "Watch the sequence of colored tones. Repeat it perfectly.",
        "color": "#22d3ee",
    },
    {
        "slug": "typing-race",
        "title": "Typing Race",
        "category": "Skill",
        "blurb": "Type the falling words before they hit the bottom.",
        "color": "#0ea5e9",
    },
    {
        "slug": "gem-swap",
        "title": "Bejeweled",
        "category": "Match Puzzle",
        "blurb": "Swap adjacent gems. Match 3+ to clear. Chain reactions multiply.",
        "color": "#ec4899",
    },
    {
        "slug": "bubble-shooter",
        "title": "Bubble Shooter",
        "category": "Match Puzzle",
        "blurb": "Aim, fire, connect. Pop 3+ bubbles of the same color.",
        "color": "#8b5cf6",
    },
    {
        "slug": "tower-defense",
        "title": "Tower Defense",
        "category": "Strategy",
        "blurb": "Place towers along the path. Survive 20 waves.",
        "color": "#dc2626",
    },
    {
        "slug": "reaction-duel",
        "title": "Reaction Duel",
        "category": "2-Player",
        "blurb": "Two players, one trigger. Hit your key first when the screen turns green.",
        "color": "#ef4444",
    },
    {
        "slug": "rock-paper-scissors",
        "title": "Rock Paper Scissors",
        "category": "2-Player",
        "blurb": "Pick simultaneously. Reveal at the same time. Best of 5.",
        "color": "#10b981",
    },
    {
        "slug": "pong",
        "title": "Pong",
        "category": "2-Player",
        "blurb": "Two paddles, one ball. First to 5.",
        "color": "#06b6d4",
    },
    {
        "slug": "connect-four",
        "title": "Connect Four",
        "category": "2-Player",
        "blurb": "Drop discs into a 7×6 grid. Four in a row wins.",
        "color": "#1d4ed8",
    },
    {
        "slug": "sumo-smash",
        "title": "Sumo Smash",
        "category": "2-Player",
        "blurb": "Ram each other off a circular platform. Last one in wins.",
        "color": "#9333ea",
    },
    {
        "slug": "tank-battle",
        "title": "Tank Battle",
        "category": "2-Player",
        "blurb": "Drive, dodge walls, and shoot. First to 5 kills wins.",
        "color": "#16a34a",
    },
    {
        "slug": "checkers",
        "title": "Checkers",
        "category": "2-Player",
        "blurb": "Standard American checkers. Captures are mandatory.",
        "color": "#7c2d12",
    },
    {
        "slug": "battleship",
        "title": "Battleship",
        "category": "2-Player",
        "blurb": "Place 5 ships, then trade shots. Pass-and-play.",
        "color": "#0f766e",
    },
    {
        "slug": "tetris",
        "title": "Tetris",
        "category": "Puzzle",
        "blurb": "Rotate falling pieces. Complete rows to clear them.",
        "color": "#06b6d4",
    },
    {
        "slug": "pacman",
        "title": "Pac-Man",
        "category": "Arcade",
        "blurb": "Currently being fixed. The ghosts are misbehaving.",
        "color": "#facc15",
        "under_construction": True,
    },
    {
        "slug": "asteroids",
        "title": "Asteroids",
        "category": "Arcade",
        "blurb": "Pilot the ship, blast rocks. Wraps around the edges.",
        "color": "#e5e7eb",
    },
    {
        "slug": "space-invaders",
        "title": "Space Invaders",
        "category": "Arcade",
        "blurb": "Shoot the descending aliens before they reach the bottom.",
        "color": "#22c55e",
    },
    {
        "slug": "breakout",
        "title": "Breakout",
        "category": "Arcade",
        "blurb": "Bounce the ball with your paddle. Clear every brick.",
        "color": "#f59e0b",
    },
    {
        "slug": "frogger",
        "title": "Frogger",
        "category": "Arcade",
        "blurb": "Cross the road and the river. Don't get hit, don't drown.",
        "color": "#84cc16",
    },
    {
        "slug": "blackjack",
        "title": "Blackjack",
        "category": "Casino",
        "blurb": "Beat the dealer to 21. Bet your chips, double down, or split.",
        "color": "#16a34a",
    },
    {
        "slug": "roulette",
        "title": "Roulette",
        "category": "Casino",
        "blurb": "European wheel. Bet on numbers, colors, dozens. Spin and pray.",
        "color": "#dc2626",
    },
    {
        "slug": "slot-machine",
        "title": "Slot Machine",
        "category": "Casino",
        "blurb": "Pull the lever. Match three for the jackpot.",
        "color": "#fbbf24",
    },
    {
        "slug": "stick-hero",
        "title": "Stick Hero",
        "category": "Reflex",
        "blurb": "Grow a stick to bridge to the next platform. Don't miss.",
        "color": "#ea580c",
    },
    {
        "slug": "hangman",
        "title": "Hangman",
        "category": "Word",
        "blurb": "Guess the word letter by letter before the figure is drawn.",
        "color": "#7c3aed",
    },
    {
        "slug": "word-search",
        "title": "Word Search",
        "category": "Word",
        "blurb": "Find every hidden word in the grid.",
        "color": "#0284c7",
    },
    {
        "slug": "plinko",
        "title": "Plinko",
        "category": "Casino",
        "blurb": "Drop a chip through the pegs and watch where it lands.",
        "color": "#f43f5e",
    },
    {
        "slug": "chrome-dino",
        "title": "Chrome Dino",
        "category": "Arcade",
        "blurb": "The Chrome offline T-Rex. Jump and duck the cacti.",
        "color": "#94a3b8",
        "external_url": "https://chromedino.com/",
    },
    {
        "slug": "asteroid-runner",
        "title": "Asteroid Runner",
        "category": "Arcade",
        "blurb": "Pilot through an endless asteroid belt. Distance is the score.",
        "color": "#a855f7",
    },
    {
        "slug": "higher-lower",
        "title": "Higher or Lower",
        "category": "Casino",
        "blurb": "Will the next card be higher or lower? Streak to multiply.",
        "color": "#10b981",
    },
    {
        "slug": "mastermind",
        "title": "Mastermind",
        "category": "Puzzle",
        "blurb": "Crack the 4-color code in 10 guesses. Pegs hint how close you are.",
        "color": "#ec4899",
    },
    {
        "slug": "repair-shop",
        "title": "The Repair Shop",
        "category": "Cozy",
        "blurb": "Fix broken radios, bikes and clocks in your pixel workshop. Autosaves everything, always.",
        "color": "#e8863c",
    },
    {
        "slug": "greenhaven",
        "title": "Greenhaven",
        "category": "Cozy",
        "blurb": "Rebuild a settlement and scavenge past the infected. No losing, ever. Walks and autosaves.",
        "color": "#6fae4a",
    },
    {
        "slug": "deep-harbor",
        "title": "Deep Harbor",
        "category": "Cozy",
        "blurb": "Fish the docks and rebuild the town. 60 species, no timers, no fail. Autosaves mid-cast.",
        "color": "#3d7fb0",
    },
    {
        "slug": "dig-site",
        "title": "The Dig Site",
        "category": "Cozy",
        "blurb": "Dig up fossils tile by tile, rebuild the skeletons, and fill your museum. 25 species.",
        "color": "#d9a441",
    },
    {
        "slug": "conveyor",
        "title": "Conveyor",
        "category": "Cozy",
        "blurb": "Drills, belts, furnaces, assemblers. A calm factory puzzle with 40 items and no pressure.",
        "color": "#e2703a",
    },
    {
        "slug": "bramble-co",
        "title": "Bramble & Co.",
        "category": "Cozy",
        "blurb": "Gather, craft and sell gear to adventurers. Set your prices. Nobody ever leaves angry.",
        "color": "#a06cd5",
    },
    {
        "slug": "terrarium",
        "title": "Terrarium",
        "category": "Cozy",
        "blurb": "Creep up on 45 creatures and build them habitats. Free-form, unscored, nothing missable.",
        "color": "#5fb98a",
    },
    {
        "slug": "signal-station",
        "title": "Signal Station",
        "category": "Cozy",
        "blurb": "Keep an arctic station running, decode signals, and drive snowcat expeditions. Never lost.",
        "color": "#4aa3c7",
    },
]

GAMES_BY_SLUG = {g["slug"]: g for g in GAMES}


_STATIC_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")


def _thumb_url(slug):
    """Return URL of a generated game thumbnail if it exists on disk, else None."""
    path = os.path.join(_STATIC_ROOT, "games", slug, "thumb.png")
    if os.path.exists(path):
        return f"/static/games/{slug}/thumb.png"
    return None


# Bump SITE_VERSION whenever there's a real user-visible change.
# Any device that hasn't seen this exact string before will see the update
# popup once on their next visit. Once dismissed, the string is stored in
# localStorage and they don't see it again until the next bump.
SITE_VERSION = "2026-07-22.a"

UPDATE_NOTES = {
    "version": SITE_VERSION,
    "added": [
        "Five more Cozy games, all with bigger screens, roomy text and play-along tutorials: The Dig Site (excavate fossils and build a museum), Conveyor (a calm factory-automation puzzle), Bramble & Co. (run the adventurers' general store), Terrarium (catch 45 creatures and build habitats), and Signal Station (keep an arctic research station running).",
        "Game pages are taller now, so the big pixel games get more room.",
        "Every Cozy game now has a step-by-step tutorial (press H or the ? button anytime) and a bigger play area.",
        "Greenhaven overhaul: a day/night cycle with a countdown to nightfall, zombie night raids on your base, a barracks + soldiers you can train to defend, a highlighted build tile, vibrant new colors, proper zombie sprites, labeled resources (M/F/W/Med), and real uses for them (Water grows food, Food speeds healing, Meds heal instantly).",
        "New Cozy category with three persistent pixel-art games that autosave on every change and never punish you: The Repair Shop, Greenhaven, and Deep Harbor.",
        "The Repair Shop: run a pixel workshop, fix radios, bikes, clocks and more across 30 items and 5 tool tiers.",
        "Greenhaven: a no-fail settlement builder — walk your survivor around, build, and scavenge past the infected.",
        "Deep Harbor: fish the docks and rebuild the town. 60 species, a collection log, and no timers of any kind.",
        "Sort dropdown next to the Category filter: Recommended, Newest, Oldest, A-Z, Z-A.",
        "This update popup. You'll see it once per device when the site updates, then never again until the next one.",
        "Casino category with four gambling games: Blackjack, Roulette, Slot Machine, Higher or Lower, Plinko.",
        "Arcade classics: Tetris, Pac-Man, Asteroids, Space Invaders, Breakout, Frogger, Chrome Dino.",
        "8 local 2-player games: Pong, Connect Four, Checkers, Battleship, Tank Battle, Sumo Smash, Reaction Duel, Rock Paper Scissors.",
        "More skill and reflex games: Stick Hero, Asteroid Runner, Tower Defense, Bubble Shooter, Bejeweled.",
        "Word & memory games: Wordle, Hangman, Word Search, Simon, Typing Race, Mastermind, Trivia.",
        "Idle and creative: Coal Clicker, Drawing & Guess, Color Switch, Stack Tower, Lockpick, Whack-a-Mole.",
        "Real gameplay thumbnails for every game on the catalog page.",
        "Themed dark scrollbars site-wide.",
        "Fullscreen button on every game page.",
        "Play again button on every win/lose popup that restarts the game in one click.",
        "WASD movement as an alternative to arrow keys across the arcade games.",
        "Wordle modes: Daily, Infinite (new word after each solve), Unlimited (grid grows until you crack it).",
    ],
    "changed": [
        "Pac-Man: bigger tiles, ghosts no longer respawn inside walls, smarter ghost AI, and a properly closed maze.",
        "Tower Defense: difficulty selector (Easy 20 / Medium 10 / Hard 5 health), 30-wave campaign, and clearer HUD.",
        "Stick Hero: the hero always walks the stick now and falls off the end if it's too long or too short.",
        "Plinko: payout buckets are visible and properly labeled.",
        "Roulette: wheel spin runs 14 to 17 full turns and lasts ~5 seconds for proper drama.",
        "Slot Machine: animation works on every spin, not just the first.",
        "Asteroid Runner: ship is much more responsive.",
        "Pong: ball no longer clips through the corners of the paddles.",
        "Sky Runner replaced by Chrome Dino as the runner-genre game.",
        "Every button now visibly presses and pulses on click so you can tell it registered.",
        "Catalog card art uses real screenshots framed with each game's accent color.",
    ],
    "removed": [
        "Sign-up and login. Saves now live on your device only.",
        "Sky Runner (replaced by Chrome Dino).",
    ],
}

# Curated 'Recommended' order. Lower index = more recommended. Slugs not in
# this list are pushed to the bottom of the Recommended sort. Update this
# list when the user passes along popularity data.
RECOMMENDED_ORDER = [
    "repair-shop", "greenhaven", "deep-harbor",
    "dig-site", "conveyor", "bramble-co", "terrarium", "signal-station",
    "tetris", "snake", "twenty-forty-eight", "word-guess",
    "flap", "tower-defense", "chrome-dino", "asteroids", "pong",
    "minesweeper", "breakout", "space-invaders", "coal-clicker",
    "memory-match", "tic-tac-toe", "connect-four", "checkers",
    "blackjack", "roulette", "slot-machine", "plinko", "higher-lower",
    "frogger", "bubble-shooter", "gem-swap", "stack-tower",
    "stick-hero", "color-switch", "lockpick", "color-echo",
    "typing-race", "asteroid-runner", "mastermind", "hangman",
    "word-search", "trivia", "draw-guess", "whack-a-mole",
    "reaction-duel", "rock-paper-scissors", "sumo-smash",
    "tank-battle", "battleship",
    # Games being fixed go at the end so they sink to the bottom of
    # the Recommended sort:
    "pacman",
]


@app.context_processor
def inject_globals():
    categories = sorted({g["category"] for g in GAMES})
    rec_rank = {slug: i for i, slug in enumerate(RECOMMENDED_ORDER)}
    games_with_meta = []
    for i, g in enumerate(GAMES):
        games_with_meta.append(dict(
            g,
            thumb=_thumb_url(g["slug"]),
            chronological_index=i,
            recommended_rank=rec_rank.get(g["slug"], 99999),
        ))
    return {
        "games": games_with_meta,
        "categories": categories,
        "site_version": SITE_VERSION,
        "update_notes": UPDATE_NOTES,
    }


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/play/<slug>")
def play(slug):
    game = GAMES_BY_SLUG.get(slug)
    if not game:
        abort(404)
    return render_template("game.html", game=game)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
