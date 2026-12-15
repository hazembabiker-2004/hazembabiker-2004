#!/usr/bin/env python3
"""Render a seamless, self-playing contribution-defense animation for GitHub README."""
from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "contribution-flight.gif"
W, H = 900, 420
FPS, DURATION = 16, 12.0
FRAMES = int(FPS * DURATION)
BG_TOP = (5, 12, 22)
BG_BOTTOM = (8, 23, 34)
CELL_COLORS = [
    (18, 37, 47),
    (15, 80, 60),
    (16, 128, 76),
    (31, 179, 93),
    (92, 238, 142),
]
ROWS, COLS = 7, 18
CELL_W, CELL_H = 21, 18
STEP_X, STEP_Y = 31, 25
GRID_X = (W - ((COLS - 1) * STEP_X + CELL_W)) // 2
GRID_Y = 95
SHOTS = 30
SHOT_PERIOD = DURATION / SHOTS
PROJECTILE_SPEED = 880.0
RESPAWN_AFTER_HIT = 1.05

random.seed(2004)
STARS = [
    (random.randrange(W), random.randrange(H), random.choice((0.2, 0.35, 0.55, 0.8)), random.randrange(20, 70))
    for _ in range(115)
]
LEVELS = [
    [random.choices(range(5), weights=(0.22, 0.25, 0.24, 0.19, 0.10))[0] for _ in range(COLS)]
    for _ in range(ROWS)
]

FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_SMALL = ImageFont.truetype(FONT_BOLD, 11)
FONT_TINY = ImageFont.truetype(FONT_REG, 9)
JET_ART = ROOT / "assets" / "fighter-jet-sprite.png"


def make_background() -> Image.Image:
    image = Image.new("RGB", (W, H))
    pixels = image.load()
    for y in range(H):
        u = y / (H - 1)
        color = tuple(round(BG_TOP[i] * (1 - u) + BG_BOTTOM[i] * u) for i in range(3))
        for x in range(W):
            pixels[x, y] = color
    return image


BACKGROUND = make_background()


def plane_position(t: float) -> tuple[float, float]:
    p = (t % DURATION) / DURATION
    x = W * 0.5 + 319 * math.sin(math.tau * 2 * p)
    y = 344 + 31 * math.sin(math.tau * 3 * p + 0.75) + 7 * math.sin(math.tau * 5 * p)
    return x, y


def make_jet() -> Image.Image:
    if JET_ART.is_file():
        artwork = Image.open(JET_ART).convert("RGBA")
        bounds = artwork.getchannel("A").getbbox()
        if bounds:
            artwork = artwork.crop(bounds)
        target_height = 126
        target_width = max(1, round(artwork.width * target_height / artwork.height))
        return artwork.resize((target_width, target_height), Image.Resampling.LANCZOS)
    sprite = Image.new("RGBA", (112, 136), (0, 0, 0, 0))
    d = ImageDraw.Draw(sprite, "RGBA")
    # Engine glow and hot exhaust, behind the airframe.
    d.ellipse((39, 92, 73, 132), fill=(36, 197, 218, 35))
    d.polygon([(46, 103), (56, 134), (66, 103)], fill=(42, 207, 228, 150))
    d.polygon([(50, 103), (56, 126), (62, 103)], fill=(216, 254, 255, 220))
    # Swept wings and tail planes.
    d.polygon([(49, 47), (9, 73), (14, 81), (47, 72), (56, 62)], fill=(57, 120, 153, 255))
    d.polygon([(63, 47), (103, 73), (98, 81), (65, 72), (56, 62)], fill=(81, 159, 187, 255))
    d.polygon([(48, 83), (27, 100), (35, 102), (53, 94)], fill=(51, 111, 143, 255))
    d.polygon([(64, 83), (85, 100), (77, 102), (59, 94)], fill=(73, 143, 169, 255))
    # Main fuselage, with shaded facets and a sharp nose.
    d.polygon([(56, 7), (63, 31), (64, 77), (76, 104), (71, 111), (56, 102), (41, 111), (36, 104), (48, 77), (49, 31)], fill=(118, 183, 201, 255))
    d.polygon([(56, 8), (62, 32), (59, 79), (56, 96), (50, 78), (50, 31)], fill=(185, 222, 228, 255))
    d.polygon([(62, 34), (64, 77), (76, 104), (70, 108), (59, 85), (59, 42)], fill=(65, 122, 151, 255))
    # Canopy and small airframe details.
    d.polygon([(56, 26), (62, 39), (61, 54), (56, 60), (51, 53), (50, 39)], fill=(18, 57, 83, 255))
    d.polygon([(56, 29), (60, 40), (59, 49), (56, 52), (53, 48), (53, 39)], fill=(82, 219, 232, 235))
    d.line((16, 77, 45, 69), fill=(182, 231, 237, 180), width=2)
    d.line((96, 77, 67, 69), fill=(204, 247, 248, 180), width=2)
    d.line((56, 64, 56, 91), fill=(218, 246, 246, 150), width=1)
    # Twin engine ports.
    d.ellipse((43, 101, 52, 108), fill=(16, 37, 54, 255))
    d.ellipse((60, 101, 69, 108), fill=(16, 37, 54, 255))
    d.ellipse((45, 102, 50, 106), fill=(90, 228, 239, 245))
    d.ellipse((62, 102, 67, 106), fill=(90, 228, 239, 245))
    return sprite


