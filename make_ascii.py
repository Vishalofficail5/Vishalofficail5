#!/usr/bin/env python3
"""Turn portrait.jpg into ascii_dark.txt and ascii_light.txt (plain text, hand-editable).

    pip install opencv-python-headless numpy
    python make_ascii.py [image] [cols]

dark  : for dark theme,  brighter pixel = denser character
light : for light theme, darker pixel   = denser character
The near-black backdrop is cut out so only the subject is drawn.
"""
import sys
import cv2
import numpy as np

SRC = sys.argv[1] if len(sys.argv) > 1 else "portrait.jpg"
COLS = int(sys.argv[2]) if len(sys.argv) > 2 else 96
ROWS = COLS // 2  # a character cell is about twice as tall as it is wide
RAMP = " :i1tfLCG08@#"  # light -> dense (no faint dots, so the picture has ink)
CLIP, TILE, GAMMA, BG_THR, SHARP = 2.0, 6, 0.6, 14, 0.8

g = cv2.imread(SRC, cv2.IMREAD_GRAYSCALE)
if g is None:
    sys.exit(f"cannot read {SRC}")

big = cv2.resize(g, (COLS * 8, ROWS * 8), interpolation=cv2.INTER_CUBIC)
subj = (cv2.GaussianBlur(big, (0, 0), 8) > BG_THR).astype(np.uint8)
subj = cv2.morphologyEx(subj, cv2.MORPH_CLOSE, np.ones((11, 11), np.uint8))

x = big.astype(np.float32)
lo, hi = np.percentile(x[subj > 0], 2), np.percentile(x[subj > 0], 99.5)
x = (np.clip((x - lo) / (hi - lo), 0, 1) ** GAMMA * 255).astype(np.uint8)
x = cv2.createCLAHE(clipLimit=CLIP, tileGridSize=(TILE, TILE)).apply(x)
x = cv2.addWeighted(x, 1 + SHARP, cv2.GaussianBlur(x, (0, 0), 3), -SHARP, 0)

small = np.clip(cv2.resize(x, (COLS, ROWS), interpolation=cv2.INTER_AREA).astype(float) / 255, 0, 1)
keep = cv2.resize(subj, (COLS, ROWS), interpolation=cv2.INTER_AREA) > 0.4
yy, xx = np.mgrid[0:ROWS, 0:COLS]
keep &= ((xx - (COLS - 1) / 2) / (COLS / 2)) ** 2 + ((yy - (ROWS - 1) / 2) / (ROWS / 2)) ** 2 <= 1

def build(invert):
    n = len(RAMP) - 1
    rows = []
    for y in range(ROWS):
        rows.append("".join(RAMP[int(round((1 - small[y, c] if invert else small[y, c]) * n))] if keep[y, c] else " " for c in range(COLS)).rstrip())
    return "\n".join(rows) + "\n"

open("ascii_dark.txt", "w", encoding="utf-8").write(build(False))
open("ascii_light.txt", "w", encoding="utf-8").write(build(True))
print(f"wrote ascii_dark.txt and ascii_light.txt ({COLS}x{ROWS})")
