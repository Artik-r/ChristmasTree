
import os
import time
import numpy as np

# Character-based terminal resolution
WIDTH = 110
HEIGHT = 42
CENTER = WIDTH // 2

rng = np.random.default_rng(42)

Y, X = np.mgrid[0:HEIGHT, 0:WIDTH]
Y = Y.astype(float)
X = X.astype(float)

# Background stars
STAR_X = rng.integers(0, WIDTH, 160)
STAR_Y = rng.integers(0, HEIGHT, 160)
STAR_PHASE = rng.uniform(0, 6.28, 160)

# Snow particles
SNOW_X = rng.uniform(0, WIDTH, 180)
SNOW_Y = rng.uniform(0, HEIGHT, 180)
SNOW_SPEED = rng.uniform(1.0, 5.0, 180)

# Decorations
LIGHTS = []
ORNAMENTS = []

for _ in range(75):
    py = rng.uniform(9, 34)
    u = (py - 5) / 31
    half = 2 + 23 * u
    px = CENTER + rng.uniform(-half * 0.75, half * 0.75)
    LIGHTS.append((px, py, rng.uniform(0, 6.28)))

for _ in range(18):
    py = rng.uniform(12, 34)
    u = (py - 5) / 31
    half = 2 + 23 * u
    px = CENTER + rng.uniform(-half * 0.72, half * 0.72)
    ORNAMENTS.append((px, py))


def add_glow(image, px, py, color, strength=20, radius=1.5):
    """Add restrained light without washing out the foliage."""
    distance = (X - px) ** 2 + (Y - py) ** 2
    effect = np.exp(-distance / (2 * radius ** 2)) * strength

    for channel in range(3):
        image[:, :, channel] += effect * color[channel] / 255.0


