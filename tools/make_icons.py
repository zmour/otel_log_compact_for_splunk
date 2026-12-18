#!/usr/bin/env python3
# Copyright 2026 zmour
# SPDX-License-Identifier: Apache-2.0
"""Generates the six app icons (opaque RGB PNG) into static/ and appserver/static/.

Not part of the app package. Requires Pillow (pinned in tools/requirements.txt).
"""
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BG = (24, 43, 73)
FG = (245, 168, 0)
TEXT = (255, 255, 255)
SIZES = {
    "appIcon.png": (36, 36),
    "appIcon_2x.png": (72, 72),
    "appIconAlt.png": (36, 36),
    "appIconAlt_2x.png": (72, 72),
    "appLogo.png": (160, 40),
    "appLogo_2x.png": (320, 80),
}


def icon(w, h, alt):
    bg, fg = (FG, BG) if alt else (BG, FG)
    img = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(img)
    s = w / 36
    # Three bars of decreasing length: logs being compacted.
    for i, length in enumerate((26, 18, 10)):
        y = round((8 + i * 8) * s)
        d.rectangle([round(5 * s), y, round((5 + length) * s), y + round(4 * s)], fill=fg)
    return img


def logo(w, h):
    img = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(img)
    s = h / 40
    for i, length in enumerate((26, 18, 10)):
        y = round((8 + i * 9) * s)
        d.rectangle([round(6 * s), y, round((6 + length) * s), y + round(5 * s)], fill=FG)
    font = None
    try:
        from PIL import ImageFont
        font = ImageFont.load_default(size=round(14 * s))
    except (ImportError, TypeError):
        pass
    d.text((round(40 * s), round(11 * s)), "Log Compact", fill=TEXT, font=font)
    return img


def main():
    for folder in ("static", os.path.join("appserver", "static")):
        out = os.path.join(ROOT, folder)
        os.makedirs(out, exist_ok=True)
        for name, (w, h) in SIZES.items():
            img = logo(w, h) if name.startswith("appLogo") else icon(w, h, "Alt" in name)
            img.save(os.path.join(out, name), format="PNG", optimize=True)
            print(os.path.join(folder, name), img.size, img.mode)


if __name__ == "__main__":
    main()
