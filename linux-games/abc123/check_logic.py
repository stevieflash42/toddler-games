"""Self-check for the game logic. Runs without a display; exits non-zero on failure."""
import array
import random
import tempfile
import wave
from pathlib import Path

from logic import (CHEER_MS, CORRECT, JUMP, PLACEHOLDER, QUIZ, QUIZ_RANDOM, STEP, TRY_AGAIN, YAY, Config, Game,
                   load_cards, speech_end_ms)

LETTERS = [chr(c) for c in range(ord("A"), ord("Z") + 1)]
DIGITS = list("0123456789")

cards = load_cards()
assert [c.name for c in cards] == LETTERS + DIGITS
assert cards[0].word == "Apple" and cards[0].label == "Aa" and cards[0].color == (0xFF, 0x6B, 0x6B)
assert cards[0].count == 1
for c in cards:
    assert c.sound.is_file(), c.sound
    assert (c.image is None) == (c.count == 0), c.name
    assert c.image is None or c.image.is_file(), c.image

# Number Cards: numeral label, number word, N copies of the picture, 0 has none.
by = {c.name: c for c in cards}
assert by["3"].label == "3" and by["3"].word == "Three" and by["3"].count == 3
assert by["0"].word == "Zero" and by["0"].count == 0 and by["0"].image is None
assert by["9"].count == 9
assert len({by[d].image for d in "123456789"}) == 9, "a different picture per number"
assert len({by[d].color for d in DIGITS}) == 10, "a colour per number"

g = Game(cards)
assert g.card.name == "A"

# Step: letters and digits advance; "other" keys do nothing.
assert g.key("q", 0).card.name == "B"
assert g.key("7", 1000).card.name == "C"
assert g.key(None, 2000) is None and g.card.name == "C"

# 300 ms throttle between accepted inputs; ignored keys don't reset it.
assert g.key("a", 2100).card.name == "D"
assert g.key("a", 2399) is None and g.card.name == "D"
assert g.key("a", 2400).card.name == "E"
assert g.click(True, 2600) is None and g.card.name == "E"

# Right click forward, left click back.
assert g.click(True, 3000).card.name == "F"
assert g.click(False, 4000).card.name == "E"

# Step walks A-Z then 0-9 and wraps 9 -> A; a left click on A goes to 9.
g = Game(cards)
t = 0
seen = [g.card.name]
for _ in range(36):
    t += 300
    seen.append(g.key("x", t).card.name)
assert seen == LETTERS + DIGITS + ["A"], seen
assert g.click(False, t + 300).card.name == "9"
assert g.click(False, t + 600).card.name == "8"
g.index = 25
assert g.click(True, t + 900).card.name == "0"
assert g.click(False, t + 1200).card.name == "Z"

# Jump: each letter or digit key shows its own Card; other keys do nothing.
g = Game(cards, JUMP)
assert g.card.name == "A"
assert g.key("q", 0).card.name == "Q"
assert g.key("7", 1000).card.name == "7"
assert g.key("z", 2000).card.name == "Z"
assert g.key("0", 3000).card.name == "0"
assert g.key(None, 4000) is None and g.card.name == "0"
# Pressing the shown Card's key shows it again (so its audio replays).
assert g.key("0", 5000).card.name == "0"
# Throttle applies in Jump too.
assert g.key("b", 5299) is None and g.card.name == "0"
assert g.key("b", 5300).card.name == "B"
# Clicks step through the Sequence from the Card shown: back from A wraps to 9.
assert g.click(True, 6000).card.name == "C"
assert g.click(False, 7000).card.name == "B"
assert g.key("a", 8000).card.name == "A"
assert g.click(False, 9000).card.name == "9"
assert g.key("9", 10000).card.name == "9"
assert g.click(True, 11000).card.name == "A"

# Step and Jump play the Card's own audio and give no cue.
r = Game(cards).key("b", 0)
assert (r.card.name, r.sound, r.cue) == ("B", r.card.sound, None)
r = Game(cards, JUMP).key("b", 0)
assert (r.card.name, r.sound, r.cue) == ("B", r.card.sound, None)

