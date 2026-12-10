"""WeMath punch cards: business-card size (3.5 x 2 in), 10 to a letter sheet, colour and black-and-white.

Run from the curriculum folder:  python punch-cards/build_punch_cards.py
Writes punch-cards/color/ and punch-cards/black-and-white/ (or $WEMATH_OUT/punch-cards/...):
  <nn>-<design>.pdf   page 1: ten copies of the card, page 2: ten backs (print double-sided)
  all-punch-cards.pdf one of every design and both backs, to look at or print a sampler
  backs.pdf           a sheet of each back
Same fonts as build_worksheets.py (Avenir Next + Arial Rounded on the Mac, WEMATH_PREVIEW_FONTS elsewhere).
"""
import math
import os
from pathlib import Path
from types import SimpleNamespace

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import letter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

HERE = Path(__file__).resolve().parent
AVENIR = "/System/Library/Fonts/Avenir Next.ttc"
PREVIEW_FONTS = None if Path(AVENIR).exists() else os.environ.get("WEMATH_PREVIEW_FONTS")
if PREVIEW_FONTS:
    for name, file in [("Av", "Inter-Regular"), ("AvM", "Inter-Medium"), ("AvD", "Inter-SemiBold"),
                       ("AvB", "Inter-Bold"), ("Rnd", "LiberationSans-Bold")]:
        pdfmetrics.registerFont(TTFont(name, f"{PREVIEW_FONTS}/{file}.ttf"))
else:
    for name, idx in [("Av", 7), ("AvM", 5), ("AvD", 2), ("AvB", 0)]:
        pdfmetrics.registerFont(TTFont(name, AVENIR, subfontIndex=idx))
    pdfmetrics.registerFont(TTFont("Rnd", "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"))

PW, PH = letter
CW, CH = 252, 144  # one card, 3.5 x 2 in
COLS, ROWS = 2, 5
X0, Y0 = (PW - COLS * CW) / 2, (PH - ROWS * CH) / 2

# The buddies mark (assets/wemath-logo.svg), same as build_worksheets.LOGO_PIECES.
LOGO_PIECES = [("#1d63e0", [(12, 12), (60, 12), (60, 40), (40, 40), (40, 88), (12, 88)]),
               ("#f08c00", [(70, 12), (88, 12), (88, 88), (50, 88), (50, 50), (70, 50)])]

T = None


def theme(color):
    """Colour: blue and orange with light tints. Black-and-white: outlines only, no fills."""
    if color:
        return SimpleNamespace(
            color=True, ink=HexColor("#0f2742"), text2=HexColor("#5b6b80"), muted=HexColor("#94a3b8"),
            line=HexColor("#d3dbe6"), a=HexColor("#1d63e0"), b=HexColor("#f08c00"), red=HexColor("#e03131"),
            a_tint=HexColor("#dbe8fd"), b_tint=HexColor("#fff0d9"), red_tint=HexColor("#ffe3e3"),
            panel=HexColor("#f3f7fe"), panel_line=HexColor("#c9defc"),
            crust=HexColor("#f5d9a8"), cheese=HexColor("#fff6e8"))
    ink = HexColor("#111111")
    return SimpleNamespace(
        color=False, ink=ink, text2=HexColor("#444444"), muted=HexColor("#8a8a8a"), line=HexColor("#c4c4c4"),
        a=ink, b=ink, red=ink, a_tint=None, b_tint=None, red_tint=None, panel=None, panel_line=ink,
        crust=None, cheese=None)


# ---------- small drawing helpers ----------

def draw_logo(c, x, y, size):
    k = size / 88
    c.setLineJoin(1)
    c.setLineWidth(5 * k)
    for i, (hexcol, pts) in enumerate(LOGO_PIECES):
        col = HexColor(hexcol) if T.color else (T.ink if i == 0 else T.muted)
        c.setFillColor(col)
        c.setStrokeColor(col)
        p = c.beginPath()
        for j, (px, py) in enumerate(pts):
            (p.moveTo if j == 0 else p.lineTo)(x + (px - 6) * k, y + (94 - py) * k)
        p.close()
        c.drawPath(p, stroke=1, fill=1)
    c.setLineJoin(0)


