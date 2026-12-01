#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy Art Jam - entry program.

Draws, with pure Python stdlib only (no Pillow, no numpy, no network),
one square picture of the cutest tiny robot buddy holding a cup of
coffee, and writes it to /output/entry.png (1024x1024, under 1 MiB).

The robot: a small mint-teal buddy with a round head, a wobbly antenna,
big sparkling eyes, a happy open smile and rosy blush, standing behind a
warm wooden table and holding a steaming cup with latte-art heart.
Warm cream/peach background, soft sun glow, floating hearts and
sparkles, a couple of coffee beans on the table. Clean bold outlines so
the picture still reads as a game icon at small size.

Deterministic: no randomness, no clock, no network. Two runs produce
byte-identical output.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# Palette (warm, cozy)
CREAM_TOP = (255, 243, 214)
CREAM_BOT = (255, 214, 160)
SUN = (255, 232, 170)
TABLE = (196, 141, 90)
TABLE_DARK = (170, 115, 70)
TABLE_LINE = (150, 98, 58)
OUTLINE = (58, 46, 42)
TEAL = (126, 208, 197)
TEAL_DARK = (94, 178, 168)
TEAL_LIGHT = (168, 226, 216)
BELLY = (255, 244, 220)
WHITE = (255, 255, 255)
EYE_DARK = (52, 44, 42)
PINK = (255, 150, 165)
BLUSH = (255, 170, 175)
COFFEE = (122, 72, 38)
LATTE = (238, 205, 150)
CUP = (255, 250, 240)
ORANGE = (255, 166, 66)
RED = (235, 90, 90)
BROWN = (92, 58, 32)


# ---------------------------------------------------------------- PNG encode
def _chunk(kind, data):
    out = bytearray()
    out += struct.pack(">I", len(data))
    out += kind
    out += data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return bytes(out)


def write_png(path, rgb, w, h):
    """rgb: bytes, 3 bytes per pixel, row-major. Filter 0 per scanline."""
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    png = bytearray(b"\x89PNG\r\n\x1a\n")
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(bytes(png))


