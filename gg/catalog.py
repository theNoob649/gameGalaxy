"""The Game Galaxy catalog: every game, its category, copy, controls,
tutorial steps and achievements.

`slug` is the public URL (/fun/<slug>). `dir` is the folder under
static/games/ and doubles as the game's save key (gg:save:<dir>); it only
differs from the slug for games renamed to trademark-safe names, so existing
players keep their saves.

Achievement rules are evaluated in the browser (static/js/gg-core.js):
  save   - compare a value inside the game's own save blob
  sum    - compare the sum of several save values
  any    - any of the nested rules
  plays  - number of sessions of this game
  time   - total seconds spent in this game
  event  - number of wins / losses the game reported
  custom - the game unlocks it itself via GG.unlock(key)
"""

from datetime import date


# --------------------------------------------------------------------------
# Categories (the plan's seven, minus Sports which has no games yet, plus the
# three the live site already had: Cozy, Versus and Casino).
# --------------------------------------------------------------------------
CATEGORIES = [
    {"key": "arcade",   "name": "Classic Arcade",          "chip": "ARCADE",   "icon": "joystick"},
    {"key": "puzzle",   "name": "Puzzle",                  "chip": "PUZZLE",   "icon": "puzzle"},
    {"key": "word",     "name": "Word & Daily",            "chip": "WORD",     "icon": "letter"},
    {"key": "skill",    "name": "Skill & Reflex",          "chip": "SKILL",    "icon": "bolt"},
    {"key": "idle",     "name": "Idle · Timing · Creative", "chip": "IDLE",     "icon": "coins"},
    {"key": "strategy", "name": "Strategy & Memory",       "chip": "STRATEGY", "icon": "brain"},
    {"key": "cozy",     "name": "Cozy",                    "chip": "COZY",     "icon": "sprout"},
    {"key": "versus",   "name": "Versus · 2 Players",      "chip": "VERSUS",   "icon": "swords"},
    {"key": "casino",   "name": "Casino",                  "chip": "CASINO",   "icon": "die"},
]
CATEGORY_BY_KEY = {c["key"]: c for c in CATEGORIES}


# --------------------------------------------------------------------------
# Rule helpers
# --------------------------------------------------------------------------
def S(path, op, v):
    return {"t": "save", "path": path, "op": op, "v": v}


def SUM(paths, op, v):
    return {"t": "sum", "paths": paths, "op": op, "v": v}


def ANY(*rules):
    return {"t": "any", "rules": list(rules)}


def PLAYS(n):
    return {"t": "plays", "n": n}


def TIME(sec):
    return {"t": "time", "n": sec}


def WINS(n=1):
    return {"t": "event", "e": "win", "n": n}


def CUSTOM():
    return {"t": "custom"}


def A(key, name, desc, rule, secret=False):
    return {"key": key, "name": name, "desc": desc, "rule": rule, "secret": secret}


def G(slug, title, category, blurb, description, color, *, dir=None,
      controls=(), tutorial=(), achievements=(), hud=(), difficulty=1,
      wins=False, own_tutorial=False, under_construction=False,
      external_url=None, daily=False, players="1", landscape=False,
      src=None, online=False, room_links=False):
    """src: load the game from this URL instead of /static/games/<dir>/.
    online: an online multiplayer game (gets a MULTIPLAYER badge).
    room_links: pass ?room= / ?create= / ?join= from the game page to the game."""
    return {
        "slug": slug,
        "dir": dir or slug,
        "title": title,
        "category": category,
        "blurb": blurb,
        "description": description,
        "color": color,
        "controls": [list(c) for c in controls],
        "tutorial": [{"title": t, "body": b} for t, b in tutorial],
        "extra_achievements": list(achievements),
        "hud": [list(h) for h in hud],
        "difficulty": difficulty,
        "wins": wins,
        "own_tutorial": own_tutorial,
        "under_construction": under_construction,
        "external_url": external_url,
        "daily": daily,
        "players": players,
        "landscape": landscape,
        "src_override": src,
        "online": online,
        "room_links": room_links,
    }


COZY_TUT = [
    ("Move", "Walk with the arrow keys or WASD, and click to interact."),
    ("Full guide", "Press H (or the ? button above) any time for the in-game guide."),
    ("No pressure", "Nothing can be lost here. Every change saves itself, even mid-task."),
]


