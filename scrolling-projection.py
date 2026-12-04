import queue
import threading

import cv2
import numpy as np
import pygame
from openai import OpenAI

# Each panel is 500 x 600; the full window is 1000 x 600.
PANEL_W, HEIGHT = 500, 600
WINDOW_W = PANEL_W * 2
FPS = 60

BG_COLOR = (0, 0, 0)  # Black
TEXT_COLORS = [
    (0, 255, 0),  # Green
]

FONT_PATH = "assets/MPLUSCodeLatin-VariableFont_wdth,wght.ttf"
TOKEN_FONT_SIZE = 16

MARGIN_X = 10
TOP_MARGIN = 42
MARGIN_BOTTOM = 12
TOKEN_GAP = 7

PROMPT = "Write a 500 words long summary of the plot of Terminator 2."

# Right-panel calibration points, in this order:
# top-left, top-right, bottom-right, bottom-left.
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


def make_font(size):
    try:
        return pygame.font.Font(FONT_PATH, size)
    except (FileNotFoundError, OSError):
        print(f"Font not found at {FONT_PATH}; using a system monospace font.")
        return pygame.font.SysFont("monospace", size)


def main():
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_W, HEIGHT))
    pygame.display.set_caption("LLM Projection Mapping Preview")
    clock = pygame.time.Clock()

    token_font = make_font(TOKEN_FONT_SIZE)
    ui_font = pygame.font.SysFont("sans-serif", 14)

    scene = pygame.Surface((PANEL_W, HEIGHT))
    line_height = token_font.get_linesize() + 4
    visible_rows = max(
        1, (HEIGHT - TOP_MARGIN - MARGIN_BOTTOM) // line_height
    )

    # Each entry is (rendered_surface, x, y).
    tokens = []
    current_row = 0
    cursor_x = MARGIN_X

    incoming_text = queue.Queue()
    text_buffer = ""
    stream_finished = False

    destination = DEFAULT_DESTINATION.copy()
    calibrating = False
    picked_points = []

    def start_next_row():
        nonlocal current_row, cursor_x, tokens

        if current_row < visible_rows - 1:
            current_row += 1
        else:
            # Move existing text up one row.
            moved_tokens = []
            for surface, x, y in tokens:
                new_y = y - line_height
                if new_y + surface.get_height() > TOP_MARGIN:
                    moved_tokens.append((surface, x, new_y))
            tokens = moved_tokens
            current_row = visible_rows - 1

        cursor_x = MARGIN_X

    def add_text_token(label):
        nonlocal cursor_x

        if not label:
            return

        text_surface = token_font.render(
            label, True, TEXT_COLORS[0]
        )

        if cursor_x + text_surface.get_width() > PANEL_W - MARGIN_X:
            start_next_row()

        y = TOP_MARGIN + current_row * line_height
        tokens.append((text_surface, cursor_x, y))
        cursor_x += text_surface.get_width() + TOKEN_GAP

    def stream_model_reply():
        """Read Ollama's OpenAI-compatible streaming response in a worker."""
        try:
            client = OpenAI(
                base_url="http://127.0.0.1:11434/v1",
                api_key="ollama",  # Ollama accepts a placeholder locally.
            )

            response = client.chat.completions.create(
                model="qwen2.5:0.5b",
                messages=[{"role": "user", "content": PROMPT}],
                stream=True,
            )

            for chunk in response:
                if not chunk.choices:
                    continue

                text = chunk.choices[0].delta.content
                if text:
                    incoming_text.put(text)

        except Exception as exc:
            incoming_text.put(f"[Connection error: {exc}]")
        finally:
            # Tells the Pygame loop the response is complete.
            incoming_text.put(None)

    # Start the model request without blocking Pygame's animation.
    threading.Thread(target=stream_model_reply, daemon=True).start()

    running = True
    while running:
        clock.tick(FPS)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif event.key == pygame.K_c:
                    calibrating = True
                    picked_points = []
                    print(
                        "Click 4 points on the RIGHT panel, clockwise "
                        "from top-left."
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
                # Convert full-window mouse coordinates to right-panel ones.
                x = event.pos[0] - PANEL_W
                y = event.pos[1]
                picked_points.append([x, y])
                print(f"Selected point {len(picked_points)}: ({x}, {y})")

                if len(picked_points) == 4:
                    destination = np.float32(picked_points)
                    picked_points = []
                    calibrating = False
                    print("Preview calibration set.")

        # Read all text chunks currently waiting in the queue.
        while True:
            try:
                chunk = incoming_text.get_nowait()
            except queue.Empty:
                break

            if chunk is None:
                stream_finished = True
                break

            text_buffer += chunk

        # Display complete words. Keep a possibly incomplete final word
        # until another chunk arrives; flush it when the stream finishes.
        words = text_buffer.split()

        if stream_finished:
            for word in words:
                add_text_token(word)
            text_buffer = ""
        elif len(words) > 1:
            for word in words[:-1]:
                add_text_token(word)
            text_buffer = words[-1]

        # Draw the original scrolling text on the left.
        scene.fill(BG_COLOR)
        for text_surface, x, y in tokens:
            scene.blit(text_surface, (x, y))

        status = "Streaming..." if not stream_finished else "Stream finished"
        hud = ui_font.render(
            f"{status} | C: calibrate  R: reset  Esc: quit",
            True,
            (201, 209, 217),
        )
        scene.blit(hud, (MARGIN_X, 10))

        # Perspective-warp the original panel for the right preview.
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

        # Mark points as they are being selected.
        for i, (x, y) in enumerate(picked_points):
            cv2.circle(warped, (x, y), 9, (0, 255, 255), -1)
            cv2.putText(
                warped,
                str(i + 1),
                (x + 12, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 255),
                2,
            )

        screen.blit(scene, (0, 0))
        screen.blit(bgr_to_surface(warped), (PANEL_W, 0))
        pygame.draw.line(
            screen,
            (220, 220, 220),
            (PANEL_W, 0),
            (PANEL_W, HEIGHT),
            2,
        )
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()

