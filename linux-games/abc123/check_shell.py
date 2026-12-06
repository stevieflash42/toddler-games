"""Headless check of the pygame shell: posts real key and mouse events. Exits non-zero on failure."""
import os
import tempfile

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame  # noqa: E402

import abc123  # noqa: E402
from abc123 import App, picture_rects  # noqa: E402
from abc123 import FLASH_MS, GREEN, SHAKE_MS  # noqa: E402
from logic import CHEER_MS, JUMP, QUIZ, QUIZ_RANDOM, STEP, YAY, Config  # noqa: E402

volume_calls = []  # never touch the real system volume
real_system_volume = abc123.system_volume


def fake_system_volume(change=None):
    volume_calls.append(change)
    return f"fake {change}"


abc123.system_volume = fake_system_volume
TMP = tempfile.mkdtemp()
CONF = os.path.join(TMP, "abc123.conf")  # keeps the checks away from the real config file
app = App(config=CONF)
assert os.path.isfile(CONF), "config file created on first launch"
assert app.game.card.name == "A"
assert not pygame.mouse.get_visible()
now = 0


def press(key):
    """Post one key press long after the last input, so neither the throttle nor the cheer's wait interferes."""
    global now
    now += 1000 + CHEER_MS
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
         pygame.K_LALT, pygame.K_LCTRL, pygame.K_LSHIFT, pygame.K_KP_ENTER, pygame.K_KP_PLUS, pygame.K_MINUS,
         pygame.K_VOLUMEUP, pygame.K_VOLUMEDOWN]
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
    app.draw(now)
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

app.draw(now)

# Jump: each letter or digit key (top row or numpad) shows its own Card; other keys do nothing.
app = App(JUMP, CONF)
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

# Quiz in order: waits for the shown Card's key.
app = App(QUIZ, CONF)
played = []
real_play = app.play
app.play = lambda sound: (played.append(sound), real_play(sound))
corner = (w - 1, app.screen.get_height() - 1)
assert app.game.card.name == "A"


def tick(dt):
    """No input, just time passing."""
    global now
    now += dt
    app.process(now)


# Wrong letter, top-row digit, or numpad digit: the silent Try-again cue, and the Card stays.
a = app.game.card
for k in (pygame.K_b, pygame.K_7, pygame.K_KP3):
    played.clear()
    assert not press(k) and app.game.card.name == "A"
    assert played == [], "the Try-again cue is silent"
    r, g, b, _ = app.screen.get_at(corner)
    assert (r, g, b) != a.color and r >= a.color[0] and g <= a.color[1], "faint red overlay"
    still = app.screen.copy()
    tick(SHAKE_MS // 12)  # a quarter of the first wobble
    assert pygame.image.tobytes(app.screen, "RGB") != pygame.image.tobytes(still, "RGB"), "the Card shakes"
    tick(SHAKE_MS - SHAKE_MS // 12)
    assert app.screen.get_at(corner)[:3] == a.color, "overlay gone after the shake"
    assert played == []
# Other keys and clicks do nothing, and make no sound.
played.clear()
for k in other:
    assert not press(k), f"{pygame.key.name(k)} should do nothing"
assert click(w * 3 // 4) == "A" and click(w // 4) == "A"
assert played == [] and app.screen.get_at(corner)[:3] == a.color
# Right key: "Yaaaay!" and a green flash over the answered Card, then the next Card with its own audio.
assert press(pygame.K_a) and app.game.card.name == "B"
assert played == [YAY], played
flash = [c + (o - c) * GREEN[3] / 255 for c, o in zip(a.color, GREEN)]
assert all(abs(p - f) <= 2 for p, f in zip(app.screen.get_at(corner), flash)), "green flash over the A Card"
# Keys during the flash are ignored, so nothing cuts the cheer short.
pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_b, mod=0, unicode="", scancode=0))
tick(FLASH_MS - 2)
assert app.game.card.name == "B" and played == [YAY], played
tick(1)
assert played == [YAY]
tick(1)
b_card = app.game.card
assert played == [YAY, b_card.sound], played
assert app.screen.get_at(corner)[:3] == b_card.color
# Right keys walk the whole Sequence (numpad digits for numbers) and wrap 9 -> A.
seen = ["B"]
for _ in range(35):
    name = app.game.card.name
    assert press(getattr(pygame, f"K_KP{name}") if name.isdigit() else getattr(pygame, f"K_{name.lower()}"))
    seen.append(app.game.card.name)
assert "".join(seen) == "BCDEFGHIJKLMNOPQRSTUVWXYZ0123456789A", seen

# Quiz random: right keys (top-row digits this time) visit every Card before repeating.
app = App(QUIZ_RANDOM, CONF)
seen = [app.game.card.name]
for _ in range(35):
    name = app.game.card.name
    assert press(getattr(pygame, f"K_{name.lower()}"))
    seen.append(app.game.card.name)
assert sorted(seen) == sorted("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"), seen
assert click(w - 1) == seen[-1] and click(0) == seen[-1], "clicks ignored"

# An unknown Mode on the command line is refused before any window opens.
import subprocess, sys  # noqa: E402,E401
r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "abc123.py"), "nope"], capture_output=True, text=True)
assert r.returncode != 0 and "usage" in r.stderr, r

