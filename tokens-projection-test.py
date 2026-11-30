import random
import math
import pygame

WIDTH, HEIGHT = 1000, 600
FPS = 60
BG_COLOR = (13, 17, 23)
COLORS = [
    (255, 255, 255),
    (245, 245, 245),
    (220, 220, 220),
    (211, 211, 211),
    (192, 192, 192),
    (169, 169, 169),
    (128, 128, 128),
    (105, 105, 105),
    (47, 47, 47),
    (0, 0, 0)
]
SAMPLE_TOKENS = ["the", "and", "data", "01", "fn()", "->", "null", "true", "str", "int", "AI", "tok", "FBR"]


class TokenParticle:
    def __init__(self, base_speed: float, is_burst: bool = False):
        self.x = WIDTH * 0.2 if is_burst else -20.0
        spread = 120 if is_burst else 250
        self.y = (HEIGHT / 2) + random.uniform(-spread / 2, spread / 2)
        
        self.vx = base_speed + random.uniform(-0.5, 1.5) + (random.uniform(0, 4) if is_burst else 0)
        self.vy = random.uniform(-1.5, 1.5) if is_burst else random.uniform(-0.3, 0.3)
        
        self.radius = random.randint(3, 6)
        self.color = random.choice(COLORS)
        self.label = random.choice(SAMPLE_TOKENS)
        self.show_label = random.random() > 0.65
        self.alpha = 255.0

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.y += math.sin(self.x * 0.01) * 0.3  # Gentle wave motion

        if self.x > WIDTH * 0.85:
            self.alpha -= 5.0

    def draw(self, surface: pygame.Surface, font: pygame.font.Font):
        if self.alpha <= 0:
            return

        alpha_int = max(0, int(self.alpha))
        
        # Draw glow + core on a temporary alpha surface
        glow_radius = self.radius * 3
        particle_surf = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
        
        # Outer soft glow
        pygame.draw.circle(
            particle_surf,
            (*self.color, int(alpha_int * 0.25)),
            (glow_radius, glow_radius),
            glow_radius,
        )
        # Inner bright core
        pygame.draw.circle(
            particle_surf,
            (*self.color, alpha_int),
            (glow_radius, glow_radius),
            self.radius,
        )
        surface.blit(particle_surf, (int(self.x - glow_radius), int(self.y - glow_radius)))

        # Optional token text label
        if self.show_label:
            text_surf = font.render(self.label, True, (139, 148, 158))
            text_surf.set_alpha(alpha_int)
            surface.blit(text_surf, (int(self.x + self.radius + 6), int(self.y - 6)))


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Token Particle Stream Simulation")
    clock = pygame.time.Clock()

    token_font = pygame.font.SysFont("monospace", 13)
    ui_font = pygame.font.SysFont("sans-serif", 16)

    # Semi-transparent overlay for motion trails
    trail_surface = pygame.Surface((WIDTH, HEIGHT))
    trail_surface.set_alpha(80)
    trail_surface.fill(BG_COLOR)

    particles = []
    tokens_per_second = 30.0
    base_speed = 4.0
    spawn_accumulator = 0.0

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0  # Delta time in seconds

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    # Simulate a sudden burst of 40 tokens
                    for _ in range(40):
                        particles.append(TokenParticle(base_speed, is_burst=True))
                elif event.key == pygame.K_UP:
                    tokens_per_second = min(150.0, tokens_per_second + 5.0)
                elif event.key == pygame.K_DOWN:
                    tokens_per_second = max(1.0, tokens_per_second - 5.0)
                elif event.key == pygame.K_RIGHT:
                    base_speed = min(15.0, base_speed + 0.5)
                elif event.key == pygame.K_LEFT:
                    base_speed = max(1.0, base_speed - 0.5)

        # Spawn tokens based on rate
        spawn_accumulator += tokens_per_second * dt
        while spawn_accumulator >= 1.0:
            particles.append(TokenParticle(base_speed))
            spawn_accumulator -= 1.0

        # Apply motion trail fade
        screen.blit(trail_surface, (0, 0))

        # Update and render particles
        for p in particles[:]:
            p.update()
            p.draw(screen, token_font)
            if p.x > WIDTH + 50 or p.alpha <= 0:
                particles.remove(p)

        # Draw HUD / Controls
        hud_lines = [
            f"Rate: {int(tokens_per_second)} tokens/sec  [UP / DOWN]",
            f"Speed: {base_speed:.1f} px/frame    [LEFT / RIGHT]",
            f"Active Particles: {len(particles)}",
            "Press [SPACE] for Token Burst",
        ]
        for idx, line in enumerate(hud_lines):
            hud_surf = ui_font.render(line, True, (201, 209, 217))
            screen.blit(hud_surf, (16, 16 + idx * 22))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()