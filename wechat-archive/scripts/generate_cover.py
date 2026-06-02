#!/usr/bin/env python3
"""Generate modern WeChat MP cover images (900x383) with gradient + geometric accents.

Usage:
    python3 generate_cover.py \
        "OpenClaw vs Hermes Agent" \
        "企业级 Agent 框架选型指南" \
        "2026-05-13" \
        "tech" \
        cover.png

Themes: tech (navy/cyan), market (purple/gold), ops (teal/mint), default (slate/coral).
Requires: Pillow, WenQuanYi Zen Hei (or any CJK ttf at /usr/share/fonts/truetype/wqy/wqy-zenhei.ttc).
"""

from PIL import Image, ImageDraw, ImageFont
import sys


def generate_cover(title: str, subtitle: str, date_str: str, theme: str, output_path: str):
    W, H = 900, 383
    themes = {
        "tech": {
            "bg_top": (15, 32, 75),
            "bg_bottom": (30, 60, 114),
            "accent": (0, 198, 255),
            "title": (255, 255, 255),
            "subtitle": (180, 200, 230),
        },
        "market": {
            "bg_top": (45, 20, 60),
            "bg_bottom": (120, 40, 80),
            "accent": (255, 180, 60),
            "title": (255, 255, 255),
            "subtitle": (230, 200, 180),
        },
        "ops": {
            "bg_top": (10, 40, 35),
            "bg_bottom": (25, 90, 80),
            "accent": (0, 230, 180),
            "title": (255, 255, 255),
            "subtitle": (180, 220, 210),
        },
        "default": {
            "bg_top": (20, 25, 40),
            "bg_bottom": (50, 55, 80),
            "accent": (255, 100, 100),
            "title": (255, 255, 255),
            "subtitle": (200, 200, 210),
        },
    }
    t = themes.get(theme, themes["default"])
    img = Image.new("RGB", (W, H), t["bg_top"])
    draw = ImageDraw.Draw(img)

    # Gradient background
    for y in range(H):
        ratio = y / H
        r = int(t["bg_top"][0] + (t["bg_bottom"][0] - t["bg_top"][0]) * ratio)
        g = int(t["bg_top"][1] + (t["bg_bottom"][1] - t["bg_top"][1]) * ratio)
        b = int(t["bg_top"][2] + (t["bg_bottom"][2] - t["bg_top"][2]) * ratio)
        draw.line([(0, y), (W, y)], fill=(r, g, b))

    # Geometric accents
    draw.ellipse([W - 180, -80, W + 80, 180], outline=t["accent"], width=2)
    draw.ellipse([-60, H - 160, 100, H - 40], fill=t["accent"])
    draw.line([(0, H - 20), (W // 3, 0)], fill=t["accent"], width=3)

    # Subtle grid
    for i in range(0, W, 60):
        draw.line([(i, 0), (i, H)], fill=(255, 255, 255), width=1)
    for i in range(0, H, 60):
        draw.line([(0, i), (W, i)], fill=(255, 255, 255), width=1)

    # Fonts
    font_path = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
    try:
        font_title = ImageFont.truetype(font_path, 44)
        font_sub = ImageFont.truetype(font_path, 22)
        font_date = ImageFont.truetype(font_path, 16)
    except OSError:
        font_title = font_sub = font_date = ImageFont.load_default()

    # Left accent bar
    draw.rectangle([40, 70, 48, H - 70], fill=t["accent"])

    # Title wrapping (max 2 lines)
    max_width = W - 140
    lines = []
    current = ""
    for char in title:
        test = current + char
        bbox = draw.textbbox((0, 0), test, font=font_title)
        if bbox[2] - bbox[0] > max_width and current:
            lines.append(current)
            current = char
        else:
            current = test
    if current:
        lines.append(current)

    y_offset = 90
    for line in lines[:2]:
        draw.text((80, y_offset), line, font=font_title, fill=t["title"])
        y_offset += 58

    # Subtitle
    if subtitle:
        draw.text((80, y_offset + 15), subtitle, font=font_sub, fill=t["subtitle"])

    # Date bottom-right
    draw.text((W - 200, H - 45), date_str, font=font_date, fill=t["subtitle"])

    img.save(output_path, "PNG", quality=95)
    print(f"Saved: {output_path}")


if __name__ == "__main__":
    if len(sys.argv) < 6:
        print("Usage: generate_cover.py <title> <subtitle> <date> <theme> <output>")
        sys.exit(1)
    generate_cover(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])
