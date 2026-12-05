"""abc123 game logic. No pygame here, so it can be checked without a display."""
import json
import random
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROKU_ABCS = HERE.parent.parent / "roku-games" / "abcs"
THROTTLE_MS = 300  # same as the Roku and web games
STEP = "step"
JUMP = "jump"
QUIZ = "quiz"  # Quiz in Sequence order
QUIZ_RANDOM = "quiz-random"  # Quiz in a shuffled order, reshuffled after every Card has been shown
MODES = (STEP, QUIZ, QUIZ_RANDOM, JUMP)
YAY = HERE / "sounds" / "yay.wav"
TRY_AGAIN = "try-again"  # Quiz, wrong key: shake and faint red overlay, no sound
CORRECT = "correct"  # Quiz, right key: green flash with "Yay!"


@dataclass(frozen=True)
class Card:
    name: str  # "A".."Z" or "0".."9"
    label: str
    word: str
    color: tuple
    image: Path  # None when count is 0
    count: int  # copies of the picture to draw
    sound: Path


@dataclass(frozen=True)
class Result:
    """What an accepted input does: the Card to show, the audio to play (or None), and the cue (or None)."""
    card: Card
    sound: Path
    cue: str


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
    """One Mode over the Sequence. Each input returns a Result, or None if it does nothing."""

    def __init__(self, cards, mode=STEP, rng=None):
        assert mode in MODES, mode
        self.cards = cards
        self.mode = mode
        self.rng = rng or random.Random()
        self.last = None
        self.order = list(range(len(cards)))
        if mode == QUIZ_RANDOM:
            self.rng.shuffle(self.order)
        self.pos = 0
        self.index = self.order[0]

    @property
    def card(self):
        return self.cards[self.index]

    def key(self, key, now):
        """key: a lowercase letter, a digit, or None for any other key."""
        if key is None or self._throttled(now):
            return None
        if self.mode in (QUIZ, QUIZ_RANDOM):
            if key != self.card.name.lower():
                return Result(self.card, None, TRY_AGAIN)
            self._next_quiz_card()
            return Result(self.card, YAY, CORRECT)
        if self.mode == JUMP:
            self.index = next(i for i, c in enumerate(self.cards) if c.name.lower() == key)
        else:
            self.index = (self.index + 1) % len(self.cards)
        return Result(self.card, self.card.sound, None)

    def click(self, right_half, now):
        if self.mode in (QUIZ, QUIZ_RANDOM) or self._throttled(now):
            return None
        self.index = (self.index + (1 if right_half else -1)) % len(self.cards)
        return Result(self.card, self.card.sound, None)

    def _next_quiz_card(self):
        self.pos += 1
        if self.pos == len(self.order):
            self.pos = 0
            if self.mode == QUIZ_RANDOM:
                ended = self.order[-1]
                self.rng.shuffle(self.order)
                if self.order[0] == ended:  # don't ask for the same Card twice in a row
                    self.order[0], self.order[-1] = self.order[-1], self.order[0]
        self.index = self.order[self.pos]

    def _throttled(self, now):
        """True if too soon after the last accepted input; otherwise accepts this one."""
        if self.last is not None and now - self.last < THROTTLE_MS:
            return True
        self.last = now
        return False
