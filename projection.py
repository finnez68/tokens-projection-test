import cv2
import numpy as np
import pygame

WIDTH, HEIGHT = 1000, 700  # Use a size that fits your screen.
screen = pygame.display.set_mode((WIDTH, HEIGHT))

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
pygame.display.set_caption("Projection")

# Face corners: top-left, top-right, bottom-right, bottom-left.
destination = np.float32([
    [250, 100],
    [750, 100],
    [850, 600],
    [150, 600],
])


calibrating = False
picked_points = []
clock = pygame.time.Clock()


def draw_scene(surface):
    """Replace this example with your own Pygame visuals."""
    surface.fill((0, 0, 0))
    colors = [(25, 70, 180), (170, 30, 90), (20, 150, 100)]
    band_height = HEIGHT // len(colors)

    for i, color in enumerate(colors):
        pygame.draw.rect(surface, color, (0, i * band_height, WIDTH, band_height))

    font = pygame.font.Font(None, 100)
    text = font.render("OBELISK", True, (255, 255, 255))
    surface.blit(text, text.get_rect(center=(WIDTH // 2, HEIGHT // 2)))


def numpy_to_surface(image):
    """Convert an OpenCV BGR image to a Pygame surface."""
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    return pygame.surfarray.make_surface(np.transpose(rgb, (1, 0, 2)))


running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_q):
                running = False
            elif event.key == pygame.K_c:
                calibrating = True
                picked_points = []
                print("Click top-left, top-right, bottom-right, bottom-left.")

        elif event.type == pygame.MOUSEBUTTONDOWN and calibrating:
            picked_points.append(list(event.pos))
            print(f"Selected point {len(picked_points)}: {event.pos}")

            if len(picked_points) == 4:
                destination = np.float32(picked_points)
                picked_points = []
                calibrating = False
                print("Calibration set. Press C to recalibrate.")

    scene = pygame.Surface((WIDTH, HEIGHT))
    draw_scene(scene)

    # Convert the Pygame scene to an OpenCV image.
    rgb = pygame.surfarray.array3d(scene)
    rgb = np.transpose(rgb, (1, 0, 2))
    source = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)

    source_corners = np.float32([
        [0, 0],
        [WIDTH - 1, 0],
        [WIDTH - 1, HEIGHT - 1],
        [0, HEIGHT - 1],
    ])

    transform = cv2.getPerspectiveTransform(source_corners, destination)
    warped = cv2.warpPerspective(source, transform, (WIDTH, HEIGHT))

    # Show calibration clicks while choosing the four corners.
    for i, point in enumerate(picked_points):
        x, y = point
        cv2.circle(warped, (x, y), 12, (0, 255, 255), -1)
        cv2.putText(
            warped, str(i + 1), (x + 15, y),
            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2,
        )

    screen.blit(numpy_to_surface(warped), (0, 0))
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