# ---------------------------------------------------------------- canvas
class Canvas:
    """Byte RGB buffer with scanline shape fills (painter's algorithm)."""

    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)

    def span(self, y, x0, x1, color):
        """Fill one horizontal run, clipped."""
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        r, g, b = color
        row = y * self.w * 3
        n = x1 - x0 + 1
        self.buf[row + x0 * 3: row + (x1 + 1) * 3] = bytes((r, g, b)) * n

    def blend_span(self, y, x0, x1, color, alpha):
        """Fill a run with alpha 0..1 over what is already there."""
        if y < 0 or y >= self.h or alpha <= 0:
            return
        x0 = max(0, int(x0))
        x1 = min(self.w - 1, int(x1))
        if x1 < x0:
            return
        r, g, b = color
        row = y * self.w * 3
        for x in range(x0, x1 + 1):
            i = row + x * 3
            self.buf[i] = int(self.buf[i] + (r - self.buf[i]) * alpha)
            self.buf[i + 1] = int(self.buf[i + 1] + (g - self.buf[i + 1]) * alpha)
            self.buf[i + 2] = int(self.buf[i + 2] + (b - self.buf[i + 2]) * alpha)

    def gradient(self, top, bottom):
        for y in range(self.h):
            t = y / (self.h - 1)
            c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
            self.span(y, 0, self.w - 1, c)

    def disc(self, cx, cy, r, color, alpha=1.0):
        r = int(r)
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            if alpha >= 1.0:
                self.span(y, cx - dx, cx + dx, color)
            else:
                self.blend_span(y, cx - dx, cx + dx, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        for y in range(cy - ry, cy + ry + 1):
            dy = (y - cy) / ry
            if abs(dy) > 1:
                continue
            dx = int(rx * math.sqrt(max(0.0, 1.0 - dy * dy)))
            if alpha >= 1.0:
                self.span(y, cx - dx, cx + dx, color)
            else:
                self.blend_span(y, cx - dx, cx + dx, color, alpha)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(y0, y1 + 1):
            self.span(y, x0, x1, color)

    def rrect(self, x0, y0, x1, y1, r, color):
        """Rounded rectangle, solid fill."""
        r = min(r, (x1 - x0) // 2, (y1 - y0) // 2)
        for y in range(y0, y1 + 1):
            if y < y0 + r:
                dy = (y0 + r) - y
                dx = int(r - math.sqrt(max(0, r * r - dy * dy))) if r else 0
                self.span(y, x0 + dx, x1 - dx, color)
            elif y > y1 - r:
                dy = y - (y1 - r)
                dx = int(r - math.sqrt(max(0, r * r - dy * dy))) if r else 0
                self.span(y, x0 + dx, x1 - dx, color)
            else:
                self.span(y, x0, x1, color)

    def poly(self, pts, color):
        """Scanline fill for a simple polygon."""
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h - 1, max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, xs[i], xs[i + 1], color)

    def thick_line(self, x0, y0, x1, y1, color, width):
        steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        r = max(1, width // 2)
        for i in range(steps + 1):
            t = i / steps
            self.disc(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), r, color)

    def arc(self, cx, cy, rx, ry, a0, a1, color, width):
        steps = 48
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            x = int(cx + rx * math.cos(a))
            y = int(cy + ry * math.sin(a))
            self.disc(x, y, max(1, width // 2), color)


# ---------------------------------------------------------------- scene
def draw_background(cv):
    cv.gradient(CREAM_TOP, CREAM_BOT)
    # Soft sun glow, top left.
    for r, a in ((300, 0.35), (220, 0.45), (150, 0.6)):
        cv.disc(200, 170, r, SUN, a)
    # Table: warm wood band across the bottom third.
    cv.rect(0, 760, W - 1, H - 1, TABLE)
    cv.rect(0, 760, W - 1, 772, TABLE_DARK)
    cv.thick_line(0, 830, W - 1, 830, TABLE_LINE, 3)
    cv.thick_line(0, 905, W - 1, 905, TABLE_LINE, 3)
    # A few soft dots of light on the wall.
    cv.disc(860, 180, 14, (255, 220, 150), 0.7)
    cv.disc(120, 420, 10, (255, 220, 150), 0.6)
    cv.disc(920, 480, 9, (255, 220, 150), 0.6)


def draw_robot(cv):
    # ---- antenna: stem + orange ball, wobbling slightly right
    cv.thick_line(512, 250, 540, 168, OUTLINE, 12)
    cv.thick_line(512, 250, 540, 168, TEAL_DARK, 7)
    cv.disc(544, 158, 26, OUTLINE)
    cv.disc(544, 158, 20, ORANGE)
    cv.disc(538, 150, 7, (255, 220, 150), 0.9)

    # ---- ears / side bolts
    for ex in (330, 694):
        cv.rrect(ex - 28, 360, ex + 28, 420, 14, OUTLINE)
        cv.rrect(ex - 20, 368, ex + 20, 412, 10, TEAL_DARK)
        cv.disc(ex, 390, 10, (255, 220, 150))

    # ---- head: big rounded square, mint teal with dark outline
    cv.rrect(322, 238, 702, 556, 92, OUTLINE)
    cv.rrect(334, 250, 690, 544, 82, TEAL)
    # Top shine on the head.
    cv.ellipse(512, 268, 150, 26, TEAL_LIGHT, 0.55)

    # ---- eyes: big, white, sparkling, joyful
    for ex in (436, 588):
        cv.ellipse(ex, 392, 52, 62, OUTLINE)
        cv.ellipse(ex, 392, 44, 54, WHITE)
        cv.disc(ex + 6, 400, 24, EYE_DARK)
        cv.disc(ex - 8, 378, 12, WHITE)
        cv.disc(ex + 16, 418, 6, WHITE)
    # ---- blush
    cv.ellipse(378, 478, 34, 20, BLUSH, 0.85)
    cv.ellipse(646, 478, 34, 20, BLUSH, 0.85)

    # ---- smile: wide open happy mouth
    cv.ellipse(512, 492, 52, 34, OUTLINE)
    cv.ellipse(512, 486, 52, 34, TEAL)
    cv.ellipse(512, 500, 40, 24, (120, 60, 55))
    cv.ellipse(512, 512, 26, 12, PINK)

    # ---- body: rounded, a little darker, belly panel
    cv.rrect(352, 560, 672, 800, 70, OUTLINE)
    cv.rrect(364, 572, 660, 788, 60, TEAL)
    cv.ellipse(512, 690, 108, 82, BELLY)
    cv.ellipse(512, 690, 108, 82, BELLY)
    # Two little buttons on the belly.
    cv.disc(512, 656, 12, OUTLINE)
    cv.disc(512, 656, 8, ORANGE)
    cv.disc(512, 716, 12, OUTLINE)
    cv.disc(512, 716, 8, RED)

    # ---- feet
    for fx in (430, 594):
        cv.ellipse(fx, 806, 62, 30, OUTLINE)
        cv.ellipse(fx, 802, 54, 24, TEAL_DARK)

    # ---- right arm waving up (viewer right)
    cv.thick_line(660, 640, 730, 540, OUTLINE, 34)
    cv.thick_line(660, 640, 730, 540, TEAL, 24)
    cv.disc(736, 532, 26, OUTLINE)
    cv.disc(736, 532, 19, TEAL)
    # Three little fingers on the waving hand.
    for dx, dy in ((-14, -18), (0, -24), (14, -18)):
        cv.disc(736 + dx, 532 + dy, 9, OUTLINE)
        cv.disc(736 + dx, 532 + dy, 6, TEAL_LIGHT)


def draw_cup(cv):
    # ---- left arm reaching to the cup (viewer left)
    cv.thick_line(366, 650, 420, 700, OUTLINE, 34)
    cv.thick_line(366, 650, 420, 700, TEAL, 24)

    # ---- saucer
    cv.ellipse(512, 792, 150, 30, OUTLINE)
    cv.ellipse(512, 788, 140, 26, CUP)
    cv.ellipse(512, 786, 110, 18, (240, 225, 200))

    # ---- cup body: white, slightly tapered, held front and centre
    cv.poly([(430, 640), (594, 640), (578, 780), (446, 780)], OUTLINE)
    cv.poly([(440, 650), (584, 650), (570, 770), (454, 770)], CUP)
    # Coffee surface with a latte heart.
    cv.ellipse(512, 652, 66, 16, COFFEE)
    cv.ellipse(512, 652, 66, 16, COFFEE)
    # Heart: two discs + a triangle, in latte cream.
    cv.disc(500, 648, 9, LATTE)
    cv.disc(524, 648, 9, LATTE)
    cv.poly([(492, 652), (532, 652), (512, 666)], LATTE)
    # Cup shine stripe.
    cv.poly([(462, 660), (478, 660), (472, 760), (458, 760)], (255, 255, 255), )
    # Handle on the right of the cup.
    cv.ellipse(606, 712, 34, 40, OUTLINE)
    cv.ellipse(606, 712, 24, 30, TABLE)
    cv.ellipse(606, 712, 24, 30, CREAM_BOT)
    # Small heart stamped on the cup.
    cv.disc(500, 716, 8, RED)
    cv.disc(516, 716, 8, RED)
    cv.poly([(493, 720), (523, 720), (508, 734)], RED)

    # ---- steam: two short soft curls rising from the cup, staying
    # clear of the mouth so they never read as drool.
    for sx, phase in ((468, 0.0), (556, 1.2)):
        pts = []
        for i in range(25):
            t = i / 24
            x = sx + int(10 * math.sin(t * 5.0 + phase))
            y = int(638 - t * 62)
            pts.append((x, y))
        for i in range(len(pts) - 1):
            cv.thick_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                          (255, 255, 255), 7)


def draw_extras(cv):
    # Floating hearts and sparkles around the robot.
    def heart(cx, cy, s, color):
        cv.disc(cx - s // 2, cy - s // 3, s // 2, color)
        cv.disc(cx + s // 2, cy - s // 3, s // 2, color)
        cv.poly([(cx - s, cy - s // 4), (cx + s, cy - s // 4), (cx, cy + s)], color)

    heart(220, 300, 26, PINK)
    heart(820, 330, 20, PINK)
    heart(850, 620, 16, (255, 190, 200))
    heart(180, 620, 16, (255, 190, 200))
    # Sparkles: four-point stars made of two thin diamonds.
    for sx, sy, s in ((300, 180, 16), (760, 200, 12), (880, 500, 14), (140, 500, 12)):
        cv.poly([(sx, sy - s), (sx + s // 3, sy), (sx, sy + s), (sx - s // 3, sy)],
                (255, 220, 120))
        cv.poly([(sx - s, sy), (sx, sy - s // 3), (sx + s, sy), (sx, sy + s // 3)],
                (255, 220, 120))
    # Two coffee beans resting on the table.
    for bx in (180, 830):
        cv.ellipse(bx, 880, 34, 22, OUTLINE)
        cv.ellipse(bx, 878, 28, 18, BROWN)
        cv.arc(bx, 878, 20, 12, math.pi * 0.6, math.pi * 1.4, (60, 35, 18), 4)


def main():
    cv = Canvas(W, H)
    draw_background(cv)
    draw_robot(cv)
    draw_cup(cv)
    draw_extras(cv)
    outdir = os.environ.get("OUTPUT_DIR")
    if not outdir:
        outdir = "/output"
        try:
            os.makedirs(outdir, exist_ok=True)
            probe = os.path.join(outdir, ".wtest")
            with open(probe, "wb") as f:
                f.write(b"")
            os.remove(probe)
        except OSError:
            outdir = "output"
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    write_png(path, bytes(cv.buf), W, H)
    print("wrote", path, os.path.getsize(path), "bytes")


if __name__ == "__main__":
    main()