def text(c, x, y, s, font="Av", size=8, color=None, anchor="left"):
    c.setFillColor(color if color is not None else T.ink)
    c.setFont(font, size)
    w = pdfmetrics.stringWidth(s, font, size)
    if anchor == "center":
        x -= w / 2
    elif anchor == "right":
        x -= w
    c.drawString(x, y, s)
    return w


def lines_of(c, x, y, rows, size=8, gap=None, font="Av", color=None, anchor="left"):
    gap = gap or size * 1.3
    for i, s in enumerate(rows):
        text(c, x, y - i * gap, s, font, size, color if color is not None else T.text2, anchor)


def shape(c, pts, stroke, fill, width=1.4, close=True, join=1):
    p = c.beginPath()
    for j, (px, py) in enumerate(pts):
        (p.moveTo if j == 0 else p.lineTo)(px, py)
    if close:
        p.close()
    c.setLineJoin(join)
    c.setLineWidth(width)
    if stroke is not None:
        c.setStrokeColor(stroke)
    if fill is not None:
        c.setFillColor(fill)
    c.drawPath(p, stroke=1 if stroke is not None else 0, fill=1 if fill is not None else 0)
    c.setLineJoin(0)


def circle(c, x, y, r, stroke, fill, width=1.4):
    c.setLineWidth(width)
    if stroke is not None:
        c.setStrokeColor(stroke)
    if fill is not None:
        c.setFillColor(fill)
    c.circle(x, y, r, stroke=1 if stroke is not None else 0, fill=1 if fill is not None else 0)


def spot(c, x, y, r, which="a", label=None, size=None):
    """A punch spot: a ring with a light tint and a small count in it."""
    col, tint = {"a": (T.a, T.a_tint), "b": (T.b, T.b_tint), "red": (T.red, T.red_tint)}[which]
    circle(c, x, y, r, col, tint if tint is not None else white, 1.5)
    if label is not None:
        size = size or max(5.5, r * 0.85)
        text(c, x, y - size * 0.36, str(label), "Rnd", size, col if T.color else T.muted, "center")


def star_pts(cx, cy, R, r=None, n=5, rot=90):
    r = r if r is not None else R * 0.45
    pts = []
    for i in range(2 * n):
        rad = R if i % 2 == 0 else r
        a = math.radians(rot + i * 180 / n)
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    return pts


def twinkle(c, x, y, s=3.2):
    """A tiny plus sign used as a star in the sky."""
    c.setStrokeColor(T.b if T.color else T.muted)
    c.setLineWidth(1.1)
    c.setLineCap(1)
    c.line(x - s, y, x + s, y)
    c.line(x, y - s, x, y + s)
    c.setLineCap(0)


def header(c, title):
    draw_logo(c, 10, 121, 15)
    text(c, 29, 125, "WeMath", "AvB", 9.5)
    text(c, 242, 124.5, title, "AvB", 12, T.a if T.color else T.ink, "right")
    c.setStrokeColor(T.line)
    c.setLineWidth(0.6)
    c.line(10, 116, 242, 116)


# ---------- the designs (each draws one card in local coordinates, 0..252 x 0..144) ----------

def d_ten_frame(c):
    header(c, "Ten Buddies")
    cell, x0, y0 = 28, 14, 34
    c.setStrokeColor(T.ink)
    c.setLineWidth(1.6)
    c.rect(x0, y0, 5 * cell, 2 * cell)
    c.setLineWidth(0.8)
    for i in range(1, 5):
        c.line(x0 + i * cell, y0, x0 + i * cell, y0 + 2 * cell)
    c.line(x0, y0 + cell, x0 + 5 * cell, y0 + cell)
    for i in range(10):
        row, col = divmod(i, 5)
        spot(c, x0 + cell * (col + 0.5), y0 + cell * (1.5 - row), 10, "a" if row == 0 else "b", i + 1)
    text(c, x0 + 2.5 * cell, 17, "Fill the ten-frame!", "AvD", 8.5, T.text2, "center")
    shape(c, star_pts(204, 62, 36, 16), T.b, T.b_tint, 1.8)
    text(c, 204, 60, "10", "Rnd", 17, T.ink, "center")
    text(c, 204, 49, "Prize!", "AvB", 7, T.ink, "center")


