#!/usr/bin/env python3
"""Draw THE WORLD IN ONE DAY v4 — a dense newspaper front page, 1024x1024.

All artwork is drawn from scratch in this session with PIL. No starter files,
no earlier entry files and no copied pixels are used anywhere.
"""
import math
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W = H = 1024
OUT = "entry.png"

FONT_DIR = "/usr/share/fonts/truetype/dejavu/"
SERIF_B = FONT_DIR + "DejaVuSerif-Bold.ttf"
SERIF = FONT_DIR + "DejaVuSerif.ttf"
SANS = FONT_DIR + "DejaVuSans.ttf"
SANS_B = FONT_DIR + "DejaVuSans-Bold.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


# ---------------------------------------------------------------- palette
CREAM = (250, 246, 232)
PAPER = (247, 241, 222)
INK = (28, 28, 26)
NAVY_TOP = (16, 44, 70)
NAVY_BOT = (10, 30, 52)
BAND = (16, 40, 64)
GOLD = (201, 162, 39)
GOLD_DARK = (168, 132, 28)
WHITE = (255, 255, 255)
CARD_LINE = (120, 110, 90)

REGION_TINT = {
    "EUROPE": (232, 238, 248),
    "MIDDLE EAST": (248, 236, 222),
    "AMERICAS": (238, 232, 248),
    "ASIA": (232, 244, 232),
    "AFRICA": (248, 244, 224),
    "UNITED NATIONS": (236, 238, 244),
    "MARKETS": (248, 240, 214),
    "OCEANIA": (228, 240, 248),
}
REGION_ACCENT = {
    "EUROPE": (40, 90, 160),
    "MIDDLE EAST": (190, 80, 30),
    "AMERICAS": (120, 70, 160),
    "ASIA": (30, 140, 110),
    "AFRICA": (90, 140, 60),
    "UNITED NATIONS": (60, 80, 140),
    "MARKETS": (160, 120, 30),
    "OCEANIA": (30, 110, 170),
}


