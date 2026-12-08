import queue
import cv2
import numpy as np
import pygame
from openai import OpenAI
from flask import Flask, Response, jsonify, request
from threading import Lock, Thread
import os
import yaml

with open("config.yaml", encoding="utf-8") as f:
    config = yaml.safe_load(f)

llm_config = config["llm"]
web_config = config["web"]
display_config = config["display"]

PANEL_W = display_config["panel_width"]
HEIGHT = display_config["height"]
FONT_PATH = display_config["font_path"]
TOKEN_FONT_SIZE = display_config["font_size"]


TAILSCALE_IP = "100.92.86.53"
WEB_PORT = 5000

PANEL_W, HEIGHT = 1000, 800
WINDOW_W = PANEL_W * 2
FPS = 60

BG_COLOR = (0, 0, 0)  # Black
TEXT_COLORS = [
    (0, 255, 0),  # Green
]

FONT_PATH = "assets/M+CodeLat60NerdFontMono-Regular.ttf"
TOKEN_FONT_SIZE = 32

MARGIN_X = 10
TOP_MARGIN = 42
MARGIN_BOTTOM = 12
TOKEN_GAP = 7

cursor_visible = True
cursor_timer = 0
CURSOR_BLINK_MS = 500
CURSOR_WIDTH = 12
CURSOR_HEIGHT = 60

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
    screen = pygame.display.set_mode((PANEL_W, HEIGHT))
    pygame.display.set_caption("LLM Projection Mapping Preview")
    clock = pygame.time.Clock()



    token_font = make_font(TOKEN_FONT_SIZE)
    ui_font = pygame.font.SysFont("serif", 14)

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
    generation_lock = Lock()

    client = OpenAI(
        base_url=llm_config["base_url"],
        api_key=llm_config["api_key"] or "not needed"
    )

    app = Flask(__name__)

    @app.get("/")
    def home():
        return """
        <!doctype html>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>Prompt local model</title>

        <style>
        :root {
            color-scheme: dark;
            --green: #39ff14;
            --green-dim: #1ea80c;
            --white: #ffffff;
            --panel: #ffffff;
        }

        body {
            margin: 0;
            padding: 24px;
            background: var(--white);
            color: var(--green);
            font-family: "MS Plus Code Latin", monospace;
        }

        h2 {
            margin-top: 0;
            color: var(--green);
        }

        input, button {
            box-sizing: border-box;
            padding: 12px;
            border: 1px solid var(--green-dim);
            border-radius: 4px;
            background: var(--panel);
            color: var(--green);
            font: inherit;
        }

        input {
            width: 95%;
            margin-bottom: 10px;
        }

        input::placeholder {
            color: var(--green-dim);
        }

        button {
            cursor: pointer;
        }

        button:hover {
            background: var(--green);
            color: var(--white);
        }

        input:focus, button:focus-visible {
            outline: 2px solid var(--green);
            outline-offset: 2px;
        }

        #output {
            white-space: pre-wrap;
            color: var(--green);
        }
        </style>

        <h2>Prompt the model</h2>

        <form id="form">
        <input id="prompt" placeholder="Type a prompt" required>
        <button type="submit">Send</button>
        </form>

        <pre id="output" style="white-space:pre-wrap"></pre>
        <iframe
        id="preview"
        title="Generated website preview"
        sandbox="allow-scripts"
        style="display:none;width:100%;height:600px;border:1px solid #1ea80c;margin-top:16px;background:white">
        </iframe>
`
        <script>
            const form = document.getElementById("form");
            const input = document.getElementById("prompt");
            const output = document.getElementById("output");
            const preview = document.getElementById("preview");

            form.addEventListener("submit", async (event) => {
                event.preventDefault();

                output.textContent = "";
                preview.srcdoc = "";
                preview.style.display = "none";

                try {
                const response = await fetch("/generate", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ prompt: input.value })
                });

                if (!response.ok) {
                    output.textContent = await response.text();
                    return;
                }

                if (!response.body) {
                    output.textContent = "The server returned no response body.";
                    return;
                }

                const reader = response.body.getReader();
                const decoder = new TextDecoder();

                while (true) {
                    const { value, done } = await reader.read();
                    if (done) break;
                    output.textContent += decoder.decode(value, { stream: true });
                    window.scrollTo(0, document.documentElement.scrollHeight);

                }

                output.textContent += decoder.decode();
                window.scrollTo(0, document.documentElement.scrollHeight);

                const html = output.textContent.trim();
                const page = html
                    .replace(/^```(?:html)?\s*/i, "")
                    .replace(/\s*```$/, "");

                if (/<html[\s>]|<!doctype html/i.test(page)) {
                    preview.srcdoc = page;
                    preview.style.display = "block";
                }
                } catch (error) {
                output.textContent = `Request failed: ${error.message}`;
                }
            });
            </script>
        """


    @app.post("/generate")
    def generate():
        data = request.get_json(silent=True) or {}
        prompt = data.get("prompt", "").strip()

        if not prompt:
            return "Enter a prompt.", 400

        if not generation_lock.acquire(blocking=False):
            return "A response is already being generated.", 409

        incoming_text.put(("start", None))

        def stream_reply():
            try:
                response = client.chat.completions.create(
                    model=llm_config["model"],
                    messages=[{"role": "user", "content": prompt}],
                    stream=True,
                )

                for chunk in response:
                    if chunk.choices:
                        text = chunk.choices[0].delta.content
                        if text:
                            incoming_text.put(("text", text))
                            yield text

            except Exception as exc:
                error_text = f"\n[Model error: {exc}]"
                incoming_text.put(("text", error_text))
                yield error_text

            finally:
                incoming_text.put(("end", None))
                generation_lock.release()

        return Response(
            stream_reply(),
            mimetype="text/plain",
            headers={"Cache-Control": "no-cache"},
        )

    Thread(
        target=lambda: app.run(
            host=web_config["host"],
            port=web_config["port"],
            threaded=True,
            use_reloader=False,
        ),
        daemon=True,
    ).start()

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
            for surface, x, y, label in tokens:
                new_y = y - line_height
                if new_y + surface.get_height() > TOP_MARGIN:
                    moved_tokens.append((surface, x, new_y, label))
            tokens = moved_tokens
            current_row = visible_rows - 1

        cursor_x = MARGIN_X

    def add_text_token(label):
        nonlocal cursor_x

        if not label:
            return

        if cursor_x + token_font.size(label)[0] > PANEL_W - MARGIN_X:
            start_next_row()

        # Recolor the previous latest word to the regular text color.
        if tokens:
            _, old_x, old_y, old_label = tokens[-1]
            tokens[-1] = (
                token_font.render(old_label, True, TEXT_COLORS[0]),
                old_x,
                old_y,
                old_label,
            )

        text_surface = token_font.render(label, True, (255, 255, 255))
        y = TOP_MARGIN + current_row * line_height
        tokens.append((text_surface, cursor_x, y, label))
        cursor_x += text_surface.get_width() + TOKEN_GAP
    
    print("C: calibrate  R reset  Esc/q quit")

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

            elif event.type == pygame.MOUSEBUTTONDOWN and calibrating:
                x, y = event.pos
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
                kind, value = incoming_text.get_nowait()
            except queue.Empty:
                break

            if kind == "start":
                text_buffer = ""
                stream_finished = False

            elif kind == "text":
                text_buffer += value

                words = text_buffer.split()
                if len(words) > 1:
                    for word in words[:-1]:
                        add_text_token(word)
                    text_buffer = words[-1]

            elif kind == "end":
                for word in text_buffer.split():
                    add_text_token(word)
                text_buffer = ""
                stream_finished = True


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
        for text_surface, x, y, _label in tokens:
            scene.blit(text_surface, (x, y))

        cursor_visible = (pygame.time.get_ticks() // 500) % 2 == 0
        if cursor_visible:
            cursor_y = TOP_MARGIN + current_row * line_height
            pygame.draw.rect(
                scene,
                TEXT_COLORS[0],
                (
                    cursor_x,
                    cursor_y,
                    8,
                    token_font.get_linesize(),
                ),
            )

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

        screen.blit(bgr_to_surface(warped), (0, 0))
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

