"""abc123: toddler letters and numbers game for Linux. Run with `python3 abc123.py` (the saved Mode), or name a Mode
to try it without saving: `python3 abc123.py [step|quiz|quiz-random|jump]`."""
import math
import subprocess
import sys

import pygame

from logic import CHEER_MS, CONFIG, CORRECT, MODES, TRY_AGAIN, Config, Game, load_cards

KEYS = {getattr(pygame, f"K_{c}"): c for c in "abcdefghijklmnopqrstuvwxyz"}
KEYS.update({getattr(pygame, f"K_{d}"): d for d in "0123456789"})
KEYS.update({getattr(pygame, f"K_KP{d}"): d for d in "0123456789"})
SHAKE_MS = 400  # Try-again cue length
SHAKE_PX = 30  # how far the Card moves sideways at the start of the shake
RED = (255, 0, 0, 50)  # see-through red over the Card during the shake
# Green flash on a right Quiz key. It lasts as long as the game ignores input after the cheer,
# so the cheer finishes and the next Card's audio always gets played.
FLASH_MS = CHEER_MS
GREEN = (0, 220, 0, 110)
MENU_SHADE = (0, 0, 0, 200)
MENU_LINES = ("Parent menu", "1  Step", "2  Quiz in order", "3  Quiz random", "4  Jump", "5  Quit")
# The keyboard's volume keys (Fn+F-key on many laptops) change the system volume while the parent menu is open.
# cage has no volume control of its own, so the game does it.
# By SDL name: pygame 2.6 has no K_VOLUMEUP/K_VOLUMEDOWN constants.
VOLUME_KEYS = {pygame.key.key_code("VolumeUp"): "5%+", pygame.key.key_code("VolumeDown"): "5%-"}
SINK = "@DEFAULT_AUDIO_SINK@"


def system_volume(change=None):
    """Apply `change` ("5%+" or "5%-") to the PipeWire output volume, capped at 100%, and unmute so the change
    can be heard; return the volume as text, or "?" when wpctl is missing or fails (e.g. Windows)."""
    try:
        if change:
            subprocess.run(["wpctl", "set-volume", "-l", "1.0", SINK, change], check=True)
            subprocess.run(["wpctl", "set-mute", SINK, "0"], check=True)
        reply = subprocess.run(["wpctl", "get-volume", SINK], capture_output=True, text=True, check=True)
        level = float(reply.stdout.split()[1])  # "Volume: 0.45" or "Volume: 0.45 [MUTED]"
    except (OSError, subprocess.CalledProcessError, IndexError, ValueError):
        return "?"
    muted = " (muted)" if "MUTED" in reply.stdout else ""
    return f"{round(level * 100)}%{muted}"


def square(size, center):
    r = pygame.Rect(0, 0, size, size)
    r.center = center
    return r