# --------------------------------------------------------------------------
# The catalog. Order = date added (oldest first), which drives "Newest".
# --------------------------------------------------------------------------
GAMES = [
    G("memory-match", "Memory Match", "puzzle",
      "Flip cards two at a time. Match every pair.",
      "Flip two cards per turn and remember where everything is. Clear the board in as few "
      "moves as you can across three grid sizes and six pixel-art themes.",
      "#ff6b9d", wins=True, difficulty=1,
      controls=[(["click"], "Flip a card")],
      tutorial=[("Flip", "Click a card to flip it face-up. Flip two at a time."),
                ("Match", "If they match, they stay face-up."),
                ("Remember", "If not, they flip back. Clear every pair to win.")],
      hud=[["BEST 4x4", "best.4.moves"], ["GAMES", "games"]],
      achievements=[
          A("perfect", "Perfect Memory", "Clear a 4x4 board without a single wrong flip.", CUSTOM()),
          A("all-grids", "All Grids", "Win on 4x4, 6x6 and 8x8.", CUSTOM()),
          A("all-themes", "All Themes", "Win once with every theme.", CUSTOM()),
          A("speed", "Speed Flipper", "Clear a 4x4 board in under 30 seconds.", CUSTOM()),
          A("marathon", "Card Shark", "Finish 50 games.", S("games", ">=", 50)),
      ]),
    G("tic-tac-toe", "Tic Tac Toe", "puzzle",
      "Three in a row. Play a friend or beat the computer.",
      "The classic 3x3 duel against three computer personalities, from random to unbeatable. "
      "Against the perfect AI a draw is the best you can do.",
      "#4ecdc4", wins=True, difficulty=1, players="1-2",
      controls=[(["click"], "Place your mark")],
      tutorial=[("Place", "Click a square to place your mark."),
                ("Win", "Get three in a row (across, down or diagonal) to win.")],
      hud=[["WINS vs HARD", "stats.ai-hard.wins"], ["TIES vs HARD", "stats.ai-hard.ties"]],
      achievements=[
          A("first-win", "First Win", "Beat the computer once.",
            ANY(S("stats.ai-easy.wins", ">=", 1), S("stats.ai-medium.wins", ">=", 1), S("stats.ai-hard.wins", ">=", 1))),
          A("beat-normal", "Beat Normal", "Beat the Medium computer.", S("stats.ai-medium.wins", ">=", 1)),
          A("draw-unbeatable", "Stalemate", "Draw against the Hard computer (the best possible result).", S("stats.ai-hard.ties", ">=", 1)),
          A("ten-draws", "Immovable", "Draw the Hard computer 10 times.", S("stats.ai-hard.ties", ">=", 10)),
      ]),
    G("snake", "Snake", "arcade",
      "Eat, grow, and don't hit yourself.",
      "Steer a growing snake around the grid to eat apples. Every apple makes you longer, and "
      "the only thing that can stop you is a wall or your own tail.",
      "#a8e6cf", difficulty=1,
      controls=[(["arrows", "wasd"], "Turn")],
      tutorial=[("Move", "Arrow keys or WASD turn the snake."),
                ("Eat", "Eat the apples to grow longer."),
                ("Survive", "Hitting a wall or your own tail ends the run.")],
      hud=[["BEST", "best"]],
      achievements=[
          A("first-bite", "First Bite", "Eat your first apple.", S("best", ">=", 1)),
          A("growing-pains", "Growing Pains", "Eat 10 apples in one run.", S("best", ">=", 10)),
          A("big-worm", "Big Worm", "Eat 30 apples in one run.", S("best", ">=", 30)),
          A("snake-charmer", "Snake Charmer", "Eat 60 apples in one run.", S("best", ">=", 60)),
      ]),
    G("twenty-forty-eight", "2048", "puzzle",
      "Slide and merge tiles to reach 2048.",
      "Slide every tile on the board at once. Matching numbers merge and double, and the board "
      "fills up fast if you are careless. Your board is saved between visits.",
      "#ffd166", wins=True, difficulty=2,
      controls=[(["arrows", "wasd"], "Slide tiles"), (["drag"], "Swipe on touch")],
      tutorial=[("Slide", "Arrow keys (or swipe) slide every tile in that direction."),
                ("Merge", "Two matching tiles merge into one with double the value."),
                ("Goal", "Reach the 2048 tile to win. The game ends when no move is left.")],
      hud=[["BEST", "best"], ["SCORE", "score"]],
      achievements=[
          A("starter", "Starter", "Make a 128 tile.", S("grid.$max", ">=", 128)),
          A("halfway", "Halfway", "Make a 1024 tile.", S("grid.$max", ">=", 1024)),
          A("winner", "2048!", "Make the 2048 tile.", S("grid.$max", ">=", 2048)),
          A("beyond", "Beyond", "Make a 4096 tile.", S("grid.$max", ">=", 4096)),
          A("legend", "Legend", "Make an 8192 tile.", S("grid.$max", ">=", 8192)),
          A("score-20k", "Big Board", "Score 20,000 points.", S("best", ">=", 20000)),
      ]),
    G("minesweeper", "Minesweeper", "puzzle",
      "Reveal the grid without clicking a mine.",
      "Numbers tell you how many mines touch each cell. Use them to clear every safe square "
      "on Easy, Medium or Hard. Your first click is always safe.",
      "#7dd3fc", wins=True, difficulty=2,
      controls=[(["click"], "Reveal"), (["rclick"], "Flag a mine")],
      tutorial=[("Reveal", "Left-click a cell to reveal it. Right-click to flag a mine."),
                ("Read", "Each number counts the mines touching that cell."),
                ("Win", "Reveal every safe cell to win. Click a mine and it's over.")],
      hud=[["BEST EASY", "easy"], ["BEST MED", "medium"], ["BEST HARD", "hard"]],
      achievements=[
          A("first-win", "First Sweep", "Clear any board.", S("$size", ">=", 1)),
          A("medium", "Minefield", "Clear a Medium board.", S("medium", "exists", True)),
          A("hard-won", "Hard Won", "Clear a Hard board.", S("hard", "exists", True)),
          A("quick", "Quick Sweep", "Clear Easy in 30 seconds or less.", S("easy", "<=", 30)),
          A("lucky", "Lucky Start", "Clear Easy in 10 seconds or less.", S("easy", "<=", 10), secret=True),
      ]),
    G("flap", "Tap-to-Fly Bird", "skill",
      "Tap to fly. Don't hit the pipes.",
      "Every tap gives your bird a little lift, and gravity does the rest. Thread the gaps "
      "between the pipes for as long as you can.",
      "#fcd34d", difficulty=2,
      controls=[(["space", "click", "tap"], "Flap")],
      tutorial=[("Flap", "Tap, click or press Space to flap upward. Gravity pulls you down."),
                ("Survive", "Fly through the gaps. Touching a pipe or the ground ends the run.")],
      hud=[["BEST", "best"]],
      achievements=[
          A("first-pipe", "First Pipe", "Clear your first pipe.", S("best", ">=", 1)),
          A("ten", "10 Pipes", "Clear 10 pipes in one flight.", S("best", ">=", 10)),
          A("fifty", "50 Pipes", "Clear 50 pipes in one flight.", S("best", ">=", 50)),
          A("century", "Century", "Clear 100 pipes in one flight.", S("best", ">=", 100)),
      ]),
    G("daily-word", "Daily Word", "word", dir="word-guess",
      blurb="Guess today's 5-letter word in 6 tries.",
      description="One five-letter word a day, the same for everyone, and six guesses to find it. "
                  "Infinite and Unlimited modes let you keep going after the daily is done.",
      color="#fb7185", wins=True, difficulty=2, daily=True,
      controls=[(["type"], "Type a guess"), (["enter"], "Submit"), (["backspace"], "Delete")],
      tutorial=[("Guess", "Type a 5-letter word and press Enter."),
                ("Colors", "Green: right letter, right spot. Yellow: right letter, wrong spot. Gray: not in the word."),
                ("Daily", "Six guesses. Same word for everyone. Come back tomorrow to grow your streak.")],
      hud=[["STREAK", "daily.streak"], ["SOLVED", "daily.won"]],
      achievements=[
          A("first-solve", "First Solve", "Solve any word.",
            ANY(S("daily.won", ">=", 1), S("infinite.won", ">=", 1), S("unlimited.won", ">=", 1))),
          A("lucky", "Lucky Guess", "Solve a word on your very first guess.", CUSTOM()),
          A("no-yellows", "Straight Shooter", "Solve a word without ever seeing a yellow letter.", CUSTOM()),
          A("streak-7", "7-Day Streak", "Solve the daily word 7 days in a row.", S("daily.streak", ">=", 7)),
          A("streak-30", "30-Day Streak", "Solve the daily word 30 days in a row.", S("daily.streak", ">=", 30)),
          A("infinite-10", "Wordsmith", "Solve 10 words in Infinite mode.", S("infinite.won", ">=", 10)),
          A("daily-25", "Dedicated Reader", "Solve 25 daily words.", S("daily.won", ">=", 25)),
      ]),
    G("coal-clicker", "Coal Clicker", "idle",
      "Click coal. Buy upgrades. Watch the numbers go up forever.",
      "Mine coal by hand, then hire miners, carts, drills and whole coal plants to do it for "
      "you. Passive income keeps flowing while you are away, and selling the mine earns "
      "permanent bonuses.",
      "#f97316", difficulty=1,
      controls=[(["click", "space"], "Mine coal"), (["click"], "Buy upgrades")],
      tutorial=[("Click", "Click the coal (or press Space) to mine it."),
                ("Upgrade", "Spend coal on upgrades. Some boost clicks, others mine for you while idle."),
                ("Prestige", "Eventually sell the mine to prestige: you restart with permanent bonuses.")],
      hud=[["COAL", "coal"], ["PRESTIGE", "prestigePoints"]],
      achievements=[
          A("first-click", "First Click", "Mine your first lump.", S("totalClicks", ">=", 1)),
          A("tier-5", "Getting Serious", "Buy a mechanical drill.", S("upgrades.drill", ">=", 1)),
          A("tier-10", "Coal Empire", "Buy the Coal Empire.", S("upgrades.empire", ">=", 1)),
          A("millionaire", "Millionaire", "Mine 1 million coal in one run.", S("totalCoalEver", ">=", 1e6)),
          A("billionaire", "Billionaire", "Mine 1 billion coal in one run.", S("totalCoalEver", ">=", 1e9)),
          A("trillionaire", "Trillionaire", "Mine 1 trillion coal in one run.", S("totalCoalEver", ">=", 1e12)),
          A("first-prestige", "Sold the Mine", "Prestige once.", S("prestigePoints", ">=", 1)),
          A("mogul", "Mogul", "Own 100 of any single upgrade.", S("upgrades.$max", ">=", 100)),
          A("clicks-1000", "Sore Finger", "Click 1,000 times.", S("totalClicks", ">=", 1000)),
      ]),
    G("lockpick", "Lockpick", "idle",
      "Time the spinning pin. Crack lock after lock.",
      "A pin sweeps around the dial. Tap exactly when it crosses the target to set it, and "
      "set every pin to open the lock. Each lock is faster and tighter than the last.",
      "#fbbf24", difficulty=2,
      controls=[(["click", "space", "tap"], "Set the pin")],
      tutorial=[("Timing", "A pin rotates around the lock. Tap when it's inside the target zone."),
                ("Open", "Each hit sets a pin. Set them all to open the lock."),
                ("Miss", "Tap outside the zone and the lock resets. Start again!")],
      hud=[["LEVEL", "currentLevel"], ["BEST", "bestLevel"]],
      achievements=[
          A("first-pick", "First Pick", "Open your first lock.", S("totalLocksPicked", ">=", 1)),
          A("level-10", "Level 10", "Reach lock 10.", S("bestLevel", ">=", 10)),
          A("level-25", "Level 25", "Reach lock 25.", S("bestLevel", ">=", 25)),
          A("level-50", "Level 50", "Reach lock 50.", S("bestLevel", ">=", 50)),
          A("level-100", "Level 100", "Reach lock 100.", S("bestLevel", ">=", 100)),
          A("streak-20", "Steady Hands", "Set 20 pins in a row without a miss.", S("bestStreak", ">=", 20)),
          A("locks-100", "Master Thief", "Open 100 locks in total.", S("totalLocksPicked", ">=", 100)),
      ]),
    G("color-switch", "Color Switch", "idle",
      "Bounce upward. Match the ball's color through every obstacle.",
      "Your ball can only pass through the parts of each spinning obstacle that match its "
      "color. Grab stars to change color and unlock new ball skins.",
      "#a78bfa", difficulty=2,
      controls=[(["space", "click", "tap"], "Bounce")],
      tutorial=[("Bounce", "Tap or press Space to bounce up. Gravity brings you back down."),
                ("Match", "Only pass through sections that match your ball's color."),
                ("Stars", "Touch the color wheel to switch colors. Wrong color = game over.")],
      hud=[["BEST", "highScore"], ["STARS", "totalStars"]],
      achievements=[
          A("first", "First Checkpoint", "Score your first point.", S("highScore", ">=", 1)),
          A("ten", "10 Checkpoints", "Score 10 in one run.", S("highScore", ">=", 10)),
          A("fifty", "50 Checkpoints", "Score 50 in one run.", S("highScore", ">=", 50)),
          A("skins", "Dressed Up", "Unlock 3 ball skins.", S("unlockedSkins.length", ">=", 3)),
      ]),
    G("stack-tower", "Stack Tower", "idle",
      "Stack sliding blocks. Land perfectly to keep going.",
      "A block slides back and forth above your tower. Drop it at the right moment: any "
      "overhang is sliced off, and perfect drops keep your block full size.",
      "#60a5fa", difficulty=1,
      controls=[(["click", "space", "tap"], "Drop the block")],
      tutorial=[("Drop", "Tap or press Space to drop the sliding block."),
                ("Trim", "Any overhang gets sliced off, so your block gets smaller."),
                ("Perfect", "Land perfectly for a bonus. The game ends when nothing is left to drop.")],
      hud=[["BEST", "bestHeight"], ["PERFECT RUN", "bestPerfectStreak"]],
      achievements=[
          A("tower-20", "Tower of 20", "Stack 20 blocks.", S("bestHeight", ">=", 20)),
          A("tower-50", "Tower of 50", "Stack 50 blocks.", S("bestHeight", ">=", 50)),
          A("tower-100", "Skyscraper", "Stack 100 blocks.", S("bestHeight", ">=", 100)),
          A("tower-200", "Space Elevator", "Stack 200 blocks.", S("bestHeight", ">=", 200)),
          A("perfect-5", "Perfect 5", "Land 5 perfect drops in a row.", S("bestPerfectStreak", ">=", 5)),
          A("perfect-10", "Perfect 10", "Land 10 perfect drops in a row.", S("bestPerfectStreak", ">=", 10)),
      ]),
    G("doodle-pad", "Doodle Pad", "idle", dir="draw-guess",
      blurb="Get a prompt. Draw it. Save it. No judging, just fun.",
      description="A word appears and you draw whatever it makes you think of. Pick a brush, "
                  "a color and a difficulty tier, then save your best work as a PNG.",
      color="#34d399", difficulty=1,
      controls=[(["drag"], "Draw"), (["click"], "Pick tools")],
      tutorial=[("Prompt", "A word appears. Draw whatever it makes you think of."),
                ("Tools", "Change brush size and color, or erase, with the tools."),
                ("Save", "Save your drawing as a PNG or move on to the next prompt.")],
      hud=[["DRAWINGS", "drawingsCompleted"]],
      achievements=[
          A("first", "First Drawing", "Finish a drawing.", S("drawingsCompleted", ">=", 1)),
          A("ten", "Sketchbook", "Finish 10 drawings.", S("drawingsCompleted", ">=", 10)),
          A("fifty", "Gallery", "Finish 50 drawings.", S("drawingsCompleted", ">=", 50)),
      ]),
    G("trivia", "Trivia", "idle",
      "Open Trivia DB questions across a dozen categories.",
      "Multiple-choice questions on science, history, geography, sport and more. Play a quick "
      "round, a category round, or Survival where three wrong answers end the run.",
      "#fb923c", difficulty=2,
      controls=[(["click"], "Pick an answer")],
      tutorial=[("Answer", "Pick one of the four answers."),
                ("Score", "Right answers score. In Survival, three wrong answers end the game."),
                ("Mix it up", "Choose a category or play them all.")],
      hud=[["CORRECT", "totalCorrect"], ["BEST STREAK", "bestStreak"]],
      achievements=[
          A("first", "First Correct", "Answer a question correctly.", S("totalCorrect", ">=", 1)),
          A("streak-10", "On a Roll", "Answer 10 in a row correctly.", S("bestStreak", ">=", 10)),
          A("streak-20", "Survivor", "Answer 20 in a row correctly.", S("bestStreak", ">=", 20)),
          A("hundred", "Know-It-All", "Answer 100 questions correctly.", S("totalCorrect", ">=", 100)),
      ]),
    G("whack-a-mole", "Whack-a-Mole", "strategy",
      "Hit the moles, miss the bombs. Gold ones are worth +5.",
      "Moles pop out of nine holes. Whack them fast, go for the golden ones, and never touch a "
      "bomb. Classic, Kids and Hardcore modes.",
      "#a3e635", difficulty=1,
      controls=[(["click"], "Whack"), (["1-9"], "Whack by hole")],
      tutorial=[("Whack", "Moles pop up from the holes. Click them fast to score."),
                ("Gold and bombs", "Golden moles are +5. Bombs cost points, so don't click them."),
                ("Hardcore", "In Hardcore mode every missed mole costs a life.")],
      hud=[["BEST", "bestClassicScore"], ["WHACKED", "totalMolesWhacked"]],
      achievements=[
          A("fifty", "50 Moles", "Whack 50 moles in total.", S("totalMolesWhacked", ">=", 50)),
          A("two-hundred", "200 Moles", "Whack 200 moles in total.", S("totalMolesWhacked", ">=", 200)),
          A("classic-40", "Hammer Time", "Score 40 in Classic.", S("bestClassicScore", ">=", 40)),
          A("hardcore-50", "Hardcore", "Score 50 in Hardcore.", S("bestHardcoreScore", ">=", 50)),
      ]),
    G("memory-sequence", "Memory Sequence", "strategy", dir="color-echo",
      blurb="Watch the sequence of colored tones. Repeat it perfectly.",
      description="Four colored pads light up in a sequence, each with its own tone. Repeat it "
                  "back, and the sequence grows by one every round. Try Speed and Reverse modes.",
      color="#22d3ee", difficulty=2,
      controls=[(["click"], "Press a pad")],
      tutorial=[("Watch", "Watch the pads light up in order. Each one has its own tone."),
                ("Repeat", "Click the pads in exactly the same order."),
                ("Grow", "Each round adds one more. One wrong press ends the game.")],
      hud=[["BEST", "bestSequenceClassic"]],
      achievements=[
          A("round-5", "Round 5", "Reach round 5 in Classic.", S("bestSequenceClassic", ">=", 5)),
          A("round-10", "Round 10", "Reach round 10 in Classic.", S("bestSequenceClassic", ">=", 10)),
          A("round-20", "Round 20", "Reach round 20 in Classic.", S("bestSequenceClassic", ">=", 20)),
          A("speed", "Beat Speed", "Reach round 10 in Speed mode.", S("bestSequenceSpeed", ">=", 10)),
          A("reverse", "Beat Reverse", "Reach round 10 in Reverse mode.", S("bestSequenceReverse", ">=", 10)),
      ]),
    G("typing-race", "Typing Race", "strategy",
      "Type the falling words before they hit the bottom.",
      "Words fall from the top of the screen. Type each one before it lands. Endless mode "
      "tests your nerve and Timed mode measures your words per minute.",
      "#0ea5e9", difficulty=2,
      controls=[(["type"], "Type words"), (["backspace"], "Fix typos")],
      tutorial=[("Type", "Type the words falling from the top."),
                ("Submit", "A word clears as soon as it's fully typed."),
                ("Lives", "Three missed words and it's game over.")],
      hud=[["BEST WPM", "bestWPM"], ["BEST SCORE", "bestScore"]],
      achievements=[
          A("hundred", "100 Words", "Type 100 words in total.", S("totalWordsTyped", ">=", 100)),
          A("thousand", "1,000 Words", "Type 1,000 words in total.", S("totalWordsTyped", ">=", 1000)),
          A("wpm-40", "40 WPM", "Reach 40 words per minute.", S("bestWPM", ">=", 40)),
          A("wpm-60", "60 WPM", "Reach 60 words per minute.", S("bestWPM", ">=", 60)),
          A("wpm-90", "90 WPM", "Reach 90 words per minute.", S("bestWPM", ">=", 90)),
      ]),
    G("gem-swap", "Gem Swap", "strategy",
      "Swap adjacent gems. Match 3+ to clear. Chain reactions multiply.",
      "Swap neighboring gems to line up three or more of a kind. Cleared gems fall and "
      "cascade into chains. Every gem has its own shape as well as color.",
      "#ec4899", difficulty=1,
      controls=[(["click"], "Select and swap"), (["drag"], "Drag to swap")],
      tutorial=[("Swap", "Click a gem, then an adjacent gem to swap them. Or drag."),
                ("Match", "Three or more in a row or column clear."),
                ("Chain", "Falling gems can start chain reactions for bigger scores.")],
      hud=[["BEST", "highScore"]],
      achievements=[
          A("score-1k", "Sparkler", "Score 1,000 points.", S("highScore", ">=", 1000)),
          A("score-5k", "Gem Hoarder", "Score 5,000 points.", S("highScore", ">=", 5000)),
          A("matches-500", "Jeweler", "Make 500 matches in total.", S("totalMatchesEver", ">=", 500)),
      ]),
    G("bubble-shooter", "Bubble Shooter", "strategy",
      "Aim, fire, connect. Pop 3+ bubbles of the same color.",
      "Aim your launcher and fire bubbles into the cluster above. Connect three or more of a "
      "color to pop them, and anything left hanging drops for bonus points.",
      "#8b5cf6", difficulty=1,
      controls=[(["move"], "Aim"), (["click"], "Shoot")],
      tutorial=[("Aim", "Move the mouse to aim and click to shoot."),
                ("Pop", "Connect 3 or more of the same color to pop them."),
                ("Drop", "Bubbles cut off from the top fall too. Don't let the pile reach you.")],
      hud=[["BEST", "bestEndlessScore"], ["POPPED", "totalBubblesPopped"]],
      achievements=[
          A("hundred", "Pop Star", "Pop 100 bubbles.", S("totalBubblesPopped", ">=", 100)),
          A("thousand", "Bubble Wrap", "Pop 1,000 bubbles.", S("totalBubblesPopped", ">=", 1000)),
          A("score-2k", "High Pressure", "Score 2,000 in one game.", S("bestEndlessScore", ">=", 2000)),
      ]),
    G("tower-defense", "Tower Defense", "strategy",
      "Place towers along the path. Survive the waves.",
      "Enemies march along the road. Spend gold on towers, upgrade them, and survive every "
      "wave on Easy, Medium or Hard.",
      "#dc2626", wins=True, difficulty=3,
      controls=[(["click"], "Place and upgrade towers")],
      tutorial=[("Build", "Click an empty spot to place a tower. Each type behaves differently."),
                ("Earn", "Towers shoot enemies in range. Kills earn gold."),
                ("Upgrade", "Spend gold between waves on more towers or upgrades."),
                ("Hold", "Don't let your health hit zero. Survive every wave to win.")],
      hud=[["KILLS", "totalEnemiesKilled"], ["MAPS", "mapsBeaten.length"]],
      achievements=[
          A("kills-100", "Defender", "Defeat 100 enemies.", S("totalEnemiesKilled", ">=", 100)),
          A("kills-1000", "Fortress", "Defeat 1,000 enemies.", S("totalEnemiesKilled", ">=", 1000)),
          A("map", "Map Beaten", "Survive a whole campaign.", S("mapsBeaten.length", ">=", 1)),
      ]),
    G("reaction-duel", "Reaction Duel", "versus",
      "Two players, one trigger. Hit your key first when the screen turns green.",
      "Two players share the keyboard and wait for the signal. Whoever reacts first wins the "
      "round. Jump early and you lose it.",
      "#ef4444", difficulty=1, players="2",
      controls=[(["A"], "Player 1"), (["L"], "Player 2")],
      tutorial=[("Wait", "Both players wait for the screen to turn green."),
                ("React", "Hit your key the moment it changes. Fastest wins."),
                ("Careful", "Press too early and you lose the round.")],
      hud=[["BEST ms", "bestRT"], ["MATCHES", "matchesPlayed"]],
      achievements=[
          A("ten", "Rivals", "Play 10 matches.", S("matchesPlayed", ">=", 10)),
          A("fast", "Quick Draw", "React in 250 ms or less.", S("bestRT", "<=", 250)),
          A("faster", "Lightning", "React in 200 ms or less.", S("bestRT", "<=", 200)),
      ]),
    G("rock-paper-scissors", "Rock Paper Scissors", "versus",
      "Pick simultaneously. Reveal at the same time. Best of 5.",
      "Both players lock in a hidden choice, then reveal together. Rock beats scissors, "
      "scissors beat paper, paper beats rock. First to win the best of five.",
      "#10b981", difficulty=1, players="2",
      controls=[(["click"], "Choose")],
      tutorial=[("Choose", "Each player secretly picks rock, paper or scissors."),
                ("Reveal", "Both choices reveal at once. Best of five wins.")],
      hud=[["MATCHES", "matchesPlayed"]],
      achievements=[
          A("ten", "Best of Friends", "Play 10 matches.", S("matchesPlayed", ">=", 10)),
      ]),
    G("pong", "Pong", "versus",
      "Two paddles, one ball. First to 5.",
      "Two players, two paddles and one ball that speeds up with every hit. Angle your "
      "returns with the edge of the paddle. First to five points wins.",
      "#06b6d4", difficulty=1, players="2", landscape=True,
      controls=[(["ws"], "Left paddle"), (["updown"], "Right paddle")],
      tutorial=[("Move", "Left player uses W/S, right player uses the up/down arrows."),
                ("Return", "Bounce the ball back. Hit it with the paddle's edge for sharp angles."),
                ("Win", "First to 5 points wins.")],
      hud=[["MATCHES", "matches"]],
      achievements=[
          A("ten", "Rally", "Play 10 matches.", S("matches", ">=", 10)),
      ]),
    G("connect-four", "Connect Four", "versus",
      "Drop discs into a 7x6 grid. Four in a row wins.",
      "Take turns dropping discs into the columns. Line up four of your color in any "
      "direction before your opponent does.",
      "#1d4ed8", wins=True, difficulty=1, players="2",
      controls=[(["click"], "Drop a disc")],
      tutorial=[("Drop", "Click a column to drop your disc. It falls to the lowest free spot."),
                ("Win", "First to four in a row (any direction) wins.")],
      hud=[["P1 WINS", "p1Wins"], ["P2 WINS", "p2Wins"]],
      achievements=[
          A("ten", "Ten Games", "Finish 10 games.", SUM(["p1Wins", "p2Wins", "draws"], ">=", 10)),
      ]),
    G("sumo-smash", "Sumo Smash", "versus",
      "Ram each other off a circular platform. Last one in wins.",
      "Two wrestlers, one ring. Build momentum and shove your opponent over the edge before "
      "they do the same to you.",
      "#9333ea", wins=True, difficulty=1, players="2",
      controls=[(["wasd"], "Player 1"), (["arrows"], "Player 2")],
      tutorial=[("Move", "Player 1 uses WASD, player 2 uses the arrow keys."),
                ("Shove", "Ram into your opponent to push them toward the edge."),
                ("Win", "Push them out of the ring to win.")],
      hud=[["MATCHES", "matches"]],
      achievements=[A("ten", "Yokozuna", "Play 10 matches.", S("matches", ">=", 10))]),
    G("tank-battle", "Tank Battle", "versus",
      "Drive, dodge walls, and shoot. First to 5 kills wins.",
      "Two tanks in a walled arena. Bounce shots off cover, keep moving, and score five "
      "hits first.",
      "#16a34a", wins=True, difficulty=2, players="2", landscape=True,
      controls=[(["wasd", "Q"], "Player 1 move / fire"), (["arrows", "/"], "Player 2 move / fire")],
      tutorial=[("Drive", "Player 1: WASD to drive, Q to fire. Player 2: arrows to drive, / to fire."),
                ("Win", "First tank to 5 hits wins.")],
      hud=[["MATCHES", "matches"]],
      achievements=[A("ten", "Veteran", "Play 10 matches.", S("matches", ">=", 10))]),
    G("checkers", "Checkers", "versus",
      "Standard American checkers. Captures are mandatory.",
      "Classic pass-and-play checkers on an 8x8 board. Jump to capture, captures are "
      "mandatory, and reaching the far side crowns a king.",
      "#7c2d12", wins=True, difficulty=2, players="2",
      controls=[(["click"], "Select and move")],
      tutorial=[("Move", "Click your piece, then a highlighted square."),
                ("Capture", "Jumps are mandatory. Reach the far row to crown a king."),
                ("Win", "Capture or block every enemy piece to win.")],
      hud=[["P1 WINS", "p1Wins"], ["P2 WINS", "p2Wins"]],
      achievements=[A("ten", "Club Player", "Finish 10 games.", SUM(["p1Wins", "p2Wins", "draws"], ">=", 10))]),
    G("sea-battle", "Sea Battle", "versus", dir="battleship",
      blurb="Place 5 ships, then trade shots. Pass-and-play.",
      description="Hide your fleet on a 10x10 grid, then take turns calling shots at your "
                  "opponent's waters. Sink all five ships to win.",
      color="#0f766e", wins=True, difficulty=1, players="2",
      controls=[(["click"], "Place / fire"), (["R", "rclick"], "Rotate ship")],
      tutorial=[("Deploy", "Each player places 5 ships. Press R or right-click to rotate."),
                ("Fire", "Take turns clicking the enemy grid to fire."),
                ("Win", "Sink every enemy ship to win.")],
      hud=[["MATCHES", "matches"]],
      achievements=[A("ten", "Admiral", "Play 10 matches.", S("matches", ">=", 10))]),
    G("stack-attack", "Stack Attack", "arcade", dir="tetris",
      blurb="Rotate falling pieces. Complete rows to clear them.",
      description="Seven shapes fall from the top. Rotate and slide them into place to complete "
                  "full rows, which clear. The pace picks up as you go.",
      color="#06b6d4", difficulty=2,
      controls=[(["leftright"], "Move"), (["key-up"], "Rotate"), (["key-down"], "Soft drop"), (["space"], "Hard drop")],
      tutorial=[("Move", "Left/right move, up rotates, Space drops the piece instantly."),
                ("Clear", "Fill a complete row to clear it."),
                ("Combo", "Clear several rows at once for a bigger bonus."),
                ("Lose", "Game over if the stack reaches the top.")],
      hud=[["BEST", "best"]],
      achievements=[
          A("score-1k", "First Lines", "Score 1,000 points.", S("best", ">=", 1000)),
          A("score-5k", "Stacker", "Score 5,000 points.", S("best", ">=", 5000)),
          A("score-20k", "Block Master", "Score 20,000 points.", S("best", ">=", 20000)),
      ]),
    G("maze-muncher", "Maze Muncher", "arcade", dir="pacman",
      blurb="Clear the maze of dots. Four ghosts hunt you down.",
      description="Munch all 240 dots while four ghosts hunt you, each in its own way: one "
                  "chases, one cuts you off, one flanks and one keeps its distance. Power "
                  "pellets turn them blue so you can eat them. 256 levels, and your game saves "
                  "between levels.",
      color="#facc15", difficulty=3,
      controls=[(["arrows", "wasd"], "Move (press early to turn at the next corner)"),
                (["drag"], "Swipe on touch")],
      tutorial=[("Move", "Arrow keys or WASD move you through the maze. Press a direction early "
                         "and you'll turn at the next corner."),
                ("Eat", "Eat every small dot to clear the level."),
                ("Ghosts", "The 4 ghosts chase you. Touching one costs a life."),
                ("Power up", "Eat a big flashing pellet in a corner to turn the ghosts blue, "
                             "then eat them for big points."),
                ("Fruit", "Grab the fruit when it appears under the ghost house for extra "
                          "score.")],
      hud=[["BEST", "best"], ["LEVEL", "maxLevel"]],
      achievements=[
          A("first-dot", "First Dot", "Eat your first dot.", S("dots", ">=", 1)),
          A("pellet-head", "Pellet Head", "Eat a power pellet.", S("pellets", ">=", 1)),
          A("ghostbuster", "Ghostbuster", "Eat all 4 ghosts on one power pellet.", CUSTOM()),
          A("fruit-hunter", "Fruit Hunter", "Eat 10 pieces of fruit.", S("fruits", ">=", 10)),
          A("level-5", "Level 5", "Reach level 5.", S("maxLevel", ">=", 5)),
          A("level-10", "Level 10", "Reach level 10.", S("maxLevel", ">=", 10)),
          A("level-50", "Level 50", "Reach level 50.", S("maxLevel", ">=", 50)),
          A("10k", "10K Club", "Score 10,000 points in one game.", S("best", ">=", 10000)),
          A("extra-life", "Extra Life", "Earn the bonus life at 10,000 points.", CUSTOM()),
          A("perfect", "Perfect Level", "Clear a level without losing a life.", CUSTOM()),
          A("marathon", "Marathon Muncher", "Eat 10,000 dots in total.", S("dots", ">=", 10000)),
      ]),
    G("asteroids", "Asteroids", "arcade",
      "Pilot the ship, blast rocks. Wraps around the edges.",
      "Drift through space blasting rocks. Big rocks split into smaller, faster ones. Fly off "
      "any edge and you reappear on the other side.",
      "#e5e7eb", difficulty=2, landscape=True,
      controls=[(["ad"], "Rotate"), (["W"], "Thrust"), (["space"], "Fire")],
      tutorial=[("Fly", "A/D rotate the ship and W thrusts. You keep drifting, it's space."),
                ("Shoot", "Space fires. Big rocks split into smaller ones."),
                ("Wrap", "Fly off one edge to appear on the other. A rock hit costs a life.")],
      hud=[["BEST", "best"]],
      achievements=[
          A("score-1k", "Rock Breaker", "Score 1,000 points.", S("best", ">=", 1000)),
          A("score-5k", "Belt Clearer", "Score 5,000 points.", S("best", ">=", 5000)),
          A("score-20k", "Ace Pilot", "Score 20,000 points.", S("best", ">=", 20000)),
      ]),
    G("space-shooter", "Space Shooter", "arcade", dir="space-invaders",
      blurb="Shoot the descending aliens before they reach the bottom.",
      description="Rows of aliens march back and forth, creeping lower each pass. Slide your "
                  "cannon along the ground and clear every wave before they land.",
      color="#22c55e", difficulty=1,
      controls=[(["leftright"], "Move"), (["space"], "Shoot")],
      tutorial=[("Move", "Left/right to move, Space to shoot."),
                ("Clear", "Destroy every alien before they reach the bottom."),
                ("Dodge", "Their shots cost you a life.")],
      hud=[["BEST", "best"]],
      achievements=[
          A("score-500", "First Contact", "Score 500 points.", S("best", ">=", 500)),
          A("score-2k", "Defender", "Score 2,000 points.", S("best", ">=", 2000)),
          A("score-5k", "Earth's Hero", "Score 5,000 points.", S("best", ">=", 5000)),
      ]),
    G("block-breaker", "Block Breaker", "arcade", dir="breakout",
      blurb="Bounce the ball with your paddle. Clear every brick.",
      description="Keep the ball in play with your paddle and smash through every row of "
                  "bricks. Where the ball hits the paddle decides its angle.",
      color="#f59e0b", wins=True, difficulty=1,
      controls=[(["move", "leftright"], "Move paddle"), (["click"], "Launch")],
      tutorial=[("Paddle", "Move the paddle with the mouse or arrow keys. Click to launch."),
                ("Break", "Hit every brick to clear the level."),
                ("Lives", "Let the ball past you and you lose a life.")],
      hud=[["BEST", "best"]],
      achievements=[
          A("score-500", "Breaker", "Score 500 points.", S("best", ">=", 500)),
          A("score-2k", "Wrecking Ball", "Score 2,000 points.", S("best", ">=", 2000)),
      ]),
    G("road-crosser", "Road Crosser", "arcade", dir="frogger",
      blurb="Cross the road and the river. Don't get hit, don't drown.",
      description="Hop across lanes of traffic, then ride logs over the river to reach home. "
                  "Each level gets busier and faster.",
      color="#84cc16", difficulty=2,
      controls=[(["arrows"], "Hop")],
      tutorial=[("Hop", "Arrow keys hop one tile at a time."),
                ("Road", "Dodge the cars."),
                ("River", "Ride the logs across the water. Falling in costs a life.")],
      hud=[["BEST", "best"]],
      achievements=[
          A("score-500", "Safe Crossing", "Score 500 points.", S("best", ">=", 500)),
          A("score-2k", "Road Warrior", "Score 2,000 points.", S("best", ">=", 2000)),
      ]),
    G("blackjack", "Blackjack", "casino",
      "Beat the dealer to 21. Bet your chips, double down, or split.",
      "Play chips against the dealer. Get closer to 21 without going over. Double down on "
      "strong hands and split pairs. Chips are pretend, always.",
      "#16a34a", difficulty=2,
      controls=[(["click"], "Bet and play"), (["H"], "Hit"), (["S"], "Stand"), (["D"], "Double")],
      tutorial=[("Bet", "Place a bet, then click Deal."),
                ("Play", "Hit for another card or Stand. Go over 21 and you bust."),
                ("Win", "Beat the dealer's total without busting.")],
      hud=[["CHIPS", "chips"], ["BEST", "bestChips"]],
      achievements=[
          A("hands-50", "Regular at the Table", "Play 50 hands.", S("hands", ">=", 50)),
          A("chips-2k", "Up on the House", "Reach 2,000 chips.", S("bestChips", ">=", 2000)),
          A("chips-5k", "High Roller", "Reach 5,000 chips.", S("bestChips", ">=", 5000)),
      ]),
    G("roulette", "Roulette", "casino",
      "European wheel. Bet on numbers, colors, dozens. Spin and pray.",
      "Place chips on numbers, colors, rows or dozens, then spin the single-zero wheel. "
      "Chips are pretend, always.",
      "#dc2626", difficulty=1,
      controls=[(["click"], "Place bets and spin")],
      tutorial=[("Bet", "Click a number, color or row to place a bet."),
                ("Spin", "Spin the wheel and see where the ball lands.")],
      hud=[["CHIPS", "chips"], ["BEST", "best"]],
      achievements=[
          A("spins-50", "Spinner", "Spin 50 times.", S("spins", ">=", 50)),
          A("chips-2k", "Lucky Night", "Reach 2,000 chips.", S("best", ">=", 2000)),
      ]),
    G("slot-machine", "Slot Machine", "casino",
      "Pull the lever. Match three for the jackpot.",
      "Three reels, one lever. Line up matching symbols across the payline for a payout. "
      "Chips are pretend, always.",
      "#fbbf24", difficulty=1,
      controls=[(["click"], "Spin")],
      tutorial=[("Spin", "Set your bet and pull the lever."),
                ("Match", "Matching symbols on the line pay out. Three of a kind is the jackpot.")],
      hud=[["CHIPS", "chips"], ["BEST", "best"]],
      achievements=[
          A("spins-50", "Lever Puller", "Spin 50 times.", S("spins", ">=", 50)),
          A("chips-2k", "Jackpot", "Reach 2,000 chips.", S("best", ">=", 2000)),
      ]),
    G("stick-bridge", "Stick Bridge", "skill", dir="stick-hero",
      blurb="Grow a stick to bridge to the next platform. Don't miss.",
      description="Hold to grow a stick, release to drop it across the gap. Too short or too "
                  "long and your hero takes a fall.",
      color="#ea580c", difficulty=2,
      controls=[(["space", "click"], "Hold to grow, release to drop")],
      tutorial=[("Grow", "Hold the mouse or Space to grow the stick."),
                ("Drop", "Release to drop it across the gap."),
                ("Fall", "Too short or too long and you fall.")],
      hud=[["BEST", "best"]],
      achievements=[
          A("ten", "Bridge Builder", "Cross 10 gaps.", S("best", ">=", 10)),
          A("twenty-five", "Engineer", "Cross 25 gaps.", S("best", ">=", 25)),
          A("fifty", "Architect", "Cross 50 gaps.", S("best", ">=", 50)),
      ]),
    G("hangman", "Hangman", "word",
      "Guess the word letter by letter before the figure is drawn.",
      "Guess the hidden word one letter at a time. Every wrong letter adds to the drawing, and "
      "six misses ends the round. Easy, medium and hard word lists.",
      "#7c3aed", wins=True, difficulty=1,
      controls=[(["type", "click"], "Guess a letter")],
      tutorial=[("Guess", "Click a letter or type it."),
                ("Reveal", "Right letters fill in. Wrong letters add to the drawing."),
                ("Win", "Solve the word before six wrong guesses.")],
      hud=[["WINS", "wins"]],
      achievements=[
          A("ten", "Word Hunter", "Win 10 rounds.", S("wins", ">=", 10)),
          A("fifty", "Dictionary Nerd", "Win 50 rounds.", S("wins", ">=", 50)),
      ]),
    G("word-search", "Word Search", "word",
      "Find every hidden word in the grid.",
      "Words hide across, down and diagonally in a grid of letters. Drag across each one to "
      "circle it, and find them all as fast as you can.",
      "#0284c7", wins=True, difficulty=1,
      controls=[(["drag"], "Circle a word")],
      tutorial=[("Find", "Words hide in every direction in the grid."),
                ("Drag", "Drag from a word's first letter to its last."),
                ("Win", "Find every word on the list to win.")],
      hud=[["SOLVED", "puzzles"], ["BEST", "bestTime"]],
      achievements=[
          A("ten", "Seeker", "Solve 10 puzzles.", S("puzzles", ">=", 10)),
          A("fast", "Eagle Eye", "Solve a puzzle in 90 seconds or less.", S("bestTime", "<=", 90)),
      ]),
    G("plinko", "Plinko", "casino",
      "Drop a chip through the pegs and watch where it lands.",
      "Drop a chip from anywhere along the top and watch it bounce down through the pegs into "
      "a payout bucket. Chips are pretend, always.",
      "#f43f5e", difficulty=1,
      controls=[(["click"], "Drop a chip")],
      tutorial=[("Drop", "Click anywhere along the top to drop a chip."),
                ("Land", "Where it lands decides the payout.")],
      hud=[["CHIPS", "chips"], ["DROPS", "totalDrops"]],
      achievements=[
          A("drops-100", "Peg Board", "Drop 100 chips.", S("totalDrops", ">=", 100)),
      ]),
    G("asteroid-runner", "Asteroid Runner", "skill",
      "Pilot through an endless asteroid belt. Distance is the score.",
      "Weave your ship through a never-ending asteroid belt. Shoot what you can't dodge, and "
      "see how far you get.",
      "#a855f7", difficulty=2, landscape=True,
      controls=[(["ws", "updown"], "Dodge"), (["space"], "Shoot")],
      tutorial=[("Dodge", "W/S or up/down move your ship."),
                ("Shoot", "Space fires at rocks in your way."),
                ("Distance", "One hit ends the run. Distance is your score.")],
      hud=[["BEST", "best"]],
      achievements=[
          A("score-100", "Into the Belt", "Score 100.", S("best", ">=", 100)),
          A("score-500", "Deep Space", "Score 500.", S("best", ">=", 500)),
      ]),
    G("higher-lower", "Higher or Lower", "casino",
      "Will the next card be higher or lower? Streak to multiply.",
      "Bet on whether the next card beats this one. Every correct call grows your streak and "
      "your multiplier. Chips are pretend, always.",
      "#10b981", difficulty=1,
      controls=[(["click"], "Higher / Lower / Cash out")],
      tutorial=[("Call", "Guess whether the next card is higher or lower."),
                ("Streak", "Right calls build a multiplier. Cash out before you miss!")],
      hud=[["CHIPS", "chips"], ["BEST STREAK", "bestStreak"]],
      achievements=[
          A("streak-5", "Card Counter", "Call 5 in a row.", S("bestStreak", ">=", 5)),
          A("streak-10", "Psychic", "Call 10 in a row.", S("bestStreak", ">=", 10)),
      ]),
    G("code-breaker", "Code Breaker", "puzzle", dir="mastermind",
      blurb="Crack the 4-color code in 10 guesses. Pegs hint how close you are.",
      description="A secret code of four colors is hidden. Each guess earns pegs that tell you "
                  "how many colors are right and how many are in the right place.",
      color="#ec4899", wins=True, difficulty=2,
      controls=[(["click"], "Pick colors, submit")],
      tutorial=[("Guess", "Click a color, then a slot. Fill all four and press Submit."),
                ("Pegs", "Solid peg: right color, right place. Hollow peg: right color, wrong place."),
                ("Win", "Crack the code within 10 guesses.")],
      hud=[["WINS", "wins"]],
      achievements=[
          A("ten", "Codebreaker", "Crack 10 codes.", S("wins", ">=", 10)),
      ]),
    G("repair-shop", "The Repair Shop", "cozy",
      "Fix broken radios, bikes and clocks in your pixel workshop. Autosaves everything, always.",
      "Run a cozy pixel workshop. Take in broken radios, bikes and clocks, fix them across 30 "
      "items and five tool tiers, and grow your little business at your own pace.",
      "#e8863c", difficulty=1, own_tutorial=True,
      controls=[(["arrows", "wasd"], "Move"), (["click"], "Interact"), (["H"], "Guide")],
      tutorial=COZY_TUT),
    G("greenhaven", "Greenhaven", "cozy",
      "Rebuild a settlement and scavenge past the infected. Walks and autosaves.",
      "Walk your survivor around a ruined town, scavenge supplies and rebuild Greenhaven. Days "
      "are calm, nights bring raids, and nothing is ever permanently lost.",
      "#6fae4a", difficulty=2, own_tutorial=True,
      controls=[(["arrows", "wasd"], "Walk"), (["click"], "Interact"), (["H"], "Guide")],
      tutorial=COZY_TUT),
    G("deep-harbor", "Deep Harbor", "cozy",
      "Fish the docks and rebuild the town. 60 species, no timers, no fail.",
      "Cast off the docks of a sleepy harbor town, fill a 60-species collection log and spend "
      "your catch rebuilding the town. There are no timers of any kind.",
      "#3d7fb0", wins=True, difficulty=1, own_tutorial=True,
      controls=[(["arrows"], "Move"), (["enter", "click"], "Cast / interact"), (["H"], "Guide")],
      tutorial=COZY_TUT),
    G("dig-site", "The Dig Site", "cozy",
      "Dig up fossils tile by tile, rebuild the skeletons, and fill your museum.",
      "Excavate a quarry tile by tile, carefully brush out fossils, reassemble 25 skeletons "
      "and fill your own museum.",
      "#d9a441", difficulty=1, own_tutorial=True,
      controls=[(["click"], "Dig and brush"), (["H"], "Guide")],
      tutorial=COZY_TUT),
    G("conveyor", "Conveyor", "cozy",
      "Drills, belts, furnaces, assemblers. A calm factory puzzle.",
      "Lay down drills, belts, furnaces and assemblers to automate a little factory that makes "
      "40 different items. There's no pressure and no failure.",
      "#e2703a", difficulty=2, own_tutorial=True,
      controls=[(["click"], "Build"), (["rclick"], "Remove"), (["arrows"], "Pan"), (["H"], "Guide")],
      tutorial=COZY_TUT),
    G("bramble-co", "Bramble & Co.", "cozy",
      "Gather, craft and sell gear to adventurers. Nobody ever leaves angry.",
      "Gather materials, craft gear and run the adventurers' general store. Set your own "
      "prices and decorate the shop. Every customer leaves happy.",
      "#a06cd5", difficulty=1, own_tutorial=True,
      controls=[(["arrows"], "Move"), (["click"], "Interact"), (["H"], "Guide")],
      tutorial=COZY_TUT),
    G("terrarium", "Terrarium", "cozy",
      "Creep up on 45 creatures and build them habitats.",
      "Creep up on 45 creatures across meadows, ponds and caves, then build them habitats. "
      "Free-form, unscored, and nothing is missable.",
      "#5fb98a", difficulty=1, own_tutorial=True,
      controls=[(["click"], "Catch and build"), (["rclick"], "Erase"), (["H"], "Guide")],
      tutorial=COZY_TUT),
    G("signal-station", "Signal Station", "cozy",
      "Keep an arctic station running, decode signals, and drive snowcat expeditions.",
      "Keep a remote arctic research station humming, decode mysterious signals and drive the "
      "snowcat out on expeditions. You can never get lost for good.",
      "#4aa3c7", difficulty=2, own_tutorial=True,
      controls=[(["arrows"], "Drive"), (["click"], "Operate"), (["H"], "Guide")],
      tutorial=COZY_TUT),
    G("word-wheel", "Word Wheel", "word",
      "Seven letters, one in the middle. Make every word you can.",
      "A new wheel of seven letters every day. Make words of four or more letters that always "
      "use the center letter. Find the word that uses all seven for a big bonus.",
      "#f59e0b", difficulty=2, daily=True,
      controls=[(["type", "click"], "Spell a word"), (["enter"], "Submit"), (["space"], "Shuffle")],
      tutorial=[("Spell", "Make words from the 7 letters. Every word must use the center letter."),
                ("Rules", "Words need at least 4 letters. Letters can repeat."),
                ("Bonus", "A word that uses all 7 letters earns a big bonus. Reach Galactic rank!")],
      hud=[["STREAK", "streak"], ["WORDS", "totalWords"]],
      achievements=[
          A("first-word", "First Word", "Find your first word.", S("totalWords", ">=", 1)),
          A("first-pangram", "Full Wheel", "Find a word that uses all seven letters.", S("totalPangrams", ">=", 1)),
          A("genius", "Genius", "Reach Genius rank on a daily wheel.", CUSTOM()),
          A("galactic", "Galactic", "Find every word on a daily wheel.", CUSTOM()),
          A("streak-7", "7-Day Streak", "Play the daily wheel 7 days in a row.", S("bestStreak", ">=", 7)),
          A("words-1000", "Polyglot", "Find 1,000 words in total.", S("totalWords", ">=", 1000)),
      ]),
    G("daily-chain", "Daily Chain", "word",
      "Sixteen words, four hidden groups. Find the links.",
      "Sort sixteen words into four groups of four that share a hidden link. Four mistakes "
      "and it's over. A new chain every day.",
      "#22d3ee", wins=True, difficulty=3, daily=True,
      controls=[(["click"], "Select words"), (["enter"], "Submit")],
      tutorial=[("Group", "Sort the 16 words into 4 groups of 4. Each group shares a hidden link."),
                ("Submit", "Pick 4 words and press Submit. Right groups lock in."),
                ("Careful", "Four wrong guesses and the chain breaks. The pink group is the trickiest.")],
      hud=[["STREAK", "streak"], ["SOLVED", "solved"]],
      achievements=[
          A("first", "First Solve", "Solve a daily chain.", S("solved", ">=", 1)),
          A("perfect", "Flawless Chain", "Solve a chain without a mistake.", S("perfect", ">=", 1)),
          A("hard-first", "Pink First", "Find the trickiest (pink) group first.", S("hardFirst", ">=", 1)),
          A("streak-7", "7-Day Streak", "Solve 7 daily chains in a row.", S("bestStreak", ">=", 7)),
          A("streak-30", "30-Day Streak", "Solve 30 daily chains in a row.", S("bestStreak", ">=", 30)),
      ]),
    G("brawlogy", "Brawlogy", "word",
      "Every answer is a spell. Rare answers hit harder. Brawl your friends.",
      "Rarity-scored trivia with a spellcasting twist. Name as many answers as you can before "
      "time runs out: the fewer players who think of an answer, the more powerful the spell. "
      "Play seven solo rounds, each filling 3 grimoire pages with your rarest spells, or start a room for up to 20 mages, where "
      "casting the same spell as someone else drags you both into a 15-second duel.",
      "#b23cff", difficulty=2, players="1-20", online=True, room_links=True,
      src="/brawlogy/play",
      controls=[(["type"], "Cast a spell (type an answer)"), (["enter"], "Cast"), (["R"], "Recast (solo)")],
      tutorial=[("Cast spells", "Every answer you type is a spell you cast. Cast as many as you can before time runs out."),
                ("Rare is powerful", "Cantrip, Minor Hex, Enchantment, Ritual, Archmagic, One in a Brawlogy. "
                                     "The fewer players who think of an answer, the more it's worth. Aim for the weird, specific ones!"),
                ("Solo: Cast or Recast", "Your grimoire has 3 pages a round, and only spells cast onto them score. "
                                         "After each spell, CAST it onto a page or RECAST to keep the page open for "
                                         "something rarer. Recasting costs mana, and you get 3 per round."),
                ("Multiplayer: the Brawl", "If you and another mage cast the SAME spell, you're pulled into a BRAWL: "
                                           "a 15-second spell duel. The winner steals all the points."),
                ("Go!", "Pick a theme pack, pick a mode, and cast smart.")],
      hud=[["BEST", "solo.best"], ["SPELLS", "spells"]],
      achievements=[
          A("apprentice", "Apprentice", "Complete your first solo round.", S("solo.rounds", ">=", 1)),
          A("mana-master", "Mana Master", "Recast 3 times in one round and trade up every time.", CUSTOM()),
          A("pure-cast", "Pure Cast", "Finish a solo game without spending any mana.", S("solo.pure", ">=", 1)),
          A("enchanter", "Enchanter", "Cast an Enchantment-tier spell.", S("topTier", ">=", 2)),
          A("archmage", "Archmage", "Cast an Archmagic-tier spell.", S("topTier", ">=", 4)),
          A("one", "One in a Brawlogy", "Cast a top-tier spell.", S("topTier", ">=", 5)),
          A("duelist", "Duelist", "Win your first Brawl.", S("mp.brawlsWon", ">=", 1)),
          A("undefeated", "Undefeated", "Win 5 Brawls in a row.", S("mp.bestStreak", ">=", 5)),
          A("jinxed", "Jinxed", "Lose a Brawl. It happens to the best of us.", S("mp.brawlsLost", ">=", 1)),
          A("host", "Host with the Most", "Host 10 games.", S("mp.hosted", ">=", 10)),
          A("coven", "Coven", "Play in a room with 10 or more mages.", S("mp.maxRoom", ">=", 10)),
          A("polyglot", "Polyglot Mage", "Win a room in every theme pack.", CUSTOM()),
          A("grimoire", "Grimoire", "Cast 1,000 valid spells.", S("spells", ">=", 1000)),
          A("alexandria", "Library of Alexandria", "Cast 10,000 valid spells.", S("spells", ">=", 10000)),
          A("chain", "Chain Duelist", "Win 3 Brawls in one game.", S("mp.chain", ">=", 3)),
          A("secret", "Brews and Spells", "Cast \"jinxed\" as a spell.", CUSTOM(), secret=True),
      ]),
]


