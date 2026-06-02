#!/usr/bin/env python3
"""
generate_unique_cover.py — 6 种完全不同的封面风格，避免批量生成时的视觉重复。

Usage:
  python3 generate_unique_cover.py "标题" "副标题" "2026-05-13" <style_id(1-6)> out.png

风格对照：
  1 = 极光流·科技蓝   (aurora + left layout)
  2 = 热浪·紫红市场   (rings + center layout)
  3 = 矩阵·青绿数据   (matrix + left_bar layout)
  4 = 对比·橙蓝分裂   (blocks + split layout)
  5 = 蓝图·藏青工程   (blueprint + boxed layout)
  6 = 极简·银灰线条   (lines + minimal layout)
"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import sys
import math

def draw_glow(draw, cx, cy, radius, color, alpha_base, W, H):
    for r in range(radius, 0, -4):
        alpha = int(255 * alpha_base * (r / radius) ** 0.6)
        draw.ellipse([cx-r, cy-r, cx+r, cy+r], fill=(color[0], color[1], color[2], alpha))

def generate_unique_cover(title, subtitle, date_str, style_id, output_path):
    W, H = 900, 383
    font_path = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
    
    styles = {
        1: {
            "bg": (6, 10, 26),
            "accent1": (0, 180, 255),
            "accent2": (80, 0, 220),
            "accent3": (0, 255, 200),
            "title_color": (255, 255, 255),
            "sub_color": (150, 180, 220),
            "layout": "left",
            "decor": "aurora",
        },
        2: {
            "bg": (18, 6, 18),
            "accent1": (255, 50, 100),
            "accent2": (255, 160, 0),
            "accent3": (200, 0, 80),
            "title_color": (255, 255, 255),
            "sub_color": (220, 180, 170),
            "layout": "center",
            "decor": "rings",
        },
        3: {
            "bg": (4, 16, 12),
            "accent1": (0, 230, 150),
            "accent2": (0, 120, 180),
            "accent3": (100, 255, 200),
            "title_color": (255, 255, 255),
            "sub_color": (160, 210, 190),
            "layout": "left_bar",
            "decor": "matrix",
        },
        4: {
            "bg": (20, 20, 24),
            "accent1": (255, 120, 0),
            "accent2": (0, 140, 255),
            "accent3": (255, 80, 60),
            "title_color": (255, 255, 255),
            "sub_color": (180, 180, 190),
            "layout": "split",
            "decor": "blocks",
        },
        5: {
            "bg": (8, 14, 28),
            "accent1": (60, 130, 220),
            "accent2": (0, 80, 160),
            "accent3": (100, 180, 255),
            "title_color": (255, 255, 255),
            "sub_color": (160, 180, 210),
            "layout": "boxed",
            "decor": "blueprint",
        },
        6: {
            "bg": (22, 22, 24),
            "accent1": (200, 200, 210),
            "accent2": (120, 120, 130),
            "accent3": (255, 255, 255),
            "title_color": (255, 255, 255),
            "sub_color": (160, 160, 170),
            "layout": "minimal",
            "decor": "lines",
        },
    }
    
    s = styles[style_id]
    img = Image.new("RGBA", (W, H), s["bg"])
    draw = ImageDraw.Draw(img)
    
    if s["decor"] == "aurora":
        for i in range(3):
            y = int(H * (0.25 + i * 0.25))
            c = [s["accent1"], s["accent2"], s["accent3"]][i % 3]
            for r in range(180, 0, -3):
                alpha = int(40 * (r / 180))
                draw.ellipse([W*0.1 - r, y - r//3, W*0.9 + r, y + r//3], fill=(c[0], c[1], c[2], alpha))
        for i in range(0, W, 50):
            draw.line([(i, 0), (i, H)], fill=(255, 255, 255, 5), width=1)
        for i in range(0, H, 50):
            draw.line([(0, i), (W, i)], fill=(255, 255, 255, 5), width=1)
            
    elif s["decor"] == "rings":
        cx, cy = W - 120, 100
        for r in range(150, 0, -15):
            c = s["accent1"] if r % 30 < 15 else s["accent2"]
            draw.ellipse([cx-r, cy-r, cx+r, cy+r], outline=(c[0], c[1], c[2], 60), width=1)
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        g_draw = ImageDraw.Draw(glow)
        draw_glow(g_draw, int(W*0.7), int(H*0.5), 250, s["accent1"], 0.10, W, H)
        draw_glow(g_draw, int(W*0.2), int(H*0.8), 200, s["accent2"], 0.08, W, H)
        img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(20)))
        draw = ImageDraw.Draw(img)
        for i in range(30):
            x = int(W * (0.1 + (i % 10) * 0.08))
            y = int(H * (0.1 + (i // 10) * 0.3))
            draw.ellipse([x, y, x+3, y+3], fill=(s["accent3"][0], s["accent3"][1], s["accent3"][2], 120))
            
    elif s["decor"] == "matrix":
        for i in range(0, W, 30):
            for j in range(0, H, 30):
                if (i + j) % 60 == 0:
                    draw.ellipse([i, j, i+2, j+2], fill=(s["accent1"][0], s["accent1"][1], s["accent1"][2], 100))
        for x in [120, 780]:
            for y in range(0, H, 8):
                alpha = int(80 * abs(math.sin(y * 0.05)))
                draw.line([(x, y), (x, y+4)], fill=(s["accent2"][0], s["accent2"][1], s["accent2"][2], alpha), width=1)
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        g_draw = ImageDraw.Draw(glow)
        draw_glow(g_draw, int(W*0.3), int(H*0.4), 220, s["accent1"], 0.12, W, H)
        img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(25)))
        draw = ImageDraw.Draw(img)
        
    elif s["decor"] == "blocks":
        draw.rectangle([0, 0, W//2, H], fill=(s["accent1"][0], s["accent1"][1], s["accent1"][2], 15))
        draw.rectangle([W//2, 0, W, H], fill=(s["accent2"][0], s["accent2"][1], s["accent2"][2], 12))
        draw.polygon([(W//2 - 20, 0), (W//2 + 20, 0), (W//2 + 60, H), (W//2 - 60, H)], fill=(255, 255, 255, 8))
        draw.rectangle([40, 40, 80, 80], outline=(s["accent1"][0], s["accent1"][1], s["accent1"][2], 120), width=2)
        draw.rectangle([W-80, H-80, W-40, H-40], outline=(s["accent2"][0], s["accent2"][1], s["accent2"][2], 120), width=2)
        for x in range(100, W-100, 15):
            draw.ellipse([x, H//2, x+2, H//2+2], fill=(255, 255, 255, 40))
            
    elif s["decor"] == "blueprint":
        for i in range(0, W, 40):
            draw.line([(i, 0), (i, H)], fill=(s["accent1"][0], s["accent1"][1], s["accent1"][2], 25), width=1)
        for i in range(0, H, 40):
            draw.line([(0, i), (W, i)], fill=(s["accent1"][0], s["accent1"][1], s["accent1"][2], 25), width=1)
        cx, cy = W//2, H//2
        draw.line([(cx-30, cy), (cx+30, cy)], fill=(s["accent3"][0], s["accent3"][1], s["accent3"][2], 80), width=1)
        draw.line([(cx, cy-30), (cx, cy+30)], fill=(s["accent3"][0], s["accent3"][1], s["accent3"][2], 80), width=1)
        draw.ellipse([cx-60, cy-60, cx+60, cy+60], outline=(s["accent2"][0], s["accent2"][1], s["accent2"][2], 60), width=1)
        br = 30
        draw.line([(br, br), (br+20, br)], fill=s["accent3"], width=2)
        draw.line([(br, br), (br, br+20)], fill=s["accent3"], width=2)
        draw.line([(W-br, br), (W-br-20, br)], fill=s["accent3"], width=2)
        draw.line([(W-br, br), (W-br, br+20)], fill=s["accent3"], width=2)
        
    elif s["decor"] == "lines":
        draw.line([(60, H-80), (W-60, H-80)], fill=(s["accent1"][0], s["accent1"][1], s["accent1"][2], 60), width=1)
        draw.line([(60, H-78), (W-60, H-78)], fill=(s["accent2"][0], s["accent2"][1], s["accent2"][2], 40), width=1)
        draw.line([(60, 60), (100, 60)], fill=s["accent3"], width=2)
        draw.line([(60, 60), (60, 100)], fill=s["accent3"], width=2)
        for i in range(60):
            alpha = int(30 * (i / 60))
            draw.rectangle([0, 0, W, i], fill=(0, 0, 0, alpha))
            draw.rectangle([0, H-i, W, H], fill=(0, 0, 0, alpha))
    
    font_title = ImageFont.truetype(font_path, 46 if len(title) < 12 else 40)
    font_sub = ImageFont.truetype(font_path, 21)
    font_date = ImageFont.truetype(font_path, 14)
    
    max_w = W - 160
    lines = []
    current = ""
    for ch in title:
        test = current + ch
        bbox = draw.textbbox((0, 0), test, font=font_title)
        if bbox[2] - bbox[0] > max_w and current:
            lines.append(current)
            current = ch
        else:
            current = test
    if current:
        lines.append(current)
    
    if s["layout"] == "left":
        x0, y0 = 70, 90
        for line in lines[:2]:
            draw.text((x0+2, y0+2), line, font=font_title, fill=(0, 0, 0, 60))
            draw.text((x0, y0), line, font=font_title, fill=s["title_color"])
            y0 += 58
        if subtitle:
            draw.text((x0, y0 + 15), subtitle, font=font_sub, fill=s["sub_color"])
        draw.text((x0, H - 45), date_str, font=font_date, fill=s["sub_color"])
        
    elif s["layout"] == "center":
        y0 = 100
        for line in lines[:2]:
            bbox = draw.textbbox((0, 0), line, font=font_title)
            tw = bbox[2] - bbox[0]
            x0 = (W - tw) // 2
            draw.text((x0+2, y0+2), line, font=font_title, fill=(0, 0, 0, 60))
            draw.text((x0, y0), line, font=font_title, fill=s["title_color"])
            y0 += 58
        if subtitle:
            bbox = draw.textbbox((0, 0), subtitle, font=font_sub)
            tw = bbox[2] - bbox[0]
            draw.text(((W - tw) // 2, y0 + 15), subtitle, font=font_sub, fill=s["sub_color"])
        draw.text((W - 180, H - 45), date_str, font=font_date, fill=s["sub_color"])
        
    elif s["layout"] == "left_bar":
        for y in range(70, H-70):
            ratio = (y - 70) / (H - 140)
            r = int(s["accent1"][0] * (1-ratio) + s["accent2"][0] * ratio)
            g = int(s["accent1"][1] * (1-ratio) + s["accent2"][1] * ratio)
            b = int(s["accent1"][2] * (1-ratio) + s["accent2"][2] * ratio)
            draw.line([(42, y), (48, y)], fill=(r, g, b))
        x0, y0 = 75, 95
        for line in lines[:2]:
            draw.text((x0+2, y0+2), line, font=font_title, fill=(0, 0, 0, 60))
            draw.text((x0, y0), line, font=font_title, fill=s["title_color"])
            y0 += 58
        if subtitle:
            draw.text((x0, y0 + 12), subtitle, font=font_sub, fill=s["sub_color"])
        draw.text((x0, H - 45), date_str, font=font_date, fill=s["sub_color"])
        
    elif s["layout"] == "split":
        x0, y0 = 70, 95
        for line in lines[:2]:
            draw.text((x0+2, y0+2), line, font=font_title, fill=(0, 0, 0, 60))
            draw.text((x0, y0), line, font=font_title, fill=s["title_color"])
            y0 += 58
        if subtitle:
            draw.text((x0, y0 + 12), subtitle, font=font_sub, fill=s["sub_color"])
        draw.text((W - 200, H - 45), date_str, font=font_date, fill=s["sub_color"])
        
    elif s["layout"] == "boxed":
        draw.rectangle([50, 50, W-50, H-50], outline=(s["accent1"][0], s["accent1"][1], s["accent1"][2], 80), width=1)
        draw.rectangle([54, 54, W-54, H-54], outline=(s["accent2"][0], s["accent2"][1], s["accent2"][2], 50), width=1)
        x0, y0 = 80, 100
        for line in lines[:2]:
            draw.text((x0+2, y0+2), line, font=font_title, fill=(0, 0, 0, 60))
            draw.text((x0, y0), line, font=font_title, fill=s["title_color"])
            y0 += 58
        if subtitle:
            draw.text((x0, y0 + 12), subtitle, font=font_sub, fill=s["sub_color"])
        draw.text((W - 200, H - 70), date_str, font=font_date, fill=s["sub_color"])
        
    elif s["layout"] == "minimal":
        x0, y0 = 80, 110
        for line in lines[:2]:
            draw.text((x0, y0), line, font=font_title, fill=s["title_color"])
            y0 += 58
        if subtitle:
            draw.text((x0, y0 + 10), subtitle, font=font_sub, fill=s["sub_color"])
        draw.text((x0, H - 55), date_str, font=font_date, fill=s["sub_color"])
    
    img.convert("RGB").save(output_path, "PNG", quality=95)
    print(f"Saved: {output_path}")

if __name__ == "__main__":
    if len(sys.argv) < 6:
        print("Usage: generate_unique_cover.py <title> <subtitle> <date> <style_id(1-6)> <output>")
        sys.exit(1)
    generate_unique_cover(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5])
