#!/usr/bin/env python3
"""News Image 5 December 2026 - front-page newspaper of the day's world news.

Draws a 1024x1024 PNG with the Python standard library only (no PIL, no
network, no external files). Every glyph and every scene is drawn from data
defined in this file. Writes /output/entry.png (or $MAKEFUN_OUTPUT_DIR).
Deterministic: same bytes on every run.
"""

import os
import struct
import zlib

W = 1024
H = 1024
OUT = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")

# ---------------------------------------------------------------- palette
INK = (26, 26, 26)          # near-black text
PAPER = (250, 247, 238)      # newsprint cream
PAPER2 = (242, 236, 222)     # slightly darker cream
NAVY = (18, 38, 66)          # masthead
NAVY2 = (28, 56, 92)
RED = (178, 34, 34)          # accent / breaking
RED2 = (205, 60, 50)
BLUE = (36, 90, 158)
SKY = (168, 205, 232)
SKY2 = (120, 170, 215)
GOLD = (212, 160, 40)
GREEN = (46, 125, 70)
GREY = (110, 110, 105)
LGREY = (200, 198, 188)
WHITE = (255, 255, 255)
BLACK = (10, 10, 10)
ORANGE = (224, 122, 26)
YELLOW = (240, 200, 60)
BROWN = (122, 84, 52)
TEAL = (24, 130, 128)
PURPLE = (96, 70, 140)
PINK = (214, 140, 160)
SAND = (226, 205, 160)
SEA = (52, 120, 160)
SEA2 = (30, 90, 130)
DARK = (40, 44, 52)

# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill(bg)

    def fill(self, c):
        r, g, b = c
        row = bytes((r, g, b)) * self.w
        for y in range(self.h):
            self.px[y * self.w * 3:(y + 1) * self.w * 3] = row

    def rect(self, x, y, w, h, c):
        if w <= 0 or h <= 0:
            return
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        r, g, b = c
        row = bytes((r, g, b)) * (x1 - x0)
        for yy in range(y0, y1):
            off = (yy * self.w + x0) * 3
            self.px[off:off + len(row)] = row

    def hline(self, x, y, w, c):
        self.rect(x, y, w, 1, c)

    def vline(self, x, y, h, c):
        self.rect(x, y, 1, h, c)

    def box(self, x, y, w, h, c, t=1):
        self.rect(x, y, w, t, c)
        self.rect(x, y + h - t, w, t, c)
        self.rect(x, y, t, h, c)
        self.rect(x + w - t, y, t, h, c)

    def circle(self, cx, cy, r, c):
        # filled circle via scanlines
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.rect(cx - dx, cy + dy, dx * 2 + 1, 1, c)

    def ring(self, cx, cy, r, c, t=2):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            inner = int(max(0, (r - t) * (r - t) - dy * dy) ** 0.5) if abs(dy) < r - t else 0
            if dx > inner:
                self.rect(cx - dx, cy + dy, dx - inner, 1, c)
                self.rect(cx + inner + 1, cy + dy, dx - inner, 1, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for dy in range(-ry, ry + 1):
            dx = int(rx * (1 - (dy * dy) / (ry * ry)) ** 0.5)
            self.rect(cx - dx, cy + dy, dx * 2 + 1, 1, c)

    def tri(self, x1, y1, x2, y2, x3, y3, c):
        self.poly([(x1, y1), (x2, y2), (x3, y3)], c)

    def poly(self, pts, c):
        # scanline fill for a simple polygon
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0, y1 = max(0, min(ys)), min(self.h - 1, max(ys))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x1, yy1 = pts[i]
                x2, yy2 = pts[(i + 1) % n]
                if yy1 == yy2:
                    continue
                if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                    xs.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                xa, xb = int(xs[i]), int(xs[i + 1])
                if xb >= xa:
                    self.rect(xa, y, xb - xa + 1, 1, c)

    def line(self, x1, y1, x2, y2, c, t=1):
        dx = abs(x2 - x1)
        dy = -abs(y2 - y1)
        sx = 1 if x1 < x2 else -1
        sy = 1 if y1 < y2 else -1
        err = dx + dy
        x, y = x1, y1
        while True:
            self.rect(x, y, t, t, c)
            if x == x2 and y == y2:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def zigzag(self, x, y, w, amp, step, c):
        # seismograph-style line
        pts = []
        xx = x
        up = True
        while xx < x + w:
            pts.append((xx, y + (-amp if up else amp)))
            xx += step
            up = not up
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], c, 1)

    def to_png(self):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)
            raw += self.px[y * stride:(y + 1) * stride]
        comp = zlib.compress(bytes(raw), 6)

        def chunk(tag, data):
            out = struct.pack(">I", len(data)) + tag + data
            out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
            return out

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows, each a 5-bit string. Uppercase + digits + punctuation.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "—": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "°": ("00110", "01001", "01001", "00110", "00000", "00000", "00000"),
    "·": ("00000", "00000", "00000", "01100", "01100", "00000", "00000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "×": ("00000", "10001", "01010", "00100", "01010", "10001", "00000"),
}

# advance per char = 6 * scale; glyph height = 7 * scale
def text_w(s, scale):
    return len(s) * 6 * scale - scale

def draw_text(cv, x, y, s, scale, color):
    cx = x
    for ch in s:
        g = FONT.get(ch.upper(), FONT[" "])
        for r in range(7):
            row = g[r]
            for cix in range(5):
                if row[cix] == "1":
                    cv.rect(cx + cix * scale, y + r * scale, scale, scale, color)
        cx += 6 * scale
    return cx

