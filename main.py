#!/usr/bin/env python3
"""Wordless comedy image: the world's worst guard dog helps a raccoon raid
the cookie jar. Pure standard library; renders entry.png deterministically.

Scene (no text anywhere): a big dopey dog in an askew guard cap proudly
steadies a step-ladder while a delighted raccoon, boosted to counter
height, hugs an oversized cookie jar. Crumbs, a tipped lid, wagging tail
and floating hearts sell the joke at a glance.
"""
import math
import os
import struct
import zlib

W = 1024
SS = 2                      # supersampling factor for anti-aliasing
S = W * SS                  # internal canvas size


class Canvas:
    def __init__(self):
        self.buf = bytearray(S * S * 3)

    # -- low level -----------------------------------------------------
    def span(self, y, x0, x1, color):
        if y < 0 or y >= S:
            return
        x0 = max(0, int(x0)); x1 = min(S - 1, int(x1))
        if x1 < x0:
            return
        i = (y * S + x0) * 3
        n = x1 - x0 + 1
        self.buf[i:i + n * 3] = bytes(color) * n

    def rect(self, x, y, w, h, color):
        x0, y0 = int(x * SS), int(y * SS)
        x1, y1 = int((x + w) * SS) - 1, int((y + h) * SS) - 1
        for yy in range(y0, y1 + 1):
            self.span(yy, x0, x1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(yy, cx - dx, cx + dx, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def polygon(self, pts, color):
        p = [(x * SS, y * SS) for x, y in pts]
        ys = [q[1] for q in p]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(p)):
                x0, y0 = p[i]
                x1, y1 = p[(i + 1) % len(p)]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    nodes.append(x0 + (yy - y0) / (y1 - y0) * (x1 - x0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(yy, nodes[i], nodes[i + 1], color)

    def rot_ellipse(self, cx, cy, rx, ry, deg, color):
        a = math.radians(deg)
        pts = []
        for i in range(48):
            t = 2 * math.pi * i / 48
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * math.cos(a) - ey * math.sin(a),
                        cy + ex * math.sin(a) + ey * math.cos(a)))
        self.polygon(pts, color)

    def line(self, p1, p2, width, color):
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln * width / 2, dx / ln * width / 2
        self.polygon([(p1[0] + nx, p1[1] + ny), (p2[0] + nx, p2[1] + ny),
                      (p2[0] - nx, p2[1] - ny), (p1[0] - nx, p1[1] - ny)], color)
        self.circle(p1[0], p1[1], width / 2, color)
        self.circle(p2[0], p2[1], width / 2, color)

    def polyline(self, pts, width, color):
        for a, b in zip(pts, pts[1:]):
            self.line(a, b, width, color)

    def rrect(self, x, y, w, h, r, color):
        self.rect(x + r, y, w - 2 * r, h, color)
        self.rect(x, y + r, w, h - 2 * r, color)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, color)

    def heart(self, cx, cy, s, color):
        pts = []
        for i in range(40):
            t = 2 * math.pi * i / 40
            hx = 16 * math.sin(t) ** 3
            hy = (13 * math.cos(t) - 5 * math.cos(2 * t)
                  - 2 * math.cos(3 * t) - math.cos(4 * t))
            pts.append((cx + hx * s / 16, cy - hy * s / 16))
        self.polygon(pts, color)

    def sparkle(self, cx, cy, s, color):
        pts = []
        for i in range(8):
            r = s if i % 2 == 0 else s * 0.28
            a = math.pi * i / 4
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.polygon(pts, color)

    def star(self, cx, cy, s, color, rot=-90):
        pts = []
        for i in range(10):
            r = s if i % 2 == 0 else s * 0.45
            a = math.radians(rot) + math.pi * i / 5
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.polygon(pts, color)

    def arc(self, cx, cy, r, a0, a1, width, color):
        pts = []
        steps = 24
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.polyline(pts, width, color)

    # -- output --------------------------------------------------------
    def downsample(self):
        out = bytearray(W * W * 3)
        buf = self.buf
        for y in range(W):
            r0 = (2 * y) * S * 3
            r1 = (2 * y + 1) * S * 3
            o = y * W * 3
            for x in range(W):
                i0 = r0 + 6 * x
                i1 = r1 + 6 * x
                out[o] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
                out[o + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
                out[o + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
                o += 3
        return bytes(out)


def png_bytes(rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(W):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


# palette
CREAM = (252, 240, 214); WALL = (250, 231, 196); WALL2 = (244, 219, 176)
TEAL = (64, 145, 150); TEAL_D = (46, 112, 118); TEAL_L = (96, 172, 176)
WOOD = (196, 138, 86); WOOD_D = (160, 104, 60); WOOD_L = (222, 172, 116)
FLOOR_A = (238, 220, 192); FLOOR_B = (206, 178, 140)
DOG = (240, 178, 92); DOG_D = (214, 142, 62); DOG_L = (252, 214, 150)
CREAMFUR = (255, 244, 222); BROWN = (110, 72, 44); DARK = (52, 38, 30)
PINK = (244, 138, 150); PINK_D = (226, 102, 120); RED = (214, 70, 66)
NAVY = (44, 66, 110); GOLD = (250, 196, 64)
RAC = (150, 156, 168); RAC_D = (96, 102, 118); RAC_L = (216, 220, 228)
COOKIE = (216, 156, 88); COOKIE_D = (172, 112, 56); CHOC = (96, 58, 36)
GLASS = (196, 232, 238); WHITE = (255, 255, 255); BLACK = (34, 30, 32)
GREEN = (110, 184, 110); NIGHT = (52, 74, 120)


def draw(c):
    # ---- kitchen backdrop ----
    c.rect(0, 0, W, 830, WALL)
    for i in range(6):  # soft wall stripes
        c.rect(i * 176, 0, 84, 830, WALL2 if i % 2 else WALL)
    # checkered floor
    c.rect(0, 830, W, 194, FLOOR_A)
    for row in range(3):
        for col in range(8):
            if (row + col) % 2:
                c.rect(col * 128, 830 + row * 65, 128, 65, FLOOR_B)
    c.rect(0, 824, W, 10, WOOD_D)

    # window with moon (top-left): night raid
    c.rrect(56, 56, 252, 252, 18, WOOD_D)
    c.rrect(72, 72, 220, 220, 12, NIGHT)
    c.circle(232, 138, 38, (252, 236, 170))
    c.circle(216, 126, 34, NIGHT)
    for sx, sy in ((112, 110), (150, 180), (118, 246), (262, 226), (196, 262)):
        c.sparkle(sx, sy, 11, (255, 244, 196))
    c.rect(174, 72, 14, 220, WOOD_D)
    c.rect(72, 174, 220, 14, WOOD_D)
    c.rrect(44, 300, 276, 22, 8, WOOD)

    # hanging lamp
    c.line((512, 0), (512, 74), 7, DARK)
    c.polygon([(452, 138), (572, 138), (540, 74), (484, 74)], RED)
    c.ellipse(512, 140, 62, 13, (240, 120, 104))
    c.circle(512, 150, 17, (255, 226, 140))
    c.ellipse(512, 470, 330, 46, (250, 224, 168))  # warm pool of light

    # upper cabinets (right)
    c.rrect(648, 52, 340, 196, 14, TEAL)
    c.rrect(666, 70, 146, 160, 10, TEAL_L)
    c.rrect(826, 70, 146, 160, 10, TEAL_L)
    c.circle(796, 152, 9, GOLD); c.circle(842, 152, 9, GOLD)

    # counter + cabinets below (right half)
    c.rect(560, 470, 464, 360, TEAL)
    c.rrect(586, 512, 182, 130, 10, TEAL_D)
    c.rrect(796, 512, 182, 130, 10, TEAL_D)
    c.rrect(586, 668, 182, 130, 10, TEAL_D)
    c.rrect(796, 668, 182, 130, 10, TEAL_D)
    for kx, ky in ((742, 540), (822, 540), (742, 696), (822, 696)):
        c.circle(kx, ky, 10, GOLD)
    c.rrect(536, 434, 488, 44, 12, WOOD_L)       # countertop
    c.rect(536, 464, 488, 14, WOOD)
    # backsplash tiles
    for i in range(6):
        c.rrect(566 + i * 76, 386, 64, 40, 6, TEAL_L if i % 2 else GLASS)


    # ---- step ladder (dog steadies it, raccoon climbs it) ----
    # shadow
    c.ellipse(430, 902, 330, 34, (222, 196, 158))
    c.ellipse(700, 900, 220, 30, (222, 196, 158))
    rail = WOOD_D
    c.line((548, 884), (632, 452), 24, rail)     # left rail (leaning)
    c.line((736, 884), (728, 452), 24, rail)     # right rail
    for i, t in enumerate((0.16, 0.38, 0.60, 0.82)):
        y = 884 + (452 - 884) * t
        xl = 548 + (632 - 548) * t
        xr = 736 + (728 - 736) * t
        c.rrect(xl - 4, y - 11, xr - xl + 8, 22, 9, WOOD_L)
        c.rect(xl - 4, y + 5, xr - xl + 8, 6, WOOD)

    # ---- raccoon on top step, hugging the jar ----
    # striped tail curling out left of the ladder, pale tip
    tail_pts = [(632, 584), (566, 636), (528, 716), (548, 796), (612, 836)]
    c.polyline(tail_pts, 50, RAC)
    for a, b in (((584, 622), (556, 656)), ((534, 700), (536, 742)),
                 ((556, 788), (590, 820))):
        c.line(a, b, 51, RAC_D)
    c.circle(612, 836, 26, RAC_L)
    # body leaning right toward counter
    c.rot_ellipse(676, 540, 86, 104, -18, RAC)
    c.rot_ellipse(700, 562, 56, 74, -18, RAC_L)   # belly
    # feet on top step
    c.ellipse(632, 646, 34, 17, RAC_D)
    c.ellipse(716, 640, 34, 17, RAC_D)
    # head
    c.polygon([(612, 392), (626, 338), (662, 376)], RAC)   # ears
    c.polygon([(712, 376), (748, 338), (758, 394)], RAC)
    c.polygon([(624, 382), (632, 356), (652, 378)], PINK)
    c.polygon([(720, 378), (742, 356), (746, 384)], PINK)
    c.ellipse(686, 430, 82, 72, RAC)
    c.ellipse(686, 462, 54, 40, RAC_L)            # muzzle area
    # bandit mask
    c.rot_ellipse(652, 422, 34, 24, 18, RAC_D)
    c.rot_ellipse(720, 422, 34, 24, -18, RAC_D)
    c.rect(672, 412, 28, 20, RAC_D)
    # blissful closed eyes (happy arcs) + brows
    c.arc(652, 424, 15, 200, 340, 7, BLACK)
    c.arc(720, 424, 15, 200, 340, 7, BLACK)
    # nose + huge grin with cookie crumb
    c.ellipse(686, 456, 14, 10, BLACK)
    c.arc(686, 458, 30, 25, 155, 7, BLACK)
    c.circle(642, 462, 13, PINK); c.circle(730, 462, 13, PINK)  # cheeks

    # ---- oversized cookie jar on the counter ----
    jx, jy = 852, 322
    c.ellipse(jx, 450, 106, 17, (206, 164, 112))  # jar shadow on counter
    c.rrect(jx - 100, jy - 70, 200, 190, 36, (168, 214, 224))   # glass edge
    c.rrect(jx - 90, jy - 60, 180, 172, 30, GLASS)              # glass body
    for cx, cy, r in ((800, 388, 38), (874, 396, 42), (836, 330, 40),
                      (896, 318, 33), (782, 322, 31), (848, 420, 30)):
        c.circle(cx, cy, r, COOKIE)
        c.arc(cx, cy, r - 3, 30, 150, 5, COOKIE_D)
        for dx, dy in ((-13, -7), (11, -13), (3, 11), (-7, 15), (17, 5)):
            c.circle(cx + dx, cy + dy, 6, CHOC)
    c.rrect(jx - 90, jy - 60, 180, 172, 30, GLASS) if False else None
    # blank heart label (wordless) + glass shine
    c.ellipse(jx, 372, 40, 30, CREAM)
    c.heart(jx, 372, 20, PINK_D)
    c.line((jx - 68, jy - 30), (jx - 76, jy + 44), 7, (238, 252, 255))
    c.line((jx + 74, jy - 16), (jx + 68, jy + 30), 5, (238, 252, 255))
    # rim, and the lid tipped on the counter beside the jar
    c.rrect(jx - 104, jy - 92, 208, 32, 15, TEAL_L)
    c.rrect(jx - 104, jy - 92, 208, 13, 6, GLASS)
    c.rot_ellipse(972, 408, 16, 44, 18, RED)
    c.circle(958, 408, 11, (240, 120, 104))
    # one cookie escaping over the rim toward the raccoon
    c.circle(724, 282, 29, COOKIE)
    for dx, dy in ((-9, -6), (10, -9), (2, 10)):
        c.circle(724 + dx, 282 + dy, 5, CHOC)
    c.arc(724, 282, 26, -50, 70, 5, COOKIE_D)

    # raccoon arms wrapped around the jar, paws gripping side and base
    c.polyline([(718, 498), (776, 452), (806, 424)], 36, RAC)
    c.polyline([(710, 562), (782, 520), (830, 470)], 36, RAC)
    c.circle(812, 420, 22, RAC_D)
    c.circle(836, 464, 22, RAC_D)
    for fx in (-11, 0, 11):
        c.line((812 + fx, 406), (812 + fx, 426), 5, RAC_L)
        c.line((836 + fx, 450), (836 + fx, 470), 5, RAC_L)
    # crumbs on the grin: a cookie already eaten
    for cx, cy in ((650, 486), (668, 496), (724, 490)):
        c.circle(cx, cy, 5, COOKIE_D)

    # ---- the guard dog (left, big, dopey, proud) ----
    # wagging tail with motion arcs
    c.polyline([(238, 742), (150, 700), (104, 612)], 44, DOG)
    c.circle(104, 606, 30, CREAMFUR)
    c.arc(150, 640, 86, 150, 235, 9, DOG_D)
    c.arc(150, 640, 118, 158, 228, 9, DOG_D)
    # hind legs / feet
    c.rot_ellipse(300, 812, 52, 78, 12, DOG)
    c.rot_ellipse(452, 812, 52, 78, -12, DOG)
    c.ellipse(282, 886, 62, 26, DOG_L)
    c.ellipse(478, 886, 62, 26, DOG_L)
    for tx in (252, 282, 312, 448, 478, 508):
        c.line((tx, 874), (tx, 892), 6, DOG_D)
    # body
    c.rot_ellipse(376, 664, 148, 176, 0, DOG)
    c.ellipse(392, 700, 96, 128, CREAMFUR)        # belly
    # spot
    c.ellipse(292, 596, 44, 58, DOG_D)
    # collar + gold guard star badge (no text)
    c.arc(376, 520, 108, 18, 162, 30, RED)
    c.star(392, 612, 34, GOLD)
    c.star(392, 612, 34, GOLD)
    c.circle(392, 612, 12, (240, 170, 40))
    # front leg reaching to steady the ladder rail
    c.polyline([(492, 622), (548, 646), (586, 664)], 52, DOG)
    c.circle(592, 666, 35, DOG_L)                 # paw gripping rail
    for fx in (-14, 0, 14):
        c.line((592 + fx, 646), (592 + fx, 670), 6, DOG_D)
    # other front leg: proud thumbs-up-ish raised paw
    c.polyline([(268, 620), (196, 566), (176, 492)], 52, DOG)
    c.circle(174, 478, 36, DOG_L)
    c.ellipse(150, 438, 15, 26, DOG_L)            # thumb
    for fx in (-16, 0, 16):
        c.line((174 + fx, 456), (174 + fx, 480), 6, DOG_D)

    # head (big, tilted up toward raccoon)
    c.rot_ellipse(252, 420, 44, 104, 18, BROWN)   # floppy ears
    c.rot_ellipse(500, 404, 44, 100, -22, BROWN)
    c.ellipse(376, 408, 146, 128, DOG)
    c.ellipse(376, 330, 120, 62, DOG)             # forehead
    c.ellipse(300, 356, 40, 34, DOG_D)            # eye patch spot
    # muzzle
    c.ellipse(404, 470, 88, 62, CREAMFUR)
    c.ellipse(438, 436, 30, 22, BLACK)            # nose
    c.circle(428, 428, 9, WHITE)
    # huge open grin + tongue
    c.polygon([(336, 486), (452, 478), (440, 536), (372, 548), (340, 522)], (122, 52, 48))
    c.ellipse(398, 534, 34, 26, PINK)             # tongue
    c.line((398, 516), (398, 548), 5, PINK_D)
    c.rrect(356, 482, 30, 22, 6, WHITE)           # goofy tooth
    c.arc(404, 466, 66, 20, 160, 8, BROWN)
    # eyes looking up-right at raccoon, raised brows
    for ex in (318, 428):
        c.ellipse(ex, 386, 27, 33, WHITE)
        c.circle(ex + 11, 374, 13, BLACK)
        c.circle(ex + 15, 368, 5, WHITE)
    c.arc(318, 344, 30, 205, 325, 9, BROWN)
    c.arc(428, 340, 30, 205, 325, 9, BROWN)
    c.circle(272, 452, 20, PINK)                  # cheeks
    c.circle(492, 438, 18, PINK)
    # guard cap, askew
    c.rot_ellipse(348, 282, 118, 46, -14, NAVY)
    c.rot_ellipse(348, 262, 92, 44, -14, NAVY)
    c.rot_ellipse(452, 306, 66, 18, -14, (30, 46, 80))   # brim
    c.star(330, 256, 22, GOLD, rot=-104)
    c.circle(348, 222, 13, GOLD)

    # ---- storytelling extras ----
    c.sparkle(120, 420, 15, GOLD)
    c.sparkle(196, 396, 11, GOLD)
    # hearts between dog and raccoon
    c.heart(560, 330, 30, PINK_D)
    c.heart(612, 262, 21, PINK)
    c.heart(520, 238, 16, PINK)
    # crumbs raining from jar / ladder
    for cx, cy, r in ((770, 500, 8), (806, 560, 7), (752, 612, 9),
                      (700, 700, 7), (660, 772, 8), (726, 824, 7),
                      (806, 486, 6), (640, 860, 8)):
        c.circle(cx, cy, r, COOKIE_D)
    # crumb trail + paw prints on floor
    for cx, cy in ((560, 928), (622, 946), (690, 930), (756, 950)):
        c.ellipse(cx, cy, 15, 10, (196, 164, 124))
        for dx in (-14, 0, 14):
            c.circle(cx + dx, cy - 14, 6, (196, 164, 124))
    # tipped empty dog bowl
    c.rot_ellipse(120, 918, 58, 20, 16, TEAL)
    c.rot_ellipse(120, 910, 48, 14, 16, TEAL_D)
    # sparkles around jar
    for sx, sy, ss in ((742, 268, 16), (936, 250, 18), (958, 356, 13)):
        c.sparkle(sx, sy, ss, GOLD)
    # one cookie offered on dog's head? no: cookie balanced on cap brim
    c.circle(486, 282, 24, COOKIE)
    for dx, dy in ((-8, -5), (8, -8), (1, 8)):
        c.circle(486 + dx, 282 + dy, 4, CHOC)


def main():
    canvas = Canvas()
    draw(canvas)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(png_bytes(canvas.downsample()))
    print(path)


if __name__ == "__main__":
    main()