# Quiz in order: shows A and waits for its key.
g = Game(cards, QUIZ)
assert g.card.name == "A"
# Wrong letter or digit key: Try-again cue, silent, the Card stays.
r = g.key("b", 0)
assert (r.card.name, r.sound, r.cue) == ("A", None, TRY_AGAIN)
r = g.key("7", 1000)
assert (r.card.name, r.sound, r.cue) == ("A", None, TRY_AGAIN)
# Other keys and all clicks do nothing.
assert g.key(None, 2000) is None and g.card.name == "A"
assert g.click(True, 3000) is None and g.click(False, 4000) is None and g.card.name == "A"
# Right key: the cheer and the correct cue, then the next Card.
r = g.key("a", 5000)
assert (r.card.name, r.sound, r.cue) == ("B", YAY, CORRECT)
# Every key is ignored until the cheer is over, then the 300 ms throttle is back.
assert g.key("b", 5000 + CHEER_MS - 1) is None and g.key("x", 5000 + CHEER_MS - 1) is None and g.card.name == "B"
t = 5000 + CHEER_MS
assert g.key("x", t).cue == TRY_AGAIN
assert g.key("b", t + 299) is None and g.key("b", t + 300).card.name == "C"
# In order walks the whole Sequence and wraps 9 -> A.
t = 10000
seen = [g.card.name]
for _ in range(35):
    t += CHEER_MS
    seen.append(g.key(g.card.name.lower(), t).card.name)
assert seen == LETTERS[2:] + DIGITS + ["A", "B"], seen


def quiz_run(seed, n):
    """The first n Cards a seeded random Quiz shows when every answer is right."""
    g = Game(cards, QUIZ_RANDOM, random.Random(seed))
    seen, t = [g.card.name], 0
    for _ in range(n - 1):
        t += CHEER_MS
        r = g.key(g.card.name.lower(), t)
        assert r.sound == YAY and r.cue == CORRECT
        seen.append(r.card.name)
    return seen


# Quiz random: a seeded run visits every Card before repeating, and again in the next round.
run = quiz_run(1, 72)
assert sorted(run[:36]) == sorted(LETTERS + DIGITS), run
assert sorted(run[36:]) == sorted(LETTERS + DIGITS), run
assert run[:36] != LETTERS + DIGITS, "random order should not be the Sequence"
assert run[:36] != run[36:], "each round is shuffled again"
assert quiz_run(1, 72) == run, "same seed, same order"
assert quiz_run(2, 36) != run[:36]
# A new round never starts with the Card that ended the last one.
for seed in range(200):
    r = quiz_run(seed, 37)
    assert r[35] != r[36], seed
# Random Quiz also waits for the right key and ignores clicks.
g = Game(cards, QUIZ_RANDOM, random.Random(3))
first = g.card.name
wrong = "b" if first != "B" else "c"
assert g.key(wrong, 0).cue == TRY_AGAIN and g.card.name == first
assert g.click(True, 1000) is None and g.card.name == first

# Config file: created with the placeholder password and Step when missing.
tmp = Path(tempfile.mkdtemp())
conf = tmp / "abc123.conf"
c = Config(conf)
assert conf.is_file() and (c.password, c.mode) == (PLACEHOLDER, STEP)
assert f"password={PLACEHOLDER}" in conf.read_text()
conf.write_text("# my notes\npassword = Mum42\nmode=jump\n")
c = Config(conf)
assert (c.password, c.mode) == ("mum42", JUMP), "password is case-insensitive, spaces trimmed"
conf.write_text("password=mum42\nmode=nope\n")
assert Config(conf).mode == STEP, "an unknown Mode falls back to Step"
conf.write_text("password=mum 42\n")
try:
    Config(conf)
    raise AssertionError("a password that can't be typed with letter and digit keys is refused")
except ValueError:
    pass


def typed(g, word, start, gap):
    """Type word one key every gap ms from start; returns the last Result."""
    for i, k in enumerate(word):
        r = g.key(k, start + i * gap)
    return r