def picture_rects(count, box):
    """Where to draw `count` copies of a Card's picture: a centred grid of squares inside `box`."""
    if not count:
        return []
    cols = math.ceil(math.sqrt(count))
    rows = math.ceil(count / cols)
    cell = min(box.width // cols, box.height // rows)
    size = cell * 9 // 10
    top = box.centery - cell * rows // 2
    rects = []
    for i in range(count):
        row = i // cols
        in_row = min(cols, count - row * cols)  # the last row may be short; centre it too
        left = box.centerx - cell * in_row // 2
        rects.append(square(size, (left + cell * (i % cols) + cell // 2, top + cell * row + cell // 2)))
    return rects


class App:
    def __init__(self, mode=None, config=CONFIG):
        """mode: start in this Mode instead of the saved one. config: path of the config file."""
        config = Config(config)
        pygame.init()
        pygame.mixer.init()
        self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        pygame.mouse.set_visible(False)
        pygame.event.set_grab(True)
        self.game = Game(load_cards(), mode or config.mode, config=config)
        h = self.screen.get_height()
        self.big = pygame.font.Font(None, h * 2 // 5)
        self.small = pygame.font.Font(None, h // 6)
        self.menu_font = pygame.font.Font(None, h // 10)
        self.images = {}
        self.sounds = {}
        self.cue = None  # TRY_AGAIN or CORRECT while its animation runs
        self.cue_at = 0
        self.shown = self.game.card  # the Card on screen; during the green flash, the one just answered
        self.volume = "?"  # system volume as shown in the parent menu, read when it opens
        self.play(self.shown.sound)
        self.draw(0)

    def play(self, sound):
        if sound not in self.sounds:
            self.sounds[sound] = pygame.mixer.Sound(sound)
        pygame.mixer.stop()  # new audio stops the previous one
        self.sounds[sound].play()

    def show(self, result, now):
        self.cue, self.cue_at = result.cue, now
        if result.menu:
            self.volume = system_volume()
        if result.sound:  # the Try-again cue is silent
            self.play(result.sound)
        self.draw(now)

    def update(self, now):
        """Advance the cue animation; at the end of the green flash, show the next Card with its audio."""
        if self.cue is None:
            return
        if now - self.cue_at >= (FLASH_MS if self.cue == CORRECT else SHAKE_MS):
            if self.cue == CORRECT:
                self.play(self.game.card.sound)
            self.cue = None
        self.draw(now)

    def draw(self, now):
        if self.cue != CORRECT:  # after a right Quiz key, the next Card waits for the flash to end
            self.shown = self.game.card
        card = self.shown
        w, h = self.screen.get_size()
        t = now - self.cue_at
        dx = 0
        if self.cue == TRY_AGAIN:
            dx = round(SHAKE_PX * (1 - t / SHAKE_MS) * math.sin(t / SHAKE_MS * 6 * math.pi))
        self.screen.fill(card.color)
        label = self.big.render(card.label, True, "white")
        self.screen.blit(label, label.get_rect(center=(w // 4 + dx, h * 2 // 5)))
        side = min(w // 2, h * 3 // 5)
        rects = picture_rects(card.count, square(side, (w * 3 // 4 + dx, h * 2 // 5)))
        if rects:
            if card.image not in self.images:
                self.images[card.image] = pygame.image.load(card.image).convert_alpha()
            pic = pygame.transform.smoothscale(self.images[card.image], rects[0].size)
            for r in rects:
                self.screen.blit(pic, r)
        word = self.small.render(card.word, True, "white")
        self.screen.blit(word, word.get_rect(center=(w // 2 + dx, h * 17 // 20)))
        if self.cue:
            overlay = pygame.Surface((w, h), pygame.SRCALPHA)
            overlay.fill(RED if self.cue == TRY_AGAIN else GREEN)
            self.screen.blit(overlay, (0, 0))
        if self.game.menu:
            shade = pygame.Surface((w, h), pygame.SRCALPHA)
            shade.fill(MENU_SHADE)
            self.screen.blit(shade, (0, 0))
            lines = MENU_LINES + (f"Volume keys  {self.volume}",)
            for i, line in enumerate(lines):
                text = self.menu_font.render(line, True, "white")
                self.screen.blit(text, text.get_rect(midleft=(w // 3, h * (i + 2) // (len(lines) + 3))))
        pygame.display.flip()

    def process(self, now):
        """Handle queued events. Returns False when the window was closed or Quit was chosen."""
        self.update(now)  # end a finished cue before new input can start another
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return False
            if e.type == pygame.KEYDOWN and self.game.menu and e.key in VOLUME_KEYS:
                self.volume = system_volume(VOLUME_KEYS[e.key])
                self.play(self.game.card.sound)  # so the parent hears the new level
                self.draw(now)
                continue
            if e.type == pygame.KEYDOWN:
                shown = self.game.key(KEYS.get(e.key), now)
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button in (1, 2, 3):
                shown = self.game.click(e.pos[0] >= self.screen.get_width() // 2, now)
            else:
                continue
            if shown and shown.quit:
                return False
            if shown:
                self.show(shown, now)
        return True

    def run(self):
        clock = pygame.time.Clock()
        while self.process(pygame.time.get_ticks()):
            clock.tick(30)
        pygame.quit()


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else None
    if mode not in MODES + (None,):
        sys.exit(f"usage: abc123.py [{'|'.join(MODES)}]")
    App(mode).run()
