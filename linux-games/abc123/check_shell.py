"""Headless check of the pygame shell: posts real key and mouse events. Exits non-zero on failure."""
import os

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame  # noqa: E402

from abc123 import App  # noqa: E402

app = App()
assert app.game.card.letter == "A"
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
    return app.game.card.letter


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
start = app.game.card.letter
assert click(w * 3 // 4) == chr(ord(start) + 1)
assert click(w // 4) == start
app.game.index = 0
assert click(w // 4) == "Z"
assert click(w - 1) == "A"

# Mouse wheel is not a click.
now += 1000
pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(w - 1, 10), button=4))
app.process(now)
assert app.game.card.letter == "A"

app.draw()
print("shell ok")
