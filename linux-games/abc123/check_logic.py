"""Self-check for the game logic. Runs without a display; exits non-zero on failure."""
from logic import Game, load_cards

cards = load_cards()
assert [c.letter for c in cards] == [chr(c) for c in range(ord("A"), ord("Z") + 1)]
assert cards[0].word == "Apple" and cards[0].label == "Aa" and cards[0].color == (0xFF, 0x6B, 0x6B)
assert cards[0].image.is_file() and cards[0].sound.is_file()

g = Game(cards)
assert g.card.letter == "A"

# Step: letters and digits advance; "other" keys do nothing.
assert g.key("q", 0).letter == "B"
assert g.key("7", 1000).letter == "C"
assert g.key(None, 2000) is None and g.card.letter == "C"

# 300 ms throttle between accepted inputs; ignored keys don't reset it.
assert g.key("a", 2100).letter == "D"
assert g.key("a", 2399) is None and g.card.letter == "D"
assert g.key("a", 2400).letter == "E"
assert g.click(True, 2600) is None and g.card.letter == "E"

# Right click forward, left click back.
assert g.click(True, 3000).letter == "F"
assert g.click(False, 4000).letter == "E"

# Wrap Z -> A forward and A <- Z on a left click.
g = Game(cards)
t = 0
for _ in range(25):
    t += 300
    g.key("x", t)
assert g.card.letter == "Z"
assert g.key("x", t + 300).letter == "A"
assert g.click(False, t + 600).letter == "Z"

print("logic ok")
