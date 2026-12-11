"""One Image: The Fridge at 3 A.M.

Writes /output/entry.png (1024x1024): inside a fridge at night, the
food is awake. A milk carton stands guard with a toothpick spear and
a bottle-cap shield, a cake with a slice missing tries to look
innocent, three pickles play poker around a cheese-wedge table, and
the eggs sleep through all of it under a wall clock showing 3:00.

Standard library only: the picture is drawn into a pixel buffer with
scanline shapes at twice the final size, box-downsampled for smooth
edges, and encoded as PNG with zlib. No fonts, no text: the joke has
to read at thumbnail size from the shapes alone.
"""

import os
import struct
import zlib
from math import cos, sin, pi

S = 2                 # supersampling factor
W = H = 1024 * S
OUT = 1024

INK = (43, 32, 48)
NIGHT = (18, 22, 48)
NIGHT2 = (30, 36, 72)
FLOOR = (24, 26, 54)
FRIDGE = (52, 96, 110)
FRIDGE_D = (36, 70, 84)
INSIDE = (255, 236, 196)
INSIDE2 = (250, 214, 158)
SHELF = (255, 250, 238)
CREAM = (255, 248, 230)
MILK_BLUE = (70, 140, 220)
CAKE = (246, 178, 196)
CAKE_D = (226, 128, 160)
CHOCO = (110, 64, 48)
PICKLE = (96, 168, 74)
PICKLE_D = (62, 122, 52)
CHEESE = (250, 196, 64)
EGG = (255, 244, 224)
CARROT = (244, 124, 48)
RED = (220, 72, 72)
GOLD = (252, 204, 84)


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def _row(self, y, x0, x1, color):
        if y < 0 or y >= H:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        start = (y * W + x0) * 3
        self.px[start:start + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, color):
        for yy in range(int(y * S), int((y + h) * S)):
            self._row(yy, int(x * S), int((x + w) * S) - 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
            t = (yy / S - cy) / ry
            if abs(t) > 1:
                continue
            half = rx * (1 - t * t) ** 0.5
            self._row(yy, int((cx - half) * S), int((cx + half) * S), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def poly(self, points, color):
        pts = [(x * S, y * S) for x, y in points]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._row(yy, int(nodes[i]), int(nodes[i + 1]), color)

    def line(self, x1, y1, x2, y2, width, color):
        steps = max(2, int(max(abs(x2 - x1), abs(y2 - y1)) * S / 2))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, color)

    def rounded(self, x, y, w, h, r, color):
        self.rect(x + r, y, w - 2 * r, h, color)
        self.rect(x, y + r, w, h - 2 * r, color)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, color)

    def outline_rounded(self, x, y, w, h, r, width, color):
        self.rounded(x - width, y - width, w + 2 * width, h + 2 * width,
                     r + width, color)

    def blend_ellipse(self, cx, cy, rx, ry, color, alpha):
        for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
            if yy < 0 or yy >= H:
                continue
            t = (yy / S - cy) / ry
            if abs(t) > 1:
                continue
            half = rx * (1 - t * t) ** 0.5
            x0 = max(0, int((cx - half) * S))
            x1 = min(W - 1, int((cx + half) * S))
            base = yy * W * 3
            for xx in range(x0, x1 + 1):
                i = base + xx * 3
                for k in range(3):
                    self.px[i + k] = int(self.px[i + k] * (1 - alpha) + color[k] * alpha)


def eyes(c, x, y, gap, r=7, look=0):
    for dx in (-gap, gap):
        c.circle(x + dx, y, r + 3, INK)
        c.circle(x + dx, y, r, (255, 255, 255))
        c.circle(x + dx + look, y + 1, r * 0.45, INK)