def draw_text_c(cv, x, y, w, s, scale, color):
    tw = text_w(s, scale)
    draw_text(cv, x + max(0, (w - tw) // 2), y, s, scale, color)

def wrap(s, max_chars):
    words = s.split(" ")
    lines = []
    cur = ""
    for wd in words:
        if cur == "":
            cur = wd
        elif len(cur) + 1 + len(wd) <= max_chars:
            cur += " " + wd
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines

# ---------------------------------------------------------------- scenes
# Each scene draws inside (x, y, w, h). Every scene has >= 3 elements.

def scene_forthood(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)                       # sky
    cv.circle(x + int(w * 0.82), y + int(h * 0.22), 12, YELLOW)  # sun
    cv.rect(x, y + int(h * 0.62), w, h - int(h * 0.62), (96, 140, 90))  # ground
    # courthouse / base building
    bx, by = x + int(w * 0.30), y + int(h * 0.30)
    bw, bh = int(w * 0.55), int(h * 0.38)
    cv.rect(bx, by, bw, bh, (232, 222, 198))
    cv.tri(bx - 6, by, bx + bw // 2, by - 16, bx + bw + 6, by, (200, 52, 52))
    for i in range(4):  # columns
        cv.rect(bx + 8 + i * (bw // 4), by + 6, 6, bh - 12, WHITE)
    cv.rect(bx + bw // 2 - 10, by + bh - 18, 20, 18, (90, 60, 40))  # door
    # flag at half-mast
    fx = x + int(w * 0.10)
    cv.rect(fx, y + int(h * 0.12), 3, int(h * 0.55), INK)
    fw, fh = int(w * 0.16), int(h * 0.20)
    for i in range(7):  # stripes
        cv.rect(fx + 3, y + int(h * 0.16) + i * (fh // 7), fw, fh // 7 + 1,
                RED if i % 2 == 0 else WHITE)
    cv.rect(fx + 3, y + int(h * 0.16), fw // 2, fh // 2 + 2, NAVY)
    for r in range(2):
        for c in range(3):
            cv.rect(fx + 5 + c * 5, y + int(h * 0.16) + 2 + r * 5, 2, 2, WHITE)
    # clock tower showing 1:00
    cx, cy = x + int(w * 0.90), y + int(h * 0.55)
    cv.rect(cx - 8, cy - 8, 16, 34, (232, 222, 198))
    cv.circle(cx, cy, 11, WHITE)
    cv.ring(cx, cy, 11, INK, 2)
    cv.line(cx, cy, cx + 6, cy - 6, INK, 2)   # hour hand to 1
    cv.line(cx, cy, cx, cy - 9, INK, 2)       # minute hand to 12


def scene_kim(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cv.circle(x + int(w * 0.85), y + int(h * 0.20), 11, YELLOW)
    cv.poly([(x, y + h), (x + int(w * 0.25), y + int(h * 0.30)),
             (x + int(w * 0.45), y + h)], (120, 150, 120))       # mountains
    cv.poly([(x + int(w * 0.35), y + h), (x + int(w * 0.60), y + int(h * 0.22)),
             (x + int(w * 0.85), y + h)], (100, 135, 105))
    gy = y + int(h * 0.72)
    cv.rect(x, gy, w, h - int(h * 0.72), (150, 145, 130))         # ground
    # armoured train: loco + 2 cars
    ty = y + int(h * 0.48)
    cv.rect(x + int(w * 0.06), ty, int(w * 0.30), int(h * 0.24), (30, 70, 45))
    cv.rect(x + int(w * 0.38), ty, int(w * 0.26), int(h * 0.24), (40, 90, 55))
    cv.rect(x + int(w * 0.66), ty, int(w * 0.26), int(h * 0.24), (40, 90, 55))
    for i in range(3):  # windows
        cv.rect(x + int(w * 0.10) + i * int(w * 0.09), ty + 5, 12, 8, YELLOW)
    for i in range(2):
        cv.rect(x + int(w * 0.42) + i * int(w * 0.11), ty + 5, 12, 8, YELLOW)
        cv.rect(x + int(w * 0.70) + i * int(w * 0.11), ty + 5, 12, 8, YELLOW)
    for i in range(6):  # wheels
        cv.circle(x + int(w * 0.10) + i * int(w * 0.15), ty + int(h * 0.24) + 2, 5, INK)
    cv.rect(x, ty + int(h * 0.24) + 8, w, 3, (90, 80, 70))        # rail
    # two flags on the station
    cv.rect(x + int(w * 0.06), y + int(h * 0.10), 3, int(h * 0.34), INK)
    cv.rect(x + int(w * 0.06) + 3, y + int(h * 0.10), 26, 14, RED)
    cv.rect(x + int(w * 0.88), y + int(h * 0.10), 3, int(h * 0.34), INK)
    cv.rect(x + int(w * 0.88) + 3, y + int(h * 0.10), 26, 14, (200, 40, 40))
    cv.circle(x + int(w * 0.88) + 16, y + int(h * 0.10) + 7, 4, WHITE)


def scene_gaza(cv, x, y, w, h):
    cv.rect(x, y, w, h, (150, 160, 175))          # grey storm sky
    cv.circle(x + int(w * 0.80), y + int(h * 0.18), 10, (240, 220, 130))
    for cx0, cy0 in [(0.18, 0.16), (0.48, 0.10), (0.72, 0.24)]:  # clouds
        ccx, ccy = x + int(w * cx0), y + int(h * cy0)
        cv.ellipse(ccx, ccy, 26, 10, (110, 118, 128))
        cv.ellipse(ccx - 14, ccy + 3, 16, 8, (110, 118, 128))
        cv.ellipse(ccx + 14, ccy + 3, 16, 8, (110, 118, 128))
    for i in range(9):  # rain
        rx = x + 12 + i * int(w * 0.11)
        cv.line(rx, y + int(h * 0.30), rx - 4, y + int(h * 0.44), (90, 130, 180), 1)
    gy = y + int(h * 0.62)
    cv.rect(x, gy, w, h - int(h * 0.62), (70, 120, 175))   # flood water
    for i in range(4):  # waves
        cv.line(x + 6 + i * 8, gy + 8 + (i % 2) * 8, x + 30 + i * 8, gy + 8 + (i % 2) * 8,
                (200, 225, 245), 2)
    cv.rect(x, gy - 10, w, 10, (190, 175, 140))   # dry ground above flood
    for i, tc in enumerate([(230, 225, 200), (210, 200, 170), (200, 190, 160)]):
        tx = x + int(w * (0.10 + i * 0.32))
        cv.tri(tx, gy - 10, tx + 22, gy - 10, tx + 11, gy - 34, tc)  # tents
        cv.rect(tx, gy - 10, 22, 3, (120, 100, 70))


def scene_sarov(cv, x, y, w, h):
    cv.rect(x, y, w, h, (240, 190, 130))          # dusk sky
    cv.circle(x + int(w * 0.85), y + int(h * 0.20), 10, (250, 230, 160))
    gy = y + int(h * 0.70)
    cv.rect(x, gy, w, h - int(h * 0.70), (110, 100, 85))
    # research complex: hall + dome + chimney
    cv.rect(x + int(w * 0.06), y + int(h * 0.42), int(w * 0.42), int(h * 0.28), (150, 140, 125))
    cv.rect(x + int(w * 0.52), y + int(h * 0.50), int(w * 0.20), int(h * 0.20), (140, 130, 115))
    cv.ellipse(x + int(w * 0.27), y + int(h * 0.42), int(w * 0.13), int(h * 0.10), (170, 160, 145))
    cv.rect(x + int(w * 0.76), y + int(h * 0.28), 8, int(h * 0.42), (120, 110, 100))
    for i in range(3):  # windows
        cv.rect(x + int(w * 0.10) + i * int(w * 0.12), y + int(h * 0.52), 10, 8, (60, 55, 50))
    # explosion burst
    ex, ey = x + int(w * 0.62), y + int(h * 0.30)
    cv.circle(ex, ey, 20, ORANGE)
    cv.circle(ex, ey, 13, YELLOW)
    cv.circle(ex, ey, 6, WHITE)
    for dx, dy in [(-24, -8), (24, -10), (-20, 12), (22, 10), (0, -22)]:
        cv.line(ex, ey, ex + dx, ey + dy, RED, 3)
    # smoke
    for sx0, sy0, sr in [(0.30, 0.22, 9), (0.38, 0.16, 7), (0.70, 0.12, 8)]:
        cv.circle(x + int(w * sx0), y + int(h * sy0), sr, (105, 105, 105))
    # fence + warning sign
    cv.rect(x, gy - 4, w, 2, INK)
    for i in range(6):
        cv.vline(x + 8 + i * int(w * 0.16), gy - 14, 14, INK)
    wx, wy = x + int(w * 0.86), gy - 26
    cv.tri(wx, wy, wx + 12, wy + 20, wx - 12, wy + 20, YELLOW)
    cv.rect(wx - 1, wy + 7, 2, 7, INK)
    cv.rect(wx - 1, wy + 16, 2, 2, INK)


def scene_ukraine(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cv.circle(x + int(w * 0.86), y + int(h * 0.18), 10, YELLOW)
    gy = y + int(h * 0.74)
    cv.rect(x, gy, w, h - int(h * 0.74), (140, 135, 120))
    # Kyiv skyline with golden domes
    for i, bh in enumerate([0.30, 0.42, 0.34, 0.46]):
        bx = x + int(w * (0.05 + i * 0.20))
        cv.rect(bx, y + int(h * (0.74 - bh)), int(w * 0.15), int(h * bh), (170, 160, 140))
        cv.circle(bx + int(w * 0.075), y + int(h * (0.74 - bh)) - 4, 7, GOLD)
        cv.vline(bx + int(w * 0.075), y + int(h * (0.74 - bh)) - 16, 8, GOLD)
        cv.hline(bx + int(w * 0.075) - 3, y + int(h * (0.74 - bh)) - 13, 6, GOLD)
    # smoke columns
    for sx0, sy0 in [(0.22, 0.30), (0.58, 0.22)]:
        for j in range(3):
            cv.circle(x + int(w * sx0) + j * 4, y + int(h * sy0) - j * 10, 8 - j, (120, 118, 112))
    # embassy building with German flag band
    ex = x + int(w * 0.68)
    cv.rect(ex, y + int(h * 0.50), int(w * 0.26), int(h * 0.24), WHITE)
    cv.rect(ex, y + int(h * 0.50), int(w * 0.26), 5, BLACK)
    cv.rect(ex, y + int(h * 0.50) + 5, int(w * 0.26), 5, RED)
    cv.rect(ex, y + int(h * 0.50) + 10, int(w * 0.26), 5, GOLD)
    for i in range(3):
        cv.rect(ex + 6 + i * 14, y + int(h * 0.60), 8, 10, NAVY2)
    # warning triangle
    tx, ty = x + int(w * 0.08), y + int(h * 0.52)
    cv.tri(tx, ty, tx + 11, ty + 18, tx - 11, ty + 18, YELLOW)
    cv.rect(tx - 1, ty + 6, 2, 6, INK)


def scene_f16(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cv.circle(x + int(w * 0.82), y + int(h * 0.18), 11, YELLOW)
    for cx0, cy0 in [(0.20, 0.14), (0.55, 0.10)]:
        cv.ellipse(x + int(w * cx0), y + int(h * cy0), 22, 8, WHITE)
    sy = y + int(h * 0.66)
    cv.rect(x, sy, w, h - int(h * 0.66), SEA)          # sea
    for i in range(5):
        cv.line(x + 8 + i * int(w * 0.18), sy + 10 + (i % 2) * 8,
                x + 34 + i * int(w * 0.18), sy + 10 + (i % 2) * 8, (190, 220, 240), 2)
    # jet diving
    jx, jy = x + int(w * 0.42), y + int(h * 0.38)
    cv.poly([(jx, jy), (jx + 44, jy - 6), (jx + 52, jy), (jx + 44, jy + 6),
             (jx + 18, jy + 4), (jx + 8, jy + 12), (jx + 2, jy + 4)], (60, 65, 75))
    cv.line(jx - 4, jy + 2, jx - 16, jy + 10, ORANGE, 3)   # flame trail
    # parachute + pilot
    px, py = x + int(w * 0.70), y + int(h * 0.30)
    cv.ellipse(px, py, 18, 9, (220, 60, 50))
    cv.line(px - 16, py + 4, px, py + 22, INK, 1)
    cv.line(px + 16, py + 4, px, py + 22, INK, 1)
    cv.line(px, py + 4, px, py + 22, INK, 1)
    cv.circle(px, py + 26, 4, INK)
    # drone boat
    bx = x + int(w * 0.62)
    cv.poly([(bx, sy + 4), (bx + 44, sy + 4), (bx + 36, sy + 14), (bx + 8, sy + 14)], (200, 200, 195))
    cv.rect(bx + 20, sy - 8, 3, 12, INK)
    cv.circle(bx + 21, sy - 10, 3, RED)


def scene_nvidia(cv, x, y, w, h):
    cv.rect(x, y, w, h, (24, 28, 34))                 # dark board
    for i in range(5):  # circuit traces
        cv.hline(x + 8, y + 6 + i * 10, int(w * 0.28), (60, 120, 80))
    # chip sized by the SHORTER side so it can never overflow the scene
    side = int(min(w, h) * 0.52)
    cx, cy = x + int(w * 0.30), y + (h - side) // 2
    cv.rect(cx - 5, cy - 5, side + 10, side + 10, (40, 90, 55))
    cv.rect(cx, cy, side, side, (20, 130, 70))
    cv.rect(cx + side // 4, cy + side // 4, side // 2, side // 2, (10, 70, 40))
    for i in range(4):  # pins
        px = cx + 4 + i * (side // 4)
        cv.rect(px, cy - 10, 3, 5, GOLD)
        cv.rect(px, cy + side + 5, 3, 5, GOLD)
    # calendar panel: House panel 10 Dec
    px, py = x + int(w * 0.56), y + h - 20
    cv.rect(px, py, 46, 16, WHITE)
    cv.rect(px, py, 46, 4, RED)
    draw_text(cv, px + 4, py + 7, "10 DEC", 1, INK)
    # red down arrow (missed deadline)
    ax = x + int(w * 0.88)
    cv.line(ax, y + 6, ax, y + h - 16, RED2, 4)
    cv.tri(ax - 10, y + h - 18, ax + 10, y + h - 18, ax, y + h - 4, RED2)


def scene_rbi(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cv.circle(x + int(w * 0.86), y + int(h * 0.18), 10, YELLOW)
    gy = y + int(h * 0.72)
    cv.rect(x, gy, w, h - int(h * 0.72), (150, 145, 130))
    # central bank building
    bx, by = x + int(w * 0.22), y + int(h * 0.34)
    bw, bh = int(w * 0.56), int(h * 0.38)
    cv.rect(bx, by, bw, bh, (232, 222, 198))
    cv.tri(bx - 5, by, bx + bw // 2, by - 14, bx + bw + 5, by, (200, 52, 52))
    for i in range(4):
        cv.rect(bx + 8 + i * (bw // 4), by + 5, 6, bh - 10, WHITE)
    cv.rect(bx, by + bh, bw, 5, (180, 170, 150))      # steps
    # big 6% panel
    px, py = x + int(w * 0.06), y + int(h * 0.10)
    cv.rect(px, py, 52, 26, NAVY)
    draw_text(cv, px + 6, py + 6, "6%", 2, GOLD)
    # green up arrow
    ax = x + int(w * 0.90)
    cv.line(ax, y + int(h * 0.55), ax, y + int(h * 0.25), GREEN, 4)
    cv.tri(ax - 9, y + int(h * 0.30), ax + 9, y + int(h * 0.30), ax, y + int(h * 0.12), GREEN)
    # coin stacks
    for i in range(3):
        cv.ellipse(x + int(w * (0.10 + i * 0.07)), gy - 6 - i * 5, 12, 4, GOLD)
    cv.ellipse(x + int(w * 0.80), gy - 6, 12, 4, GOLD)
    cv.ellipse(x + int(w * 0.80), gy - 11, 12, 4, GOLD)


def scene_parliament(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cv.circle(x + int(w * 0.85), y + int(h * 0.18), 10, YELLOW)
    gy = y + int(h * 0.74)
    cv.rect(x, gy, w, h - int(h * 0.74), (150, 145, 130))
    # parliament building with dome
    bx, by = x + int(w * 0.18), y + int(h * 0.40)
    bw, bh = int(w * 0.64), int(h * 0.34)
    cv.rect(bx, by, bw, bh, (232, 222, 198))
    cv.ellipse(bx + bw // 2, by, bw // 3, int(h * 0.12), (200, 190, 170))
    cv.rect(bx + bw // 2 - 2, by - 16, 4, 16, GOLD)
    for i in range(4):
        cv.rect(bx + 8 + i * (bw // 4), by + 5, 6, bh - 10, WHITE)
    # India flag
    fx = x + int(w * 0.06)
    cv.rect(fx, y + int(h * 0.12), 3, int(h * 0.55), INK)
    cv.rect(fx + 3, y + int(h * 0.12), 30, 6, (255, 153, 51))
    cv.rect(fx + 3, y + int(h * 0.12) + 6, 30, 6, WHITE)
    cv.rect(fx + 3, y + int(h * 0.12) + 12, 30, 6, (19, 136, 8))
    cv.circle(fx + 18, y + int(h * 0.12) + 9, 3, NAVY)
    # ballot box + checkmark
    qx, qy = x + int(w * 0.82), y + int(h * 0.52)
    cv.rect(qx, qy, 26, 20, WHITE)
    cv.box(qx, qy, 26, 20, INK, 1)
    cv.rect(qx + 8, qy - 8, 10, 8, PAPER)
    cv.box(qx + 8, qy - 8, 10, 8, INK, 1)
    cv.line(qx + 4, qy + 10, qx + 10, qy + 16, GREEN, 3)
    cv.line(qx + 10, qy + 16, qx + 22, qy + 4, GREEN, 3)


def scene_chess(cv, x, y, w, h):
    cv.rect(x, y, w, h, (60, 50, 44))                 # table
    # board on the left, sized to the scene height; pieces + clock on the right
    bs = h - 10
    bx, by = x + 8, y + 5
    sq = bs // 8
    for r in range(8):  # board
        for c in range(8):
            cv.rect(bx + c * sq, by + r * sq, sq, sq,
                    (240, 220, 180) if (r + c) % 2 == 0 else (90, 60, 40))
    cv.box(bx, by, sq * 8, sq * 8, INK, 2)
    # big white king
    kx = x + int(w * 0.42)
    cv.circle(kx, y + h // 2 - 4, 12, WHITE)
    cv.rect(kx - 2, y + h // 2 - 20, 4, 8, GOLD)
    cv.rect(kx - 7, y + h // 2 - 14, 14, 3, GOLD)
    cv.rect(kx - 12, y + h // 2 + 8, 24, 4, WHITE)
    # black pawn
    px = x + int(w * 0.62)
    cv.circle(px, y + h // 2 + 2, 9, INK)
    cv.circle(px, y + h // 2 - 6, 4, INK)
    cv.rect(px - 9, y + h // 2 + 10, 18, 3, INK)
    # clock
    cx, cy = x + w - 20, y + h // 2
    cv.rect(cx - 11, cy - 9, 22, 18, WHITE)
    cv.box(cx - 11, cy - 9, 22, 18, INK, 1)
    cv.line(cx, cy, cx + 5, cy - 5, INK, 1)
    cv.line(cx, cy, cx, cy + 6, INK, 1)


def scene_mexico(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cv.circle(x + int(w * 0.84), y + int(h * 0.18), 10, YELLOW)
    cv.poly([(x, y + h), (x + int(w * 0.30), y + int(h * 0.34)),
             (x + int(w * 0.55), y + h)], (120, 150, 120))       # mountains
    gy = y + int(h * 0.72)
    cv.rect(x, gy, w, h - int(h * 0.72), (150, 145, 130))
    # two shaking buildings (tilted)
    b1x, b1y = x + int(w * 0.10), y + int(h * 0.42)
    cv.poly([(b1x, b1y + 30), (b1x + 6, b1y), (b1x + 40, b1y + 4), (b1x + 36, b1y + 30)],
            (200, 180, 150))
    b2x, b2y = x + int(w * 0.55), y + int(h * 0.34)
    cv.poly([(b2x, b2y + 40), (b2x + 8, b2y), (b2x + 46, b2y + 6), (b2x + 42, b2y + 40)],
            (170, 150, 125))
    for i in range(2):  # windows
        cv.rect(b1x + 10 + i * 12, b1y + 10, 7, 7, NAVY2)
        cv.rect(b2x + 12 + i * 12, b2y + 12, 7, 7, NAVY2)
    # cracks
    cv.zigzag(x + int(w * 0.30), y + int(h * 0.30), int(w * 0.25), 5, 8, INK)
    cv.zigzag(x + int(w * 0.05), y + int(h * 0.62), int(w * 0.30), 4, 7, (90, 70, 50))
    # dust puffs
    for dx0, dy0 in [(0.30, 0.66), (0.70, 0.68)]:
        cv.circle(x + int(w * dx0), y + int(h * dy0), 7, (200, 190, 170))


def scene_pakistan(cv, x, y, w, h):
    cv.rect(x, y, w, h, (90, 75, 60))                 # dusk rock
    cv.circle(x + int(w * 0.85), y + int(h * 0.16), 9, (250, 220, 140))
    gy = y + int(h * 0.74)
    cv.rect(x, gy, w, h - int(h * 0.74), (70, 60, 50))
    # mine entrance: arch + dark tunnel
    mx, my = x + int(w * 0.30), y + int(h * 0.30)
    mw, mh = int(w * 0.40), int(h * 0.44)
    cv.rect(mx, my, mw, mh, (60, 50, 42))
    cv.ellipse(mx + mw // 2, my, mw // 2, int(h * 0.14), (60, 50, 42))
    cv.rect(mx + 8, my + 8, mw - 16, mh - 8, BLACK)
    cv.ellipse(mx + mw // 2, my + 8, (mw - 16) // 2, int(h * 0.10), BLACK)
    # timber beams
    cv.rect(mx - 4, my, 4, mh, (120, 95, 60))
    cv.rect(mx + mw, my, 4, mh, (120, 95, 60))
    cv.rect(mx - 4, my - 4, mw + 8, 4, (120, 95, 60))
    # helmets
    for hx0 in [0.10, 0.78]:
        hx = x + int(w * hx0)
        cv.ellipse(hx, gy - 8, 12, 8, YELLOW)
        cv.rect(hx - 12, gy - 8, 24, 4, YELLOW)
    # crossed pickaxes
    px, py = x + int(w * 0.86), y + int(h * 0.42)
    cv.line(px - 12, py - 10, px + 12, py + 10, (200, 200, 190), 2)
    cv.line(px + 12, py - 10, px - 12, py + 10, (200, 200, 190), 2)
    # lantern glow
    lx, ly = x + int(w * 0.12), y + int(h * 0.40)
    cv.circle(lx, ly, 10, (250, 220, 120))
    cv.rect(lx - 4, ly - 6, 8, 12, (240, 180, 60))
    cv.rect(lx - 2, ly - 9, 4, 3, INK)


def scene_gambia(cv, x, y, w, h):
    cv.rect(x, y, w, h, SKY)
    cv.circle(x + int(w * 0.84), y + int(h * 0.18), 12, YELLOW)
    gy = y + int(h * 0.72)
    cv.rect(x, gy, w, h - int(h * 0.72), (150, 145, 130))
    # Gambia flag bands
    cv.rect(x, y + int(h * 0.08), w, 5, RED)
    cv.rect(x, y + int(h * 0.08) + 7, w, 5, BLUE)
    cv.rect(x, y + int(h * 0.08) + 14, w, 5, GREEN)
    # ballot box
    bx, by = x + int(w * 0.38), y + int(h * 0.38)
    cv.rect(bx, by, int(w * 0.26), int(h * 0.32), WHITE)
    cv.box(bx, by, int(w * 0.26), int(h * 0.32), INK, 1)
    cv.rect(bx + 6, by - 12, 16, 12, PAPER)
    cv.box(bx + 6, by - 12, 16, 12, INK, 1)
    cv.line(bx + 8, by + 8, bx + 14, by + 14, GREEN, 2)
    cv.line(bx + 14, by + 14, bx + 26, by + 2, GREEN, 2)
    # queue of voters
    for i, vx0 in enumerate([0.10, 0.22, 0.72, 0.84]):
        vx = x + int(w * vx0)
        cv.circle(vx, gy - 22, 6, (200, 160, 120) if i % 2 == 0 else (90, 60, 40))
        cv.rect(vx - 7, gy - 16, 14, 16, [(180, 60, 60), (60, 90, 160),
                                           (60, 130, 80), (200, 160, 60)][i])
    # sun rays
    sx, sy = x + int(w * 0.84), y + int(h * 0.18)
    for ang in range(0, 360, 45):
        import math
        dx = int(18 * math.cos(math.radians(ang)))
        dy = int(18 * math.sin(math.radians(ang)))
        cv.line(sx + dx // 2, sy + dy // 2, sx + dx, sy + dy, YELLOW, 2)


# ---------------------------------------------------------------- world map
CONTINENTS = [
    # North America
    [(-168, 66), (-150, 70), (-135, 69), (-125, 71), (-112, 70), (-100, 73),
     (-90, 73), (-82, 70), (-76, 68), (-70, 62), (-60, 55), (-55, 47),
     (-60, 44), (-68, 44), (-74, 39), (-76, 35), (-81, 31), (-84, 30),
     (-89, 29), (-91, 21), (-96, 19), (-97, 16), (-94, 16), (-90, 14),
     (-86, 13), (-83, 9), (-80, 8), (-83, 12), (-87, 15), (-92, 15),
     (-97, 16), (-102, 18), (-106, 23), (-110, 24), (-114, 28), (-117, 33),
     (-122, 37), (-124, 42), (-124, 48), (-128, 52), (-135, 58), (-145, 60),
     (-155, 58), (-162, 58), (-168, 66)],
    # South America
    [(-79, 9), (-77, 4), (-80, 1), (-81, -3), (-80, -6), (-77, -12),
     (-75, -18), (-70, -22), (-70, -30), (-72, -37), (-73, -44), (-71, -50),
     (-68, -54), (-66, -55), (-65, -48), (-62, -41), (-58, -35), (-52, -33),
     (-48, -28), (-41, -23), (-39, -17), (-35, -9), (-35, -6), (-40, -3),
     (-44, -2), (-50, 0), (-54, 2), (-58, 6), (-62, 9), (-68, 11),
     (-72, 12), (-76, 10), (-79, 9)],
    # Africa
    [(-17, 15), (-16, 20), (-15, 27), (-10, 31), (-6, 35), (0, 36),
     (10, 37), (11, 34), (19, 32), (25, 32), (30, 31), (32, 31),
     (34, 28), (36, 22), (38, 18), (40, 15), (43, 12), (48, 11),
     (51, 11), (51, 10), (48, 5), (46, 0), (42, -5), (40, -10),
     (40, -16), (36, -20), (35, -24), (32, -28), (28, -32), (20, -35),
     (18, -34), (16, -29), (14, -22), (12, -18), (13, -12), (12, -6),
     (9, 4), (6, 4), (2, 6), (-3, 5), (-8, 5), (-12, 8), (-15, 11), (-17, 15)],
    # Eurasia
    [(-9, 37), (-9, 43), (-2, 44), (-1, 46), (-4, 48), (0, 50),
     (2, 51), (4, 53), (7, 54), (8, 57), (10, 59), (12, 56),
     (18, 56), (21, 55), (24, 58), (26, 59), (28, 60), (30, 62),
     (33, 65), (40, 68), (50, 69), (60, 69), (68, 73), (75, 72),
     (85, 75), (95, 76), (105, 77), (115, 74), (125, 73), (135, 72),
     (145, 72), (155, 70), (165, 70), (175, 66), (178, 65), (173, 64),
     (170, 60), (162, 56), (158, 52), (156, 51), (150, 47), (142, 45),
     (140, 40), (135, 35), (132, 33), (129, 33), (127, 35), (126, 38),
     (122, 38), (121, 31), (120, 28), (118, 25), (114, 22), (110, 21),
     (108, 18), (108, 12), (105, 9), (103, 7), (100, 7), (98, 10),
     (97, 15), (94, 17), (92, 21), (89, 22), (86, 20), (83, 18),
     (80, 15), (80, 13), (77, 8), (75, 10), (73, 16), (72, 20),
     (70, 22), (68, 23), (66, 25), (62, 25), (58, 26), (57, 26),
     (54, 27), (52, 28), (50, 29), (48, 30), (47, 30), (44, 29),
     (42, 31), (39, 32), (36, 36), (35, 36), (33, 35), (30, 36),
     (27, 37), (26, 38), (23, 36), (22, 37), (20, 40), (18, 40),
     (16, 41), (14, 42), (12, 44), (10, 44), (8, 44), (6, 43),
     (3, 43), (0, 40), (-2, 37), (-6, 36), (-9, 37)],
    # Australia
    [(114, -22), (114, -30), (115, -35), (118, -35), (124, -33), (129, -32),
     (132, -32), (135, -35), (137, -35), (140, -38), (145, -38), (147, -39),
     (150, -37), (153, -32), (153, -27), (151, -24), (150, -22), (146, -19),
     (142, -15), (142, -11), (137, -12), (135, -15), (132, -12), (130, -13),
     (126, -14), (122, -17), (118, -20), (114, -22)],
]

PINS = [  # (letter, lon, lat)
    ("A", -97.8, 31.1),    # Fort Hood
    ("B", 116.4, 39.9),    # Beijing
    ("C", 34.5, 31.5),     # Gaza
    ("D", 43.3, 54.9),     # Sarov
    ("E", 30.5, 50.4),     # Kyiv
    ("F", 56.5, 26.6),     # Hormuz
    ("H", 77.2, 28.6),     # Delhi
    ("K", -99.1, 19.4),    # Mexico
    ("L", 67.0, 30.2),     # Pakistan
    ("M", -16.6, 13.5),    # Gambia
]


def draw_map(cv, x, y, w, h):
    cv.rect(x, y, w, h, (178, 208, 228))  # sea
    for cont in CONTINENTS:
        pts = []
        for lon, lat in cont:
            px = x + int((lon + 180) / 360.0 * w)
            py = y + int((75 - lat) / 130.0 * h)
            pts.append((px, py))
        cv.poly(pts, (216, 200, 150))
        # coastline
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            cv.line(x1, y1, x2, y2, (150, 135, 95), 1)
    for letter, lon, lat in PINS:
        px = x + int((lon + 180) / 360.0 * w)
        py = y + int((75 - lat) / 130.0 * h)
        cv.circle(px, py, 7, RED)
        cv.ring(px, py, 7, WHITE, 1)
        draw_text(cv, px - 3, py - 3, letter, 1, WHITE)

# ---------------------------------------------------------------- card
CHIP_COLORS = {"TODAY": RED, "OFFICIAL": BLUE, "CONFIRMED": GREEN}


def draw_card(cv, x, y, w, h, accent, kicker, head_lines, body_lines, why,
              src, chip, scene_fn, scene_h, head_scale=2):
    cv.rect(x, y, w, h, PAPER)
    cv.box(x, y, w, h, INK, 2)
    cv.rect(x, y, w, 4, accent)
    # scene height is fitted from the text block so body text can never
    # reach the WHY box: the text block must end at y+h-36 at the latest.
    head_h = len(head_lines) * (7 * head_scale + 2)
    body_h = (len(body_lines) - 1) * 16 + 14
    scene_h = min(scene_h, h - 62 - head_h - body_h)
    scene_h = max(scene_h, 24)
    scene_fn(cv, x + 3, y + 7, w - 6, scene_h)
    cv.box(x + 3, y + 7, w - 6, scene_h, INK, 1)
    ty = y + 7 + scene_h + 5
    # kicker
    draw_text(cv, x + 8, ty, kicker, 1, RED)
    # headline
    hy = ty + 11
    for i, ln in enumerate(head_lines):
        draw_text(cv, x + 8, hy + i * (7 * head_scale + 2), ln, head_scale, INK)
    # body
    by = hy + len(head_lines) * (7 * head_scale + 2) + 3
    for i, ln in enumerate(body_lines):
        draw_text(cv, x + 8, by + i * 16, ln, 2, (60, 58, 52))
    # WHY IT MATTERS box (anchored to bottom)
    why_y = y + h - 34
    cv.rect(x + 3, why_y, w - 6, 20, PAPER2)
    cv.rect(x + 3, why_y, 4, 20, accent)
    why_lines = wrap("WHY: " + why, (w - 26) // 6)
    for i, ln in enumerate(why_lines[:2]):
        draw_text(cv, x + 12, why_y + 3 + i * 8, ln, 1, INK)
    # source + chip row
    draw_text(cv, x + 8, y + h - 11, src, 1, GREY)
    chip_w = len(chip) * 6 + 10
    cv.rect(x + w - chip_w - 6, y + h - 13, chip_w, 11, CHIP_COLORS[chip])
    draw_text(cv, x + w - chip_w - 1, y + h - 11, chip, 1, WHITE)


CARDS = [
    # (x, y, w, h, accent, kicker, head, body, why, src, chip, scene, scene_h, head_scale)
    (8, 96, 492, 200, RED, "UNITED STATES · TEXAS",
     ["FORT HOOD EXECUTION"],
     ["FIRST US MILITARY EXECUTION",
      "IN 65 YEARS"],
     "FIRST MILITARY EXECUTION SINCE 1961 · FIRST FIRING SQUAD SINCE WWII, 1945",
     "US ARMY · SUPREME COURT", "TODAY", scene_forthood, 90, 3),
    (508, 96, 250, 200, NAVY2, "CHINA · BEIJING",
     ["KIM ENDS", "CHINA VISIT"],
     ["STATE VISIT ENDS", "AFTER MEETING XI", "IN BEIJING"],
     "RARE STATE VISIT CEMENTS BEIJING TIES",
     "KCNA · XINHUA", "OFFICIAL", scene_kim, 80, 2),
    (766, 96, 250, 200, TEAL, "GAZA",
     ["GAZA FLOODS", "WINTER RAIN"],
     ["TORRENTIAL RAINS", "SWAMP TENTS ACROSS", "DISPLACEMENT CAMPS"],
     "STORMS DEEPEN MISERY FOR THE DISPLACED",
     "UNRWA · AP", "TODAY", scene_gaza, 80, 2),
    (8, 302, 246, 188, ORANGE, "RUSSIA · SAROV",
     ["BLAST AT RUSSIA", "NUCLEAR CENTRE"],
     ["FIVE DEAD;", "OFFICIALS SAY NO", "RADIATION RISK"],
     "DEADLY BLAST AT SECRETIVE WEAPONS SITE",
     "ROSATOM · REUTERS", "CONFIRMED", scene_sarov, 68, 2),
    (262, 302, 246, 188, RED, "UKRAINE · KYIV",
     ["KYIV STRIKE", "KILLS 25"],
     ["GERMAN EMBASSY", "DAMAGED; BERLIN", "SUMMONS ENVOY"],
     "EMBASSY HIT RAISES STAKES FOR EUROPE",
     "KYIV · BERLIN", "TODAY", scene_ukraine, 68, 2),
    (516, 302, 246, 188, NAVY2, "STRAIT OF HORMUZ",
     ["F-16 DOWN IN STRAIT", "OF HORMUZ"],
     ["PILOT RESCUED WITH", "HELP OF DRONE BOAT"],
     "RESCUE SHOWS NEW DRONE ROLE AT SEA",
     "US NAVY · AP", "CONFIRMED", scene_f16, 68, 2),
    (770, 302, 246, 188, GREEN, "TECH · CHIPS",
     ["NVIDIA MISSES SEC", "DEADLINE"],
     ["CEO JENSEN HUANG TO", "FACE HOUSE PANEL", "DEC 10"],
     "CHIP GIANT UNDER RARE DOUBLE SCRUTINY",
     "SEC FILING · REUTERS", "OFFICIAL", scene_nvidia, 68, 2),
    (508, 496, 250, 172, ORANGE, "INDIA · ECONOMY",
     ["INDIA RAISES RATES", "50BP TO 6%"],
     ["RBI MOVES TO TAME", "INFLATION AS GROWTH", "COOLS"],
     "HIKE FIGHTS INFLATION AS GROWTH HOLDS",
     "RBI · REUTERS", "OFFICIAL", scene_rbi, 52, 2),
    (766, 496, 250, 172, PURPLE, "INDIA · PARLIAMENT",
     ["WOMEN'S QUOTA", "BILL PASSES"],
     ["RESERVATION AND", "DELIMITATION BILLS", "CLEAR PARLIAMENT"],
     "LANDMARK QUOTA RESHAPES REPRESENTATION",
     "LOK SABHA · PTI", "TODAY", scene_parliament, 52, 2),
    (8, 674, 246, 168, DARK, "CHESS · WORLD TITLE",
     ["GUKESH DRAWS", "GAME 8"],
     ["SINDAROV LEADS AS", "TITLE RACE TIGHTENS"],
     "TITLE RACE TIGHTENS AT THE HALFWAY MARK",
     "FIDE · CHESS.COM", "TODAY", scene_chess, 48, 2),
    (262, 674, 246, 168, BROWN, "MEXICO",
     ["MEXICO QUAKE 6.8"],
     ["TREMOR FELT IN", "CAPITAL; NO MAJOR", "DAMAGE REPORTED"],
     "STRONG TREMOR RATTLES MEXICO CITY",
     "SSN · AP", "CONFIRMED", scene_mexico, 48, 2),
    (516, 674, 246, 168, (90, 70, 50), "PAKISTAN",
     ["11 MINERS SHOT", "DEAD IN PAKISTAN"],
     ["GUNMEN KILL ELEVEN", "DAYS AFTER SECURITY", "PLEDGE"],
     "ATTACK HITS A VULNERABLE WORKFORCE",
     "POLICE · AP", "TODAY", scene_pakistan, 48, 2),
    (770, 674, 246, 168, TEAL, "GAMBIA · ELECTION",
     ["GAMBIA VOTES"],
     ["1.1M+ VOTERS", "CHOOSE AMONG SEVEN", "CANDIDATES"],
     "TURNOUT TEST FOR A YOUNG DEMOCRACY",
     "IEC · AFP", "TODAY", scene_gambia, 48, 2),
]

ALSO_ON = [
    "EL NINO MAY RUN INTO 2027",
    "MACRON: FIRMS MUST KEEP HIRING YOUTH",
    "UN SEEKS $2.8BN FOR HORN OF AFRICA HUNGER",
    "BURKINA FASO, MALI, NIGER PLAN ICC EXIT",
    "SPICEJET GROUNDED FOR 6 DAYS",
    "ZAPORIZHZHIA PLANT'S 28TH BLACKOUT",
    "DOHA FORUM OPENS, 24TH EDITION",
    "NSW HEAT REACHES 40C",
    "CHELSEA V LIVERPOOL, 12:30 UTC",
    "F1 ABU DHABI QUALIFYING, 14:00 UTC",
    "GAMBIA POLLS CLOSE 17:00 UTC",
    "FORT HOOD EXECUTION 19:00 UTC",
    "GUKESH TRAILS AFTER GAME 8 DRAW",
    "RBI RATE NOW 6% AFTER 50BP HIKE",
]

TIMELINE = [
    ("00:00", "SPICEJET HALT", "UKRAINE BLACKOUTS"),
    ("08:00", "GAMBIA POLLS", "OPEN"),
    ("12:30", "CHELSEA V", "LIVERPOOL"),
    ("14:00", "F1 ABU DHABI", "QUALIFYING"),
    ("17:00", "GAMBIA POLLS", "CLOSE"),
    ("19:00", "FORT HOOD", "EXECUTION"),
]

STATS = [
    ("1.1M+", "GAMBIA VOTERS"),
    ("28TH", "ZAPORIZHZHIA BLACKOUT"),
    ("65 YRS", "SINCE LAST MILITARY EXECUTION"),
    ("6 DAYS", "SPICEJET SUSPENSION"),
    ("24TH", "DOHA FORUM"),
    ("40°C", "NSW HEAT"),
]


def draw_masthead(cv):
    cv.rect(0, 0, W, 56, NAVY)
    draw_text(cv, 16, 14, "THE WORLD TODAY", 4, WHITE)
    draw_text(cv, 16, 46, "WORLD NEWS IN ONE PAGE", 1, (200, 200, 190))
    draw_text(cv, 700, 10, "SATURDAY, 5 DECEMBER 2026", 2, GOLD)
    draw_text(cv, 700, 32, "27 STORIES · 6 CONTINENTS · ONE DAY · ALL VERIFIED", 1, (200, 200, 190))
    cv.rect(0, 56, W, 4, GOLD)


def draw_stats(cv):
    y = 60
    cv.rect(0, y, W, 32, PAPER2)
    cw = W // 6
    for i, (num, label) in enumerate(STATS):
        cx = i * cw
        draw_text_c(cv, cx, y + 4, cw, num, 2, RED)
        draw_text_c(cv, cx, y + 21, cw, label, 1, INK)
        if i:
            cv.vline(cx, y + 4, 24, LGREY)
    cv.rect(0, y + 32, W, 2, INK)


def draw_also(cv):
    y = 848
    cv.rect(0, y, W, 70, PAPER2)
    cv.rect(0, y, W, 2, INK)
    draw_text(cv, 16, y + 6, "ALSO ON TODAY", 2, RED)
    col_w = (W - 32) // 7
    for idx, item in enumerate(ALSO_ON):
        row, col = divmod(idx, 7)
        ix = 16 + col * col_w
        iy = y + 26 + row * 22
        cv.rect(ix, iy + 1, 5, 5, RED)
        lines = wrap(item, (col_w - 12) // 6)
        for li, ln in enumerate(lines[:2]):
            draw_text(cv, ix + 9, iy + li * 8, ln, 1, INK)


def draw_timeline(cv):
    y = 924
    line_y = y + 26
    cv.hline(40, line_y, W - 80, INK)
    for i, (t, l1, l2) in enumerate(TIMELINE):
        dx = 40 + i * (W - 80) // 5
        cv.circle(dx, line_y, 5, RED)
        cv.ring(dx, line_y, 5, WHITE, 1)
        tx0 = max(8, min(dx - 42, W - 92))
        draw_text(cv, tx0, y + 2, t, 2, INK)
        lx0 = max(8, min(dx - 78, W - 164))
        draw_text_c(cv, lx0, line_y + 8, 156, l1, 1, INK)
        draw_text_c(cv, lx0, line_y + 16, 156, l2, 1, INK)


def draw_footer(cv):
    y = 974
    cv.rect(0, y, W, 40, NAVY)
    draw_text(cv, 16, y + 6,
              "NOT 5 DECEMBER — EARLIER STORIES, NOT TODAY'S NEWS: MEXICO QUAKE 30 NOV · "
              "TUNISIA SHIP 4 DEC · BOLTON SENTENCED 4 DEC · US JOBS 4 DEC",
              1, (210, 210, 200))
    draw_text(cv, 16, y + 17,
              "TODAY = HAPPENED TODAY · OFFICIAL = OFFICIAL WORD · CONFIRMED = VERIFIED "
              "REPORT — SOURCES: WIRES AND OFFICIAL STATEMENTS",
              1, (210, 210, 200))
    draw_text_c(cv, 0, y + 28, W, "ONE DAY · ONE PAGE · SATURDAY 5 DECEMBER 2026", 1, GOLD)


def main():
    cv = Canvas(W, H, PAPER)
    draw_masthead(cv)
    draw_stats(cv)
    for card in CARDS:
        draw_card(cv, *card)
    # map panel
    cv.rect(8, 496, 492, 172, PAPER)
    cv.box(8, 496, 492, 172, INK, 2)
    cv.rect(8, 496, 492, 4, TEAL)
    draw_text(cv, 16, 506, "WHERE IT HAPPENED", 2, INK)
    draw_text(cv, 300, 506, "LETTERS MATCH THE STORIES", 1, GREY)
    draw_map(cv, 11, 526, 486, 136)
    cv.box(11, 526, 486, 136, INK, 1)
    draw_also(cv)
    draw_timeline(cv)
    draw_footer(cv)
    data = cv.to_png()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "wb") as f:
        f.write(data)
    import hashlib
    print("WROTE", OUT, len(data), "bytes sha256", hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
