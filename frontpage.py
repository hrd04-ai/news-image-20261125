"""Front-page renderer for the 25 November 2026 news image.

Pure standard library: a hand-built 5x7 bitmap font, a small
raster canvas, and a minimal PNG writer (zlib + struct).
Everything is deterministic: no clock, no randomness, no network.
"""

import binascii
import struct
import zlib

W = 1024
H = 1024

# --- palette -------------------------------------------------------------
PAPER = (247, 243, 232)
INK = (20, 20, 20)
RED = (178, 32, 40)
DARKRED = (120, 18, 26)
NAVY = (23, 54, 93)
TEAL = (13, 110, 110)
AMBER = (214, 132, 16)
GREY = (105, 100, 92)
LIGHT = (255, 255, 255)
CREAM = (255, 251, 240)
SKY = (219, 233, 245)
SAND = (245, 233, 205)

# --- 5x7 bitmap font -----------------------------------------------------
# Each glyph is 7 rows of 5 bits, '#' = ink.
GLYPHS = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    ",": [".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."],
    ":": [".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."],
    ";": [".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    '"': [".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "?": [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    "/": ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
    "%": ["##..#", "##.#.", "...#.", "..#..", ".#...", ".#.##", "#..##"],
    "$": ["..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    "(": ["...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."],
    ")": [".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."],
    "&": [".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"],
    "*": [".....", ".#.#.", "..#..", "#####", "..#..", ".#.#.", "....."],
    ">": ["#....", ".#...", "..#..", "...#.", "..#..", ".#...", "#...."],
    "<": ["....#", "...#.", "..#..", ".#...", "..#..", "...#.", "....#"],
    "=": [".....", ".....", "#####", ".....", "#####", ".....", "....."],
    "~": [".....", ".....", ".##.#", "#..##", ".....", ".....", "....."],
    "|": ["..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
}

CHAR_W = 5
CHAR_H = 7


def text_width(s, scale):
    if not s:
        return 0
    return len(s) * (CHAR_W + 1) * scale - scale


def wrap_words(s, max_px, scale):
    words = s.split()
    lines = []
    cur = ""
    for w in words:
        trial = w if not cur else cur + " " + w
        if text_width(trial, scale) <= max_px:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


class Canvas:
    def __init__(self, width=W, height=H, bg=PAPER):
        self.w = width
        self.h = height
        self.px = bytearray(width * height * 3)
        r, g, b = bg
        for i in range(width * height):
            o = i * 3
            self.px[o] = r
            self.px[o + 1] = g
            self.px[o + 2] = b

    def set_px(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            o = (y * self.w + x) * 3
            self.px[o] = color[0]
            self.px[o + 1] = color[1]
            self.px[o + 2] = color[2]

    def fill_rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        r, g, b = color
        for yy in range(y0, y1):
            base = yy * self.w * 3
            for xx in range(x0, x1):
                o = base + xx * 3
                self.px[o] = r
                self.px[o + 1] = g
                self.px[o + 2] = b

    def outline_rect(self, x, y, w, h, color, t=2):
        self.fill_rect(x, y, w, t, color)
        self.fill_rect(x, y + h - t, w, t, color)
        self.fill_rect(x, y, t, h, color)
        self.fill_rect(x + w - t, y, t, h, color)

    def fill_circle(self, cx, cy, rad, color):
        for yy in range(cy - rad, cy + rad + 1):
            for xx in range(cx - rad, cx + rad + 1):
                if (xx - cx) * (xx - cx) + (yy - cy) * (yy - cy) <= rad * rad:
                    self.set_px(xx, yy, color)

    def ring(self, cx, cy, rad, color, t=3):
        for yy in range(cy - rad - t, cy + rad + t + 1):
            for xx in range(cx - rad - t, cx + rad + t + 1):
                d2 = (xx - cx) * (xx - cx) + (yy - cy) * (yy - cy)
                if (rad - t) * (rad - t) <= d2 <= (rad + t) * (rad + t):
                    self.set_px(xx, yy, color)

    def line(self, x0, y0, x1, y1, color, t=2):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(steps + 1):
            x = x0 + (x1 - x0) * i // steps
            y = y0 + (y1 - y0) * i // steps
            for dy in range(t):
                for dx in range(t):
                    self.set_px(x + dx, y + dy, color)

    def text(self, x, y, s, color, scale=2):
        s = s.upper()
        cx = x
        for ch in s:
            glyph = GLYPHS.get(ch, GLYPHS["?"])
            for row in range(CHAR_H):
                bits = glyph[row]
                for col in range(CHAR_W):
                    if bits[col] == "#":
                        self.fill_rect(cx + col * scale, y + row * scale,
                                       scale, scale, color)
            cx += (CHAR_W + 1) * scale
        return cx

    def text_centered(self, cx, y, s, color, scale=2):
        w = text_width(s.upper(), scale)
        return self.text(cx - w // 2, y, s, color, scale)

    def block(self, x, y, s, color, scale, max_px, line_gap=6):
        lines = wrap_words(s.upper(), max_px, scale)
        lh = CHAR_H * scale + line_gap
        for i, ln in enumerate(lines):
            self.text(x, y + i * lh, ln, color, scale)
        return y + len(lines) * lh

    def to_png_bytes(self):
        raw = bytearray()
        stride = self.w * 3
        for yy in range(self.h):
            raw.append(0)
            raw.extend(self.px[yy * stride:(yy + 1) * stride])
        comp = zlib.compress(bytes(raw), 9)

        def chunk(tag, data):
            out = struct.pack(">I", len(data)) + tag + data
            out += struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF)
            return out

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", ihdr)
        png += chunk(b"IDAT", comp)
        png += chunk(b"IEND", b"")
        return png


# --- little pictograms (simple geometry, drawn fresh) --------------------

def icon_flame(c, x, y, s=3):
    c.fill_circle(x + 10 * s, y + 14 * s, 7 * s, AMBER)
    c.fill_circle(x + 10 * s, y + 8 * s, 4 * s, RED)
    c.fill_circle(x + 10 * s, y + 15 * s, 3 * s, (255, 214, 64))


def icon_rocket(c, x, y, s=3):
    c.fill_rect(x + 8 * s, y + 2 * s, 5 * s, 13 * s, NAVY)
    c.fill_circle(x + 10 * s, y + 6 * s, 2 * s, LIGHT)
    c.fill_rect(x + 5 * s, y + 12 * s, 3 * s, 5 * s, RED)
    c.fill_rect(x + 13 * s, y + 12 * s, 3 * s, 5 * s, RED)
    c.fill_rect(x + 9 * s, y + 15 * s, 3 * s, 4 * s, AMBER)


def icon_shield(c, x, y, s=3):
    c.fill_rect(x + 4 * s, y + 2 * s, 13 * s, 11 * s, TEAL)
    c.fill_circle(x + 10 * s, y + 13 * s, 6 * s, TEAL)
    c.text(x + 7 * s, y + 5 * s, "S", LIGHT, s)


def icon_scales(c, x, y, s=3):
    c.line(x + 10 * s, y + 2 * s, x + 10 * s, y + 16 * s, INK, 2)
    c.line(x + 3 * s, y + 5 * s, x + 17 * s, y + 5 * s, INK, 2)
    c.fill_rect(x + 1 * s, y + 9 * s, 5 * s, 2 * s, INK)
    c.fill_rect(x + 14 * s, y + 9 * s, 5 * s, 2 * s, INK)
    c.fill_rect(x + 7 * s, y + 16 * s, 7 * s, 2 * s, INK)


def icon_chart(c, x, y, s=3):
    c.fill_rect(x + 2 * s, y + 12 * s, 3 * s, 6 * s, NAVY)
    c.fill_rect(x + 7 * s, y + 9 * s, 3 * s, 9 * s, NAVY)
    c.fill_rect(x + 12 * s, y + 6 * s, 3 * s, 12 * s, RED)
    c.line(x + 2 * s, y + 10 * s, x + 16 * s, y + 4 * s, RED, 2)


def icon_shirt(c, x, y, s=3):
    c.fill_rect(x + 6 * s, y + 4 * s, 9 * s, 13 * s, TEAL)
    c.fill_rect(x + 2 * s, y + 5 * s, 4 * s, 5 * s, TEAL)
    c.fill_rect(x + 15 * s, y + 5 * s, 4 * s, 5 * s, TEAL)
    c.fill_circle(x + 10 * s, y + 4 * s, 2 * s, PAPER)


def icon_balloon(c, x, y, s=3):
    c.fill_circle(x + 10 * s, y + 8 * s, 7 * s, RED)
    c.fill_rect(x + 8 * s, y + 15 * s, 5 * s, 4 * s, NAVY)
    c.line(x + 8 * s, y + 13 * s, x + 8 * s, y + 15 * s, INK, 1)
    c.line(x + 12 * s, y + 13 * s, x + 12 * s, y + 15 * s, INK, 1)


# --- layout ----------------------------------------------------------------

def panel(c, x, y, w, h, fill=CREAM, edge=INK):
    c.fill_rect(x, y, w, h, fill)
    c.outline_rect(x, y, w, h, edge, 3)


def kicker(c, x, y, label, color):
    c.fill_rect(x, y, text_width(label, 2) + 16, 22, color)
    c.text(x + 8, y + 4, label, LIGHT, 2)


def build_image():
    c = Canvas()
    M = 36
    CW = W - 2 * M

    # Masthead
    c.fill_rect(0, 0, W, 152, INK)
    c.fill_rect(0, 152, W, 6, RED)
    c.text_centered(W // 2, 16, "THE WORLD IN ONE DAY", LIGHT, 7)
    c.fill_rect(M, 78, CW, 3, RED)
    c.text_centered(W // 2, 90, "WEDNESDAY 25 NOVEMBER 2026", (255, 214, 64), 4)
    c.text_centered(W // 2, 126, "THE DAY'S WORLD NEWS IN ONE IMAGE", LIGHT, 2)

    # Lead: energy under fire (wide, two claims side by side)
    ly = 170
    panel(c, M, ly, CW, 222, CREAM, INK)
    c.fill_rect(M, ly, CW, 52, RED)
    c.text(M + 18, ly + 8, "ENERGY UNDER FIRE", LIGHT, 5)
    icon_flame(c, M + CW - 90, ly + 4, 2)
    half = (CW - 36) // 2
    lx = M + 18
    rx = M + 18 + half + 12
    c.text(lx, ly + 64, "HORMUZ", DARKRED, 4)
    c.block(lx, ly + 98, "IRAN SAYS 2 TANKERS HIT MINES, CAUGHT FIRE. UNCONFIRMED.",
            INK, 3, half - 8, 5)
    c.fill_rect(M + 18 + half + 2, ly + 60, 3, 118, GREY)
    c.text(rx, ly + 64, "RAS TANURA", DARKRED, 4)
    c.block(rx, ly + 98, "HOUTHIS CLAIM REFINERY FIRES. COALITION: 4 DRONES DOWNED.",
            INK, 3, half - 8, 5)
    c.fill_rect(M, ly + 186, CW, 36, INK)
    c.text_centered(W // 2, ly + 194, "BRENT ~$93.60  +2.4% THAT MORNING", (255, 214, 64), 3)

    # Middle: tall space panel left, two stacked right
    my = 404
    mh = 286
    lw = 470
    rw = CW - lw - 12
    rx2 = M + lw + 12
    panel(c, M, my, lw, mh, SKY, NAVY)
    kicker(c, M + 14, my + 12, "SPACE", NAVY)
    c.block(M + 14, my + 44, "SHENZHOU-24 DOCKS AT TIANGONG", NAVY, 4, lw - 28, 4)
    c.block(M + 14, my + 114, "FIRST FOREIGN ASTRONAUT ABOARD: MUHAMMAD ZEESHAN ALI OF PAKISTAN.",
            INK, 3, lw - 28, 6)
    c.block(M + 14, my + 202, "CREW: TANG HONGBO, WU YI, M. ZEESHAN ALI.", GREY, 2, lw - 28, 4)
    c.block(M + 14, my + 238, "LAUNCHED 08:18, DOCKED 11:56 BEIJING TIME.", GREY, 2, lw - 110, 4)
    icon_rocket(c, M + lw - 78, my + mh - 72, 3)

    panel(c, rx2, my, rw, 137, CREAM, TEAL)
    kicker(c, rx2 + 14, my + 10, "PACIFIC", TEAL)
    c.block(rx2 + 14, my + 40, "AUSTRALIA-SOLOMONS PACT", TEAL, 3, rw - 28, 4)
    c.block(rx2 + 14, my + 68, "PRIMARY PARTNER. NO FOREIGN BASE.",
            INK, 3, rw - 100, 5)
    icon_shield(c, rx2 + rw - 78, my + 62, 3)

    hy = my + 149
    panel(c, rx2, hy, rw, 137, CREAM, INK)
    kicker(c, rx2 + 14, hy + 10, "COURT", INK)
    c.block(rx2 + 14, hy + 40, "HUAWEI CONVICTED IN US", INK, 3, rw - 28, 4)
    c.block(rx2 + 14, hy + 68, "10 OF 12 COUNTS: FRAUD, SECRETS.",
            INK, 3, rw - 100, 5)
    icon_scales(c, rx2 + rw - 78, hy + 62, 3)

    # Bottom row: three briefs
    by = 702
    bh = 192
    bw = (CW - 24) // 3
    x1 = M
    x2 = M + bw + 12
    x3 = M + 2 * bw + 24
    panel(c, x1, by, bw, bh, SAND, AMBER)
    kicker(c, x1 + 12, by + 10, "TRADE", AMBER)
    c.block(x1 + 12, by + 40, "US TARIFFS: 14 PARTNERS", INK, 3, bw - 24, 4)
    c.block(x1 + 12, by + 96, "20-40% PROPOSED. HEARING 25 JAN. WALL ST PLUNGED INTRADAY, PARED LOSSES BY CLOSE.",
            INK, 2, bw - 24, 4)
    icon_chart(c, x1 + bw - 66, by + bh - 62, 3)

    panel(c, x2, by, bw, bh, CREAM, TEAL)
    kicker(c, x2 + 12, by + 10, "WORK", TEAL)
    c.block(x2 + 12, by + 40, "BANGLADESH WAGE +36%", INK, 3, bw - 24, 4)
    c.block(x2 + 12, by + 96, "GARMENT MINIMUM: 12,500 TO 17,000 TAKA A MONTH, FROM 1 DEC.",
            INK, 2, bw - 24, 4)
    icon_shirt(c, x2 + bw - 66, by + bh - 62, 3)

    panel(c, x3, by, bw, bh, (250, 232, 232), RED)
    kicker(c, x3 + 12, by + 10, "CAIRO", RED)
    c.block(x3 + 12, by + 40, "RING ROAD FIRE: 31 DEAD", INK, 3, bw - 24, 4)
    c.block(x3 + 12, by + 96, "FUEL TANKER OVERTURNED IN GIZA. 21 INJURED, 27 VEHICLES BURNED.",
            INK, 2, bw - 24, 4)
    icon_flame(c, x3 + bw - 66, by + bh - 62, 3)

    # Footer: parade line + sources
    fy = 906
    c.fill_rect(M, fy, CW, 64, NAVY)
    icon_balloon(c, M + 10, fy + 8, 2)
    c.text_centered(W // 2 + 20, fy + 10, "MACY'S 100TH PARADE POSTPONED TO SATURDAY", LIGHT, 3)
    c.text_centered(W // 2 + 20, fy + 36, "FIRST WEATHER DELAY IN 100 YEARS", (255, 214, 64), 2)
    c.text_centered(W // 2, 982, "SOURCES: REUTERS / AP / XINHUA REPORTS OF 25 NOV 2026", GREY, 2)
    return c


def render_png_bytes():
    return build_image().to_png_bytes()