def create_frame(t):
    image = np.zeros((HEIGHT, WIDTH, 3), dtype=float)
    chars = np.full((HEIGHT, WIDTH), " ", dtype="<U1")

    # Midnight background
    image[:, :, :] = [3, 5, 13]

    # Background stars
    star_pulse = 0.45 + 0.55 * (
        0.5 + 0.5 * np.sin(t * 2.2 + STAR_PHASE)
    )

    for sx, sy, pulse in zip(STAR_X, STAR_Y, star_pulse):
        x, y = int(sx), int(sy)
        image[y, x] = [95 * pulse, 120 * pulse, 170 * pulse]
        chars[y, x] = "." if pulse < 0.65 else "*"

    # Tree gradually grows
    growth = np.clip(t / 4.0, 0, 1)

    top = 5
    bottom = 36
    current_bottom = top + (bottom - top) * growth

    u = np.clip((Y - top) / (bottom - top), 0, 1)

    # Layered, slightly irregular branches
    half_width = 2 + 24 * u
    branch_edge = half_width * (
        0.91 + 0.09 * np.sin(Y * 1.5)
    )

    tree = (
        (Y >= top) &
        (Y <= current_bottom) &
        (np.abs(X - CENTER) <= branch_edge)
    )

    # Detailed foliage texture
    texture = (
        0.5
        + 0.22 * np.sin(X * 2.1 + Y * 1.7)
        + 0.16 * np.cos(X * 3.7 - Y * 2.4)
        + 0.12 * np.sin(X * 5.2 + Y * 3.1)
    )

    green = np.clip(95 + texture * 48 - u * 35, 45, 145)

    foliage = np.zeros_like(image)
    foliage[:, :, 0] = 5 + texture * 9
    foliage[:, :, 1] = green
    foliage[:, :, 2] = 12 + texture * 15

    image[tree] = foliage[tree]

    # Character texture inside the tree
    foliage_chars = np.where(
        texture > 0.70, "*",
        np.where(
            texture > 0.57, "+",
            np.where(texture > 0.43, ":", ".")
        )
    )

    chars[tree] = foliage_chars[tree]

    # Darker branch shadows
    shadows = tree & (np.sin(Y * 2.0 + X * 0.35) > 0.82)
    image[shadows, 1] *= 0.65
    chars[shadows] = ";"

    # Golden garland
    garland_line = np.abs(
        (X - CENTER) - 12 * np.sin((Y - top) * 0.42)
    ) < 0.48

    garland = tree & garland_line
    image[garland] += [32, 21, 4]
    chars[garland] = "."

    # Soft, warm lights
    for px, py, phase in LIGHTS:
        if py > current_bottom:
            continue

        pulse = 0.45 + 0.55 * (
            0.5 + 0.5 * np.sin(t * 4.0 + phase)
        )

        add_glow(
            image, px, py,
            [255, 190, 95],
            strength=13 * pulse,
            radius=1.25
        )

        ix, iy = int(px), int(py)

        if 0 <= ix < WIDTH and 0 <= iy < HEIGHT:
            image[iy, ix] = [
                255,
                175 + 65 * pulse,
                75 + 90 * pulse
            ]
            chars[iy, ix] = "*"

    # Red and golden ornaments
    for index, (px, py) in enumerate(ORNAMENTS):
        if py > current_bottom:
            continue

        ix, iy = int(px), int(py)

        if 0 <= ix < WIDTH and 0 <= iy < HEIGHT:
            if index % 2 == 0:
                color = [235, 35, 50]
            else:
                color = [255, 185, 45]

            add_glow(image, px, py, color, 10, 1.1)
            image[iy, ix] = color
            chars[iy, ix] = "o"

    # Tree trunk
    trunk = (
        (Y >= 36) &
        (Y <= 40) &
        (np.abs(X - CENTER) <= 2)
    )

    image[trunk] = [125, 75, 40]
    chars[trunk] = "|"

    # Five-point glowing star
    dx = X - CENTER
    dy = Y - 3
    radius = np.sqrt(dx ** 2 + dy ** 2)
    angle = np.arctan2(dy, dx)

    star_edge = 1.5 + 0.8 * np.cos(5 * angle)
    star = radius < star_edge

    add_glow(image, CENTER, 3, [255, 195, 75], 35, 2.0)

    image[star] = [255, 215, 105]
    chars[star] = "*"

    # Falling snow
    snow_y = (SNOW_Y + t * SNOW_SPEED) % HEIGHT
    snow_x = (
        SNOW_X + 1.4 * np.sin(t + SNOW_Y)
    ) % WIDTH

    for sx, sy in zip(snow_x, snow_y):
        ix, iy = int(sx), int(sy)

        if 0 <= ix < WIDTH and 0 <= iy < HEIGHT:
            image[iy, ix] = [155, 180, 225]
            chars[iy, ix] = "."

    return chars, np.clip(image, 0, 255).astype(np.uint8)


def export(frame):
    """Render individual coloured text characters."""
    chars, image = frame
    output = []

    for row in range(HEIGHT):
        for col in range(WIDTH):
            char = chars[row, col]

            if char == " ":
                output.append(" ")
                continue

            r, g, b = image[row, col]

            output.append(
                f"\033[38;2;{r};{g};{b}m{char}"
            )

        output.append("\033[0m\n")

    print("".join(output), end="", flush=True)


def play(duration=20, fps=24):
    """Play the Christmas tree animation."""
    start = time.perf_counter()
    next_frame = start

    os.system("")

    print("\033[2J\033[H\033[?25l", end="", flush=True)

    try:
        while True:
            t = time.perf_counter() - start

            if t >= duration:
                break

            frame = create_frame(t)

            print("\033[H", end="", flush=True)
            export(frame)

            next_frame += 1 / fps
            delay = next_frame - time.perf_counter()

            if delay > 0:
                time.sleep(delay)

    except KeyboardInterrupt:
        pass

    finally:
        print("\033[0m\033[?25h", flush=True)
        print("\nMerry Christmas! 🎄")