JET = make_jet()


def target_list() -> list[tuple[int, int, int, float, float]]:
    targets = []
    for row in range(ROWS):
        for col in range(COLS):
            if LEVELS[row][col] > 0:
                x = GRID_X + col * STEP_X + CELL_W / 2
                y = GRID_Y + row * STEP_Y + CELL_H / 2
                targets.append((row, col, row * COLS + col, x, y))
    return targets


TARGETS = target_list()
SHOT_TARGETS = [TARGETS[int(shot * len(TARGETS) / SHOTS)] for shot in range(SHOTS)]


def draw_projectile(draw: ImageDraw.ImageDraw, x: float, y: float, ux: float, uy: float) -> None:
    # A compact, pointed round with a soft halo; deliberately no continuous tracer.
    px, py = -uy, ux
    draw.ellipse((x - 8, y - 8, x + 8, y + 8), fill=(80, 244, 200, 32))
    shape = [
        (x + ux * 7, y + uy * 7),
        (x + ux * 2 + px * 2.4, y + uy * 2 + py * 2.4),
        (x - ux * 6 + px * 1.8, y - uy * 6 + py * 1.8),
        (x - ux * 6 - px * 1.8, y - uy * 6 - py * 1.8),
        (x + ux * 2 - px * 2.4, y + uy * 2 - py * 2.4),
    ]
    draw.polygon(shape, fill=(143, 255, 216, 255))
    draw.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(246, 255, 249, 255))


def shot_geometry(shot: int) -> tuple[float, float, float, float, float]:
    launch_t = shot * SHOT_PERIOD
    sx, sy = plane_position(launch_t)
    target = SHOT_TARGETS[shot]
    tx, ty = target[3], target[4]
    dx, dy = tx - sx, ty - (sy - 48)
    distance = math.hypot(dx, dy)
    flight = distance / PROJECTILE_SPEED
    ux, uy = dx / distance, dy / distance
    return sx, sy - 47, ux, uy, flight


SHOT_GEOMETRY = [shot_geometry(i) for i in range(SHOTS)]
HIT_TIMES = []
for shot, target in enumerate(SHOT_TARGETS):
    *_, flight = SHOT_GEOMETRY[shot]
    HIT_TIMES.append((target[2], (shot * SHOT_PERIOD + flight) % DURATION, target[3], target[4], shot))