def draw():
    c = Canvas()
    # Night kitchen.
    for y in range(1024):
        t = y / 1024
        c.rect(0, y, 1024, 1, tuple(int(NIGHT[i] + (NIGHT2[i] - NIGHT[i]) * t)
                                    for i in range(3)))
    c.rect(0, 900, 1024, 124, FLOOR)
    # Window with moon, top left.
    c.rounded(48, 60, 150, 190, 14, (16, 20, 44))
    c.rounded(60, 72, 126, 166, 10, (36, 48, 96))
    c.circle(140, 120, 30, (250, 240, 200))
    c.circle(126, 112, 26, (36, 48, 96))
    for sx, sy in ((84, 96), (104, 160), (160, 190), (80, 210)):
        c.circle(sx, sy, 4, (240, 240, 210))
    c.line(123, 72, 123, 238, 7, (16, 20, 44))
    c.line(60, 155, 186, 155, 7, (16, 20, 44))
    # Wall clock showing 3:00, top right.
    c.circle(906, 140, 66, INK)
    c.circle(906, 140, 58, CREAM)
    for a in range(12):
        ang = a * pi / 6
        c.circle(906 + 48 * sin(ang), 140 - 48 * cos(ang), 4, INK)
    c.line(906, 140, 906, 98, 9, INK)          # minute hand up
    c.line(906, 140, 940, 140, 11, RED)        # hour hand at 3
    c.circle(906, 140, 8, INK)

    # Fridge body, door swung open to the right.
    c.poly([(800, 150), (950, 210), (950, 880), (800, 950)], FRIDGE_D)
    c.poly([(822, 205), (928, 252), (928, 830), (822, 892)], INSIDE2)
    for sy in (420, 620):
        c.poly([(822, sy), (928, sy + 34), (928, sy + 48), (822, sy + 14)], SHELF)
    c.rounded(838, 300, 34, 86, 8, RED)        # ketchup on the door
    c.rounded(886, 316, 30, 70, 8, CHEESE)     # mustard
    c.rounded(850, 500, 58, 74, 10, MILK_BLUE)  # juice box
    c.ellipse(875, 560, 18, 20, (255, 170, 60))

    c.outline_rounded(232, 84, 576, 876, 36, 6, INK)
    c.rounded(232, 84, 576, 876, 36, FRIDGE)
    c.rounded(262, 114, 516, 816, 24, INSIDE)
    # Warm bulb glow.
    c.blend_ellipse(520, 260, 240, 170, (255, 224, 150), 0.30)
    c.circle(520, 150, 20, GOLD)
    c.circle(520, 150, 12, (255, 246, 200))
    # Shelves.
    for sy in (392, 648, 884):
        c.rect(262, sy, 516, 16, SHELF)
        c.rect(262, sy + 16, 516, 6, INSIDE2)

    # --- Top shelf: milk guard + guilty cake -------------------------
    # Milk carton with toothpick spear and bottle-cap shield.
    c.ellipse(392, 392, 78, 12, INSIDE2)
    c.poly([(336, 250), (392, 196), (448, 250)], MILK_BLUE)   # gable top
    c.outline_rounded(336, 248, 112, 144, 8, 5, INK)
    c.rounded(336, 248, 112, 144, 8, CREAM)
    c.rect(336, 248, 112, 34, MILK_BLUE)
    eyes(c, 392, 306, 20, 8, look=3)
    c.line(380, 330, 404, 330, 5, INK)                         # stern mouth
    c.ellipse(392, 366, 26, 17, MILK_BLUE)                     # label blob
    c.line(448, 330, 492, 300, 13, CREAM)                      # arm
    c.line(486, 392, 522, 196, 7, (214, 164, 96))              # spear shaft
    c.poly([(522, 196), (508, 232), (534, 228)], (200, 208, 220))  # spear tip
    c.circle(322, 352, 34, INK)                                # shield
    c.circle(322, 352, 29, RED)
    c.circle(322, 352, 17, GOLD)
    c.line(336, 344, 308, 352, 12, CREAM)
    # Cake with a slice gone, whistling innocence, fork behind its back.
    c.ellipse(636, 392, 104, 13, INSIDE2)
    c.line(716, 330, 756, 262, 8, (200, 208, 220))             # hidden fork
    for fx in (-9, 0, 9):
        c.line(756 + fx, 262, 762 + fx, 232, 5, (200, 208, 220))
    c.outline_rounded(548, 268, 176, 124, 14, 5, INK)
    c.rounded(548, 268, 176, 124, 14, CAKE)
    c.rect(548, 316, 176, 22, CREAM)
    c.poly([(548, 268), (724, 268), (724, 292), (548, 292)], CAKE_D)
    # The missing slice: a wedge cut out of the front-left corner.
    c.poly([(548, 330), (616, 330), (548, 392)], INSIDE)
    c.poly([(548, 330), (616, 330), (600, 352), (548, 372)], CHOCO)
    for cx, cy in ((586, 252), (640, 244), (694, 252)):       # cherries
        c.circle(cx, cy, 15, INK)
        c.circle(cx, cy, 12, RED)
        c.circle(cx - 4, cy - 4, 4, (255, 190, 190))
    eyes(c, 656, 352, 20, 8, look=-4)                          # looking away
    c.circle(656, 378, 7, INK)                                 # whistling mouth
    for cx, cy in ((560, 402), (596, 408), (636, 404)):       # crumbs
        c.circle(cx, cy, 5, CHOCO)

    def pickle(x, y, tilt, shades=False, hat=False):
        c.ellipse(x, y + 96, 44, 10, INSIDE2)
        c.line(x, y + 92, x + tilt, y - 66, 62, INK)
        c.line(x, y + 92, x + tilt, y - 66, 52, PICKLE)
        for bx, by in ((-12, 30), (10, 2), (-8, -28), (12, 56)):
            c.circle(x + tilt * (92 - by) / 158 + bx, y + by, 5, PICKLE_D)
        ex, ey = x + tilt, y - 44
        if shades:
            c.rounded(ex - 34, ey - 13, 68, 26, 12, INK)
            c.line(ex - 34, ey - 6, ex - 52, ey - 18, 7, INK)
            c.line(ex + 34, ey - 6, ex + 52, ey - 18, 7, INK)
        else:
            eyes(c, ex, ey, 15, 7)
        c.line(ex - 12, ey + 26, ex + 14, ey + 22, 5, INK)     # smirk
        if hat:
            c.poly([(ex - 40, ey - 34), (ex + 40, ey - 34), (ex + 24, ey - 62),
                    (ex - 24, ey - 62)], CHOCO)
            c.rect(ex - 48, ey - 40, 96, 10, CHOCO)
    # --- Middle shelf: pickles' poker game ---------------------------
    pickle(520, 500, 0, hat=True)  # behind the table
    # Cheese-wedge table.
    c.ellipse(520, 648, 210, 14, INSIDE2)
    c.poly([(392, 648), (648, 648), (596, 560), (444, 560)], CHEESE)
    c.poly([(444, 560), (596, 560), (648, 648), (392, 648)], CHEESE)
    for hx, hy, hr in ((500, 606, 17), (566, 626, 12), (462, 632, 10)):
        c.ellipse(hx, hy, hr, hr * 0.62, (232, 168, 44))
    # Cards and chips on the table.
    for i, (cx, cy, ang) in enumerate(((486, 578, -14), (522, 570, 8), (556, 580, 20))):
        rad = ang * pi / 180
        pts = []
        for dx, dy in ((-17, -24), (17, -24), (17, 24), (-17, 24)):
            pts.append((cx + dx * cos(rad) - dy * sin(rad),
                        cy + dx * sin(rad) + dy * cos(rad)))
        c.poly(pts, (255, 255, 255))
        c.circle(cx, cy, 6, RED if i != 1 else INK)
    for cx, cy, col in ((452, 600, RED), (452, 588, CREAM), (598, 602, MILK_BLUE),
                        (598, 590, GOLD)):
        c.ellipse(cx, cy, 16, 7, col)
    # Three pickles around the table.
    pickle(356, 548, 14, shades=True)
    pickle(688, 548, -14)
    # Arms reaching for cards.
    c.line(386, 576, 452, 584, 15, PICKLE)
    c.line(660, 576, 598, 584, 15, PICKLE)
    c.line(520, 566, 522, 596, 15, PICKLE)

    # --- Bottom shelf: sleeping eggs, carrot with a scarf ------------
    c.ellipse(420, 884, 140, 12, INSIDE2)
    c.outline_rounded(300, 806, 240, 78, 12, 5, INK)
    c.rounded(300, 806, 240, 78, 12, (196, 164, 128))          # egg carton
    for i, ex in enumerate((344, 420, 496)):
        c.ellipse(ex, 782, 34, 44, INK)
        c.ellipse(ex, 782, 30, 40, EGG)
        if i == 1:                                             # nightcap
            c.poly([(ex - 28, 756), (ex + 28, 756), (ex + 44, 706)], RED)
            c.circle(ex + 46, 704, 11, CREAM)
            c.rect(ex - 30, 748, 60, 13, CREAM)
        # Closed sleeping eyes.
        c.line(ex - 18, 794, ex - 6, 786, 5, INK)
        c.line(ex + 6, 786, ex + 18, 794, 5, INK)
        c.circle(ex, 806, 5, (240, 180, 160))
    # Carrot in a scarf, watching the game.
    c.ellipse(664, 884, 52, 10, INSIDE2)
    c.poly([(632, 730), (696, 730), (664, 884)], INK)
    c.poly([(638, 736), (690, 736), (664, 872)], CARROT)
    for gx, gy in ((664, 716), (640, 700), (688, 700)):
        c.line(664, 736, gx, gy, 11, PICKLE)
    eyes(c, 664, 776, 15, 7, look=-3)
    c.line(652, 800, 676, 800, 5, INK)
    c.rounded(626, 812, 76, 24, 11, MILK_BLUE)                 # scarf
    c.rounded(684, 828, 22, 52, 9, MILK_BLUE)

    # Light spilling onto the floor.
    c.blend_ellipse(560, 958, 340, 42, (255, 220, 150), 0.30)
    return c


def downsample(c):
    out = bytearray(OUT * OUT * 3)
    for y in range(OUT):
        for x in range(OUT):
            i = ((y * S) * W + x * S) * 3
            j = (y * OUT + x) * 3
            for k in range(3):
                out[j + k] = (c.px[i + k] + c.px[i + 3 + k]
                              + c.px[i + W * 3 + k] + c.px[i + W * 3 + 3 + k]) // 4
    return bytes(out)


def png(rgb):
    raw = b"".join(b"\x00" + rgb[y * OUT * 3:(y + 1) * OUT * 3]
                   for y in range(OUT))

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(
            ">I", zlib.crc32(body) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    data = png(downsample(draw()))
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