# Parent password and parent menu.
with open(CONF, "w") as f:
    f.write("password=mum42\nmode=step\n")
app = App(config=CONF)
assert app.game.mode == STEP
center = (w // 2, app.screen.get_height() // 2)


def type_keys(keys, gap):
    """Post key presses gap ms apart, each processed on its own."""
    global now
    for k in keys:
        now += gap
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="", scancode=0))
        app.process(now)


PASSWORD = [pygame.K_m, pygame.K_u, pygame.K_m, pygame.K_4, pygame.K_KP2]  # numpad digits count too
# Typed too slowly: just Step presses, no menu.
type_keys(PASSWORD, 1300)
assert not app.game.menu and app.game.card.name == "F"
# Interrupted by Escape: no menu.
type_keys(PASSWORD[:2] + [pygame.K_ESCAPE] + PASSWORD[2:], 200)
assert not app.game.menu
# Typed quickly: the menu opens, drawn as a dark shade over the Card.
before = app.game.card.name
type_keys(PASSWORD, 200)
assert app.game.menu and app.game.card.name != before, "the password's keys were game presses first"
shown = app.game.card
r, g, b, _ = app.screen.get_at((1, 1))
assert max(r, g, b) < max(shown.color) // 2, "menu shade over the Card"
# While the menu is open, clicks, letters, and other keys do nothing.
for x in (0, w - 1):
    assert click(x) == shown.name and app.game.menu
assert volume_calls == [None], "volume keys do nothing outside the menu; opening it reads the volume"
assert app.volume == "fake None"
for k in [pygame.K_a, pygame.K_9] + [k for k in other if k not in abc123.VOLUME_KEYS]:
    assert not press(k) and app.game.menu, pygame.key.name(k)
# Volume keys change the system volume, play the Card's audio at the new level, and show it; the menu stays open.
played = []
real_play = app.play
app.play = lambda sound: (played.append(sound), real_play(sound))
try:
    for k, change in abc123.VOLUME_KEYS.items():
        played.clear()
        assert not press(k) and app.game.menu, pygame.key.name(k)
        assert volume_calls[-1] == change and played == [shown.sound], (volume_calls, played)
        assert app.volume == f"fake {change}"
finally:
    app.play = real_play
# Each choice switches Mode, saves it, and a relaunch starts in it.
for key, mode in ((pygame.K_2, QUIZ), (pygame.K_KP3, QUIZ_RANDOM), (pygame.K_4, JUMP), (pygame.K_KP1, STEP)):
    if not app.game.menu:
        type_keys(PASSWORD, 200)
    assert app.game.menu
    type_keys([key], 1000)
    assert not app.game.menu and app.game.mode == mode, (pygame.key.name(key), app.game.mode)
    assert Config(CONF).mode == mode
    assert app.screen.get_at((1, 1))[:3] == app.game.card.color, "menu gone"
    relaunched = App(config=CONF)
    assert relaunched.game.mode == mode
app = relaunched
# Quiz chosen from the menu really is Quiz: clicks are ignored.
type_keys(PASSWORD, 200)
type_keys([pygame.K_2], 1000)
assert app.game.card.name == "A" and click(w - 1) == "A"
# Quit: the game loop ends (run() returns instead of looping forever).
pygame.event.clear()
for k in PASSWORD + [pygame.K_5]:
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="", scancode=0))
app.run()
assert not pygame.get_init()
assert Config(CONF).mode == QUIZ, "quitting keeps the saved Mode"

# system_volume: wpctl commands and how its reply is shown, with wpctl faked.
wpctl_calls = []
wpctl_reply = "Volume: 0.45\n"
real_run = subprocess.run


def fake_run(args, **kwargs):
    wpctl_calls.append(args)
    return subprocess.CompletedProcess(args, 0, wpctl_reply, "")


def missing_wpctl(args, **kwargs):
    raise FileNotFoundError("wpctl")


subprocess.run = fake_run
try:
    assert real_system_volume("5%+") == "45%"
    assert wpctl_calls == [["wpctl", "set-volume", "-l", "1.0", "@DEFAULT_AUDIO_SINK@", "5%+"],
                           ["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "0"],
                           ["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"]], wpctl_calls
    wpctl_reply = "Volume: 0.30 [MUTED]\n"
    assert real_system_volume() == "30% (muted)"
    wpctl_reply = "unexpected\n"
    assert real_system_volume() == "?", "an unreadable reply doesn't crash the game"
    subprocess.run = missing_wpctl
    assert real_system_volume("5%-") == "?", "no wpctl (e.g. Windows): shown as ?"
finally:
    subprocess.run = real_run
    abc123.system_volume = real_system_volume

print("shell ok")
