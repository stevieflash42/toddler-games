"""Headless check of the pygame shell: posts real key and mouse events. Exits non-zero on failure."""
import os

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame  # noqa: E402

from abc123 import App, picture_rects  # noqa: E402
from logic import JUMP  # noqa: E402

app = App()
assert app.game.card.name == "A"
assert not pygame.mouse.get_visible()
now = 0


def press(key):
    """Post one key press 1 s after the last input, so the throttle never interferes."""
    global now
    now += 1000
    before = app.game.index
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="", scancode=0))
    pygame.event.post(pygame.event.Event(pygame.KEYUP, key=key, mod=0, unicode="", scancode=0))
    app.process(now)
    return app.game.index != before


def click(x):
    global now
    now += 1000
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(x, 10), button=1))
    pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=(x, 10), button=1))
    app.process(now)
    return app.game.card.name


allowed = ([getattr(pygame, f"K_{c}") for c in "az"] + [pygame.K_m]
           + [getattr(pygame, f"K_{d}") for d in "059"]
           + [getattr(pygame, f"K_KP{d}") for d in "059"])
for k in allowed:
    assert press(k), f"{pygame.key.name(k)} should change the Card"

other = [pygame.K_ESCAPE, pygame.K_TAB, pygame.K_LSUPER, pygame.K_RSUPER, pygame.K_LEFT, pygame.K_RIGHT,
         pygame.K_UP, pygame.K_DOWN, pygame.K_F1, pygame.K_F4, pygame.K_F12, pygame.K_SPACE, pygame.K_RETURN,
         pygame.K_LALT, pygame.K_LCTRL, pygame.K_LSHIFT, pygame.K_KP_ENTER, pygame.K_KP_PLUS, pygame.K_MINUS]
for k in other:
    assert not press(k), f"{pygame.key.name(k)} should do nothing"

w = app.screen.get_width()
start = app.game.card.name
assert click(w * 3 // 4) == chr(ord(start) + 1)
assert click(w // 4) == start
app.game.index = 0
assert click(w // 4) == "9"
assert click(w - 1) == "A"
app.game.index = 25
assert click(w - 1) == "0"
assert click(w // 4) == "Z"

# Numpad digits walk the whole Sequence: A-Z, 0-9, then wrap to A.
app.game.index = 0
seen = [app.game.card.name]
for i in range(36):
    assert press(getattr(pygame, f"K_KP{i % 10}"))
    seen.append(app.game.card.name)
assert "".join(seen) == "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789A", seen

# Picture layout: N separate squares inside the box; 0 gets none.
box = pygame.Rect(100, 50, 400, 300)
assert picture_rects(0, box) == []
for n in range(1, 10):
    rects = picture_rects(n, box)
    assert len(rects) == n and all(box.contains(r) for r in rects), n
    assert not any(a.colliderect(b) for i, a in enumerate(rects) for b in rects[i + 1:]), n

# Every Card draws; a number Card shows its picture in each of its N squares and nowhere else.
h = app.screen.get_height()
side = min(w // 2, h * 3 // 5)
pics = pygame.Rect(0, 0, side, side)
pics.center = (w * 3 // 4, h * 2 // 5)
for i, card in enumerate(app.game.cards):
    app.game.index = i
    app.draw()
    rects = picture_rects(card.count, pics)
    assert len(rects) == card.count
    for r in rects:
        area = pygame.surfarray.pixels3d(app.screen.subsurface(r))
        assert (area != card.color).any(), f"{card.name}: picture missing"
        del area
    for gap in (pygame.Rect(pics.left, pics.top, 2, 2), pygame.Rect(pics.right - 2, pics.bottom - 2, 2, 2)):
        if not any(r.colliderect(gap) for r in rects):
            area = pygame.surfarray.pixels3d(app.screen.subsurface(gap))
            assert (area == card.color).all(), f"{card.name}: unexpected drawing"
            del area

# Mouse wheel is not a click.
app.game.index = 0
now += 1000
pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(w - 1, 10), button=4))
app.process(now)
assert app.game.card.name == "A"

app.draw()

# Jump: each letter or digit key (top row or numpad) shows its own Card; other keys do nothing.
app = App(JUMP)
assert app.game.card.name == "A"
for k, name in [(pygame.K_q, "Q"), (pygame.K_7, "7"), (pygame.K_KP3, "3"), (pygame.K_z, "Z"),
                (pygame.K_KP0, "0"), (pygame.K_a, "A"), (pygame.K_9, "9"), (pygame.K_m, "M")]:
    assert press(k), f"{pygame.key.name(k)} should change the Card"
    assert app.game.card.name == name, (pygame.key.name(k), app.game.card.name)
for k in other:
    assert not press(k), f"{pygame.key.name(k)} should do nothing"
    assert app.game.card.name == "M"
assert click(w * 3 // 4) == "N"
assert click(w // 4) == "M"
press(pygame.K_a)
assert click(w // 4) == "9"

# An unknown Mode on the command line is refused before any window opens.
import subprocess, sys  # noqa: E402,E401
r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "abc123.py"), "nope"], capture_output=True, text=True)
assert r.returncode != 0 and "usage" in r.stderr, r

print("shell ok")
