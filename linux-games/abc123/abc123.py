"""abc123: toddler letters game for Linux. Run with `python3 abc123.py`."""
import pygame

from logic import Game, load_cards

KEYS = {getattr(pygame, f"K_{c}"): c for c in "abcdefghijklmnopqrstuvwxyz"}
KEYS.update({getattr(pygame, f"K_{d}"): d for d in "0123456789"})
KEYS.update({getattr(pygame, f"K_KP{d}"): d for d in "0123456789"})


class App:
    def __init__(self):
        pygame.init()
        pygame.mixer.init()
        self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        pygame.mouse.set_visible(False)
        pygame.event.set_grab(True)
        self.game = Game(load_cards())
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
        if card.image not in self.images:
            self.images[card.image] = pygame.image.load(card.image).convert_alpha()
        size = min(w // 2, h * 3 // 5) * 9 // 10
        pic = pygame.transform.smoothscale(self.images[card.image], (size, size))
        self.screen.blit(pic, pic.get_rect(center=(w * 3 // 4, h * 2 // 5)))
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
    App().run()
