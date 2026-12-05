"""Self-check for the game logic. Runs without a display; exits non-zero on failure."""
import random

from logic import CORRECT, JUMP, QUIZ, QUIZ_RANDOM, TRY_AGAIN, YAY, Game, load_cards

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
# Right key: "Yay!" and the correct cue, then the next Card.
r = g.key("a", 5000)
assert (r.card.name, r.sound, r.cue) == ("B", YAY, CORRECT)
# Throttle applies in Quiz, to right and wrong keys alike.
assert g.key("b", 5299) is None and g.key("x", 5299) is None and g.card.name == "B"
assert g.key("b", 5300).card.name == "C"
# In order walks the whole Sequence and wraps 9 -> A.
t = 10000
seen = [g.card.name]
for _ in range(35):
    t += 300
    seen.append(g.key(g.card.name.lower(), t).card.name)
assert seen == LETTERS[2:] + DIGITS + ["A", "B"], seen


def quiz_run(seed, n):
    """The first n Cards a seeded random Quiz shows when every answer is right."""
    g = Game(cards, QUIZ_RANDOM, random.Random(seed))
    seen, t = [g.card.name], 0
    for _ in range(n - 1):
        t += 300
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

print("logic ok")
