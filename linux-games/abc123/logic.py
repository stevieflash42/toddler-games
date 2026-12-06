"""abc123 game logic. No pygame here, so it can be checked without a display."""
import array
import json
import random
import re
import wave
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
SPEECH_LEVEL = 328  # 1% of 16-bit full scale: anything quieter counts as silence


def speech_end_ms(path):
    """When the last sound louder than SPEECH_LEVEL ends in a 16-bit mono WAV; 0 if it is silent."""
    with wave.open(str(path)) as w:
        rate = w.getframerate()
        samples = array.array("h", w.readframes(w.getnframes()))
    for i in range(len(samples) - 1, -1, -1):
        if abs(samples[i]) > SPEECH_LEVEL:
            return i * 1000 // rate
    return 0


# A right Quiz key blocks input until yay.wav's speech is over, so the next Card's audio can't cut it short.
# Read from the file because the clip can be re-recorded (tools/record.py).
cheer_speech_ms = speech_end_ms(YAY)
CHEER_MS = max(THROTTLE_MS, cheer_speech_ms + 100)  # +100: the speech's soft fade-out, below SPEECH_LEVEL
TRY_AGAIN = "try-again"  # Quiz, wrong key: shake and faint red overlay, no sound
CORRECT = "correct"  # Quiz, right key: green flash with "Yaaaay!"
CONFIG = HERE / "abc123.conf"  # not committed: holds the Parent password and the last Mode
PLACEHOLDER = "changeme"  # Parent password written to a new config file
PASSWORD_MS = 5000  # the whole Parent password must be typed within this long
MENU = {"1": STEP, "2": QUIZ, "3": QUIZ_RANDOM, "4": JUMP, "5": None}  # parent menu keys; None quits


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
    menu: bool = False  # the parent menu is open
    quit: bool = False  # Quit was chosen in the parent menu


class Config:
    """The config file next to the game: `password=...` and `mode=...` lines. Created if missing."""

    def __init__(self, path=CONFIG):
        self.path = Path(path)
        if not self.path.exists():
            self.path.write_text("# abc123 settings. Change the Parent password (letters and digits only).\n"
                                 f"password={PLACEHOLDER}\nmode={STEP}\n", encoding="utf-8")
        values = {}
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                values[k.strip()] = v.strip()
        self.password = values.get("password", "").lower()
        if not re.fullmatch("[a-z0-9]+", self.password):
            raise ValueError(f"{self.path}: password must be letters and digits only")
        self.mode = values.get("mode") if values.get("mode") in MODES else STEP

    def save_mode(self, mode):
        """Rewrite the mode line, keeping every other line as the parent wrote it."""
        self.mode = mode
        lines = [l for l in self.path.read_text(encoding="utf-8").splitlines()
                 if l.split("=", 1)[0].strip() != "mode"]
        self.path.write_text("\n".join(lines + [f"mode={mode}"]) + "\n", encoding="utf-8")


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

    def __init__(self, cards, mode=STEP, rng=None, config=None):
        """config: a Config for the Parent password and saving the Mode; without one the menu never opens."""
        self.cards = cards
        self.rng = rng or random.Random()
        self.config = config
        self.last = None
        self.gap = THROTTLE_MS  # how long after self.last input is ignored
        self.menu = False
        self.typed = []  # (key, time) of the latest keys, for the Parent password
        self._start(mode)

    def _start(self, mode):
        assert mode in MODES, mode
        self.mode = mode
        self.order = list(range(len(self.cards)))
        if mode == QUIZ_RANDOM:
            self.rng.shuffle(self.order)
        self.pos = 0
        self.index = self.order[0]

    @property
    def card(self):
        return self.cards[self.index]

    def key(self, key, now):
        """key: a lowercase letter, a digit, or None for any other key."""
        if self.menu:
            return self._menu_key(key)
        if self._password(key, now):
            self.menu = True
            return Result(self.card, None, None, menu=True)
        if key is None or self._throttled(now):
            return None
        if self.mode in (QUIZ, QUIZ_RANDOM):
            if key != self.card.name.lower():
                return Result(self.card, None, TRY_AGAIN)
            self._next_quiz_card()
            self.gap = CHEER_MS
            return Result(self.card, YAY, CORRECT)
        if self.mode == JUMP:
            self.index = next(i for i, c in enumerate(self.cards) if c.name.lower() == key)
        else:
            self.index = (self.index + 1) % len(self.cards)
        return Result(self.card, self.card.sound, None)

    def click(self, right_half, now):
        if self.menu or self.mode in (QUIZ, QUIZ_RANDOM) or self._throttled(now):
            return None
        self.index = (self.index + (1 if right_half else -1)) % len(self.cards)
        return Result(self.card, self.card.sound, None)

    def _password(self, key, now):
        """True when this key completes the Parent password, typed within PASSWORD_MS.
        Every key counts, throttled or not, and any other key in between breaks it."""
        if not self.config:
            return False
        word = self.config.password
        self.typed = (self.typed + [(key, now)])[-len(word):]
        if "".join(k or " " for k, _ in self.typed) == word and now - self.typed[0][1] <= PASSWORD_MS:
            self.typed = []
            return True
        return False

    def _menu_key(self, key):
        """1-4 pick a Mode (saved, starting from its first Card); 5 quits; anything else does nothing."""
        if key not in MENU:
            return None
        if MENU[key] is None:
            return Result(self.card, None, None, quit=True)
        self.menu = False
        self._start(MENU[key])
        if self.config:
            self.config.save_mode(self.mode)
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
        if self.last is not None and now - self.last < self.gap:
            return True
        self.last = now
        self.gap = THROTTLE_MS
        return False