def draw_grid(image: Image.Image, t: float) -> None:
    d = ImageDraw.Draw(image, "RGBA")
    # Glass-like board and understated scan lines.
    d.rounded_rectangle((104, 52, W - 104, 276), radius=20, fill=(7, 21, 32, 214), outline=(60, 133, 145, 130), width=1)
    d.rounded_rectangle((111, 59, W - 111, 269), radius=16, outline=(21, 78, 91, 75), width=1)
    d.line((125, 80, W - 125, 80), fill=(39, 100, 109, 90), width=1)
    # Minimal cockpit-style readouts, with no explanatory copy.
    d.text((130, 64), "CONTRIBUTION GRID", font=FONT_SMALL, fill=(143, 201, 208, 210))
    d.text((W - 204, 64), "AUTO  /  ACTIVE", font=FONT_TINY, fill=(98, 219, 157, 235))
    # Moving sweep glow above the cells.
    sweep_phase = 0.5 - 0.5 * math.cos(math.tau * 2 * t / DURATION)
    sweep_x = 129 + sweep_phase * (W - 258)
    d.line((sweep_x, 83, sweep_x, 255), fill=(75, 210, 190, 18), width=14)
    d.line((sweep_x, 83, sweep_x, 255), fill=(95, 227, 205, 70), width=1)
    # Low-level board grid texture.
    for x in range(125, W - 124, 34):
        d.line((x, 84, x, 255), fill=(29, 77, 88, 24), width=1)
    for y in range(91, 259, 22):
        d.line((124, y, W - 124, y), fill=(29, 77, 88, 19), width=1)

    for row in range(ROWS):
        for col in range(COLS):
            level = LEVELS[row][col]
            x = GRID_X + col * STEP_X
            y = GRID_Y + row * STEP_Y
            center_x, center_y = x + CELL_W / 2, y + CELL_H / 2
            hits = [hit for hit in HIT_TIMES if hit[0] == row * COLS + col]
            age = min(((t - hit[1]) % DURATION for hit in hits), default=DURATION)
            if age < RESPAWN_AFTER_HIT:
                # A hit clears the tile; a quick flare marks the exact impact.
                if age < 0.42:
                    impact = 1 - age / 0.42
                    radius = 5 + (1 - impact) * 26
                    alpha = int(210 * impact)
                    d.ellipse((center_x - radius, center_y - radius, center_x + radius, center_y + radius), outline=(121, 255, 184, alpha), width=2)
                    d.ellipse((center_x - 4, center_y - 4, center_x + 4, center_y + 4), fill=(222, 255, 231, alpha))
                    seed = row * 41 + col * 19
                    for p in range(7):
                        angle = seed * 0.073 + p * math.tau / 7
                        dist = 8 + (1 - impact) * 19
                        px, py = center_x + math.cos(angle) * dist, center_y + math.sin(angle) * dist
                        r = max(1, int(2 * impact))
                        d.ellipse((px - r, py - r, px + r, py + r), fill=(112, 247, 172, alpha))
                continue
            # Cells quietly pulse at different phases; their fill level stays legible.
            pulse = 0.5 + 0.5 * math.sin(math.tau * 3 * t / DURATION + row * 0.8 + col * 0.43)
            base = CELL_COLORS[level]
            alpha = 172 + int(pulse * 72)
            d.rounded_rectangle((x - 4, y - 4, x + CELL_W + 4, y + CELL_H + 4), radius=7, fill=(base[0], base[1], base[2], 15 + int(pulse * 17)))
            d.rounded_rectangle((x, y, x + CELL_W, y + CELL_H), radius=5, fill=(*base, alpha), outline=(121, 235, 174, 36 + int(pulse * 35)), width=1)
            if level >= 3:
                d.ellipse((center_x - 2, center_y - 2, center_x + 2, center_y + 2), fill=(206, 255, 224, 125))


def draw_bullets(image: Image.Image, t: float) -> None:
    d = ImageDraw.Draw(image, "RGBA")
    for shot, (sx, sy, ux, uy, flight) in enumerate(SHOT_GEOMETRY):
        launch = shot * SHOT_PERIOD
        elapsed = (t - launch) % DURATION
        if elapsed < 0 or elapsed >= flight:
            continue
        px = sx + ux * PROJECTILE_SPEED * elapsed
        py = sy + uy * PROJECTILE_SPEED * elapsed
        # Discrete luminous rounds only: no beam, streak or continuous tracer.
        draw_projectile(d, px, py, ux, uy)