# --------------------------------------------------------------------------
# Derived data
# --------------------------------------------------------------------------
# Old slugs (live-site URLs and folder names) that now redirect.
SLUG_ALIASES = {
    "word-guess": "daily-word",
    "tetris": "stack-attack",
    "pacman": "maze-muncher",
    "space-invaders": "space-shooter",
    "breakout": "block-breaker",
    "frogger": "road-crosser",
    "mastermind": "code-breaker",
    "battleship": "sea-battle",
    "stick-hero": "stick-bridge",
    "color-echo": "memory-sequence",
    "draw-guess": "doodle-pad",
    # Removed games: send old links to the closest game we still have.
    "chrome-dino": "asteroid-runner",
}

RECOMMENDED_ORDER = [
    "repair-shop", "greenhaven", "deep-harbor", "dig-site", "conveyor", "bramble-co",
    "terrarium", "signal-station",
    "brawlogy", "daily-word", "word-wheel", "daily-chain",
    "stack-attack", "snake", "twenty-forty-eight", "flap", "coal-clicker", "lockpick",
    "memory-match", "minesweeper", "tic-tac-toe", "tower-defense",
    "asteroids", "pong", "block-breaker", "space-shooter",
    "connect-four", "checkers", "blackjack", "roulette", "slot-machine", "plinko",
    "higher-lower", "road-crosser", "bubble-shooter", "gem-swap", "stack-tower",
    "stick-bridge", "color-switch", "memory-sequence", "typing-race", "asteroid-runner",
    "code-breaker", "hangman", "word-search", "trivia", "doodle-pad", "whack-a-mole",
    "reaction-duel", "rock-paper-scissors", "sumo-smash", "tank-battle", "sea-battle",
    "maze-muncher",
]

