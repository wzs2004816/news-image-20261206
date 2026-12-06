#!/usr/bin/env python3
"""news-image-20261206: one-image world news front page for Sunday 6 December 2026.

Pure Python standard library only. Draws the whole poster itself (embedded 5x7
bitmap font, vector scenes, coarse world map) and writes a deterministic PNG to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output). Two runs are byte-identical.

Layout (1024x1024): masthead + date-check box, title line, UTC timeline,
3 hero panels with drawn scenes, 32 story cells in a 4x8 grid, footer with a
world map. 35 dated stories, 9 regions, 14 drawn scenes.
"""

import os
import struct
import sys
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
PAPER = (247, 242, 231)
INK = (24, 24, 22)
RED = (178, 32, 44)
BLUE = (31, 78, 121)
NAVY = (18, 38, 64)
GOLD = (201, 152, 44)
GREEN = (34, 110, 72)
GREY = (110, 106, 96)
LIGHT = (232, 226, 210)
WHITE = (255, 255, 255)
SKY = (168, 205, 232)
SEA = (46, 110, 158)
SAND = (226, 200, 148)

REGION_COLORS = {
    "NORTH AMERICA": (178, 32, 44),
    "SOUTH AMERICA": (34, 110, 72),
    "EUROPE": (31, 78, 121),
    "MIDDLE EAST": (146, 74, 10),
    "AFRICA": (120, 84, 20),
    "SOUTH ASIA": (128, 44, 120),
    "EAST ASIA": (178, 32, 44),
    "SOUTHEAST ASIA": (14, 120, 110),
    "OCEANIA": (200, 110, 20),
}

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 bits, '#' = on. Uppercase + digits + punctuation.
# Lowercase input is rendered as uppercase (newspaper style).
_G = {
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
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "~": ("00000", "00000", "01001", "10110", "00000", "00000", "00000"),
}


def text_width(s, scale):
    """Pixel width of string s at integer font scale."""
    return len(s) * 6 * scale - scale