def d_twenty(c):
    header(c, "Twenty Club")
    cell = 22
    for f, x0 in enumerate((10, 132)):
        y0 = 44
        c.setStrokeColor(T.ink)
        c.setLineWidth(1.5)
        c.rect(x0, y0, 5 * cell, 2 * cell)
        c.setLineWidth(0.7)
        for i in range(1, 5):
            c.line(x0 + i * cell, y0, x0 + i * cell, y0 + 2 * cell)
        c.line(x0, y0 + cell, x0 + 5 * cell, y0 + cell)
        for i in range(10):
            row, col = divmod(i, 5)
            spot(c, x0 + cell * (col + 0.5), y0 + cell * (1.5 - row), 8, "a" if f == 0 else "b", f * 10 + i + 1, 6)
        text(c, x0 + 2.5 * cell, 98, "first 10" if f == 0 else "10 more", "AvD", 7.5, T.text2, "center")
    text(c, 126, 22, "Two full frames make 20!", "AvD", 8.5, T.text2, "center")


def d_rocket(c):
    header(c, "Blast Off!")
    for i in range(10):
        row, col = divmod(i, 5)
        spot(c, 26 + col * 34, 84 - row * 38, 12, "a" if row == 0 else "b", 10 - i)
    for x, y in [(178, 100), (236, 92), (170, 28), (240, 40), (196, 14)]:
        twinkle(c, x, y)
    # rocket
    cx = 210
    shape(c, [(cx - 12, 34), (cx - 12, 82), (cx, 104), (cx + 12, 82), (cx + 12, 34)], T.ink, T.panel or white, 1.6)
    shape(c, [(cx - 12, 46), (cx - 22, 30), (cx - 12, 36)], T.ink, T.a if T.color else white, 1.4)
    shape(c, [(cx + 12, 46), (cx + 22, 30), (cx + 12, 36)], T.ink, T.a if T.color else white, 1.4)
    shape(c, [(cx - 8, 34), (cx, 16), (cx + 8, 34)], T.b, T.b_tint or white, 1.4)
    shape(c, [(cx - 4, 34), (cx, 24), (cx + 4, 34)], T.b, T.b if T.color else white, 1.0)
    circle(c, cx, 68, 6.5, T.ink, T.a_tint or white, 1.4)
    text(c, 94, 18, "Count down: 10, 9, 8 ... blast off!", "AvD", 7.5, T.text2, "center")


def d_pizza(c):
    header(c, "Pizza Party")
    cx, cy, R = 60, 60, 47
    circle(c, cx, cy, R, T.b if T.color else T.ink, T.crust or white, 1.8)
    circle(c, cx, cy, R - 6, T.b if T.color else T.ink, T.cheese or white, 0.8)
    c.setStrokeColor(T.b if T.color else T.ink)
    c.setLineWidth(1.0)
    for i in range(8):
        a = math.radians(90 - i * 45)
        c.line(cx, cy, cx + R * math.cos(a), cy + R * math.sin(a))
    for i in range(8):
        a = math.radians(90 - 22.5 - i * 45)
        spot(c, cx + 27 * math.cos(a), cy + 27 * math.sin(a), 9, "red", i + 1)
    lines_of(c, 122, 92, ["Punch a pepperoni", "every time you come."], 8.5)
    text(c, 122, 56, "8 slices", "AvB", 13, T.ink)
    text(c, 122, 40, "= 1 whole pizza!", "AvB", 11, T.b if T.color else T.ink)
    text(c, 122, 20, "Then it's party time.", "Av", 8, T.text2)


def band_path(c, pts_fn, width):
    """Draw a road: a wide outline, then a lighter inside."""
    for w, col in ((width, T.panel_line), (width - 2.6, T.a_tint or white)):
        p = c.beginPath()
        pts_fn(p)
        c.setLineWidth(w)
        c.setStrokeColor(col)
        c.setLineCap(1)
        c.setLineJoin(1)
        c.drawPath(p, stroke=1, fill=0)
    c.setLineCap(0)
    c.setLineJoin(0)


