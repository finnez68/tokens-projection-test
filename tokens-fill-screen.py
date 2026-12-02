import random
import pygame

WIDTH, HEIGHT = 1000, 600
FPS = 60
BG_COLOR = (13, 17, 23)
TEXT_COLORS = [
    (245, 245, 245),
    (220, 220, 220),
    (192, 192, 192),
    (169, 169, 169),
    (139, 148, 158),
]
SAMPLE_TOKENS = [
    "the", "and", "data", "01", "fn()", "->",
    "null", "true", "str", "int", "AI", "tok", "FBR",
]

MARGIN_X = 18
TOP_MARGIN = 42
MARGIN_BOTTOM = 12
TOKEN_GAP = 10


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Top-Down Scrolling Token Stream")
    clock = pygame.time.Clock()

    token_font = pygame.font.SysFont("monospace", 16)
    ui_font = pygame.font.SysFont("sans-serif", 16)

    line_height = token_font.get_linesize() + 5
    visible_rows = max(
        1,
        (HEIGHT - TOP_MARGIN - MARGIN_BOTTOM) // line_height
    )

    # Each entry is (rendered_surface, x, y).
    tokens = []

    tokens_per_second = 30.0
    spawn_accumulator = 0.0

    # Row 0 is at the top; row numbers increase downward.
    current_row = 0
    cursor_x = MARGIN_X

    def start_next_row():
        nonlocal current_row, cursor_x, tokens

        if current_row < visible_rows - 1:
            current_row += 1
        else:
            # Screen is full: scroll existing tokens up one row.
            moved_tokens = []
            for surface, x, y in tokens:
                new_y = y - line_height
                if new_y + surface.get_height() > TOP_MARGIN:
                    moved_tokens.append((surface, x, new_y))
            tokens = moved_tokens

            # Continue on a fresh row at the bottom.
            current_row = visible_rows - 1

        cursor_x = MARGIN_X

    def add_token():
        nonlocal cursor_x

        label = random.choice(SAMPLE_TOKENS)
        color = random.choice(TEXT_COLORS)
        surface = token_font.render(label, True, color)

        if cursor_x + surface.get_width() > WIDTH - MARGIN_X:
            start_next_row()

        y = TOP_MARGIN + current_row * line_height
        tokens.append((surface, cursor_x, y))
        cursor_x += surface.get_width() + TOKEN_GAP

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP:
                    tokens_per_second = min(150.0, tokens_per_second + 5.0)
                elif event.key == pygame.K_DOWN:
                    tokens_per_second = max(1.0, tokens_per_second - 5.0)
                elif event.key == pygame.K_SPACE:
                    for _ in range(40):
                        add_token()

        spawn_accumulator += tokens_per_second * dt
        while spawn_accumulator >= 1.0:
            add_token()
            spawn_accumulator -= 1.0

        screen.fill(BG_COLOR)

        for surface, x, y in tokens:
            screen.blit(surface, (x, y))

        hud = ui_font.render(
            f"Rate: {int(tokens_per_second)} tokens/sec  [UP / DOWN]    "
            "Press [SPACE] for a burst",
            True,
            (201, 209, 217),
        )
        screen.blit(hud, (MARGIN_X, 10))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()