# ---------------------------------------------------------------- helpers
def vgrad(size, top, bottom):
    """Vertical gradient image."""
    w, h = size
    img = Image.new("RGB", size)
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        d.line([(0, y), (w, y)],
               fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return img


def soft_shadow(img, box, radius=9, offset=(3, 4), alpha=110, blur=3):
    """Paint a soft drop shadow for a rounded card onto img (RGBA-aware)."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x0, y0, x1, y1 = box
    d.rounded_rectangle([x0 + offset[0], y0 + offset[1], x1 + offset[0], y1 + offset[1]],
                        radius=radius, fill=(20, 20, 20, alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    img.alpha_composite(layer)


def card_face(draw, box, tint, accent, radius=9):
    """Raised card: tinted face, accent top strip, bevel highlight, base line."""
    x0, y0, x1, y1 = box
    draw.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=tint,
                           outline=CARD_LINE, width=1)
    draw.rounded_rectangle([x0, y0, x1, y0 + 5], radius=3, fill=accent)
    draw.rectangle([x0, y0 + 3, x1, y0 + 5], fill=accent)
    draw.line([(x0 + 4, y0 + 6), (x1 - 4, y0 + 6)], fill=(255, 255, 255))
    draw.line([(x0 + 4, y1 - 1), (x1 - 4, y1 - 1)], fill=(170, 158, 130))


def wrap_text(draw, text, fnt, max_w):
    """Greedy word wrap; returns a list of lines that fit max_w."""
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def point_in_poly(x, y, poly):
    """Ray-casting point-in-polygon test."""
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside


# ------------------------------------------------- simplified continents
# Rough (lon, lat) outlines, good enough for a small map and a dotted motif.
CONTINENTS = {
    "NA": [(-168, 66), (-140, 70), (-125, 72), (-110, 73), (-95, 80), (-85, 80),
           (-75, 73), (-65, 60), (-55, 52), (-60, 45), (-70, 42), (-75, 35),
           (-80, 25), (-85, 20), (-90, 15), (-95, 16), (-100, 20), (-105, 20),
           (-115, 28), (-125, 40), (-125, 48), (-140, 60), (-155, 58), (-165, 60)],
    "SA": [(-80, 10), (-75, 5), (-80, -5), (-80, -15), (-70, -20), (-70, -30),
           (-70, -40), (-65, -50), (-60, -55), (-55, -35), (-45, -25),
           (-35, -10), (-40, 0), (-50, 0), (-60, 5), (-70, 10)],
    "AF": [(-17, 15), (-10, 30), (0, 35), (10, 37), (20, 32), (30, 31),
           (35, 28), (40, 15), (43, 11), (48, 10), (51, 0), (40, -10),
           (35, -20), (30, -30), (20, -35), (15, -30), (12, -18), (9, -5),
           (9, 4), (-8, 4), (-13, 8)],
    "EU": [(-10, 36), (-9, 43), (-2, 48), (0, 50), (5, 53), (8, 57),
           (10, 59), (18, 56), (21, 55), (24, 59), (28, 60), (30, 62),
           (25, 65), (20, 70), (15, 70), (5, 60), (-5, 58), (-10, 50)],
    "AS": [(30, 62), (40, 68), (60, 70), (90, 75), (120, 73), (150, 70),
           (170, 66), (178, 65), (170, 60), (160, 55), (155, 50), (140, 40),
           (130, 35), (127, 35), (122, 30), (120, 25), (110, 20), (105, 10),
           (100, 8), (95, 15), (90, 22), (85, 20), (80, 8), (75, 10),
           (70, 20), (60, 25), (55, 26), (50, 28), (45, 30), (40, 35),
           (35, 36), (30, 36)],
    "OC": [(113, -22), (114, -30), (115, -35), (120, -34), (130, -32),
           (135, -35), (140, -38), (145, -38), (150, -37), (153, -27),
           (150, -22), (146, -19), (142, -15), (140, -17), (136, -15),
           (135, -12), (130, -12), (126, -14), (122, -17), (118, -20)],
}


def lonlat_to_xy(lon, lat, x0, y0, w, h, lon0=-180, lon1=180, lat0=80, lat1=-58):
    x = x0 + (lon - lon0) / (lon1 - lon0) * w
    y = y0 + (lat0 - lat) / (lat0 - lat1) * h
    return x, y


# ------------------------------------------------------------------- flags
def _stripe(draw, x, y, w, h, colors, horizontal=True):
    n = len(colors)
    if horizontal:
        sh = h / n
        for i, c in enumerate(colors):
            draw.rectangle([x, y + i * sh, x + w, y + (i + 1) * sh], fill=c)
    else:
        sw = w / n
        for i, c in enumerate(colors):
            draw.rectangle([x + i * sw, y, x + (i + 1) * sw, y + h], fill=c)


def _star(draw, cx, cy, r, color):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    draw.polygon(pts, fill=color)


def draw_flag(draw, x, y, code):
    """Draw a tiny (24x15) recognisable flag at (x, y)."""
    w, h = 24, 15
    if code == "eu":
        draw.rectangle([x, y, x + w, y + h], fill=(0, 51, 153))
        for i in range(12):
            a = 2 * math.pi * i / 12 - math.pi / 2
            draw.ellipse([x + 12 + 5.5 * math.cos(a) - 1, y + 7.5 + 5 * math.sin(a) - 1,
                          x + 12 + 5.5 * math.cos(a) + 1, y + 7.5 + 5 * math.sin(a) + 1],
                         fill=(255, 204, 0))
    elif code == "ir":
        _stripe(draw, x, y, w, h, [(35, 159, 64), (255, 255, 255), (218, 0, 0)])
        draw.polygon([(x + 12, y + 4), (x + 15, y + 7.5), (x + 12, y + 11), (x + 9, y + 7.5)],
                     fill=(218, 0, 0))
    elif code == "ps":
        _stripe(draw, x, y, w, h, [(0, 0, 0), (255, 255, 255), (0, 122, 61)])
        draw.polygon([(x, y), (x + 9, y + 7.5), (x, y + h)], fill=(238, 0, 0))
    elif code == "ua":
        _stripe(draw, x, y, w, h, [(0, 91, 187), (255, 213, 0)])
    elif code == "us":
        for i in range(7):
            draw.rectangle([x, y + i * h / 7, x + w, y + (i + 1) * h / 7],
                           fill=(178, 34, 52) if i % 2 == 0 else (255, 255, 255))
        draw.rectangle([x, y, x + 10, y + 8], fill=(60, 59, 110))
        for dx in (2, 5, 8):
            for dy in (2, 5):
                draw.ellipse([x + dx - 0.7, y + dy - 0.7, x + dx + 0.7, y + dy + 0.7],
                             fill=WHITE)
    elif code == "un":
        draw.rectangle([x, y, x + w, y + h], fill=(91, 154, 204))
        draw.ellipse([x + 7, y + 2.5, x + 17, y + 12.5], outline=WHITE, width=1)
        draw.line([(x + 12, y + 4), (x + 12, y + 11)], fill=WHITE)
        draw.line([(x + 8, y + 7.5), (x + 16, y + 7.5)], fill=WHITE)
    elif code == "es":
        _stripe(draw, x, y, w, h, [(170, 21, 27), (252, 209, 22), (170, 21, 27)])
        draw.rectangle([x, y + h * 0.25, x + w, y + h * 0.75], fill=(252, 209, 22))
    elif code == "nz":
        draw.rectangle([x, y, x + w, y + h], fill=(0, 20, 137))
        draw.rectangle([x, y, x + 11, y + 7], fill=(0, 20, 137))
        draw.line([(x, y + 3.5), (x + 11, y + 3.5)], fill=WHITE, width=1)
        draw.line([(x + 5.5, y), (x + 5.5, y + 7)], fill=WHITE, width=1)
        draw.line([(x, y + 3.5), (x + 11, y + 3.5)], fill=(204, 0, 0), width=1)
        for sx, sy in ((17, 4), (20, 8), (15, 10), (18, 12)):
            _star(draw, x + sx, y + sy, 1.6, (204, 0, 0))
    elif code == "ss":
        _stripe(draw, x, y, w, h, [(0, 0, 0), (213, 0, 50), (0, 121, 52)])
        draw.polygon([(x, y), (x + 9, y + 7.5), (x, y + h)], fill=(0, 60, 138))
        _star(draw, x + 4, y + 7.5, 2.2, (252, 209, 22))
    elif code == "gb":
        draw.rectangle([x, y, x + w, y + h], fill=(0, 36, 125))
        draw.line([(x, y), (x + w, y + h)], fill=WHITE, width=3)
        draw.line([(x + w, y), (x, y + h)], fill=WHITE, width=3)
        draw.line([(x + w // 2, y), (x + w // 2, y + h)], fill=WHITE, width=4)
        draw.line([(x, y + h // 2), (x + w, y + h // 2)], fill=WHITE, width=4)
        draw.line([(x + w // 2, y), (x + w // 2, y + h)], fill=(204, 0, 0), width=2)
        draw.line([(x, y + h // 2), (x + w, y + h // 2)], fill=(204, 0, 0), width=2)
    elif code == "id":
        _stripe(draw, x, y, w, h, [(206, 17, 38), (255, 255, 255)])
    elif code == "eg":
        _stripe(draw, x, y, w, h, [(206, 17, 38), (255, 255, 255), (0, 0, 0)])
        draw.ellipse([x + 10.5, y + 6, x + 13.5, y + 9], fill=(200, 160, 40))
    elif code == "tr":
        draw.rectangle([x, y, x + w, y + h], fill=(227, 10, 23))
        draw.ellipse([x + 6, y + 3, x + 14, y + 12], fill=WHITE)
        draw.ellipse([x + 8, y + 4.5, x + 14.5, y + 10.5], fill=(227, 10, 23))
        _star(draw, x + 17, y + 7.5, 2.4, WHITE)
    elif code == "ve":
        _stripe(draw, x, y, w, h, [(252, 209, 22), (0, 56, 147), (207, 20, 43)])
        for dx in (8, 12, 16):
            draw.ellipse([x + dx - 0.8, y + 6.7, x + dx + 0.8, y + 8.3], fill=WHITE)
    elif code == "kp":
        _stripe(draw, x, y, w, h, [(0, 76, 151), (255, 255, 255), (237, 28, 36),
                                    (255, 255, 255), (0, 76, 151)])
        draw.ellipse([x + 6, y + 2, x + 13, y + 13], fill=WHITE)
        _star(draw, x + 9.5, y + 7.5, 3, (237, 28, 36))
    elif code == "ru":
        _stripe(draw, x, y, w, h, [(255, 255, 255), (0, 57, 166), (213, 0, 50)])
    elif code == "ee":
        _stripe(draw, x, y, w, h, [(0, 114, 206), (0, 0, 0), (255, 255, 255)])
    elif code == "fr":
        _stripe(draw, x, y, w, h, [(0, 85, 164), (255, 255, 255), (239, 65, 53)],
                horizontal=False)
    elif code == "pk":
        draw.rectangle([x, y, x + w, y + h], fill=(1, 65, 28))
        draw.rectangle([x, y, x + 6, y + h], fill=WHITE)
        draw.ellipse([x + 12, y + 3, x + 19, y + 12], fill=WHITE)
        draw.ellipse([x + 13.5, y + 4.5, x + 19, y + 10.5], fill=(1, 65, 28))
        _star(draw, x + 20.5, y + 6, 1.8, WHITE)
    else:  # fallback: plain blue field
        draw.rectangle([x, y, x + w, y + h], fill=(40, 90, 160))
    draw.rectangle([x, y, x + w, y + h], outline=(90, 85, 70), width=1)


# ------------------------------------------------------------------- icons
def draw_icon(draw, kind, x, y, s, color):
    """Draw a small vector icon inside a s x s box at (x, y)."""
    if kind == "globe":
        draw.ellipse([x + 2, y + 2, x + s - 2, y + s - 2], outline=color, width=2)
        draw.ellipse([x + s // 2 - 4, y + 2, x + s // 2 + 4, y + s - 2], outline=color, width=1)
        draw.line([(x + 2, y + s // 2), (x + s - 2, y + s // 2)], fill=color, width=1)
        draw.arc([x + 2, y + 5, x + s - 2, y + s - 5], 200, 340, fill=color, width=1)
    elif kind == "flame":
        draw.polygon([(x + s // 2, y + 1), (x + s - 4, y + s // 2), (x + s - 5, y + s - 3),
                      (x + 4, y + s - 3), (x + 3, y + s // 2)], fill=color)
        draw.polygon([(x + s // 2, y + 9), (x + s - 8, y + 15), (x + s // 2, y + s - 4),
                      (x + 8, y + 15)], fill=(255, 220, 90))
    elif kind == "dove":
        draw.ellipse([x + 4, y + 12, x + s - 4, y + 20], fill=color)
        draw.ellipse([x + s - 10, y + 6, x + s - 3, y + 13], fill=color)
        draw.arc([x + 6, y + 4, x + s - 6, y + 16], 180, 340, fill=color, width=2)
        draw.polygon([(x + s - 3, y + 9), (x + s + 1, y + 11), (x + s - 3, y + 12)], fill=color)
    elif kind == "drone":
        cx, cy = x + s // 2, y + s // 2
        for dx, dy in ((-8, -8), (8, -8), (-8, 8), (8, 8)):
            draw.line([(cx, cy), (cx + dx, cy + dy)], fill=color, width=2)
            draw.ellipse([cx + dx - 4, cy + dy - 2, cx + dx + 4, cy + dy + 2],
                         outline=color, width=1)
        draw.rectangle([cx - 5, cy - 4, cx + 5, cy + 4], fill=color)
        draw.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=(200, 40, 40))
    elif kind == "cloud":
        draw.ellipse([x + 3, y + 8, x + 12, y + 16], fill=color)
        draw.ellipse([x + 9, y + 4, x + 19, y + 16], fill=color)
        draw.ellipse([x + 15, y + 9, x + s - 3, y + 17], fill=color)
        draw.rectangle([x + 3, y + 14, x + s - 3, y + 18], fill=color)
        draw.line([(x + 12, y + 20), (x + 10, y + s - 2)], fill=(255, 210, 60), width=2)
    elif kind == "wheat":
        draw.line([(x + s // 2, y + 3), (x + s // 2, y + s - 2)], fill=color, width=2)
        for i in range(4):
            yy = y + 5 + i * 5
            draw.ellipse([x + s // 2 - 6, yy, x + s // 2 - 1, yy + 4], fill=color)
            draw.ellipse([x + s // 2 + 1, yy, x + s // 2 + 6, yy + 4], fill=color)
    elif kind == "ballot":
        draw.rectangle([x + 4, y + 7, x + s - 4, y + s - 3], outline=color, width=2)
        draw.line([(x + 7, y + 13), (x + 11, y + 18), (x + s - 6, y + 6)], fill=color, width=2)
        draw.rectangle([x + 4, y + 2, x + s - 4, y + 7], fill=color)
    elif kind == "storm":
        draw.ellipse([x + 3, y + 4, x + 12, y + 12], fill=color)
        draw.ellipse([x + 9, y + 2, x + 19, y + 12], fill=color)
        draw.rectangle([x + 3, y + 10, x + s - 3, y + 13], fill=color)
        for dx in (5, 11, 17):
            draw.line([(x + dx, y + 16), (x + dx - 2, y + s - 2)], fill=color, width=2)
    elif kind == "building":
        draw.rectangle([x + 5, y + 4, x + s - 6, y + s - 3], outline=color, width=2)
        for wy in (8, 13, 18):
            for wx in (9, 15):
                draw.rectangle([x + wx, y + wy, x + wx + 3, y + wy + 3], fill=color)
        draw.line([(x + 4, y + s - 3), (x + s - 4, y + s - 3)], fill=color, width=2)
    elif kind == "flag":
        draw.line([(x + 6, y + 3), (x + 6, y + s - 3)], fill=color, width=2)
        draw.polygon([(x + 6, y + 3), (x + s - 3, y + 7), (x + 6, y + 11)], fill=color)
    elif kind == "helmet":
        draw.arc([x + 3, y + 5, x + s - 3, y + 19], 180, 360, fill=color, width=3)
        draw.line([(x + 2, y + 19), (x + s - 2, y + 19)], fill=color, width=2)
        draw.line([(x + s // 2, y + 5), (x + s // 2, y + 2)], fill=color, width=2)
    elif kind == "wave":
        for k, yy in enumerate((8, 15)):
            pts = []
            for t in range(0, 21):
                px = x + 2 + t * (s - 4) / 20
                py = y + yy + 2.5 * math.sin(t * math.pi / 5 + k)
                pts.append((px, py))
            draw.line(pts, fill=color, width=2)
    elif kind == "truck":
        draw.rectangle([x + 3, y + 8, x + 15, y + 17], fill=color)
        draw.rectangle([x + 15, y + 11, x + s - 3, y + 17], fill=color)
        draw.ellipse([x + 6, y + 17, x + 11, y + 22], fill=INK)
        draw.ellipse([x + 17, y + 17, x + 22, y + 22], fill=INK)
    elif kind == "shield":
        draw.polygon([(x + s // 2, y + 2), (x + s - 3, y + 6), (x + s - 3, y + 14),
                      (x + s // 2, y + s - 2), (x + 3, y + 14), (x + 3, y + 6)],
                     outline=color, width=2)
        _star(draw, x + s // 2, y + 11, 4, color)
    elif kind == "rocket":
        draw.polygon([(x + s // 2, y + 1), (x + s - 6, y + 14), (x + s // 2, y + 11),
                      (x + 6, y + 14)], fill=color)
        draw.polygon([(x + 6, y + 14), (x + 3, y + 20), (x + 9, y + 16)], fill=color)
        draw.polygon([(x + s - 6, y + 14), (x + s - 3, y + 20), (x + s - 9, y + 16)],
                     fill=color)
        draw.polygon([(x + s // 2 - 2, y + 16), (x + s // 2 + 2, y + 16),
                      (x + s // 2, y + s - 2)], fill=(255, 160, 40))
    elif kind == "chart":
        draw.line([(x + 3, y + s - 4), (x + 3, y + 4)], fill=color, width=2)
        draw.line([(x + 3, y + s - 4), (x + s - 3, y + s - 4)], fill=color, width=2)
        draw.line([(x + 5, y + 16), (x + 10, y + 11), (x + 15, y + 13), (x + s - 4, y + 5)],
                  fill=color, width=2)
        draw.polygon([(x + s - 4, y + 5), (x + s - 8, y + 5), (x + s - 4, y + 9)], fill=color)
    elif kind == "tube":
        draw.ellipse([x + 2, y + 3, x + s - 2, y + s - 3], outline=color, width=3)
        draw.rectangle([x + 1, y + s // 2 - 3, x + s - 1, y + s // 2 + 3], fill=color)
    elif kind == "radar":
        draw.ellipse([x + 2, y + 2, x + s - 2, y + s - 2], outline=color, width=2)
        draw.line([(x + s // 2, y + s // 2), (x + s - 4, y + 6)], fill=color, width=2)
        draw.ellipse([x + 7, y + 14, x + 10, y + 17], fill=color)
        draw.ellipse([x + 14, y + 7, x + 17, y + 10], fill=color)
    elif kind == "signal":
        cx, cy = x + 8, y + s - 4
        draw.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=color)
        for r in (7, 12):
            draw.arc([cx - r, cy - r, cx + r, cy + r], 270, 360, fill=color, width=2)
    elif kind == "star":
        _star(draw, x + s // 2, y + s // 2, s // 2 - 2, color)
    elif kind == "barrel":
        draw.ellipse([x + 5, y + 3, x + s - 5, y + 9], fill=color)
        draw.rectangle([x + 5, y + 6, x + s - 5, y + s - 6], fill=color)
        draw.ellipse([x + 5, y + s - 9, x + s - 5, y + s - 3], outline=color, width=1)
        draw.line([(x + 5, y + 9), (x + s - 5, y + 9)], fill=(255, 255, 255), width=1)
    else:
        draw.ellipse([x + 4, y + 4, x + s - 4, y + s - 4], outline=color, width=2)


def draw_defense(draw, kind, x, y, w, h, color):
    """Small military silhouette inside a w x h box at (x, y). All
    dimensions scale with the box so the figures read as small accents,
    roughly the size of the cards' other vector icons — clearly below
    the ~55 px version the user found too big."""
    if kind == "soldier":
        # helmet, torso, rifle — helmet height scales with the box
        hh = max(7, h // 2)
        draw.ellipse([x + 2, y, x + w - 2, y + hh], fill=color)
        draw.line([(x + 1, y + hh), (x + w - 1, y + hh)], fill=color, width=2)
        draw.polygon([(x + 3, y + hh + 1), (x + w - 3, y + hh + 1),
                      (x + w - 5, y + h), (x + 5, y + h)], fill=color)
        draw.line([(x + w - 4, y + hh - 1), (x + w - 1, y + h - 1)],
                  fill=color, width=2)
    elif kind == "rifle":
        # rifle held diagonally, barrel to the top right, stock at the bottom
        draw.line([(x + 2, y + h - 2), (x + w - 2, y + 2)], fill=color, width=3)
        draw.polygon([(x + 1, y + h - 7), (x + 10, y + h - 7),
                      (x + 7, y + h - 1), (x + 1, y + h - 1)], fill=color)
        draw.line([(x + w // 2, y + h - 6), (x + w // 2 + 3, y + h - 1)],
                  fill=color, width=2)
    elif kind == "jet":
        # delta-wing fighter flying right
        my = y + h // 2
        draw.polygon([(x + 2, my), (x + w - 14, my - 3), (x + w - 2, my),
                      (x + w - 14, my + 3)], fill=color)
        draw.polygon([(x + w // 2 - 6, my - 1), (x + w // 2 + 2, y + 1),
                      (x + w // 2 + 8, my - 1)], fill=color)
        draw.polygon([(x + w // 2 - 6, my + 1), (x + w // 2 + 2, y + h - 1),
                      (x + w // 2 + 8, my + 1)], fill=color)
        draw.polygon([(x + 4, my - 1), (x + 10, y + 3), (x + 12, my - 1)],
                     fill=color)
    elif kind == "tank":
        # hull, turret, barrel, tracks
        draw.rectangle([x + 2, y + h - 4, x + w - 2, y + h], fill=color)
        draw.rectangle([x + 4, y + h - 9, x + w - 6, y + h - 3], fill=color)
        draw.rectangle([x + w // 2 - 6, y + h - 14, x + w // 2 + 8, y + h - 8],
                       fill=color)
        draw.line([(x + w // 2 + 8, y + h - 11), (x + w - 1, y + h - 12)],
                  fill=color, width=2)
        for wx in range(x + 6, x + w - 4, 8):
            draw.ellipse([wx, y + h - 3, wx + 3, y + h], fill=(30, 30, 30))
    elif kind == "missile":
        # vertical rocket with fins and flame — wide body so it reads big
        mx = x + w // 2
        draw.polygon([(mx, y), (mx - 6, y + 6), (mx + 6, y + 6)], fill=color)
        draw.rectangle([mx - 6, y + 6, mx + 6, y + h - 6], fill=color)
        draw.polygon([(mx - 6, y + h - 6), (mx - 10, y + h - 2),
                      (mx - 6, y + h - 2)], fill=color)
        draw.polygon([(mx + 6, y + h - 6), (mx + 10, y + h - 2),
                      (mx + 6, y + h - 2)], fill=color)
        draw.polygon([(mx - 3, y + h - 2), (mx + 3, y + h - 2), (mx, y + h)],
                     fill=(255, 160, 40))
    elif kind == "shahed":
        # delta-wing flying wing, nose right
        my = y + h // 2
        draw.polygon([(x + w - 2, my), (x + 2, y + 1), (x + 10, my),
                      (x + 2, y + h - 1)], fill=color)
        draw.line([(x + 12, my - 4), (x + 12, my + 4)], fill=color, width=2)
    elif kind == "helmet":
        # filled dome so the helmet reads at a glance, plus brim and ridge
        draw.pieslice([x + 1, y + 1, x + w - 1, y + h - 5], 180, 360,
                      fill=color)
        draw.line([(x, y + h - 5), (x + w, y + h - 5)], fill=color, width=3)
        draw.line([(x + w // 2, y + 2), (x + w // 2, y + 5)], fill=color,
                  width=2)
    elif kind == "parliament":
        # domed EU parliament building with columns
        cx = x + w // 2
        draw.pieslice([cx - 7, y, cx + 7, y + 7], 180, 360, fill=color)
        draw.line([(x + 2, y + 7), (x + w - 2, y + 7)], fill=color, width=2)
        for colx in (x + 4, cx - 1, x + w - 7):
            draw.rectangle([colx, y + 8, colx + 3, y + h - 3], fill=color)
        draw.rectangle([x + 1, y + h - 3, x + w - 1, y + h], fill=color)
    elif kind == "tanker":
        # oil tanker: hull, bridge, funnel, mast
        draw.polygon([(x + 1, y + h - 6), (x + w - 2, y + h - 6),
                      (x + w - 5, y + h - 1), (x + 4, y + h - 1)],
                     fill=color)
        draw.rectangle([x + w - 13, y + 3, x + w - 6, y + h - 6], fill=color)
        draw.rectangle([x + w - 11, y + 1, x + w - 9, y + 3], fill=color)
        draw.line([(x + 6, y + 2), (x + 6, y + h - 6)], fill=color, width=2)
    elif kind == "mine":
        # spiked naval mine: circle plus 8 short spikes, all inside the box
        cx, cy = x + w // 2, y + h // 2
        draw.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=color)
        for dx, dy in ((0, -6), (0, 6), (-6, 0), (6, 0),
                       (-4, -4), (4, -4), (-4, 4), (4, 4)):
            draw.line([(cx, cy), (cx + dx, cy + dy)], fill=color, width=2)
    elif kind == "burst":
        # explosion burst: crossed spikes plus a solid centre
        cx, cy = x + w // 2, y + h // 2
        draw.line([(x + 1, cy), (x + w - 1, cy)], fill=color, width=3)
        draw.line([(cx, y + 1), (cx, y + h - 1)], fill=color, width=3)
        draw.line([(x + 2, y + 2), (x + w - 2, y + h - 2)], fill=color,
                  width=2)
        draw.line([(x + w - 2, y + 2), (x + 2, y + h - 2)], fill=color,
                  width=2)
        draw.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=color)
    elif kind == "medic":
        # aid worker / doctor: head, body, white medical cross on the chest
        cx = x + w // 2
        draw.ellipse([cx - 3, y, cx + 3, y + 5], fill=color)
        draw.polygon([(cx - 6, y + h), (cx - 5, y + 6), (cx + 5, y + 6),
                      (cx + 6, y + h)], fill=color)
        draw.rectangle([cx - 1, y + 8, cx + 1, y + h - 2],
                       fill=(255, 255, 255))
        draw.rectangle([cx - 4, y + 9, cx + 4, y + 11],
                       fill=(255, 255, 255))
    elif kind == "ballotbox":
        # ballot box with a slip sticking out of the slot
        cx = x + w // 2
        draw.polygon([(cx - 4, y + 5), (cx + 1, y + 5), (cx + 4, y),
                      (cx - 1, y)], fill=color)
        draw.rectangle([x + 2, y + 5, x + w - 2, y + h - 1], fill=color)
        draw.line([(cx - 5, y + 5), (cx + 5, y + 5)], fill=(30, 30, 30),
                  width=2)
    elif kind == "storm":
        # storm cloud with a lightning bolt
        cx = x + w // 2
        draw.ellipse([x + 1, y + 1, x + 13, y + 8], fill=color)
        draw.ellipse([x + 9, y, x + 22, y + 9], fill=color)
        draw.ellipse([x + 17, y + 2, x + w - 1, y + 8], fill=color)
        draw.polygon([(cx + 3, y + 8), (cx - 1, y + h - 2),
                      (cx + 2, y + h - 2), (cx - 1, y + 8)],
                     fill=(255, 200, 60))
    elif kind == "pole":
        # leaning power pole with crossarm and drooping wires
        draw.line([(x + 4, y + h - 1), (x + w - 7, y + 1)], fill=color,
                  width=3)
        draw.line([(x + w - 9, y + 5), (x + w - 2, y + 3)], fill=color,
                  width=2)
        draw.line([(x + 1, y + 3), (x + 7, y + 6)], fill=color, width=1)
        draw.line([(x + w - 9, y + 5), (x + w - 2, y + 8)], fill=color,
                  width=1)
    elif kind == "collapse":
        # tilted collapsed building with rubble at the base
        cx = x + w // 2
        draw.polygon([(x + 5, y + 1), (x + w - 5, y + 5),
                      (x + w - 3, y + h - 4), (x + 3, y + h - 4)],
                     fill=color)
        draw.line([(cx, y + 3), (cx + 3, y + 8)], fill=(30, 30, 30), width=1)
        draw.polygon([(x + 2, y + h - 3), (x + 9, y + h - 3),
                      (x + 5, y + h - 7)], fill=color)
        draw.polygon([(x + w - 10, y + h - 3), (x + w - 2, y + h - 3),
                      (x + w - 6, y + h - 6)], fill=color)
    elif kind == "dove":
        # dove of peace: tail, body, raised wing, head, beak
        draw.polygon([(x + 1, y + 6), (x + 9, y + 5), (x + 9, y + 9)],
                     fill=color)
        draw.ellipse([x + 7, y + 4, x + w - 7, y + h - 2], fill=color)
        draw.polygon([(x + 10, y + 5), (x + w - 10, y + 1),
                      (x + w - 8, y + 8)], fill=color)
        draw.ellipse([x + w - 9, y + 1, x + w - 2, y + 7], fill=color)
        draw.polygon([(x + w - 3, y + 3), (x + w - 1, y + 4),
                      (x + w - 3, y + 5)], fill=color)
    elif kind == "wave":
        # three flood-water wave humps, stacked
        for yy in (y, y + 5, y + 9):
            draw.arc([x + 1, yy, x + w - 1, yy + 8], 180, 360, fill=color,
                     width=2)
    elif kind == "fueltruck":
        # fuel tanker truck: tank, cab, window, wheels
        draw.rounded_rectangle([x + 2, y + 2, x + w - 11, y + h - 4],
                               radius=3, fill=color)
        draw.rectangle([x + w - 10, y + 5, x + w - 1, y + h - 4], fill=color)
        draw.rectangle([x + w - 9, y + 6, x + w - 5, y + 9],
                       fill=(30, 30, 30))
        draw.ellipse([x + 5, y + h - 4, x + 9, y + h], fill=(30, 30, 30))
        draw.ellipse([x + w - 8, y + h - 4, x + w - 4, y + h],
                     fill=(30, 30, 30))
    elif kind == "flame":
        # fuel fire: orange outer flame, pale inner flame
        cx = x + w // 2
        draw.polygon([(cx, y), (cx + 5, y + 7), (cx + 3, y + h - 1),
                      (cx - 3, y + h - 1), (cx - 5, y + 7)],
                     fill=(255, 160, 40))
        draw.polygon([(cx, y + 4), (cx + 2, y + 9), (cx, y + h - 2),
                      (cx - 2, y + 9)], fill=(255, 220, 120))
    elif kind == "handshake":
        # two clasped hands: forearms from both sides, clasp in the middle
        cx = x + w // 2
        draw.polygon([(x + 1, y + 9), (cx - 5, y + 3), (cx - 1, y + 7),
                      (x + 3, y + h - 1)], fill=color)
        draw.polygon([(x + w - 1, y + 9), (cx + 5, y + 3), (cx + 1, y + 7),
                      (x + w - 3, y + h - 1)], fill=color)
        draw.ellipse([cx - 5, y + 3, cx + 5, y + 10], fill=color)
        draw.line([(cx - 3, y + 5), (cx + 3, y + 5)], fill=(30, 30, 30),
                  width=1)
        draw.line([(cx - 3, y + 8), (cx + 3, y + 8)], fill=(30, 30, 30),
                  width=1)
    elif kind == "suitcase":
        # suitcase: body, handle arc, clasp
        cx = x + w // 2
        draw.rounded_rectangle([x + 3, y + 4, x + w - 3, y + h - 1],
                               radius=2, fill=color)
        draw.arc([cx - 5, y, cx + 5, y + 7], 180, 360, fill=color, width=2)
        draw.rectangle([cx - 2, y + 4, cx + 2, y + 7], fill=(30, 30, 30))
    elif kind == "tube":
        # tube train front: rounded body, dark window, headlights
        draw.rounded_rectangle([x + 2, y + 1, x + w - 2, y + h - 1],
                               radius=4, fill=color)
        draw.rectangle([x + 6, y + 4, x + w - 6, y + 8], fill=(30, 30, 30))
        draw.line([(x + 3, y + 10), (x + w - 3, y + 10)], fill=(30, 30, 30),
                  width=1)
        draw.ellipse([x + 5, y + h - 4, x + 8, y + h - 1],
                     fill=(255, 220, 120))
        draw.ellipse([x + w - 8, y + h - 4, x + w - 5, y + h - 1],
                     fill=(255, 220, 120))
    elif kind == "politician":
        # suited politician: head, torso, white tie
        cx = x + w // 2
        draw.ellipse([cx - 4, y, cx + 4, y + 6], fill=color)
        draw.polygon([(x + 3, y + h), (cx - 6, y + 7), (cx + 6, y + 7),
                      (x + w - 3, y + h)], fill=color)
        draw.polygon([(cx - 1, y + 7), (cx + 1, y + 7), (cx, y + h - 2)],
                     fill=(255, 255, 255))
    elif kind == "uaflag":
        # small Ukraine flag on a pole: blue over yellow
        draw.line([(x + 2, y), (x + 2, y + h)], fill=color, width=2)
        draw.rectangle([x + 4, y + 1, x + w - 1, y + 6], fill=(0, 90, 180))
        draw.rectangle([x + 4, y + 6, x + w - 1, y + 11],
                       fill=(255, 210, 0))
    elif kind == "barrel":
        # oil barrel with rim and bands
        draw.rectangle([x + 4, y + 1, x + w - 4, y + h - 1], fill=color)
        draw.line([(x + 4, y + 3), (x + w - 4, y + 3)], fill=(30, 30, 30),
                  width=2)
        draw.line([(x + 4, y + 6), (x + w - 4, y + 6)], fill=(30, 30, 30),
                  width=1)
        draw.line([(x + 4, y + 10), (x + w - 4, y + 10)], fill=(30, 30, 30),
                  width=1)
    elif kind == "pumpjack":
        # oil pumpjack: A-frame, beam, horse head, rod, counterweight
        cx = x + w // 2
        draw.polygon([(x + 6, y + h), (cx - 2, y + 3), (cx + 2, y + 3),
                      (x + w - 6, y + h)], fill=color)
        draw.line([(x + 2, y + 4), (x + w - 2, y + 1)], fill=color, width=2)
        draw.rectangle([x + w - 6, y, x + w - 1, y + 5], fill=color)
        draw.line([(x + w - 4, y + 5), (x + w - 4, y + h - 2)], fill=color,
                  width=1)
        draw.ellipse([x + 2, y + 6, x + 7, y + 11], fill=color)


def draw_globe(draw, cx, cy, r):
    """A shaded 3D globe: layered blues, highlight, meridians."""
    for i in range(r, 0, -1):
        t = i / r
        col = (int(24 + 60 * t), int(110 + 70 * t), int(150 + 80 * t))
        draw.ellipse([cx - i, cy - i, cx + i, cy + i], fill=col)
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(220, 235, 245), width=2)
    draw.ellipse([cx - r + 5, cy - r + 4, cx - r + 16, cy - r + 12], fill=(255, 255, 255))
    for wdt in (0.55, 1.0):
        draw.ellipse([cx - r * wdt, cy - r, cx + r * wdt, cy + r],
                     outline=(200, 225, 240), width=1)
    for yy in (-r * 0.5, 0, r * 0.5):
        draw.arc([cx - r, cy + yy - 6, cx + r, cy + yy + 6], 0, 180,
                 fill=(200, 225, 240), width=1)
    # a few green land dots, low key
    for gx, gy, gr in ((-0.4, -0.25, 5), (0.3, 0.1, 6), (-0.1, 0.45, 4), (0.45, -0.35, 3)):
        draw.ellipse([cx + gx * r - gr, cy + gy * r - gr,
                      cx + gx * r + gr, cy + gy * r + gr], fill=(90, 160, 110))


# --------------------------------------------------------------------- data
# (region, flag code, icon, headline, fact line) — facts verified for
# Friday 27 November 2026; nothing invented.
CARDS = [
    ("EUROPE", "eu", "globe", "EU Summit Deadlocks",
     "After 12+ hours in Brussels, no deal on the 2028\u20132034 budget or a \u20ac45bn Ukraine loan."),
    ("MIDDLE EAST", "ir", "flame", "Hormuz Tanker Hit by Mines",
     "Iran said two oil tankers were struck by naval mines near Oman's Khasab port."),
    ("MIDDLE EAST", "ps", "dove", "Gaza: 10 Killed in Strikes",
     "Israeli strikes killed 10 Palestinians on Thursday, including Hamas official Abu Nada."),
    ("EUROPE", "ua", "drone", "Ukraine Under Drone Swarm",
     "Russia launched 155 drones overnight; defences downed 110. Strikes hit 27 sites."),
    ("AMERICAS", "us", "cloud", "US Air Force Cloud Breached",
     "Hackers breached the Air Force's Cloud One service, Reuters reported."),
    ("UNITED NATIONS", "un", "wheat", "Hunger and Ebola Warnings",
     "The UN named 16 hunger hotspots. Congo's Ebola outbreak passed 12,000 cases."),
    ("EUROPE", "es", "ballot", "Spain Votes on Sunday",
     "The general election campaign ended; voters go to the polls on Sunday."),
    ("AMERICAS", "us", "storm", "Thanksgiving Storms Cut Power",
     "Severe storms disrupted electricity supplies across the United States."),
    ("ASIA", "pk", "building", "Karachi Collapse: 7 Dead",
     "Rescuers pulled more bodies from the rubble; 14 people are still missing."),
    ("AFRICA", "ss", "flag", "South Sudan Emergency Lifted",
     "President Kiir lifted the state of emergency in four states before February elections."),
    ("EUROPE", "gb", "helmet", "UK Reservists on Combat Alert",
     "Britain told 100,000 reservists to prepare for combat, a first since the Cold War."),
    ("ASIA", "id", "wave", "Indonesia Mine Flood: 13 Dead",
     "The death toll rose to 13; thirteen people remain missing."),
    ("AFRICA", "eg", "truck", "Cairo Fuel-Truck Fire Kills 31",
     "A fuel truck inferno on a highway left 31 dead."),
    ("MIDDLE EAST", "tr", "shield", "Turkey Ratifies Mecca Pact",
     "Erdogan approved the joint defence agreement with Pakistan and Saudi Arabia."),
    ("AMERICAS", "ve", "ballot", "Venezuela Eases Opposition Curbs",
     "Caracas considers removing restrictions on opposition politicians."),
    ("ASIA", "kp", "rocket", "Kim Vows More Nuclear Arms",
     "Kim Jong Un pledged new weapons after rejecting Trump's offer."),
    ("EUROPE", "gb", "chart", "UK Migration Falls to 77,000",
     "Net migration hit its lowest in three decades."),
    ("EUROPE", "gb", "tube", "London Tube Strike Begins",
     "A 24-hour strike brought disruption across the capital."),
    ("EUROPE", "ru", "radar", "Russian Sabotage Up 16%",
     "Moscow-linked sabotage across Europe rose 16% in a year; Germany and Poland hit most."),
    ("AMERICAS", "us", "star", "Trump Softens NATO Wording",
     "Trump changed a joint NATO statement's wording and rejected strikes on Iran."),
    ("EUROPE", "eu", "ballot", "24 States Back Ukraine Loan",
     "24 states backed the \u20ac45bn loan; the decision waits until December."),
    ("EUROPE", "ee", "signal", "Estonia Air Alert",
     "Estonia issued an air-threat warning as NATO jets scrambled."),
    ("EUROPE", "fr", "flag", "Macron: Don't Abandon Kyiv",
     "Macron warned against abandoning Ukraine."),
    ("MARKETS", "gb", "barrel", "Brent's First Weekly Gain",
     "Brent crude about $97.71 a barrel, first weekly gain in four weeks."),
    ("OCEANIA", "nz", "ballot", "NZ Coalition Loses Majority",
     "Final count: the ruling coalition holds 65 of 130 seats, one short of a majority. "
     "The Opportunity Party holds 7 seats."),
    ("MARKETS", "us", "chart", "Wall St's Best Week in 19 Months",
     "Wall Street capped its best week in 19 months."),
]

# defense figures per story card (headline -> figure kinds, drawn in the
# free top band next to the card's icon, at a middle size)
DEFENSE = {
    "Ukraine Under Drone Swarm": ["soldier", "shahed"],
    "US Air Force Cloud Breached": ["jet", "soldier"],
    "UK Reservists on Combat Alert": ["soldier", "tank"],
    "Turkey Ratifies Mecca Pact": ["jet", "soldier"],
    "Kim Vows More Nuclear Arms": ["soldier", "missile", "tank"],
    "Russian Sabotage Up 16%": ["soldier", "tank"],
    "Trump Softens NATO Wording": ["soldier", "jet"],
    "24 States Back Ukraine Loan": ["helmet", "rifle", "soldier"],
    "Estonia Air Alert": ["soldier", "jet"],
    "EU Summit Deadlocks": ["parliament"],
    "Hormuz Tanker Hit by Mines": ["tanker", "mine"],
    "Gaza: 10 Killed in Strikes": ["soldier", "burst"],
    "Hunger and Ebola Warnings": ["medic"],
    "Spain Votes on Sunday": ["ballotbox"],
    "Thanksgiving Storms Cut Power": ["storm", "pole"],
    "Karachi Collapse: 7 Dead": ["collapse", "helmet"],
    "South Sudan Emergency Lifted": ["dove"],
    "Indonesia Mine Flood: 13 Dead": ["helmet", "wave"],
    "Cairo Fuel-Truck Fire Kills 31": ["fueltruck", "flame"],
    "Venezuela Eases Opposition Curbs": ["handshake"],
    "UK Migration Falls to 77,000": ["suitcase"],
    "London Tube Strike Begins": ["tube"],
    "Macron: Don't Abandon Kyiv": ["politician", "uaflag"],
    "Brent's First Weekly Gain": ["barrel", "pumpjack"],
}

NUMBERS = [
    ("65/130", "NZ COALITION SEATS"),
    ("$97.71", "BRENT CRUDE"),
    ("$3,565", "GOLD"),
    ("19 MO", "WALL ST'S BEST WEEK"),
    ("77,000", "UK NET MIGRATION"),
    ("12,021", "CONGO EBOLA CASES"),
]

ALSO_ON = [
    "83 of the 155 drones were jet-powered Shaheds",
    "Opportunity Party holds 7 seats in NZ",
    "Ukraine loan decision waits until December",
    "Ebola: 12,021 infections, 5,904 deaths",
    "Venezuela considers removing restrictions on opposition politicians",
    "Kim Jong Un vowed to build more nuclear weapons after rejecting Trump's offer",
    "UK migration fell to 77,000, the lowest in three decades",
    "London Tube strike: 24-hour strike began",
]

# (lon, lat) of the 21 places marked on the map
MARKERS = [
    (4.4, 50.8), (56.2, 26.2), (34.5, 31.5), (35.2, 47.8), (-77.0, 38.9),
    (-74.0, 40.7), (-3.7, 40.4), (174.8, -41.3), (67.0, 24.9), (31.6, 4.85),
    (-0.1, 51.5), (106.8, -6.2), (31.2, 30.0), (32.9, 39.9), (-66.9, 10.5),
    (125.8, 39.0), (37.6, 55.8), (24.7, 59.4), (2.35, 48.85), (2.0, 57.0),
    (34.35, 31.42),
]


# ------------------------------------------------------------------ build
def build():
    img = Image.new("RGBA", (W, H), CREAM)
    draw = ImageDraw.Draw(img)

    # gold outer frame
    draw.rectangle([3, 3, W - 4, H - 4], outline=GOLD, width=2)

    # ---- top banner
    draw.rectangle([5, 5, W - 6, 32], fill=BAND)
    f_banner = font(SANS_B, 15)
    draw.text((14, 10), "THE WORLD IN ONE DAY", font=f_banner, fill=(232, 196, 90))
    right = "26 STORIES  \u2022  6 REGIONS  \u2022  ALL FROM THIS ONE DAY"
    draw.text((W - 14 - draw.textlength(right, font=f_banner), 10), right,
              font=f_banner, fill=WHITE)

    # ---- masthead: navy-to-teal gradient, gold rules
    grad = vgrad((W - 10, 96), NAVY_TOP, (12, 62, 78))
    img.paste(grad, (5, 32))
    draw = ImageDraw.Draw(img)
    draw.line([(5, 32), (W - 6, 32)], fill=GOLD, width=2)
    draw.line([(5, 128), (W - 6, 128)], fill=GOLD, width=2)
    # dotted world-map motif: dots only inside continent shapes, in the thin
    # strips above and below the headline — never near the letters or globe.
    rng = random.Random(20261127)
    for gx in range(14, 900, 9):
        for gy in (37, 44, 115, 122):
            lon = -180 + (gx - 5) / (W - 10) * 360
            lat = 80 - (gy - 32) / 96 * 138
            if any(point_in_poly(lon, lat, poly) for poly in CONTINENTS.values()):
                if rng.random() < 0.75:
                    draw.ellipse([gx, gy, gx + 2, gy + 2], fill=(140, 180, 205))
    # giant date headline
    f_head = font(SERIF_B, 57)
    title = "Friday 27 November 2026"
    tw = draw.textlength(title, font=f_head)
    draw.text(((W - tw) / 2 - 30, 46), title, font=f_head, fill=(250, 244, 224))
    # 3D globe at the right, clear of the headline
    draw_globe(draw, 958, 80, 36)

    # ---- sub-headline band
    draw.rectangle([5, 128, W - 6, 156], fill=(238, 230, 208))
    f_sub = font(SANS, 14)
    sub = ("NZ coalition loses its majority in final count  \u2022  "
           "Wall St caps best week in 19 months  \u2022  "
           "Iran says Hormuz tanker hit by mines")
    draw.text(((W - draw.textlength(sub, font=f_sub)) / 2, 136), sub,
              font=f_sub, fill=(24, 40, 62))
    draw.line([(5, 156), (W - 6, 156)], fill=GOLD, width=1)

    # ---- THE DAY IN NUMBERS: dark band, six raised 3D boxes
    draw.rectangle([5, 156, W - 6, 218], fill=BAND)
    f_lab = font(SANS_B, 10)
    draw.text((12, 172), "THE DAY", font=f_lab, fill=(232, 196, 90))
    draw.text((12, 186), "IN NUMBERS", font=f_lab, fill=(232, 196, 90))
    f_num = font(SANS_B, 20)
    f_nlab = font(SANS_B, 8)
    box_w, box_h, gap = 147, 50, 6
    x0 = 105
    for i, (num, lab) in enumerate(NUMBERS):
        bx = x0 + i * (box_w + gap)
        by = 162
        soft_shadow(img, (bx, by, bx + box_w, by + box_h), radius=8,
                    offset=(2, 3), alpha=110, blur=2)
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([bx, by, bx + box_w, by + box_h], radius=8,
                               fill=(44, 76, 106), outline=GOLD, width=1)
        draw.line([(bx + 5, by + 2), (bx + box_w - 5, by + 2)],
                  fill=(150, 195, 225), width=1)
        nw = draw.textlength(num, font=f_num)
        draw.text((bx + (box_w - nw) / 2, by + 5), num, font=f_num, fill=WHITE)
        lw = draw.textlength(lab, font=f_nlab)
        draw.text((bx + (box_w - lw) / 2, by + 33), lab, font=f_nlab,
                  fill=(200, 215, 230))

    # ---- story cards: 4 columns x 7 rows; last row holds the two lead
    # stories as wide cards spanning two columns each.
    cards_top, pitch, ch = 224, 91, 84
    cw = 247
    f_reg = font(SANS_B, 9)
    f_tit = font(SANS_B, 13)
    f_fac = font(SANS, 10)
    for idx, (region, flag, icon, headline, fact) in enumerate(CARDS):
        if idx < 24:
            row, col = divmod(idx, 4)
            cx = 7 + col * (cw + 7)
            w = cw
        else:
            row = 6
            col = idx - 24
            cx = 7 + col * (cw * 2 + 7)
            w = cw * 2 + 7
        cy = cards_top + row * pitch
        tint = REGION_TINT[region]
        accent = REGION_ACCENT[region]
        soft_shadow(img, (cx, cy, cx + w, cy + ch), radius=9,
                    offset=(3, 4), alpha=110, blur=3)
        draw = ImageDraw.Draw(img)
        card_face(draw, (cx, cy, cx + w, cy + ch), tint, accent)
        # flag + region label
        draw_flag(draw, cx + 6, cy + 8, flag)
        draw.text((cx + 36, cy + 9), region, font=f_reg, fill=accent)
        # icon, top right
        draw_icon(draw, icon, cx + w - 32, cy + 7, 24, accent)
        # defense figures as small accents in the free top band
        # between the region label and the icon: base widths are the
        # target sizes (big figures ~40 px, about the size of the
        # cards' other vector icons, and clearly below the ~55 px
        # version the user found too big), scaled down only enough
        # to fit the band
        figs = DEFENSE.get(headline, [])
        if figs:
            base_w = {"soldier": 20, "jet": 40, "tank": 40, "missile": 20,
                      "shahed": 40, "helmet": 28, "rifle": 28,
                      "parliament": 40, "tanker": 40, "mine": 20,
                      "burst": 20, "medic": 28, "ballotbox": 28,
                      "storm": 28, "pole": 20, "collapse": 40, "dove": 28,
                      "wave": 28, "fueltruck": 40, "flame": 20,
                      "handshake": 28, "suitcase": 28, "tube": 40,
                      "politician": 28, "uaflag": 20, "barrel": 28,
                      "pumpjack": 40}
            gap = 6
            zone_x0 = cx + 36 + draw.textlength(region, font=f_reg) + 6
            zone_x1 = cx + w - 37
            avail = zone_x1 - zone_x0
            natural = sum(base_w[k] for k in figs) + gap * (len(figs) - 1)
            scale = min(1.0, 0.85 * avail / natural) if natural else 1.0
            widths = [max(12, int(base_w[k] * scale)) for k in figs]
            total = sum(widths) + gap * (len(figs) - 1)
            while total > avail and max(widths) > 12:
                i = widths.index(max(widths))
                widths[i] -= 1
                total -= 1
            fx = zone_x1 - total
            # figures in a darker shade of the accent so they stand out
            # from the card's accent top strip instead of blending into it
            dark = tuple(max(0, int(c * 0.55)) for c in accent)
            # figures sit 5 px below the accent top strip (strip ends at
            # cy+5) so no figure ever touches the strip or the top border
            for k, fw in zip(figs, widths):
                draw_defense(draw, k, fx, cy + 10, fw, 14, dark)
                fx += fw + gap
        # headline, up to 2 lines
        lines = wrap_text(draw, headline, f_tit, w - 12)[:2]
        ty = cy + 27
        for ln in lines:
            draw.text((cx + 6, ty), ln, font=f_tit, fill=INK)
            ty += 15
        # fact, up to 2 lines, with breathing room above the bottom border
        flines = wrap_text(draw, fact, f_fac, w - 12)[:2]
        fy = ty + 2
        for ln in flines:
            draw.text((cx + 6, fy), ln, font=f_fac, fill=(60, 58, 52))
            fy += 12

    # ---- ALSO ON + WHERE IT HAPPENED
    bot_top, bot_h = 860, 128
    # left panel: numbered list
    soft_shadow(img, (5, bot_top, 610, bot_top + bot_h), radius=9,
                offset=(3, 4), alpha=100, blur=3)
    draw = ImageDraw.Draw(img)
    card_face(draw, (5, bot_top, 610, bot_top + bot_h), PAPER, (190, 60, 50))
    f_also = font(SANS_B, 12)
    draw.text((16, bot_top + 8), "ALSO ON FRIDAY 27 NOVEMBER", font=f_also,
              fill=(170, 40, 35))
    f_item = font(SANS, 10)
    for i, item in enumerate(ALSO_ON):
        col = 0 if i < 4 else 1
        row = i % 4
        ix = 16 + col * 300
        iy = bot_top + 32 + row * 24
        draw.text((ix, iy), f"{i + 1}.", font=font(SANS_B, 10), fill=(170, 40, 35))
        lines = wrap_text(draw, item, f_item, 268)[:2]
        ly = iy
        for ln in lines:
            draw.text((ix + 18, ly), ln, font=f_item, fill=INK)
            ly += 12
    # right panel: map
    mx0, my0, mw, mh = 618, bot_top, 401, bot_h
    soft_shadow(img, (mx0, my0, mx0 + mw, my0 + mh), radius=9,
                offset=(3, 4), alpha=100, blur=3)
    draw = ImageDraw.Draw(img)
    card_face(draw, (mx0, my0, mx0 + mw, my0 + mh), (234, 240, 244), (40, 90, 160))
    draw.text((mx0 + 12, my0 + 8), "WHERE IT HAPPENED", font=f_also, fill=(24, 40, 62))
    map_x, map_y, map_w, map_h = mx0 + 8, my0 + 26, mw - 16, mh - 46
    for poly in CONTINENTS.values():
        pts = [lonlat_to_xy(lon, lat, map_x, map_y, map_w, map_h) for lon, lat in poly]
        draw.polygon(pts, fill=(178, 196, 168), outline=(120, 140, 120))
    # New Zealand dots
    for lon, lat in ((167, -45), (174, -41)):
        nx, ny = lonlat_to_xy(lon, lat, map_x, map_y, map_w, map_h)
        draw.ellipse([nx - 2, ny - 2, nx + 2, ny + 2], fill=(178, 196, 168))
    for lon, lat in MARKERS:
        px, py = lonlat_to_xy(lon, lat, map_x, map_y, map_w, map_h)
        draw.ellipse([px - 2.5, py - 2.5, px + 2.5, py + 2.5],
                     fill=(200, 40, 40), outline=WHITE, width=1)
    draw.text((mx0 + 12, my0 + mh - 16), "21 places marked", font=f_item,
              fill=(90, 90, 90))

    # ---- DATE CHECK footer
    draw.rectangle([5, 988, W - 6, 1017], fill=BAND)
    draw.text((14, 995), "DATE CHECK", font=font(SANS_B, 11), fill=(232, 196, 90))
    draw.text((120, 995),
              "Every story on this page happened or was first reported on Friday 27 November 2026 (UTC).",
              font=font(SANS, 11), fill=WHITE)

    img.convert("RGB").save(OUT, optimize=True)
    print("saved", OUT)


if __name__ == "__main__":
    build()
