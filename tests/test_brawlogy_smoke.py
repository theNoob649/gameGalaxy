"""Brawlogy plays inside Game Galaxy's game page."""
from brawlogy import content


def test_solo_in_game_galaxy(open_game):
    pg, f = open_game("/fun/brawlogy")
    f.click("[data-go=solo]")
    f.wait_for_selector("#s-solo-setup:not([hidden])")
    f.click(".pack[data-pack=animals]")
    f.click("#solo-start")
    f.wait_for_selector("#so-input:enabled", timeout=10000)
    text = f.text_content("#so-prompt .prompt-text").strip()
    p = next(x for x in content.PROMPTS.values() if x.text == text and not x.narrow)
    f.fill("#so-input", p.answers[0].name)
    f.press("#so-input", "Enter")
    f.wait_for_selector("#so-weave:not([hidden])", timeout=5000)


def test_room_link_comes_back_to_game_galaxy(open_game):
    host, A = open_game("/fun/brawlogy?create=1")

    def join(f, name, avatar):
        f.wait_for_selector("#s-form:not([hidden])")
        f.fill("#f-name", name)
        f.click(f"#f-avatars .av >> nth={avatar}")
        f.click("#f-submit")
        f.wait_for_selector("#s-lobby:not([hidden])", timeout=8000)

    join(A, "Merlin", 0)
    A.wait_for_function("() => document.querySelector('#lb-code').textContent.trim().length === 4")
    code = A.text_content("#lb-code").strip()
    # The room's share link points at Game Galaxy's page, not the bare game.
    A.wait_for_function("(c) => document.querySelector('#lb-url').textContent.endsWith('/fun/brawlogy?room=' + c)",
                        arg=code, timeout=8000)
    _, B = open_game(f"/fun/brawlogy?room={code}")
    join(B, "Morgana", 4)
    A.wait_for_function("() => document.querySelectorAll('#lb-players li').length === 2", timeout=8000)
    A.click("#lb-start")
    for f in (A, B):
        f.wait_for_selector("#mp-input:enabled", timeout=12000)
