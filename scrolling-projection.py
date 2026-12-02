import random
import cv2
import numpy as np
import pygame

# Each panel is 500 × 600, so the full window is 1000 × 600.
PANEL_W, HEIGHT = 500, 600
WINDOW_W = PANEL_W * 2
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

MARGIN_X = 10
TOP_MARGIN = 42
MARGIN_BOTTOM = 12
TOKEN_GAP = 7

DEFAULT_DESTINATION = np.float32([
    [120, 90],
    [380, 90],
    [450, 520],
    [50, 520],
])


def surface_to_bgr(surface):
    rgb = pygame.surfarray.array3d(surface)
    rgb = np.transpose(rgb, (1, 0, 2))
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def bgr_to_surface(image):
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    return pygame.surfarray.make_surface(np.transpose(rgb, (1, 0, 2)))


def main():
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_W, HEIGHT))
    pygame.display.set_caption("Scrolling Text — Original and Warped Preview")
    clock = pygame.time.Clock()

    token_font = pygame.font.SysFont("monospace", 12)
    ui_font = pygame.font.SysFont("sans-serif", 14)

    scene = pygame.Surface((PANEL_W, HEIGHT))
    line_height = token_font.get_linesize() + 4
    visible_rows = max(
        1, (HEIGHT - TOP_MARGIN - MARGIN_BOTTOM) // line_height
    )

    # Each entry is (rendered_surface, x, y).
    tokens = []
    tokens_per_second = 30.0
    spawn_accumulator = 0.0
    current_row = 0
    cursor_x = MARGIN_X

    destination = DEFAULT_DESTINATION.copy()
    calibrating = False
    picked_points = []

    def start_next_row():
        nonlocal current_row, cursor_x, tokens

        if current_row < visible_rows - 1:
            current_row += 1
        else:
            moved_tokens = []
            for surface, x, y in tokens:
                new_y = y - line_height
                if new_y + surface.get_height() > TOP_MARGIN:
                    moved_tokens.append((surface, x, new_y))
            tokens = moved_tokens
            current_row = visible_rows - 1

        cursor_x = MARGIN_X

    def add_token():
        nonlocal cursor_x

        label = random.choice(SAMPLE_TOKENS)
        color = random.choice(TEXT_COLORS)
        text_surface = token_font.render(label, True, color)

        if cursor_x + text_surface.get_width() > PANEL_W - MARGIN_X:
            start_next_row()

        y = TOP_MARGIN + current_row * line_height
        tokens.append((text_surface, cursor_x, y))
        cursor_x += text_surface.get_width() + TOKEN_GAP

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif event.key == pygame.K_UP:
                    tokens_per_second = min(150.0, tokens_per_second + 5.0)
                elif event.key == pygame.K_DOWN:
                    tokens_per_second = max(1.0, tokens_per_second - 5.0)
                elif event.key == pygame.K_SPACE:
                    for _ in range(40):
                        add_token()
                elif event.key == pygame.K_c:
                    calibrating = True
                    picked_points = []
                    print(
                        "Click 4 points on the RIGHT panel: "
                        "top-left, top-right, bottom-right, bottom-left."
                    )
                elif event.key == pygame.K_r:
                    destination = DEFAULT_DESTINATION.copy()
                    calibrating = False
                    picked_points = []
                    print("Preview shape reset.")

            elif (
                event.type == pygame.MOUSEBUTTONDOWN
                and calibrating
                and event.pos[0] >= PANEL_W
            ):
                # Convert full-window coordinates to right-panel coordinates.
                x = event.pos[0] - PANEL_W
                y = event.pos[1]
                picked_points.append([x, y])
                print(f"Selected point {len(picked_points)}: ({x}, {y})")

                if len(picked_points) == 4:
                    destination = np.float32(picked_points)
                    picked_points = []
                    calibrating = False
                    print("Preview calibration set.")

        spawn_accumulator += tokens_per_second * dt
        while spawn_accumulator >= 1.0:
            add_token()
            spawn_accumulator -= 1.0

        # Draw the original scrolling animation on the left.
        scene.fill(BG_COLOR)

        for text_surface, x, y in tokens:
            scene.blit(text_surface, (x, y))

        hud = ui_font.render(
            f"Rate: {int(tokens_per_second)} tokens/sec",
            True,
            (201, 209, 217),
        )
        scene.blit(hud, (MARGIN_X, 10))

        # Warp the original scene for the right-hand preview.
        source = surface_to_bgr(scene)
        source_corners = np.float32([
            [0, 0],
            [PANEL_W - 1, 0],
            [PANEL_W - 1, HEIGHT - 1],
            [0, HEIGHT - 1],
        ])
        transform = cv2.getPerspectiveTransform(
            source_corners, destination
        )
        warped = cv2.warpPerspective(
            source, transform, (PANEL_W, HEIGHT)
        )

        for i, (x, y) in enumerate(picked_points):
            cv2.circle(warped, (x, y), 9, (0, 255, 255), -1)
            cv2.putText(
                warped, str(i + 1), (x + 12, y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2,
            )

        # Put original and preview side by side.
        screen.blit(scene, (0, 0))
        screen.blit(bgr_to_surface(warped), (PANEL_W, 0))
        pygame.draw.line(
            screen, (220, 220, 220),
            (PANEL_W, 0), (PANEL_W, HEIGHT), 2,
        )

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
