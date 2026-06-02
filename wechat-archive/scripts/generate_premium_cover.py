#!/usr/bin/env python3
"""Generate premium-quality WeChat MP cover images (900x383).

This is the REQUIRED cover generator — the basic generate_cover.py is deprecated.
User has zero tolerance for low-quality covers; this script produces:
- Multi-layer radial glows with Gaussian blur
- Subtle grid overlay
- Decorative diagonal accent lines
- Left gradient accent bar
- Text shadow
- Bottom fade overlay

Usage:
    python3 generate_premium_cover.py \\
        "OpenClaw vs Hermes Agent" \\
        "企业级 Agent 框架选型指南" \\
        "2026-05-13" \\
        "tech" \\
        cover.png

Themes: tech (navy/cyan), market (purple/gold), ops (teal/mint).
Requires: Pillow, WenQuanYi Zen Hei.
"""

from PIL import Image, ImageDraw, ImageFont, ImageFilter
import sys


def generate_premium_cover(title: str, subtitle: str, date_str: str, theme: str, output_path: str):
    W, H = 900, 383
    themes = {
        "tech": {
            "bg": (8, 12, 28),
            "glow1": (0, 150, 255),
            "glow2": (100, 0, 255),
            "accent": (0, 230, 255),
            "title": (255, 255, 255),
            "subtitle": (160, 180, 220),
        },
        "market": {
            "bg": (15, 8, 20),
            "glow1": (255, 60, 120),
            "glow2": (255, 180, 0),
            "accent": (255, 100, 80),
            "title": (255, 255, 255),
            "subtitle": (220, 190, 170),
        },
        "ops": {
            "bg": (5, 18, 15),
            "glow1": (0, 255, 180),
            "glow2": (0, 120, 200),
            "accent": (0, 240, 200),
            "title": (255, 255, 255),
            "subtitle": (170, 210, 200),
        },
    }
    t = themes.get(theme, themes["tech"])

    img = Image.new("RGB", (W, H), t["bg"])

    def add_glow(base_img, cx, cy, radius, color, intensity=0.15):
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        g_draw = ImageDraw.Draw(glow)
        for r in range(radius, 0, -3):
            alpha = int(255 * intensity * (r / radius) ** 0.5)
            g_draw.ellipse(
                [cx - r, cy - r, cx + r, cy + r],
                fill=(color[0], color[1], color[2], alpha),
            )
        return Image.alpha_composite(
            base_img.convert("RGBA"),
            glow.filter(ImageFilter.GaussianBlur(radius=radius // 3)),
        )

    img = add_glow(img, int(W * 0.75), int(H * 0.3), 280, t["glow1"], 0.12)
    img = add_glow(img, int(W * 0.2), int(H * 0.7), 250, t["glow2"], 0.10)
    img = add_glow(img, int(W * 0.5), int(H * 0.5), 200, t["accent"], 0.06)

    draw = ImageDraw.Draw(img)

    for i in range(0, W, 40):
        draw.line([(i, 0), (i, H)], fill=(255, 255, 255, 8), width=1)
    for i in range(0, H, 40):
        draw.line([(0, i), (W, i)], fill=(255, 255, 255, 8), width=1)

    draw.line(
        [(0, H), (int(W // 2.5), 0)],
        fill=(t["accent"][0], t["accent"][1], t["accent"][2], 50),
        width=2,
    )
    draw.line(
        [(W, 0), (int(W * 0.6), H)],
        fill=(t["glow1"][0], t["glow1"][1], t["glow1"][2], 40),
        width=2,
    )

    draw.ellipse(
        [W - 100, 30, W - 60, 70],
        outline=(t["accent"][0], t["accent"][1], t["accent"][2], 120),
        width=1,
    )
    draw.ellipse(
        [50, H - 100, 80, H - 70],
        fill=(t["glow2"][0], t["glow2"][1], t["glow2"][2], 100),
    )

    for y in range(60, H - 60):
        ratio = (y - 60) / (H - 120)
        r = int(t["accent"][0] * (1 - ratio) + t["glow1"][0] * ratio)
        g = int(t["accent"][1] * (1 - ratio) + t["glow1"][1] * ratio)
        b = int(t["accent"][2] * (1 - ratio) + t["glow1"][2] * ratio)
        draw.line([(42, y), (46, y)], fill=(r, g, b))

    font_path = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
    font_title = ImageFont.truetype(font_path, 48)
    font_sub = ImageFont.truetype(font_path, 22)
    font_date = ImageFont.truetype(font_path, 15)

    max_width = W - 160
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

    y_offset = 85
    for line in lines[:2]:
        draw.text((82, y_offset + 2), line, font=font_title, fill=(0, 0, 0))
        draw.text((80, y_offset), line, font=font_title, fill=t["title"])
        y_offset += 62

    if subtitle:
        draw.text((80, y_offset + 18), subtitle, font=font_sub, fill=t["subtitle"])

    draw.text((W - 220, H - 42), date_str, font=font_date, fill=t["subtitle"])

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    o_draw = ImageDraw.Draw(overlay)
    for y in range(H - 50, H):
        alpha = int(60 * ((y - (H - 50)) / 50))
        o_draw.line(
            [(0, y), (W, y)],
            fill=(t["bg"][0], t["bg"][1], t["bg"][2], alpha),
        )
    img = Image.alpha_composite(img, overlay)

    img.convert("RGB").save(output_path, "PNG", quality=95)
    print(f"Saved: {output_path}")


if __name__ == "__main__":
    if len(sys.argv) < 6:
        print("Usage: generate_premium_cover.py <title> <subtitle> <date> <theme> <output>")
        sys.exit(1)
    generate_premium_cover(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])