# Weekly featured rotation (no admin panel yet: hard-coded, changes every ISO week).
FEATURED_ROTATION = [
    ("greenhaven", "Rebuild a town by day. Hold the walls by night."),
    ("coal-clicker", "Ten tiers of upgrades between you and a coal empire."),
    ("word-wheel", "Seven letters. How many words can you find?"),
    ("deep-harbor", "Sixty species are out there. No timers, ever."),
    ("lockpick", "One pin, one dial, perfect timing."),
    ("stack-attack", "The falling-block classic, ready when you are."),
    ("repair-shop", "Grab a screwdriver. Something always needs fixing."),
    ("tower-defense", "Thirty waves. Your towers. Your plan."),
    ("dig-site", "Twenty-five skeletons are waiting under the sand."),
    ("daily-chain", "Sixteen words. Four links. One shot a day."),
    ("conveyor", "Belts, drills and furnaces humming in harmony."),
    ("signal-station", "Something is broadcasting from the ice."),
]

DAILY_SLUGS = ["daily-word", "word-wheel", "daily-chain"]


def _generic_achievements(game):
    out = [
        A("first-play", "Insert Coin", f"Start your first game of {game['title']}.", PLAYS(1)),
        A("regular", "Regular", f"Play {game['title']} 10 times.", PLAYS(10)),
        A("hooked", "Hooked", f"Spend an hour playing {game['title']}.", TIME(3600)),
    ]
    if game["wins"]:
        out.append(A("winner", "Winner", f"Win a game of {game['title']}.", WINS(1)))
    if game["category"] == "cozy":
        out.append(A("homebody", "Homebody", f"Spend five hours in {game['title']}.", TIME(5 * 3600)))
    return out


