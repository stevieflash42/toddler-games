"""abc123 game logic. No pygame here, so it can be checked without a display."""
import json
from dataclasses import dataclass
from pathlib import Path

ROKU_ABCS = Path(__file__).resolve().parent.parent.parent / "roku-games" / "abcs"
THROTTLE_MS = 300  # same as the Roku and web games


@dataclass(frozen=True)
class Card:
    letter: str
    label: str
    word: str
    color: tuple
    image: Path
    sound: Path


def load_cards(roku=ROKU_ABCS):
    """Letter Cards, read in place from the Roku ABCs assets."""
    cards = []
    for item in json.loads((roku / "words.json").read_text(encoding="utf-8")):
        l = item["letter"].lower()
        c = item["color"]  # "0xRRGGBBAA"
        cards.append(Card(item["letter"], item["letter"] + l, item["word"],
                          (int(c[2:4], 16), int(c[4:6], 16), int(c[6:8], 16)),
                          roku / "images" / f"{l}.png", roku / "sounds" / f"{l}.wav"))
    return cards


class Game:
    """Step mode. Each input returns the Card to show, or None if nothing changes."""

    def __init__(self, cards):
        self.cards = cards
        self.index = 0
        self.last = None

    @property
    def card(self):
        return self.cards[self.index]

    def key(self, key, now):
        """key: a lowercase letter, a digit, or None for any other key."""
        if key is None:
            return None
        return self._move(1, now)

    def click(self, right_half, now):
        return self._move(1 if right_half else -1, now)

    def _move(self, delta, now):
        if self.last is not None and now - self.last < THROTTLE_MS:
            return None
        self.last = now
        self.index = (self.index + delta) % len(self.cards)
        return self.card