def trophy(c, x, y, s=1.0):
    col, tint = (T.b, T.b_tint) if T.color else (T.ink, white)
    shape(c, [(x - 9 * s, y + 22 * s), (x + 9 * s, y + 22 * s), (x + 7 * s, y + 10 * s), (x + 2 * s, y + 7 * s),
              (x + 2 * s, y + 3 * s), (x + 6 * s, y), (x - 6 * s, y), (x - 2 * s, y + 3 * s), (x - 2 * s, y + 7 * s),
              (x - 7 * s, y + 10 * s)], col, tint, 1.4)
    c.setStrokeColor(col)
    c.setLineWidth(1.4)
    c.arc(x - 14 * s, y + 12 * s, x - 6 * s, y + 21 * s, 90, 180)
    c.arc(x + 6 * s, y + 12 * s, x + 14 * s, y + 21 * s, -90, 180)


def d_path(c):
    header(c, "Math Quest")
    xs = [52 + i * 31 for i in range(6)]
    top, bot, r = 88, 42, 23

    def route(p):
        p.moveTo(42, top)
        p.lineTo(xs[-1], top)
        p.arcTo(xs[-1] - r, bot, xs[-1] + r, top, 90, -180)
        p.lineTo(42, bot)
    band_path(c, route, 24)
    n = 0
    for row, y in ((0, top), (1, bot)):
        for x in (xs if row == 0 else xs[::-1]):
            n += 1
            spot(c, x, y, 9.5, "a" if row == 0 else "b", n)
    text(c, 19, top - 3, "GO", "AvB", 8.5, T.ink, "center")
    trophy(c, 18, bot - 11, 0.9)
    text(c, 126, 13, "Punch your way to the prize!", "AvD", 7.5, T.text2, "center")


def d_clock(c):
    header(c, "Around the Clock")
    cx, cy, R = 60, 60, 48
    circle(c, cx, cy, R, T.ink, T.panel or white, 2)
    for h in range(1, 13):
        a = math.radians(90 - h * 30)
        spot(c, cx + 37 * math.cos(a), cy + 37 * math.sin(a), 8.5, "b" if h == 12 else "a", h, 7)
    c.setLineCap(1)
    c.setStrokeColor(T.a)
    c.setLineWidth(3.6)
    a = math.radians(90 - 10 * 30 - 5)
    c.line(cx, cy, cx + 15 * math.cos(a), cy + 15 * math.sin(a))
    c.setStrokeColor(T.b)
    c.setLineWidth(1.8)
    c.line(cx, cy, cx, cy + 24)
    c.setLineCap(0)
    circle(c, cx, cy, 2.6, None, T.ink)
    lines_of(c, 124, 92, ["Punch one hour", "every time you come."], 8.5)
    text(c, 124, 56, "12 punches", "AvB", 13, T.ink)
    text(c, 124, 40, "= all the way around!", "AvB", 10, T.b if T.color else T.ink)