# Parent password: typed within 5 s it opens the menu.
conf.write_text("password=mum42\nmode=step\n")
g = Game(cards, STEP, config=Config(conf))
r = typed(g, "mum42", 0, 1000)  # first to last key: 4 s
assert r.menu and not r.quit and r.sound is None and r.cue is None
# While it was being typed, its keys acted as normal Step presses (the last one opened the menu instead).
assert g.card.name == "E"
# Typed slower: the keys are just game presses.
g = Game(cards, STEP, config=Config(conf))
r = typed(g, "mum42", 0, 1300)  # 5.2 s
assert not r.menu and r.card.name == "F"
# Exactly 5 s still counts.
assert typed(Game(cards, STEP, config=Config(conf)), "mum42", 0, 1250).menu
# Interrupted by another key, letter, digit, or "other": no menu.
for extra in ("x", "7", None):
    g = Game(cards, STEP, config=Config(conf))
    typed(g, "mu", 0, 100)
    g.key(extra, 300)
    r = typed(g, "m42", 400, 100)
    assert r is None or not r.menu, extra
# Keys typed faster than the 300 ms throttle still count toward the password.
g = Game(cards, STEP, config=Config(conf))
assert typed(g, "mum42", 0, 50).menu
assert g.card.name == "B", "only the first key got past the throttle"
# A repeated start still matches ("mmum42").
assert typed(Game(cards, STEP, config=Config(conf)), "mmum42", 0, 400).menu
# Quiz: the password's keys give normal Quiz results while typed.
g = Game(cards, QUIZ, config=Config(conf))
assert g.key("m", 0).cue == TRY_AGAIN
assert typed(g, "um42", 400, 400).menu
# No config, or the menu never opens.
g = Game(cards)
assert not any(g.key(k, i * 400).menu for i, k in enumerate(PLACEHOLDER))

# Menu open: clicks and other keys do nothing; 1-5 choose Step, Quiz, Quiz random, Jump, Quit.
g = Game(cards, STEP, config=Config(conf))
typed(g, "mum42", 0, 400)
assert g.menu
assert g.click(True, 5000) is None and g.click(False, 6000) is None and g.card.name == "E"
for k in ("a", "0", "6", "9", None):
    assert g.key(k, 7000) is None and g.menu, k
for choice, mode in (("2", QUIZ), ("3", QUIZ_RANDOM), ("4", JUMP), ("1", STEP)):
    r = g.key(choice, 8000)
    assert not r.menu and not r.quit and not g.menu
    assert g.mode == mode and Config(conf).mode == mode, "the Mode is saved"
    assert r.sound == r.card.sound and r.cue is None
    if mode != QUIZ_RANDOM:
        assert r.card.name == "A", "a new Mode starts at the start of the Sequence"
    assert Game(cards, Config(conf).mode).mode == mode
    typed(g, "mum42", 9000, 400)
    assert g.menu
# The chosen Mode really works: Quiz waits for the key.
g.key("2", 20000)
assert g.key("b", 21000).cue == TRY_AGAIN
assert g.key("a", 22000).cue == CORRECT
# Saving keeps the password and the parent's own lines.
conf.write_text("# my notes\npassword=mum42\nmode=step\n")
g = Game(cards, STEP, config=Config(conf))
typed(g, "mum42", 0, 400)
g.key("4", 5000)
text = conf.read_text()
assert "# my notes" in text and "password=mum42" in text and text.count("mode=") == 1 and "mode=jump" in text
# Quit.
g = Game(cards, JUMP, config=Config(conf))
typed(g, "mum42", 0, 400)
r = g.key("5", 5000)
assert r.quit and Config(conf).mode == JUMP, "quitting doesn't change the saved Mode"

# speech_end_ms finds the last loud sample, ignoring quiet noise after it; CHEER_MS comes from yay.wav.
clip = Path(tempfile.mkdtemp()) / "clip.wav"
rate = 1000  # one sample per ms
samples = array.array("h", [0] * 1000)
samples[100] = 20000
samples[450] = -20000  # speech ends at 450 ms
samples[700] = 300  # quiet noise
with wave.open(str(clip), "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(rate)
    w.writeframes(samples.tobytes())
assert speech_end_ms(clip) == 450, speech_end_ms(clip)
cheer_end = speech_end_ms(YAY)
assert cheer_end > 0, f"{YAY} is silent"
assert CHEER_MS > cheer_end, "input comes back only after the cheer"

print("logic ok")
