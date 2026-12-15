#!/usr/bin/env python3
"""Create a lightweight, infinitely looping contribution-flight animation for the profile README."""
from __future__ import annotations

import math
import random
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "contribution-flight.gif"
W, H = 640, 240
FRAMES, FPS = 72, 12
BG = (7, 13, 24)
GRID_COLORS = [(22, 36, 49), (14, 72, 55), (13, 112, 70), (17, 160, 83), (73, 218, 120)]

random.seed(17)
STARS = [(random.randrange(W), random.randrange(H), random.randrange(16, 70)) for _ in range(70)]
# A fixed, varied contribution-like calendar matrix. The animation is illustrative rather than a live count.
GRID = [[random.choices(range(5), [0.28, 0.25, 0.23, 0.17, 0.07])[0] for _ in range(18)] for _ in range(5)]
CELL, GAP = 13, 5
GRID_X, GRID_Y = 320, 77


def draw_plane(draw: ImageDraw.ImageDraw, x: float, y: float, t: float) -> None:
    # Compact vector jet facing right: fuselage, swept wings, tail and canopy.
    glow = int(70 + 35 * (0.5 + 0.5 * math.sin(t * math.tau)))
    draw.ellipse((x - 45, y - 10, x + 35, y + 10), fill=(9, 80, 103, 0))
    draw.polygon([(x - 31, y), (x - 7, y - 7), (x + 26, y - 4), (x + 42, y), (x + 26, y + 4), (x - 7, y + 7)], fill=(95, 226, 239))
    draw.polygon([(x - 7, y - 4), (x + 8, y - 21), (x + 20, y - 20), (x + 14, y - 3)], fill=(44, 164, 190))
    draw.polygon([(x - 5, y + 4), (x + 8, y + 20), (x + 20, y + 19), (x + 14, y + 3)], fill=(44, 164, 190))
    draw.polygon([(x - 27, y - 2), (x - 40, y - 11), (x - 35, y - 2), (x - 17, y)], fill=(44, 164, 190))
    draw.polygon([(x - 27, y + 2), (x - 40, y + 11), (x - 35, y + 2), (x - 17, y)], fill=(44, 164, 190))
    draw.ellipse((x + 7, y - 3, x + 17, y + 3), fill=(224, 255, 255))
    draw.line((x - 37, y, x - 55 - glow * 0.09, y), fill=(57, 219, 235), width=3)


def make_frame(index: int) -> Image.Image:
    phase = index / FRAMES
    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image, "RGBA")
    # Subtle atmospheric bands and drifting stars.
    for y in range(H):
        if y % 3 == 0:
            draw.line((0, y, W, y), fill=(12, 22, 36, 26), width=1)
    for sx, sy, speed in STARS:
        x = (sx - phase * speed) % W
        twinkle = int(95 + 105 * (0.5 + 0.5 * math.sin(phase * math.tau + sx)))
        draw.ellipse((x, sy, x + 2, sy + 2), fill=(142, 184, 205, twinkle))
    # Cockpit/HUD frame.
    draw.rounded_rectangle((14, 14, W - 14, H - 14), radius=18, outline=(44, 100, 122, 110), width=1)
    draw.line((24, 48, W - 24, 48), fill=(41, 78, 97, 105), width=1)
    draw.text((28, 27), "CONTRIBUTION FLIGHT  /  AUTO-PILOT", fill=(135, 201, 214, 230))
    # Contribution calendar targets; pulse an occasional cell as it is hit.
    cell_positions: list[tuple[float, float, int]] = []
    for row in range(5):
        for col in range(18):
            x = GRID_X + col * (CELL + GAP)
            y = GRID_Y + row * (CELL + GAP)
            level = GRID[row][col]
            draw.rounded_rectangle((x, y, x + CELL, y + CELL), radius=3, fill=GRID_COLORS[level])
            cell_positions.append((x + CELL / 2, y + CELL / 2, row * 18 + col))
    # The aircraft flies its own sweeping path and continuously fires.
    plane_x = 115 + 28 * math.sin(phase * math.tau)
    plane_y = 140 + 42 * math.sin(phase * math.tau * 2)
    draw_plane(draw, plane_x, plane_y, phase)
    # Repeating volleys travel across the calendar. Impact pulses follow a seamless cycle.
    volley_phase = (phase * 9.0) % 1.0
    impacts = int(phase * 9.0) % len(cell_positions)
    tx, ty, _ = cell_positions[impacts]
    bullet_x = plane_x + 45 + volley_phase * (tx - plane_x - 45)
    bullet_y = plane_y + (ty - plane_y) * volley_phase
    draw.line((plane_x + 43, plane_y, bullet_x, bullet_y), fill=(56, 235, 223, 185), width=2)
    draw.ellipse((bullet_x - 3, bullet_y - 3, bullet_x + 3, bullet_y + 3), fill=(221, 255, 242, 255))
    pulse = (phase * 9.0) % 1.0
    if pulse < 0.18:
        radius = 4 + pulse * 52
        alpha = int(210 * (1 - pulse / 0.18))
        draw.ellipse((tx - radius, ty - radius, tx + radius, ty + radius), outline=(112, 255, 172, alpha), width=2)
        draw.rounded_rectangle((tx - CELL / 2, ty - CELL / 2, tx + CELL / 2, ty + CELL / 2), radius=3, fill=(93, 255, 168, alpha // 2))
    # Readable non-interactive status indicator.
    draw.rounded_rectangle((28, H - 43, 196, H - 27), radius=8, fill=(13, 31, 44, 225), outline=(38, 96, 104, 140), width=1)
    draw.ellipse((39, H - 38, 47, H - 30), fill=(86, 228, 135, 255))
    draw.text((56, H - 40), "SIMULATION RUNNING", fill=(177, 224, 200, 240))
    return image


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    frames = [make_frame(i) for i in range(FRAMES)]
    frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=1000 // FPS, loop=0, optimize=True, disposal=2)
    print(f"Wrote {OUT} ({OUT.stat().st_size} bytes, {FRAMES} frames, infinite loop)")


if __name__ == "__main__":
    main()
