"""Release notes. Newest first. Bump SITE_VERSION for every user-visible
release; each device sees the "What's new" popup once per version."""

SITE_VERSION = "2026-12-06.b"

CHANGELOG = [
    {
        "version": SITE_VERSION,
        "date": "2026-12-06",
        "title": "Brawlogy: grimoire pages and fairer answer checks",
        "added": [
            "When a Brawlogy answer is worded a bit wrong, it now says which one you meant, like \"Not quite. Did you mean Chase the Skies?\"",
        ],
        "changed": [
            "Brawlogy solo: your grimoire has 3 pages a round, and only the spells cast onto them score. Recasting spends mana to keep a page open for something rarer, so every choice matters. The round ends when all 3 pages are filled or time runs out.",
            "Brawlogy never fizzles a right answer just because checking it is slow. It waits for the answer check however long it takes, in solo and in every room mode. If the check itself fails, the fizzle says so, and you can cast it again.",
        ],
        "removed": [],
    },
    {
        "version": "2026-12-06.a",
        "date": "2026-12-06",
        "title": "Brawlogy: Council, Combat and smarter answers",
        "added": [
            "Brawlogy Council mode for rooms of 3 or more: each mage takes a turn casting one spell, and everyone else votes \"I know it\" or \"never heard of it\". The fewer who knew it, the higher it ranks, from Cantrip all the way to One in a Brawlogy.",
            "Brawlogy Combat mode for rooms of 2 or more: everyone starts with 100 health and each round is a new wave. Every right answer charges a spell, and rarer answers unlock bigger ones, from Staff Smack and Mend up to Meteor. Tap a mage to aim. Last mage standing wins.",
            "Brawlogy now checks answers that aren't on its lists, so a correct but unexpected answer can still count.",
            "When a Brawlogy answer fizzles, you now see a short line on why, like \"So close! Check the spelling.\"",
            "After a Brawlogy brawl, everyone sees what each duelist cast and a few right answers nobody said.",
            "110 new Brawlogy questions across all ten packs, and questions no longer repeat from one game to the next.",
            "Brawlogy rooms: everyone votes on the pack, and there's a Leave button.",
        ],
        "changed": [
            "Brawlogy has a new look, with a pixel night sky and animated panels.",
            "Brawlogy grades answers more fairly, with stricter lists and many more characters and names.",
            "In Brawlogy you can keep casting while an answer is being checked. A small spinner shows which words are still pending, and answers cast before time runs out always count.",
            "Brawlogy no longer slides sideways on phones.",
        ],
        "removed": [],
    },
    {
        "version": "2026-12-05.a",
        "date": "2026-12-05",
        "title": "Brawlogy, and no more accounts",
        "added": [
            "Brawlogy: rarity-scored trivia where every answer is a spell, and the fewer people who think of it, the stronger it hits. Play seven solo rounds of Cast or Recast, or start a room for up to 20 players with a 4-letter code. Cast the same spell as someone else and you're both pulled into a 15-second spell duel. Ten theme packs and 16 achievements.",
            "A Multiplayer section on the Hub: create a room or type a code to join one.",
            "Pick a player name and avatar from your profile, settings or the Hub. It's saved in this browser.",
            "Maze Muncher is back, rebuilt from scratch: a new maze, four ghosts that each hunt differently, power pellets, fruit, 256 levels, sound and 11 achievements. Your game saves between levels.",
        ],
        "changed": [
            "The Game Galaxy logo is back in the top bar and as the browser tab icon.",
            "A cleaner top bar that no longer crowds together on smaller screens.",
        ],
        "removed": [
            "Accounts and cloud saves. Everything (name, saves, stats, achievements and settings) now lives in your browser. To move to another device, use Export and Import in Settings.",
        ],
    },
    {
        "version": "2026-12-02.a",
        "date": "2026-12-02",
        "title": "The Arcade Update",
        "added": [
            "A brand-new look: a retro-arcade cabinet style with a drifting starfield, pixel fonts, scanlines and neon glow. Light and dark themes are both available.",
            "A new Hub page with a daily puzzle row, the featured game of the week, a resume card, recently played games, category shelves and an achievement ticker.",
            "A new All Games page with category chips, search, sorting, and grid or list view.",
            "Every game page now has a top bar with mute, fullscreen, tutorial and pause buttons, a controls guide, an achievements panel and similar-game suggestions.",
            "Achievements: hundreds across every game, 12 site-wide ones, and 8 secret ones to discover.",
            "Stats and streaks: playtime, sessions, favorite game and a daily streak, all on your profile.",
            "Optional accounts with cloud saves, so your progress follows you to other devices. Email is optional and only used for password recovery.",
            "A Settings page covering theme, background tint, accent color, scanlines, motion, font size, audio and gameplay, plus exporting or importing your data.",
            "Two new daily puzzles: Word Wheel (make words from seven letters) and Daily Chain (find four hidden groups of four).",
            "8-bit sound effects for menus, achievements and wins. Each can be switched off in Settings.",
            "Keyboard shortcuts: / to search, ? for help, m to mute, f for fullscreen, and g then h, g, p or s to jump around the site.",
            "About, Privacy, Terms and Changelog pages.",
        ],
        "changed": [
            "Game pages moved from /play/... to /fun/.... Old links redirect automatically.",
            "Some games got new names: Daily Word, Stack Attack, Maze Muncher, Space Shooter, Block Breaker, Road Crosser, Code Breaker, Sea Battle, Stick Bridge, Memory Sequence, Doodle Pad and Tap-to-Fly Bird. Your saves carry over.",
            "Memory Match was rebuilt with pixel-art cards, 4x4, 6x6 and 8x8 grids, and six themes.",
            "Categories were reorganized into nine shelves.",
            "The Daily Word now resets at your local midnight.",
        ],
        "removed": [
            "The embedded dinosaur runner. It ran on another site, so it couldn't have saves or achievements. Try Asteroid Runner instead.",
        ],
    },
    {
        "version": "2026-07-22.a",
        "date": "2026-07-22",
        "title": "Cozy games",
        "added": [
            "Five more Cozy games: The Dig Site, Conveyor, Bramble & Co., Terrarium and Signal Station.",
            "The Repair Shop, Greenhaven and Deep Harbor: persistent pixel games that autosave every change.",
            "Greenhaven: a day/night cycle, night raids, barracks and soldiers.",
            "Step-by-step tutorials in every Cozy game (press H).",
            "A sort dropdown and this update popup.",
        ],
        "changed": [
            "Taller game pages so the big pixel games get more room.",
        ],
        "removed": [],
    },
    {
        "version": "2026-06",
        "date": "2026-06-01",
        "title": "The big expansion",
        "added": [
            "Casino games: Blackjack, Roulette, Slot Machine, Higher or Lower and Plinko.",
            "Arcade games: Stack Attack, Maze Muncher, Asteroids, Space Shooter, Block Breaker, Road Crosser and an embedded dinosaur runner.",
            "Eight local 2-player games: Pong, Connect Four, Checkers, Sea Battle, Tank Battle, Sumo Smash, Reaction Duel and Rock Paper Scissors.",
            "Skill games: Stick Bridge, Asteroid Runner, Tower Defense, Bubble Shooter and Gem Swap.",
            "Word and memory games: Daily Word, Hangman, Word Search, Memory Sequence, Typing Race, Code Breaker and Trivia.",
            "Real gameplay thumbnails, fullscreen buttons and one-click Play again.",
        ],
        "changed": [
            "Sign-up and login were removed, so saves live on your device only. They're back now as an option when the server has a database.",
        ],
        "removed": ["Sky Runner (replaced by the dinosaur runner)."],
    },
]
