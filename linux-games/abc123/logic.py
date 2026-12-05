"""abc123 game logic. No pygame here, so it can be checked without a display."""
import json
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROKU_ABCS = HERE.parent.parent / "roku-games" / "abcs"
THROTTLE_MS = 300  # same as the Roku and web games
STEP = "step"
JUMP = "jump"
MODES = (STEP, JUMP)


@dataclass(frozen=True)
class Card:
    name: str  # "A".."Z" or "0".."9"
    label: str
    word: str
    color: tuple
    image: Path  # None when count is 0
    count: int  # copies of the picture to draw
    sound: Path


def _rgb(c):
    """"0xRRGGBBAA" -> (r, g, b)"""
    return int(c[2:4], 16), int(c[4:6], 16), int(c[6:8], 16)


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_cards(roku=ROKU_ABCS, here=HERE):
    """The Sequence: letter Cards read in place from the Roku ABCs assets, then number Cards."""
    cards = []
    for item in _read(roku / "words.json"):
        l = item["letter"].lower()
        cards.append(Card(item["letter"], item["letter"] + l, item["word"], _rgb(item["color"]),
                          roku / "images" / f"{l}.png", 1, roku / "sounds" / f"{l}.wav"))
    for item in _read(here / "numbers.json"):
        n = item["number"]
        cards.append(Card(n, n, item["word"], _rgb(item["color"]),
                          here / "images" / f"{n}.png" if item["emoji"] else None, int(n),
                          here / "sounds" / f"{n}.wav"))
    return cards


class Game:
    """Step or Jump mode. Each input returns the Card to show, or None if nothing changes."""

    def __init__(self, cards, mode=STEP):
        assert mode in MODES, mode
        self.cards = cards
        self.mode = mode
        self.index = 0
        self.last = None

    @property
    def card(self):
        return self.cards[self.index]

    def key(self, key, now):
        """key: a lowercase letter, a digit, or None for any other key."""
        if key is None:
            return None
        if self.mode == JUMP:
            target = next(i for i, c in enumerate(self.cards) if c.name.lower() == key)
            return self._move(target - self.index, now)
        return self._move(1, now)

    def click(self, right_half, now):
        return self._move(1 if right_half else -1, now)

    def _move(self, delta, now):
        if self.last is not None and now - self.last < THROTTLE_MS:
            return None
        self.last = now
        self.index = (self.index + delta) % len(self.cards)
        return self.card
