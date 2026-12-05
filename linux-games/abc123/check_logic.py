"""Self-check for the game logic. Runs without a display; exits non-zero on failure."""
from logic import JUMP, Game, load_cards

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
assert g.key("q", 0).name == "B"
assert g.key("7", 1000).name == "C"
assert g.key(None, 2000) is None and g.card.name == "C"

# 300 ms throttle between accepted inputs; ignored keys don't reset it.
assert g.key("a", 2100).name == "D"
assert g.key("a", 2399) is None and g.card.name == "D"
assert g.key("a", 2400).name == "E"
assert g.click(True, 2600) is None and g.card.name == "E"

# Right click forward, left click back.
assert g.click(True, 3000).name == "F"
assert g.click(False, 4000).name == "E"

# Step walks A-Z then 0-9 and wraps 9 -> A; a left click on A goes to 9.
g = Game(cards)
t = 0
seen = [g.card.name]
for _ in range(36):
    t += 300
    seen.append(g.key("x", t).name)
assert seen == LETTERS + DIGITS + ["A"], seen
assert g.click(False, t + 300).name == "9"
assert g.click(False, t + 600).name == "8"
g.index = 25
assert g.click(True, t + 900).name == "0"
assert g.click(False, t + 1200).name == "Z"

# Jump: each letter or digit key shows its own Card; other keys do nothing.
g = Game(cards, JUMP)
assert g.card.name == "A"
assert g.key("q", 0).name == "Q"
assert g.key("7", 1000).name == "7"
assert g.key("z", 2000).name == "Z"
assert g.key("0", 3000).name == "0"
assert g.key(None, 4000) is None and g.card.name == "0"
# Pressing the shown Card's key shows it again (so its audio replays).
assert g.key("0", 5000).name == "0"
# Throttle applies in Jump too.
assert g.key("b", 5299) is None and g.card.name == "0"
assert g.key("b", 5300).name == "B"
# Clicks step through the Sequence from the Card shown: back from A wraps to 9.
assert g.click(True, 6000).name == "C"
assert g.click(False, 7000).name == "B"
assert g.key("a", 8000).name == "A"
assert g.click(False, 9000).name == "9"
assert g.key("9", 10000).name == "9"
assert g.click(True, 11000).name == "A"

print("logic ok")