def _build():
    by_slug = {}
    for i, g in enumerate(GAMES):
        g["index"] = i
        g["playable"] = not g["under_construction"]
        g["tracked"] = g["playable"] and not g["external_url"]
        achs = []
        if g["tracked"]:
            for a in _generic_achievements(g) + g["extra_achievements"]:
                achs.append(dict(a, id=f"{g['slug']}.{a['key']}", game=g["slug"]))
        g["achievements"] = achs
        g["thumb"] = f"/static/games/{g['dir']}/thumb.png"
        g["src"] = g["src_override"] or g["external_url"] or f"/static/games/{g['dir']}/index.html"
        by_slug[g["slug"]] = g
    rec = {s: i for i, s in enumerate(RECOMMENDED_ORDER)}
    for g in GAMES:
        g["rec"] = rec.get(g["slug"], 999)
    return by_slug


GAMES_BY_SLUG = _build()


def games_in(category_key):
    return sorted((g for g in GAMES if g["category"] == category_key), key=lambda g: g["rec"])


def similar_games(game, n=4):
    same = [g for g in games_in(game["category"]) if g["slug"] != game["slug"] and g["playable"]]
    if len(same) < n:
        extra = [g for g in sorted(GAMES, key=lambda g: g["rec"])
                 if g["slug"] != game["slug"] and g not in same and g["playable"]]
        same += extra[: n - len(same)]
    return same[:n]