def d_gumball(c):
    header(c, "Gumball Goals")
    cx, cy, R = 64, 70, 39
    col = T.ink
    # stand
    shape(c, [(cx - 22, 10), (cx + 22, 10), (cx + 17, 34), (cx - 17, 34)], col, T.a if T.color else white, 1.5)
    c.setFillColor(white)
    c.roundRect(cx - 7, 18, 14, 8, 2, stroke=0, fill=1)
    c.setStrokeColor(col)
    c.setLineWidth(1.0)
    c.roundRect(cx - 7, 18, 14, 8, 2, stroke=1, fill=0)
    circle(c, cx, cy, R, col, white, 1.8)
    balls = [(-17, 21), (0, 21), (17, 21), (-25.5, 4), (-8.5, 4), (8.5, 4), (25.5, 4),
             (-25.5, -13), (-8.5, -13), (8.5, -13), (25.5, -13), (0, -29)]
    for i, (dx, dy) in enumerate(balls):
        spot(c, cx + dx, cy + dy, 8, "ab"[(i + (i // 4)) % 2], i + 1, 6.5)
    lines_of(c, 124, 92, ["Punch a gumball", "for every visit."], 8.5)
    text(c, 124, 56, "Fill it up,", "AvB", 13, T.ink)
    text(c, 124, 40, "win a prize!", "AvB", 12, T.b if T.color else T.ink)


def d_caterpillar(c):
    header(c, "Count-a-pillar")
    pts = [(20 + i * 19.6, 62 + 7 * math.sin(i * 0.95)) for i in range(10)]
    c.setStrokeColor(T.ink)
    c.setLineWidth(1.3)
    c.setLineCap(1)
    for x, y in pts:
        c.line(x - 3, y - 11, x - 5, y - 18)
        c.line(x + 3, y - 11, x + 5, y - 18)
    c.setLineCap(0)
    for i, (x, y) in enumerate(pts):
        spot(c, x, y, 11, "ab"[i % 2], i + 1)
    hx, hy = 221, 70
    c.setStrokeColor(T.ink)
    c.setLineWidth(1.3)
    c.line(hx - 5, hy + 13, hx - 10, hy + 28)
    c.line(hx + 5, hy + 13, hx + 10, hy + 28)
    circle(c, hx - 10, hy + 29, 2.6, T.ink, T.b if T.color else white, 1)
    circle(c, hx + 10, hy + 29, 2.6, T.ink, T.b if T.color else white, 1)
    circle(c, hx, hy, 15, T.ink, T.b_tint or white, 1.6)
    circle(c, hx - 5, hy + 3, 2.2, None, T.ink)
    circle(c, hx + 5, hy + 3, 2.2, None, T.ink)
    c.setLineWidth(1.3)
    c.arc(hx - 6, hy - 8, hx + 6, hy + 2, 200, 140)
    text(c, 120, 18, "Every punch helps it grow!", "AvD", 8, T.text2, "center")


def d_ice_cream(c):
    header(c, "Scoop Stack")
    lines_of(c, 12, 96, ["Stack a scoop", "for every visit."], 8.5)
    text(c, 12, 58, "3 cones", "AvB", 13, T.ink)
    text(c, 12, 42, "= a treat!", "AvB", 12, T.b if T.color else T.ink)
    n = 0
    for k, cx in enumerate((132, 172, 212)):
        cone_col = T.b if T.color else T.ink
        shape(c, [(cx - 11, 37), (cx + 11, 37), (cx, 10)], cone_col, T.crust or white, 1.4)
        c.setStrokeColor(cone_col)
        c.setLineWidth(0.6)
        for t in (0.35, 0.7):
            c.line(cx - 11 + 11 * t, 37 - 27 * t * 0.6, cx + 11 - 11 * t * 0.3, 37)
        for j in range(4):
            n += 1
            spot(c, cx, 47 + j * 18.5, 9.5, "a" if (k + j) % 2 == 0 else "b", n)


def d_mountain(c):
    header(c, "Climb the Mountain")
    base, peak_x, peak_y = 10, 126, 100
    shape(c, [(10, base), (242, base), (peak_x, peak_y)], T.a if T.color else T.ink, T.a_tint or white, 1.6)
    shape(c, [(peak_x - 19, 84), (peak_x - 9, 88), (peak_x, 82), (peak_x + 9, 88), (peak_x + 19, 84),
              (peak_x, peak_y)], T.a if T.color else T.ink, white, 1.2)
    # flag
    c.setStrokeColor(T.ink)
    c.setLineWidth(1.4)
    c.line(peak_x, peak_y, peak_x, peak_y + 13)
    shape(c, [(peak_x, peak_y + 13), (peak_x + 13, peak_y + 9.5), (peak_x, peak_y + 6)], T.b, T.b if T.color else white, 1.2)
    stops = [(48, 26), (84, 26), (120, 26), (156, 26), (192, 26), (166, 50), (130, 50), (94, 50), (110, 71), (142, 71)]
    c.setDash(2.5, 2.5)
    c.setStrokeColor(T.ink if not T.color else T.text2)
    c.setLineWidth(1.0)
    p = c.beginPath()
    p.moveTo(*stops[0])
    for s in stops[1:]:
        p.lineTo(*s)
    p.lineTo(peak_x, 90)
    c.drawPath(p, stroke=1, fill=0)
    c.setDash()
    for i, (x, y) in enumerate(stops):
        spot(c, x, y, 9, "b" if i >= 8 else "a", i + 1)


def d_hundred(c):
    header(c, "100 Club")
    cell, x0, y0 = 9.6, 12, 11
    c.setStrokeColor(T.line)
    c.setLineWidth(0.5)
    for i in range(11):
        c.setStrokeColor(T.ink if i in (0, 5, 10) else (T.panel_line if T.color else T.line))
        c.setLineWidth(1.2 if i in (0, 10) else (0.9 if i == 5 else 0.5))
        c.line(x0 + i * cell, y0, x0 + i * cell, y0 + 10 * cell)
        c.line(x0, y0 + i * cell, x0 + 10 * cell, y0 + i * cell)
    text(c, x0 + cell / 2, y0 + 9 * cell + 2.6, "1", "Rnd", 5.5, T.muted, "center")
    text(c, x0 + 9.5 * cell, y0 + 2.6, "100", "Rnd", 4.6, T.muted, "center")
    lines_of(c, 124, 96, ["Color in one square", "for every page you finish."], 8.5)
    text(c, 124, 58, "100 pages", "AvB", 13, T.ink)
    text(c, 124, 42, "= 100 Club!", "AvB", 12, T.b if T.color else T.ink)
    text(c, 124, 18, "Stamp, punch or color.", "Av", 8, T.text2)


def d_stars(c):
    header(c, "Star Student")
    n = 0
    for row, y in ((0, 82), (1, 44)):
        for k in range(5):
            n += 1
            x = 42 + k * 42
            col, tint = (T.a, T.a_tint) if row == 0 else (T.b, T.b_tint)
            shape(c, star_pts(x, y, 17, 8), col, tint or white, 1.5)
            text(c, x, y - 3.5, str(n), "Rnd", 8, col if T.color else T.muted, "center")
    text(c, 126, 14, "10 stars = you're a star!", "AvD", 8, T.text2, "center")


def d_buddies(c):
    header(c, "Buddy Pairs")
    for i in range(5):
        x = 34 + i * 46
        c.setStrokeColor(T.ink)
        c.setLineWidth(1.4)
        c.setFillColor(white)
        c.roundRect(x - 15, 34, 30, 68, 6, stroke=1, fill=1)
        c.setLineWidth(0.8)
        c.line(x - 10, 68, x + 10, 68)
        spot(c, x, 85, 11, "a", i + 1, 10)
        spot(c, x, 51, 11, "b", 9 - i, 10)
    text(c, 126, 16, "Ten buddies always make 10!", "AvD", 8.5, T.text2, "center")


def d_passport(c):
    header(c, "Packet Passport")
    w, h, gap = 52, 42, 8
    for row in range(2):
        for k in range(4):
            x, y = 12 + k * (w + gap), 65 - row * (h + 6)
            c.setStrokeColor(T.a if (row + k) % 2 == 0 else T.b)
            c.setLineWidth(1.2)
            c.setDash(3, 2.2)
            c.setFillColor(white)
            c.roundRect(x, y, w, h, 6, stroke=1, fill=0)
            c.setDash()
            text(c, x + 6, y + 5, "Packet", "Av", 6, T.text2)
            c.setStrokeColor(T.line)
            c.setLineWidth(0.6)
            c.line(x + 28, y + 5, x + w - 6, y + 5)
    text(c, 126, 7, "Stamp a box for every packet you finish.", "Av", 6.5, T.text2, "center")


def d_buddies_logo(c):
    """Big buddies mark on the left; the punch spots sit in the two buddy colours like the logo."""
    header(c, "Buddy Badge")
    draw_logo(c, 8, 16, 84)
    for i in range(8):
        row, col = divmod(i, 4)
        spot(c, 116 + col * 34, 84 - row * 40, 12, "a" if row == 0 else "b", i + 1)
    text(c, 167, 18, "8 punches = a buddy badge!", "AvD", 8, T.text2, "center")


DESIGNS = [
    ("ten-buddies", d_ten_frame), ("twenty-club", d_twenty), ("blast-off", d_rocket),
    ("pizza-party", d_pizza), ("math-quest", d_path), ("around-the-clock", d_clock),
    ("gumball-goals", d_gumball), ("count-a-pillar", d_caterpillar), ("scoop-stack", d_ice_cream),
    ("climb-the-mountain", d_mountain), ("hundred-club", d_hundred), ("star-student", d_stars),
    ("buddy-pairs", d_buddies), ("packet-passport", d_passport), ("buddy-badge", d_buddies_logo),
]


# ---------- backs ----------

def back_info(c):
    draw_logo(c, 12, 112, 20)
    text(c, 38, 117, "WeMath", "AvB", 13)
    text(c, 240, 118, "Practice. Punch. Prize!", "AvD", 8, T.b if T.color else T.text2, "right")
    rows = [("This card belongs to", 92), ("When it's full, I get", 66), ("Started", 40)]
    for label, y in rows:
        text(c, 14, y, label, "AvD", 8, T.text2)
        c.setStrokeColor(T.line if T.color else T.muted)
        c.setLineWidth(0.8)
        c.line(14, y - 12, 238, y - 12)
    text(c, 132, 40, "Finished", "AvD", 8, T.text2)
    text(c, 14, 10, "Teacher initials", "Av", 7, T.muted)
    c.line(78, 10, 130, 10)


def back_logo(c):
    draw_logo(c, 96, 52, 60)
    text(c, 126, 30, "WeMath", "AvB", 18, T.ink, "center")
    text(c, 126, 16, "Every punch is practice. Keep going!", "Av", 8, T.text2, "center")


BACKS = [("back-info", back_info), ("back-logo", back_logo)]


# ---------- sheets ----------

def cut_marks(c):
    c.setStrokeColor(HexColor("#9aa5b1"))
    c.setLineWidth(0.5)
    xs = [X0 + i * CW for i in range(COLS + 1)]
    ys = [Y0 + j * CH for j in range(ROWS + 1)]
    for x in xs:
        c.line(x, Y0 - 22, x, Y0 - 6)
        c.line(x, Y0 + ROWS * CH + 6, x, Y0 + ROWS * CH + 22)
    for y in ys:
        c.line(X0 - 22, y, X0 - 6, y)
        c.line(X0 + COLS * CW + 6, y, X0 + COLS * CW + 22, y)


def card_at(c, i, fn):
    col, row = i % COLS, i // COLS
    c.saveState()
    c.translate(X0 + col * CW, Y0 + (ROWS - 1 - row) * CH)
    c.setStrokeColor(HexColor("#e6e9ee"))
    c.setLineWidth(0.4)
    c.rect(0, 0, CW, CH)  # faint cutting guide
    p = c.beginPath()
    p.rect(0, 0, CW, CH)
    c.clipPath(p, stroke=0, fill=0)
    fn(c)
    c.restoreState()


def sheet(c, fns, label):
    for i, fn in enumerate(fns[:COLS * ROWS]):
        card_at(c, i, fn)
    cut_marks(c)
    text(c, PW / 2, 12, label, "Av", 7, HexColor("#9aa5b1"), "center")
    c.showPage()


def build(out_root):
    global T
    for color in (True, False):
        T = theme(color)
        ink = "color" if color else "black-and-white"
        out = out_root / ink
        out.mkdir(parents=True, exist_ok=True)
        for n, (slug, fn) in enumerate(DESIGNS, 1):
            c = canvas.Canvas(str(out / f"{n:02d}-{slug}.pdf"), pagesize=letter)
            c.setTitle(f"WeMath punch card: {slug.replace('-', ' ')}")
            sheet(c, [fn] * 10, "WeMath punch cards · print at 100% · cut on the marks")
            sheet(c, [back_info] * 10, "Backs · print on the other side (flip on the long edge)")
            c.save()
        c = canvas.Canvas(str(out / "all-punch-cards.pdf"), pagesize=letter)
        c.setTitle("WeMath punch cards: all designs")
        fns = [fn for _, fn in DESIGNS] + [fn for _, fn in BACKS]
        for start in range(0, len(fns), 10):
            sheet(c, fns[start:start + 10], "WeMath punch cards · every design")
        c.save()
        c = canvas.Canvas(str(out / "backs.pdf"), pagesize=letter)
        c.setTitle("WeMath punch cards: backs")
        for _, fn in BACKS:
            sheet(c, [fn] * 10, "Backs · print on the other side (flip on the long edge)")
        c.save()
    print(f"{len(DESIGNS)} designs, {len(BACKS)} backs, colour and black-and-white -> {out_root}")


if __name__ == "__main__":
    root = Path(os.environ["WEMATH_OUT"]) / "punch-cards" if os.environ.get("WEMATH_OUT") else HERE
    build(root)