def draw_plane(image: Image.Image, t: float) -> None:
    px, py = plane_position(t)
    # Ease the nose between targets so the aircraft banks smoothly instead of snapping.
    slot = (t % DURATION) / SHOT_PERIOD
    shot = int(slot) % SHOTS
    next_shot = (shot + 1) % SHOTS
    blend = slot - int(slot)
    a_target = SHOT_TARGETS[shot]
    b_target = SHOT_TARGETS[next_shot]
    a0 = math.atan2(a_target[4] - (py - 48), a_target[3] - px)
    a1 = math.atan2(b_target[4] - (py - 48), b_target[3] - px)
    delta = (a1 - a0 + math.pi) % math.tau - math.pi
    aim_angle_rad = a0 + delta * blend
    aim_angle = math.degrees(aim_angle_rad)
    rotation = -(aim_angle + 90)
    sprite = JET.rotate(rotation, resample=Image.Resampling.BICUBIC, expand=True)
    # Soft turquoise exhaust aura behind the moving fighter.
    aura = Image.new("RGBA", (130, 130), (0, 0, 0, 0))
    ad = ImageDraw.Draw(aura, "RGBA")
    pulse = 0.5 + 0.5 * math.sin(math.tau * 5 * t / DURATION)
    ad.ellipse((50, 43, 80, 99), fill=(42, 223, 232, int(24 + pulse * 22)))
    aura = aura.filter(ImageFilter.GaussianBlur(11))
    image.alpha_composite(aura, (int(px - 65), int(py - 65)))
    image.alpha_composite(sprite, (int(px - sprite.width / 2), int(py - sprite.height / 2)))
    # Nose-mounted muzzle glint, in front of the airframe.
    nose_x = px + math.cos(math.radians(aim_angle)) * 51
    nose_y = py + math.sin(math.radians(aim_angle)) * 51
    d = ImageDraw.Draw(image, "RGBA")
    d.ellipse((nose_x - 4, nose_y - 4, nose_x + 4, nose_y + 4), fill=(154, 255, 225, 120))


def make_frame(index: int) -> Image.Image:
    t = index / FPS
    image = BACKGROUND.copy().convert("RGBA")
    d = ImageDraw.Draw(image, "RGBA")
    # Deep atmospheric haze and a distant horizon.
    haze = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    haze_draw = ImageDraw.Draw(haze, "RGBA")
    haze_draw.ellipse((130, 266, 790, 448), fill=(10, 113, 112, 40))
    image.alpha_composite(haze.filter(ImageFilter.GaussianBlur(48)))
    d = ImageDraw.Draw(image, "RGBA")
    d.line((34, 302, W - 34, 302), fill=(57, 128, 136, 46), width=1)
    for sx, sy, speed, phase in STARS:
        x = (sx - (t / DURATION) * W * speed) % W
        twinkle = int(70 + 95 * (0.5 + 0.5 * math.sin(math.tau * 4 * t / DURATION + phase)))
        r = 1 if speed < 0.55 else 2
        d.ellipse((x, sy, x + r, sy + r), fill=(155, 208, 222, twinkle))
    # Subtle framing and drifting particles.
    d.rounded_rectangle((17, 16, W - 17, H - 16), radius=24, outline=(45, 91, 109, 110), width=1)
    d.line((31, 35, 86, 35), fill=(69, 187, 173, 155), width=2)
    d.line((W - 86, H - 35, W - 31, H - 35), fill=(69, 187, 173, 155), width=2)

    draw_grid(image, t)
    draw_bullets(image, t)
    draw_plane(image, t)
    return image.convert("RGB")


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    frames = [make_frame(i) for i in range(FRAMES)]
    # A shared palette and infinite loop keep the README asset compact and seamless.
    palette_source = frames[0].quantize(colors=192, method=Image.Quantize.MEDIANCUT)
    indexed = []
    for frame in frames:
        q = frame.quantize(palette=palette_source, dither=Image.Dither.FLOYDSTEINBERG)
        indexed.append(q)
    indexed[0].save(
        OUT,
        save_all=True,
        append_images=indexed[1:],
        duration=round(1000 / FPS),
        loop=0,
        optimize=True,
        disposal=2,
    )
    print(f"Wrote {OUT} ({OUT.stat().st_size:,} bytes; {FRAMES} frames; infinite loop)")


if __name__ == "__main__":
    main()