# A launch week can take over the featured slot from the rotation.
LAUNCH_FEATURES = [
    (date(2026, 12, 3), date(2026, 12, 13), "brawlogy", "New! Every answer is a spell. Start a room and Brawl your friends."),
]


def featured_for(day=None):
    day = day or date.today()
    for start, end, slug, tagline in LAUNCH_FEATURES:
        if start <= day <= end and slug in GAMES_BY_SLUG:
            return GAMES_BY_SLUG[slug], tagline
    week = day.isocalendar()[1] + day.isocalendar()[0] * 53
    slug, tagline = FEATURED_ROTATION[week % len(FEATURED_ROTATION)]
    return GAMES_BY_SLUG[slug], tagline


def tracked_games():
    return [g for g in GAMES if g["tracked"]]


def client_catalog():
    """Compact catalog for the browser (cards, search, achievements engine)."""
    return [
        {
            "slug": g["slug"], "dir": g["dir"], "title": g["title"], "cat": g["category"],
            "blurb": g["blurb"], "color": g["color"], "thumb": g["thumb"], "i": g["index"],
            "rec": g["rec"], "diff": g["difficulty"], "playable": g["playable"],
            "tracked": g["tracked"], "daily": g["daily"], "hud": g["hud"], "online": g["online"],
        }
        for g in GAMES
    ]