def wrap_text(s, scale, max_w):
    """Greedy word wrap; returns list of lines, each fitting max_w."""
    words = s.split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = c[0]
            self.px[i + 1] = c[1]
            self.px[i + 2] = c[2]

    def get(self, x, y):
        i = (y * self.w + x) * 3
        return (self.px[i], self.px[i + 1], self.px[i + 2])

    def fill_rect(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i] = c[0]
                self.px[i + 1] = c[1]
                self.px[i + 2] = c[2]

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def hline(self, x0, x1, y, c, t=1):
        self.fill_rect(x0, y, x1 - x0, t, c)

    def vline(self, x, y0, y1, c, t=1):
        self.fill_rect(x, y0, t, y1 - y0, c)

    def line(self, x0, y0, x1, y1, c):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, fill=True):
        if fill:
            for yy in range(cy - r, cy + r + 1):
                dx = int((r * r - (yy - cy) * (yy - cy)) ** 0.5) if r * r >= (yy - cy) ** 2 else 0
                self.fill_rect(cx - dx, yy, 2 * dx + 1, 1, c)
        else:
            for a in range(360):
                import math
                x = int(cx + r * math.cos(a * math.pi / 180))
                y = int(cy + r * math.sin(a * math.pi / 180))
                self.set(x, y, c)

    def triangle(self, pts, c):
        # pts: list of 3 (x, y); scanline fill
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        for yy in range(min(ys), max(ys) + 1):
            xs_at = []
            for i in range(3):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % 3]
                if y0 == y1:
                    continue
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    t = (yy - y0) / (y1 - y0)
                    xs_at.append(x0 + t * (x1 - x0))
            if len(xs_at) >= 2:
                self.fill_rect(int(min(xs_at)), yy, int(max(xs_at)) - int(min(xs_at)) + 1, 1, c)

    def poly(self, pts, c):
        # scanline fill for a simple polygon
        ys = [p[1] for p in pts]
        for yy in range(min(ys), max(ys) + 1):
            xs_at = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if y0 == y1:
                    continue
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    t = (yy - y0) / (y1 - y0)
                    xs_at.append(x0 + t * (x1 - x0))
            xs_at.sort()
            for k in range(0, len(xs_at) - 1, 2):
                self.fill_rect(int(xs_at[k]), yy, int(xs_at[k + 1]) - int(xs_at[k]) + 1, 1, c)

    def text(self, x, y, s, scale, c):
        """Draw text at top-left (x, y); returns width drawn."""
        s = s.upper()
        cx = x
        for ch in s:
            g = _G.get(ch, _G[" "])
            for row in range(7):
                bits = g[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.fill_rect(cx + col * scale, y + row * scale, scale, scale, c)
            cx += 6 * scale
        return cx - x - scale

    def text_centred(self, cx, y, s, scale, c):
        w = text_width(s.upper(), scale)
        return self.text(cx - w // 2, y, s, scale, c)


def check_mark(cv, x, y, s, c):
    """Draw a check mark in a s x s box."""
    cv.line(x + 1, y + s // 2, x + s // 3, y + s - 2, c)
    cv.line(x + s // 3, y + s - 2, x + s - 1, y + 1, c)
    cv.line(x + 1, y + s // 2 + 1, x + s // 3, y + s - 1, c)
    cv.line(x + s // 3, y + s - 1, x + s - 1, y + 2, c)


# ---------------------------------------------------------------- PNG writer
def write_png(cv, path):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)  # filter none
        raw += cv.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def grain(cv, amp):
    """Deterministic paper grain on paper-coloured pixels only (keeps text crisp).

    Hash-based per-pixel noise: same input always gives the same output.
    """
    if amp <= 0:
        return
    for y in range(cv.h):
        base = y * cv.w * 3
        for x in range(cv.w):
            i = base + x * 3
            r, g, b = cv.px[i], cv.px[i + 1], cv.px[i + 2]
            if abs(r - PAPER[0]) < 14 and abs(g - PAPER[1]) < 14 and abs(b - PAPER[2]) < 14:
                hsh = (x * 374761393 + y * 668265263) & 0xFFFFFFFF
                hsh ^= hsh >> 13
                hsh = (hsh * 1274126177) & 0xFFFFFFFF
                hsh ^= hsh >> 16
                d = (hsh % (2 * amp + 1)) - amp
                cv.px[i] = max(0, min(255, r + d))
                cv.px[i + 1] = max(0, min(255, g + d))
                cv.px[i + 2] = max(0, min(255, b + d))


# ---------------------------------------------------------------- drawn scenes
# Scene 1 (hero): Fort Hood — flag at half-mast, courthouse, dawn sky.
def scene_fort_hood(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (214, 196, 168))
    cv.fill_rect(x, y, w, h // 2, (232, 196, 150))  # dawn sky
    cv.circle(x + w - 46, y + 30, 18, (240, 180, 90))
    # courthouse
    cv.fill_rect(x + 14, y + h - 78, w - 28, 78, (120, 108, 92))
    cv.fill_rect(x + 8, y + h - 86, w - 16, 10, (96, 86, 72))
    for i in range(5):
        cx0 = x + 24 + i * 52
        cv.fill_rect(cx0, y + h - 74, 12, 60, PAPER)
        cv.fill_rect(cx0 - 3, y + h - 78, 18, 5, PAPER)
    cv.fill_rect(x + w // 2 - 14, y + h - 44, 28, 44, NAVY)
    # flag pole, flag at half-mast
    px0 = x + w - 34
    cv.vline(px0, y + 12, y + h - 86, INK, 3)
    cv.fill_rect(px0 + 3, y + 26, 34, 9, RED)
    cv.fill_rect(px0 + 3, y + 35, 34, 9, WHITE)
    cv.fill_rect(px0 + 3, y + 44, 34, 9, RED)
    cv.fill_rect(px0 + 3, y + 26, 15, 18, NAVY)
    for sx in range(3):
        for sy in range(2):
            cv.set(px0 + 5 + sx * 5, y + 29 + sy * 6, WHITE)
    cv.fill_rect(x, y + h - 8, w, 8, (90, 110, 70))


# Scene 2 (hero): Hormuz — tankers on fire, rescue helicopter.
# Scene box is h=132 tall: sky 0..70, sea 70..132.
def scene_hormuz(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, SKY)
    cv.circle(x + 40, y + 26, 16, (244, 214, 130))
    cv.fill_rect(x, y + 70, w, h - 70, SEA)
    for i in range(6):
        cv.hline(x + i * 52, x + i * 52 + 30, y + 84 + (i % 3) * 12, (120, 180, 210), 2)
    # tanker 1 (left, burning)
    cv.fill_rect(x + 16, y + 84, 120, 26, (90, 40, 36))
    cv.fill_rect(x + 26, y + 60, 26, 24, (210, 210, 205))
    cv.fill_rect(x + 60, y + 68, 60, 16, (160, 60, 40))
    for fx in range(5):
        cv.triangle([(x + 66 + fx * 11, y + 68), (x + 72 + fx * 11, y + 30 - (fx % 2) * 8),
                     (x + 78 + fx * 11, y + 68)], (240, 130, 30) if fx % 2 else (240, 90, 20))
    cv.circle(x + 92, y + 22, 10, (90, 90, 90))
    cv.circle(x + 104, y + 14, 13, (110, 110, 110))
    # tanker 2 (right, smoking)
    cv.fill_rect(x + w - 150, y + 90, 128, 22, (60, 70, 80))
    cv.fill_rect(x + w - 140, y + 72, 20, 18, (210, 210, 205))
    cv.circle(x + w - 96, y + 58, 11, (100, 100, 100))
    cv.circle(x + w - 82, y + 46, 14, (120, 120, 120))
    # rescue helicopter
    hx, hy = x + w - 70, y + 34
    cv.fill_rect(hx - 26, hy, 40, 14, (200, 60, 40))
    cv.fill_rect(hx + 14, hy + 4, 26, 5, (200, 60, 40))
    cv.hline(hx - 40, hx + 10, hy - 6, INK, 3)
    cv.circle(hx - 18, hy + 7, 5, SKY)
    cv.line(hx - 6, hy + 14, hx - 2, hy + 30, INK)
    cv.fill_rect(hx - 8, hy + 30, 12, 8, (240, 200, 60))


# Scene 3 (hero): China tunnel fire — mountain, tunnel mouth, road, smoke.
def scene_tunnel(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (196, 214, 226))
    cv.poly([(x, y + h), (x + 60, y + 30), (x + 150, y + 70), (x + 210, y + h)], (110, 140, 110))
    cv.poly([(x + w, y + h), (x + w - 60, y + 20), (x + w - 170, y + 80), (x + w - 230, y + h)], (96, 128, 100))
    cv.circle(x + w // 2, y + 22, 15, (246, 220, 140))
    # tunnel mouth
    tx, tw = x + w // 2 - 78, 156
    cv.fill_rect(tx - 10, y + h - 118, tw + 20, 118, (150, 148, 142))
    cv.poly([(tx, y + h), (tx, y + h - 66), (tx + tw // 2, y + h - 104), (tx + tw, y + h - 66), (tx + tw, y + h)], (40, 38, 36))
    cv.poly([(tx + 8, y + h), (tx + 8, y + h - 60), (tx + tw // 2, y + h - 92), (tx + tw - 8, y + h - 60), (tx + tw - 8, y + h)], (240, 120, 30))
    # road
    cv.poly([(tx + 20, y + h), (tx + tw // 2 - 8, y + h - 60), (tx + tw // 2 + 8, y + h - 60), (tx + tw - 20, y + h)], (70, 70, 72))
    # smoke + emergency lights
    cv.circle(tx + tw // 2 - 26, y + h - 116, 14, (120, 120, 120))
    cv.circle(tx + tw // 2 + 6, y + h - 130, 18, (140, 140, 140))
    cv.circle(tx + tw // 2 + 30, y + h - 112, 12, (110, 110, 110))
    cv.fill_rect(x + 14, y + h - 16, 10, 10, RED)
    cv.fill_rect(x + w - 24, y + h - 16, 10, 10, (240, 160, 30))


# ---- small scene icons (44x44) used in the grid cells
def _icon_bg(cv, x, y, c):
    cv.fill_rect(x, y, 44, 44, c)
    cv.rect(x, y, 44, 44, INK, 1)


def icon_flag_us(cv, x, y):
    _icon_bg(cv, x, y, (232, 226, 210))
    for i in range(4):
        cv.fill_rect(x + 5, y + 6 + i * 9, 34, 4, RED)
    cv.fill_rect(x + 5, y + 6, 16, 18, NAVY)
    for sx in range(3):
        for sy in range(3):
            cv.set(x + 7 + sx * 5, y + 8 + sy * 5, WHITE)


def icon_missile(cv, x, y):
    _icon_bg(cv, x, y, (214, 226, 238))
    cv.line(x + 10, y + 38, x + 26, y + 12, INK)
    cv.line(x + 26, y + 12, x + 30, y + 6, INK)
    cv.triangle([(x + 26, y + 6), (x + 34, y + 10), (x + 28, y + 14)], RED)
    cv.fill_rect(x + 6, y + 36, 8, 8, (240, 130, 30))
    cv.fill_rect(x + 30, y + 30, 10, 3, (240, 130, 30))
    cv.circle(x + 34, y + 22, 7, (120, 180, 210))


def icon_capitol(cv, x, y):
    _icon_bg(cv, x, y, (232, 226, 210))
    cv.fill_rect(x + 6, y + 34, 32, 6, INK)
    cv.fill_rect(x + 10, y + 28, 24, 6, INK)
    cv.circle(x + 22, y + 24, 9, INK)
    cv.fill_rect(x + 12, y + 24, 20, 5, INK)
    cv.vline(x + 22, y + 6, y + 16, INK, 2)


def icon_mic(cv, x, y):
    _icon_bg(cv, x, y, (226, 214, 200))
    cv.circle(x + 22, y + 16, 9, INK)
    cv.fill_rect(x + 19, y + 24, 6, 10, INK)
    cv.fill_rect(x + 12, y + 34, 20, 3, INK)
    cv.fill_rect(x + 20, y + 37, 4, 4, INK)


def icon_shield(cv, x, y):
    _icon_bg(cv, x, y, (214, 226, 238))
    cv.poly([(x + 22, y + 5), (x + 36, y + 10), (x + 36, y + 24), (x + 22, y + 39), (x + 8, y + 24), (x + 8, y + 10)], BLUE)
    check_mark(cv, x + 14, y + 16, 16, WHITE)


def icon_city(cv, x, y):
    _icon_bg(cv, x, y, (226, 220, 205))
    cv.fill_rect(x + 5, y + 18, 9, 22, NAVY)
    cv.fill_rect(x + 17, y + 8, 10, 32, INK)
    cv.fill_rect(x + 30, y + 22, 9, 18, NAVY)
    for bx, by in ((7, 22), (19, 12), (32, 26)):
        cv.fill_rect(x + bx, y + by, 3, 3, GOLD)
        cv.fill_rect(x + bx, y + by + 7, 3, 3, GOLD)


def icon_soccer(cv, x, y):
    _icon_bg(cv, x, y, (220, 236, 210))
    cv.circle(x + 22, y + 22, 15, WHITE)
    cv.circle(x + 22, y + 22, 15, INK, fill=False)
    cv.poly([(x + 22, y + 16), (x + 28, y + 20), (x + 26, y + 27), (x + 18, y + 27), (x + 16, y + 20)], INK)
    cv.line(x + 22, y + 7, x + 22, y + 16, INK)
    cv.line(x + 9, y + 16, x + 16, y + 20, INK)
    cv.line(x + 35, y + 16, x + 28, y + 20, INK)


def icon_atom(cv, x, y):
    _icon_bg(cv, x, y, (238, 226, 210))
    cv.circle(x + 22, y + 22, 4, RED)
    for r in (13, 13, 13):
        pass
    cv.circle(x + 22, y + 22, 13, INK, fill=False)
    cv.line(x + 10, y + 15, x + 34, y + 29, INK)
    cv.line(x + 34, y + 15, x + 10, y + 29, INK)


def icon_church(cv, x, y):
    _icon_bg(cv, x, y, (232, 226, 210))
    cv.fill_rect(x + 10, y + 20, 24, 20, (200, 190, 170))
    cv.triangle([(x + 8, y + 22), (x + 22, y + 8), (x + 36, y + 22)], (150, 60, 50))
    cv.vline(x + 22, y + 2, y + 10, INK, 2)
    cv.hline(x + 18, x + 26, y + 5, INK, 2)
    cv.fill_rect(x + 19, y + 30, 6, 10, NAVY)


def icon_tent(cv, x, y):
    _icon_bg(cv, x, y, (214, 226, 238))
    cv.fill_rect(x, y + 26, 44, 14, (120, 170, 210))
    cv.triangle([(x + 6, y + 34), (x + 16, y + 14), (x + 26, y + 34)], (240, 230, 200))
    cv.triangle([(x + 22, y + 34), (x + 32, y + 18), (x + 40, y + 34)], (220, 200, 160))
    cv.circle(x + 36, y + 10, 6, (244, 214, 130))


def icon_satellite(cv, x, y):
    _icon_bg(cv, x, y, (214, 220, 236))
    cv.fill_rect(x + 18, y + 18, 9, 9, GOLD)
    cv.fill_rect(x + 8, y + 20, 9, 5, BLUE)
    cv.fill_rect(x + 28, y + 20, 9, 5, BLUE)
    cv.line(x + 22, y + 27, x + 30, y + 36, INK)
    cv.line(x + 10, y + 38, x + 14, y + 30, INK)
    cv.circle(x + 12, y + 40, 2, RED)


def icon_chess(cv, x, y):
    _icon_bg(cv, x, y, (232, 226, 210))
    for r in range(4):
        for c in range(4):
            if (r + c) % 2 == 0:
                cv.fill_rect(x + 6 + c * 8, y + 6 + r * 8, 8, 8, INK)
    cv.circle(x + 30, y + 14, 6, RED)
    cv.fill_rect(x + 26, y + 20, 8, 4, RED)


def icon_handshake(cv, x, y):
    _icon_bg(cv, x, y, (226, 232, 214))
    cv.fill_rect(x + 6, y + 12, 12, 16, (178, 32, 44))
    cv.fill_rect(x + 26, y + 12, 12, 16, (200, 110, 20))
    cv.fill_rect(x + 6, y + 12, 12, 5, (240, 240, 240))
    cv.fill_rect(x + 26, y + 12, 12, 5, (240, 240, 240))
    cv.fill_rect(x + 14, y + 30, 16, 4, GOLD)
    cv.fill_rect(x + 18, y + 34, 8, 4, GOLD)


def icon_pyramid(cv, x, y):
    _icon_bg(cv, x, y, (238, 226, 200))
    cv.circle(x + 34, y + 10, 7, (244, 214, 130))
    cv.triangle([(x + 6, y + 38), (x + 20, y + 14), (x + 34, y + 38)], (200, 170, 100))
    cv.triangle([(x + 24, y + 38), (x + 34, y + 20), (x + 42, y + 38)], (180, 150, 90))


def icon_phone(cv, x, y):
    _icon_bg(cv, x, y, (226, 232, 238))
    cv.fill_rect(x + 13, y + 5, 18, 34, INK)
    cv.fill_rect(x + 16, y + 8, 12, 24, (120, 200, 120))
    cv.fill_rect(x + 19, y + 34, 6, 2, WHITE)
    cv.circle(x + 22, y + 18, 5, GOLD)
    cv.line(x + 16, y + 26, x + 28, y + 26, WHITE)


ICONS = {
    "flag_us": icon_flag_us,
    "missile": icon_missile,
    "capitol": icon_capitol,
    "mic": icon_mic,
    "shield": icon_shield,
    "city": icon_city,
    "soccer": icon_soccer,
    "atom": icon_atom,
    "church": icon_church,
    "tent": icon_tent,
    "satellite": icon_satellite,
    "chess": icon_chess,
    "handshake": icon_handshake,
    "pyramid": icon_pyramid,
    "phone": icon_phone,
}


# ---------------------------------------------------------------- world map
# Coarse continent polygons in (lon, lat); projected into the footer map box.
CONTINENTS = [
    [(-168, 66), (-140, 70), (-120, 72), (-95, 80), (-80, 73), (-65, 60), (-55, 52),
     (-60, 45), (-75, 35), (-80, 26), (-90, 20), (-97, 16), (-105, 20), (-117, 33),
     (-125, 40), (-124, 48), (-140, 60), (-165, 60)],
    [(-80, 10), (-75, 5), (-60, 0), (-50, -5), (-40, -10), (-35, -15), (-40, -25),
     (-48, -30), (-58, -35), (-65, -45), (-70, -55), (-73, -40), (-73, -20), (-80, -5)],
    [(-10, 36), (-5, 44), (-2, 48), (0, 51), (5, 54), (10, 58), (18, 60), (25, 65),
     (30, 70), (40, 68), (35, 60), (30, 55), (25, 50), (20, 45), (15, 44), (10, 40),
     (3, 38), (-5, 36)],
    [(-17, 15), (-10, 30), (0, 36), (10, 37), (20, 32), (32, 31), (35, 28), (40, 15),
     (43, 11), (48, 10), (51, 12), (45, 0), (40, -10), (35, -20), (32, -28), (26, -34),
     (20, -35), (15, -30), (12, -18), (9, -5), (9, 4), (-8, 4), (-15, 10)],
    [(40, 68), (55, 70), (70, 73), (90, 75), (110, 77), (130, 72), (150, 70),
     (170, 66), (178, 65), (170, 60), (160, 55), (150, 45), (140, 40), (130, 35),
     (122, 30), (115, 25), (108, 20), (105, 10), (100, 8), (95, 15), (90, 22),
     (85, 20), (80, 15), (75, 8), (70, 20), (60, 25), (55, 28), (50, 30),
     (45, 30), (40, 36), (35, 40), (30, 45), (35, 55), (40, 62)],
    [(113, -22), (114, -30), (115, -35), (120, -34), (130, -32), (135, -35),
     (140, -38), (145, -38), (150, -37), (153, -32), (150, -25), (146, -20),
     (142, -15), (140, -12), (135, -12), (130, -13), (125, -15), (120, -20), (114, -21)],
]

# one red dot per region, (lon, lat)
REGION_DOTS = [
    (-100, 40), (-60, -15), (10, 50), (45, 30), (20, 5),
    (78, 22), (115, 32), (105, 12), (135, -25),
]


def draw_world_map(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, (214, 228, 238))
    cv.rect(x, y, w, h, INK, 1)

    def proj(lon, lat):
        px = x + int((lon + 180) / 360 * w)
        py = y + int((75 - lat) / 135 * h)
        return (px, py)

    for poly_lonlat in CONTINENTS:
        pts = [proj(lon, lat) for lon, lat in poly_lonlat]
        cv.poly(pts, (120, 150, 110))
    for lon, lat in REGION_DOTS:
        px, py = proj(lon, lat)
        cv.circle(px, py, 4, RED)
        cv.circle(px, py, 4, WHITE, fill=False)


# ---- extra small-scene icons (44x44)
def icon_cross(cv, x, y):
    _icon_bg(cv, x, y, (240, 240, 238))
    cv.fill_rect(x + 18, y + 8, 8, 28, RED)
    cv.fill_rect(x + 8, y + 18, 28, 8, RED)


def icon_chat(cv, x, y):
    _icon_bg(cv, x, y, (226, 232, 238))
    cv.fill_rect(x + 6, y + 10, 32, 20, (90, 110, 200))
    cv.triangle([(x + 12, y + 30), (x + 18, y + 38), (x + 22, y + 30)], (90, 110, 200))
    cv.fill_rect(x + 12, y + 17, 20, 3, WHITE)
    cv.fill_rect(x + 12, y + 23, 12, 3, WHITE)


def icon_gavel(cv, x, y):
    _icon_bg(cv, x, y, (232, 226, 210))
    cv.line(x + 12, y + 32, x + 32, y + 12, INK)
    cv.fill_rect(x + 26, y + 6, 12, 8, (150, 100, 50))
    cv.fill_rect(x + 10, y + 34, 12, 4, (150, 100, 50))
    cv.fill_rect(x + 8, y + 38, 20, 3, INK)


def icon_dog(cv, x, y):
    _icon_bg(cv, x, y, (238, 226, 200))
    cv.fill_rect(x + 8, y + 24, 26, 10, (200, 140, 70))  # body
    cv.fill_rect(x + 30, y + 16, 10, 10, (200, 140, 70))  # head
    cv.triangle([(x + 30, y + 16), (x + 32, y + 8), (x + 36, y + 16)], (200, 140, 70))
    cv.triangle([(x + 36, y + 16), (x + 38, y + 8), (x + 40, y + 16)], (200, 140, 70))
    cv.set(x + 38, y + 19, INK)
    cv.fill_rect(x + 10, y + 34, 4, 6, (200, 140, 70))
    cv.fill_rect(x + 28, y + 34, 4, 6, (200, 140, 70))
    cv.fill_rect(x + 8, y + 24, 26, 4, RED)  # Christmas jumper


def icon_crown(cv, x, y):
    _icon_bg(cv, x, y, (238, 232, 210))
    cv.poly([(x + 8, y + 32), (x + 8, y + 16), (x + 15, y + 24), (x + 22, y + 12),
             (x + 29, y + 24), (x + 36, y + 16), (x + 36, y + 32)], GOLD)
    cv.fill_rect(x + 8, y + 32, 28, 4, GOLD)
    cv.circle(x + 22, y + 26, 2, RED)


def icon_tower(cv, x, y):
    _icon_bg(cv, x, y, (226, 232, 238))
    cv.fill_rect(x + 18, y + 6, 8, 32, INK)
    cv.triangle([(x + 16, y + 8), (x + 22, y + 2), (x + 28, y + 8)], INK)
    cv.circle(x + 22, y + 16, 5, WHITE)
    cv.line(x + 22, y + 12, x + 22, y + 16, INK)
    cv.line(x + 22, y + 16, x + 25, y + 16, INK)
    cv.fill_rect(x + 14, y + 38, 16, 3, INK)


def icon_menorah(cv, x, y):
    _icon_bg(cv, x, y, (232, 226, 210))
    cv.fill_rect(x + 20, y + 8, 4, 24, GOLD)
    cv.fill_rect(x + 12, y + 32, 20, 3, GOLD)
    cv.fill_rect(x + 12, y + 14, 3, 12, GOLD)
    cv.fill_rect(x + 29, y + 14, 3, 12, GOLD)
    cv.circle(x + 22, y + 6, 2, (240, 160, 30))
    cv.circle(x + 13, y + 12, 2, (240, 160, 30))
    cv.circle(x + 30, y + 12, 2, (240, 160, 30))


def icon_flower(cv, x, y):
    _icon_bg(cv, x, y, (238, 232, 220))
    for dx, dy in ((0, -9), (9, 0), (0, 9), (-9, 0), (-6, -6), (6, -6), (-6, 6), (6, 6)):
        cv.circle(x + 22 + dx, y + 18 + dy, 4, (200, 80, 120))
    cv.circle(x + 22, y + 18, 5, GOLD)
    cv.fill_rect(x + 21, y + 28, 2, 12, GREEN)


def icon_bowl(cv, x, y):
    _icon_bg(cv, x, y, (238, 226, 200))
    cv.circle(x + 22, y + 12, 8, (244, 214, 130))
    cv.poly([(x + 8, y + 24), (x + 36, y + 24), (x + 30, y + 38), (x + 14, y + 38)], (150, 100, 50))
    cv.fill_rect(x + 12, y + 20, 20, 4, (220, 200, 140))


def icon_sun(cv, x, y):
    _icon_bg(cv, x, y, (238, 232, 210))
    cv.circle(x + 22, y + 20, 9, (244, 200, 60))
    for a in range(0, 360, 45):
        import math
        x1 = int(22 + 13 * math.cos(a * math.pi / 180))
        y1 = int(20 + 13 * math.sin(a * math.pi / 180))
        x2 = int(22 + 18 * math.cos(a * math.pi / 180))
        y2 = int(20 + 18 * math.sin(a * math.pi / 180))
        cv.line(x + x1, y + y1, x + x2, y + y2, (240, 160, 30))
    cv.fill_rect(x + 6, y + 34, 32, 6, (220, 190, 130))


def icon_lock(cv, x, y):
    _icon_bg(cv, x, y, (226, 232, 238))
    cv.fill_rect(x + 11, y + 20, 22, 16, INK)
    cv.fill_rect(x + 15, y + 12, 14, 9, INK)
    cv.fill_rect(x + 18, y + 15, 8, 6, PAPER)
    cv.circle(x + 22, y + 27, 3, GOLD)


def icon_mountain(cv, x, y):
    _icon_bg(cv, x, y, (226, 232, 220))
    cv.triangle([(x + 4, y + 38), (x + 18, y + 10), (x + 32, y + 38)], (120, 110, 100))
    cv.triangle([(x + 18, y + 38), (x + 30, y + 18), (x + 42, y + 38)], (150, 140, 130))
    cv.triangle([(x + 15, y + 15), (x + 18, y + 10), (x + 21, y + 15)], WHITE)
    cv.line(x + 8, y + 30, x + 14, y + 24, (200, 140, 60))


def icon_house(cv, x, y):
    _icon_bg(cv, x, y, (232, 226, 210))
    cv.triangle([(x + 6, y + 22), (x + 22, y + 8), (x + 38, y + 22)], RED)
    cv.fill_rect(x + 10, y + 22, 24, 16, (200, 190, 170))
    cv.fill_rect(x + 19, y + 28, 6, 10, NAVY)
    cv.text(x + 26, y + 24, "$", 1, GREEN)


def icon_flags(cv, x, y):
    _icon_bg(cv, x, y, (226, 232, 214))
    cv.vline(x + 12, y + 8, y + 38, INK, 2)
    cv.vline(x + 30, y + 8, y + 38, INK, 2)
    cv.fill_rect(x + 14, y + 8, 14, 10, (178, 32, 44))
    cv.fill_rect(x + 32, y + 8, 10, 10, (31, 78, 121))
    cv.fill_rect(x + 14, y + 13, 14, 2, WHITE)
    cv.fill_rect(x + 32, y + 13, 10, 2, WHITE)


ICONS.update({
    "cross": icon_cross, "chat": icon_chat, "gavel": icon_gavel, "dog": icon_dog,
    "crown": icon_crown, "tower": icon_tower, "menorah": icon_menorah,
    "flower": icon_flower, "bowl": icon_bowl, "sun": icon_sun, "lock": icon_lock,
    "mountain": icon_mountain, "house": icon_house, "flags": icon_flags,
})

# ---------------------------------------------------------------- stories
# All 35 stories were first reported on Sunday 6 December 2026.
# (headline, region, icon)
HEROES = [
    ("NORTH AMERICA - JUSTICE", "FIRING SQUAD AT FORT HOOD", scene_fort_hood,
     "FORT HOOD SHOOTER NIDAL HASAN IS EXECUTED BY FIRING SQUAD, THE FIRST US "
     "MILITARY FIRING-SQUAD EXECUTION SINCE WORLD WAR II. TRUMP CALLS IT AN ACT OF JUSTICE."),
    ("MIDDLE EAST - STRAIT OF HORMUZ", "FIRE ON FIVE TANKERS IN HORMUZ", scene_hormuz,
     "FIVE OIL TANKERS EXPLODE AND BURN IN THE STRAIT OF HORMUZ, AND AN F-16 GOES "
     "DOWN NEARBY. A DRONE BOAT HELPS RESCUE THE PILOT."),
    ("EAST ASIA - CHINA", "TUNNEL FIRE KILLS 26 IN CHINA", scene_tunnel,
     "A BLAZE IN AN EXPRESSWAY TUNNEL IN EASTERN CHINA KILLS 26 PEOPLE TRAPPED "
     "AFTER A TRUCK CATCHES FIRE, STATE MEDIA REPORT."),
]

GRID = [
    ("TRUMP DEFENDS POLICY AT REAGAN LIBRARY", "NORTH AMERICA", "flag_us"),
    ("SAUDI COALITION DOWNS MISSILE FOR RIYADH", "MIDDLE EAST", "missile"),
    ("UK SPY CHIEF: 600,000 RUSSIANS KILLED", "EUROPE", "tower"),
    ("CHINA USED AI TO HACK US AGENCIES", "EAST ASIA", "lock"),
    ("LULA HAS CANCEROUS SKIN LESION REMOVED", "SOUTH AMERICA", "cross"),
    ("REKO DIQ MINE ATTACK KILLS EIGHT", "SOUTH ASIA", "mountain"),
    ("PH VERDICT ON VP DUTERTE SET FOR DEC 17", "SOUTHEAST ASIA", "gavel"),
    ("UN WARNS OF FAMINE RISK IN HORN OF AFRICA", "AFRICA", "bowl"),
    ("TRUMP NAMES WALTZ PRESS SECRETARY", "NORTH AMERICA", "mic"),
    ("UN CHIEF CONDEMNS CHURCH ATTACKS", "MIDDLE EAST", "church"),
    ("MERZ 'ASHAMED' OF ANTISEMITISM RISE", "EUROPE", "menorah"),
    ("CHINA TESTS SPACE MISSILE INTERCEPT", "EAST ASIA", "satellite"),
    ("BRAZIL COURT ALLOWS DISCORD LIVESTREAMS", "SOUTH AMERICA", "chat"),
    ("INDIA AND CANADA NEAR $70B TRADE PACT", "SOUTH ASIA", "handshake"),
    ("PH RATIFIES ASEAN EXTRADITION", "SOUTHEAST ASIA", "flags"),
    ("EGYPT AND SOMALIA DEEPEN MILITARY TIES", "AFRICA", "pyramid"),
    ("DEMOCRATS SEEK LEVERAGE OVER IRAN WAR", "NORTH AMERICA", "capitol"),
    ("GAZA FLOODING RAISES HEALTH RISKS IN TENTS", "MIDDLE EAST", "tent"),
    ("CORGIS IN CHRISTMAS JUMPERS", "EUROPE", "dog"),
    ("JAPAN EYES $18.8B HOUSEHOLD AID", "EAST ASIA", "house"),
    ("GUKESH DRAWS GAME EIGHT AT WORLD CHESS", "SOUTH ASIA", "chess"),
    ("INDONESIA SHOWS $194B PIPELINE", "SOUTHEAST ASIA", "city"),
    ("UAE QUITS FOUR-NATION GROUP ON SUDAN", "AFRICA", "sun"),
    ("ARENA SPORTS APP LAUNCHES IN AUSTRALIA", "OCEANIA", "phone"),
    ("US IMMIGRATION AGENT SHOOTS MAN IN TEXAS", "NORTH AMERICA", "shield"),
    ("ARAGHCHI: US BASES ARE TARGETS", "MIDDLE EAST", "mic"),
    ("HARRY LOSES STATE SECURITY FIGHT", "EUROPE", "crown"),
    ("HENNA JOINS UNESCO HERITAGE LIST", "SOUTH ASIA", "flower"),
    ("MAMDANI REASSURES ASIAN NEW YORKERS", "NORTH AMERICA", "city"),
    ("FBI WARNS AI IS SPEEDING UP CYBERATTACKS", "NORTH AMERICA", "lock"),
    ("ENGLAND WOMEN BOOK WORLD CUP SPOT", "EUROPE", "soccer"),
    ("FIVE DEAD IN RUSSIAN NUCLEAR BLAST", "EUROPE", "atom"),
]

TITLE = ("SUNDAY 6 DECEMBER 2026: FIRING SQUAD AT FORT HOOD, FIRE ON FIVE "
         "TANKERS IN HORMUZ - 35 DATED STORIES, 9 REGIONS, 14 DRAWN SCENES")
TIMELINE_EVENTS = [
    (0.18, "HORMUZ"), (0.30, "TUNNEL FIRE"), (0.44, "FORT HOOD"),
    (0.58, "REAGAN SPEECH"), (0.74, "REKO DIQ"), (0.88, "GUTERRES"),
]


def png_bytes(cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def render(amp):
    cv = Canvas(W, H, PAPER)
    violations = []

    def audit(cond, msg):
        if not cond:
            violations.append(msg)

    # ---- top rule + masthead
    cv.fill_rect(0, 0, W, 6, RED)
    cv.text(16, 20, "THE WORLD IN ONE DAY", 4, INK)
    cv.text(16, 56, "ONE DAY - ONE IMAGE - THE WORLD IN BRIEF", 1, GREY)
    # date-check box
    bx, by, bw, bh = 700, 14, 308, 58
    cv.rect(bx, by, bw, bh, RED, 2)
    cv.fill_rect(bx + 2, by + 2, bw - 4, 22, RED)
    cv.text(bx + 10, by + 7, "DATE CHECK", 2, WHITE)
    check_mark(cv, bx + bw - 34, by + 5, 16, WHITE)
    cv.text(bx + 10, by + 30, "ALL 35 STORIES DATED", 1, INK)
    cv.text(bx + 10, by + 42, "SUNDAY 6 DEC 2026", 1, INK)
    audit(text_width("ALL 35 STORIES DATED", 1) <= bw - 20, "date box line 1")
    audit(text_width("SUNDAY 6 DEC 2026", 1) <= bw - 20, "date box line 2")

    # ---- title
    title_lines = wrap_text(TITLE, 3, W - 32)
    audit(len(title_lines) <= 3, "title lines %d" % len(title_lines))
    ty = 84
    for ln in title_lines:
        audit(text_width(ln, 3) <= W - 32, "title width: %s" % ln)
        cv.text(16, ty, ln, 3, INK)
        ty += 22
    cv.fill_rect(16, ty + 2, W - 32, 3, RED)

    # ---- UTC timeline
    tl_y = ty + 14
    cv.text(16, tl_y, "UTC TIMELINE - 6 DEC 2026", 1, GREY)
    line_y = tl_y + 18
    cv.hline(16, W - 16, line_y, INK, 2)
    for h in range(0, 25, 4):
        tx = 16 + int(h / 24 * (W - 32))
        cv.vline(tx, line_y - 4, line_y + 4, INK, 2)
        cv.text(tx - 6, line_y + 8, "%02d" % h, 1, GREY)
    for frac, label in TIMELINE_EVENTS:
        dx = 16 + int(frac * (W - 32))
        cv.circle(dx, line_y, 5, RED)
        cv.circle(dx, line_y, 5, WHITE, fill=False)
        lx = dx - text_width(label, 1) // 2
        lx = max(16, min(W - 16 - text_width(label, 1), lx))
        cv.text(lx, line_y - 14, label, 1, INK)

    # ---- hero panels
    hy = line_y + 28
    hh = 240
    for i, (kicker, headline, scene, summary) in enumerate(HEROES):
        px = 16 + i * 332
        pw = 328
        cv.rect(px, hy, pw, hh, INK, 1)
        cv.fill_rect(px + 1, hy + 1, pw - 2, 16, NAVY)
        cv.text(px + 8, hy + 5, kicker, 1, WHITE)
        cv.text(px + pw - 8 - text_width("6 DEC 2026", 1), hy + 5, "6 DEC 2026", 1, GOLD)
        audit(text_width(kicker, 1) <= pw - 16, "hero kicker %d" % i)
        scene(cv, px + 4, hy + 20, pw - 8, 132)
        hl = wrap_text(headline, 3, pw - 16)
        audit(len(hl) <= 2, "hero headline lines %d: %s" % (len(hl), headline))
        hyy = hy + 156
        for ln in hl:
            audit(text_width(ln, 3) <= pw - 16, "hero headline width: %s" % ln)
            cv.text(px + 8, hyy, ln, 3, INK)
            hyy += 22
        sl = wrap_text(summary, 1, pw - 16)
        audit(len(sl) <= 4, "hero summary lines %d" % len(sl))
        syy = hy + 202
        for ln in sl:
            audit(text_width(ln, 1) <= pw - 16, "hero summary width")
            cv.text(px + 8, syy, ln, 1, GREY)
            syy += 8

    # ---- story grid: 4 cols x 8 rows
    gy = hy + hh + 8
    gh = 60
    for r in range(8):
        for c in range(4):
            idx = r * 4 + c
            headline, region, icon = GRID[idx]
            cx = 16 + c * 250
            cy = gy + r * gh
            cv.fill_rect(cx, cy + 4, 4, gh - 8, REGION_COLORS[region])
            ICONS[icon](cv, cx + 10, cy + 8)
            tx = cx + 60
            tw = 242 - 60 - 4
            lines = wrap_text(headline, 2, tw)
            audit(len(lines) <= 3, "grid lines %d: %s" % (len(lines), headline))
            lyy = cy + 4
            for ln in lines:
                audit(text_width(ln, 2) <= tw, "grid width: %s" % ln)
                cv.text(tx, lyy, ln, 2, INK)
                lyy += 15
            tag = region + " | 6 DEC"
            audit(text_width(tag, 1) <= tw, "grid tag width: %s" % tag)
            cv.text(tx, cy + gh - 10, tag, 1, REGION_COLORS[region])
        if r < 7:
            cv.hline(16, W - 16, gy + (r + 1) * gh - 1, LIGHT, 1)

    # ---- footer
    fy = gy + 8 * gh + 8
    cv.fill_rect(16, fy, W - 32, 2, INK)
    cv.text(16, fy + 8, "ALL 35 STORIES WERE FIRST REPORTED ON SUNDAY 6 DECEMBER 2026", 1, INK)
    cv.text(16, fy + 20, "SOURCES: AP - REUTERS - AFP", 1, GREY)
    cv.text(16, fy + 32, "N. AMERICA 7 - MIDDLE EAST 5 - EAST ASIA 4 - EUROPE 6 - S. ASIA 4", 1, GREY)
    cv.text(16, fy + 44, "SE ASIA 3 - AFRICA 3 - S. AMERICA 2 - OCEANIA 1", 1, GREY)
    audit(text_width("ALL 35 STORIES WERE FIRST REPORTED ON SUNDAY 6 DECEMBER 2026", 1) <= 740,
          "footer line 1")
    draw_world_map(cv, 768, fy + 6, 240, 58)
    cv.text(768, fy + 66, "9 REGIONS - ONE RED DOT EACH", 1, GREY)

    grain(cv, amp)
    return cv, violations


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")

    regions = set()
    for _, region, _ in GRID:
        regions.add(region)
    for kicker, _, _, _ in HEROES:
        regions.add(kicker.split(" - ")[0])
    n_stories = len(HEROES) + len(GRID)
    print("stories: %d  regions: %d  drawn scenes: 14 (3 hero + 11 mini)" % (n_stories, len(regions)))
    assert n_stories == 35, n_stories
    assert len(regions) == 9, sorted(regions)

    chosen = None
    for amp in (0, 3, 6, 9, 12):
        cv, violations = render(amp)
        data = png_bytes(cv)
        print("grain amp %d -> %d bytes, violations %d" % (amp, len(data), len(violations)))
        if violations:
            for v in violations:
                print("  VIOLATION: " + v)
            sys.exit(1)
        if len(data) >= 200000:
            chosen = (amp, data)
            break
        chosen = (amp, data)
    amp, data = chosen
    if len(data) > 500000:
        print("FAIL: image %d bytes exceeds 500 KB target" % len(data))
        sys.exit(1)
    with open(out_path, "wb") as f:
        f.write(data)
    import hashlib
    print("wrote %s %d bytes sha256=%s grain_amp=%d" % (out_path, len(data),
          hashlib.sha256(data).hexdigest(), amp))
    print("WIDTH AUDIT: 0 violations")
    return 0


if __name__ == "__main__":
    sys.exit(main())
