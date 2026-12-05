"""abc123: toddler letters and numbers game for Linux. Run with `python3 abc123.py [step|jump]`."""
import math
import sys

import pygame

from logic import MODES, STEP, Game, load_cards

KEYS = {getattr(pygame, f"K_{c}"): c for c in "abcdefghijklmnopqrstuvwxyz"}
KEYS.update({getattr(pygame, f"K_{d}"): d for d in "0123456789"})
KEYS.update({getattr(pygame, f"K_KP{d}"): d for d in "0123456789"})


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
    def __init__(self, mode=STEP):
        pygame.init()
        pygame.mixer.init()
        self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        pygame.mouse.set_visible(False)
        pygame.event.set_grab(True)
        self.game = Game(load_cards(), mode)
        h = self.screen.get_height()
        self.big = pygame.font.Font(None, h * 2 // 5)
        self.small = pygame.font.Font(None, h // 6)
        self.images = {}
        self.sounds = {}
        self.show()

    def show(self):
        card = self.game.card
        if card.sound not in self.sounds:
            self.sounds[card.sound] = pygame.mixer.Sound(card.sound)
        pygame.mixer.stop()  # a new Card's audio stops the previous one
        self.sounds[card.sound].play()
        self.draw()

    def draw(self):
        card = self.game.card
        w, h = self.screen.get_size()
        self.screen.fill(card.color)
        label = self.big.render(card.label, True, "white")
        self.screen.blit(label, label.get_rect(center=(w // 4, h * 2 // 5)))
        side = min(w // 2, h * 3 // 5)
        rects = picture_rects(card.count, square(side, (w * 3 // 4, h * 2 // 5)))
        if rects:
            if card.image not in self.images:
                self.images[card.image] = pygame.image.load(card.image).convert_alpha()
            pic = pygame.transform.smoothscale(self.images[card.image], rects[0].size)
            for r in rects:
                self.screen.blit(pic, r)
        word = self.small.render(card.word, True, "white")
        self.screen.blit(word, word.get_rect(center=(w // 2, h * 17 // 20)))
        pygame.display.flip()

    def process(self, now):
        """Handle queued events. Returns False when the window was closed."""
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return False
            if e.type == pygame.KEYDOWN:
                shown = self.game.key(KEYS.get(e.key), now)
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button in (1, 2, 3):
                shown = self.game.click(e.pos[0] >= self.screen.get_width() // 2, now)
            else:
                continue
            if shown:
                self.show()
        return True

    def run(self):
        clock = pygame.time.Clock()
        while self.process(pygame.time.get_ticks()):
            clock.tick(30)
        pygame.quit()


if __name__ == "__main__":
    # Temporary way to pick the Mode until the parent menu exists.
    mode = sys.argv[1] if len(sys.argv) > 1 else STEP
    if mode not in MODES:
        sys.exit(f"usage: abc123.py [{'|'.join(MODES)}]")
    App(mode).run()
