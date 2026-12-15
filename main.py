#!/usr/bin/env python3
"""Deny Everything: The Golden Retriever Sofa Cushion Contest.

Stdlib-only flat-vector cartoon, drawn programmatically at 3x supersampling
and box-downsampled to a 1024x1024 PNG. No text anywhere in the image:
a proud golden retriever sits like royalty inside the exploded fluff of a
sofa cushion, calmly pretending nothing happened, while a trail of fluffy
paw prints gives the game away.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 3  # supersampling factor for anti-aliased edges
SW, SH = W * SS, H * SS

# Palette (limited, punchy)
NAVY = (27, 38, 66)
NAVY_L = (38, 52, 86)
FLOOR = (233, 221, 197)
RUG = (190, 158, 124)
RUG_L = (205, 176, 141)
TERRA = (198, 92, 58)
TERRA_D = (163, 67, 41)
TERRA_L = (216, 114, 75)
INK = (43, 32, 38)
GOLD = (233, 161, 64)
GOLD_D = (198, 124, 42)
GOLD_L = (246, 190, 98)
CREAM = (250, 237, 206)
IVORY = (253, 249, 239)
IVORY_SH = (236, 224, 199)
NOSE = (40, 34, 42)
BLUSH = (242, 156, 112)
WOOD = (96, 62, 44)

buf = bytearray(SW * SH * 3)


def _row_span(y, x0, x1, color):
    if y < 0 or y >= SH:
        return
    x0 = max(0, int(round(x0)))
    x1 = min(SW - 1, int(round(x1)))
    if x1 < x0:
        return
    start = (y * SW + x0) * 3
    n = x1 - x0 + 1
    buf[start:start + n * 3] = bytes(color) * n


def rect(x0, y0, x1, y1, color):
    for y in range(int(y0 * SS), int(y1 * SS)):
        _row_span(y, x0 * SS, x1 * SS - 1, color)


def ellipse(cx, cy, rx, ry, color, outline=0):
    if outline:
        ellipse(cx, cy, rx + outline, ry + outline, INK)
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        dy = (yy / SS - cy) / ry
        if abs(dy) >= 1:
            continue
        dx = rx * math.sqrt(1 - dy * dy)
        _row_span(yy, (cx - dx) * SS, (cx + dx) * SS, color)


def rrect(x0, y0, x1, y1, r, color, outline=0):
    if outline:
        rrect(x0 - outline, y0 - outline, x1 + outline, y1 + outline,
              r + outline, INK)
    for yy in range(int(y0 * SS), int(y1 * SS) + 1):
        y = yy / SS
        inset = 0.0
        if y < y0 + r:
            d = (y0 + r) - y
            inset = r - math.sqrt(max(0.0, r * r - d * d))
        elif y > y1 - r:
            d = y - (y1 - r)
            inset = r - math.sqrt(max(0.0, r * r - d * d))
        _row_span(yy, (x0 + inset) * SS, (x1 - inset) * SS, color)


def poly(points, color, outline=0):
    pts = [(x * SS, y * SS) for x, y in points]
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
            _row_span(yy, nodes[i], nodes[i + 1], color)
    if outline:
        for i in range(len(points)):
            line([points[i], points[(i + 1) % len(points)]], outline, INK)


def _capsule(p, q, w, color):
    r = w / 2.0
    x0 = int((min(p[0], q[0]) - r) * SS)
    x1 = int((max(p[0], q[0]) + r) * SS)
    y0 = int((min(p[1], q[1]) - r) * SS)
    y1 = int((max(p[1], q[1]) + r) * SS)
    vx, vy = q[0] - p[0], q[1] - p[1]
    vv = vx * vx + vy * vy or 1.0
    for yy in range(max(0, y0), min(SH - 1, y1) + 1):
        y = yy / SS
        run_start = None
        for xx in range(max(0, x0), min(SW - 1, x1) + 1):
            x = xx / SS
            t = max(0.0, min(1.0, ((x - p[0]) * vx + (y - p[1]) * vy) / vv))
            dx = x - (p[0] + t * vx)
            dy = y - (p[1] + t * vy)
            inside = dx * dx + dy * dy <= r * r
            if inside and run_start is None:
                run_start = xx
            elif not inside and run_start is not None:
                _row_span(yy, run_start, xx - 1, color)
                run_start = None
        if run_start is not None:
            _row_span(yy, run_start, min(SW - 1, x1), color)


def line(points, w, color):
    for i in range(len(points) - 1):
        _capsule(points[i], points[i + 1], w, color)
    for p in points:
        ellipse(p[0], p[1], w / 2.0, w / 2.0, color)


def arc(cx, cy, rx, ry, a0, a1, w, color, steps=40):
    pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / steps),
            cy + ry * math.sin(a0 + (a1 - a0) * i / steps))
           for i in range(steps + 1)]
    line(pts, w, color)


def cloud(blobs, color=IVORY, outline=5):
    """A puffy fluff cluster: overlapping outlined circles, then a clean
    inner fill so only the outer silhouette keeps its outline."""
    for x, y, r in blobs:
        ellipse(x, y, r, r * 0.88, color, outline=outline)
    for x, y, r in blobs:
        ellipse(x, y, r - outline, (r - outline) * 0.88, color)


def paw_print(cx, cy, s, color=IVORY):
    ellipse(cx, cy, 16 * s, 12 * s, color, outline=3)
    for dx, dy in ((-17, -13), (0, -18), (17, -13)):
        ellipse(cx + dx * s, cy + dy * s, 7 * s, 9 * s, color, outline=3)


def draw():
    # ---- room ----------------------------------------------------------
    rect(0, 0, W, 768, NAVY)
    rect(0, 768, W, H, FLOOR)
    rect(0, 752, W, 770, NAVY_L)                      # baseboard
    for x in (70, 512, 954):                          # wall panel seams
        rect(x - 3, 60, x + 3, 700, NAVY_L)
    # two quiet picture frames (abstract, no text)
    for fx in (128, 752):
        rrect(fx, 104, fx + 144, 292, 10, WOOD, outline=5)
        rrect(fx + 16, 120, fx + 128, 276, 6, NAVY_L)
        ellipse(fx + 72, 182, 34, 34, (222, 178, 96))
        poly([(fx + 24, 268), (fx + 66, 206), (fx + 96, 244),
              (fx + 116, 216), (fx + 124, 268)], (74, 96, 128))
    ellipse(512, 918, 452, 96, RUG, outline=5)        # rug
    ellipse(512, 918, 392, 74, RUG_L)

    # ---- exploded fluff halo behind the dog ----------------------------
    cloud([(512, 268, 92), (408, 300, 80), (616, 300, 80),
           (330, 392, 78), (694, 392, 78), (300, 512, 74),
           (724, 512, 74), (356, 612, 70), (668, 612, 70),
           (452, 216, 66), (572, 216, 66)])
    # flying stuffing tufts
    for x, y, r in ((252, 420, 26), (778, 404, 28), (206, 540, 22),
                    (824, 528, 24), (300, 150, 20), (730, 138, 22),
                    (168, 668, 20), (862, 660, 22)):
        cloud([(x, y, r), (x + r * 0.8, y + r * 0.35, r * 0.7)])

    # ---- sofa ----------------------------------------------------------
    for lx in (168, 816):
        rrect(lx, 806, lx + 40, 862, 8, WOOD, outline=5)
    rrect(108, 428, 916, 738, 72, TERRA, outline=7)   # backrest
    rrect(146, 464, 420, 678, 44, TERRA_L, outline=5)  # back cushions
    rrect(604, 464, 878, 678, 44, TERRA_L, outline=5)
    rrect(126, 684, 898, 838, 42, TERRA_D, outline=7)  # seat base
    rrect(214, 668, 428, 778, 36, TERRA_L, outline=5)  # intact seat cushions
    rrect(596, 668, 810, 778, 36, TERRA_L, outline=5)
    for ax in (78, 812):                               # arms
        rrect(ax, 556, ax + 134, 830, 56, TERRA, outline=7)
        ellipse(ax + 67, 592, 52, 26, TERRA_L)
    for bx in (252, 352, 672, 772):                    # cushion buttons
        ellipse(bx, 566, 8, 8, TERRA_D)
    cloud([(288, 662, 36), (322, 690, 28)])            # stuffing at the seat
    cloud([(736, 662, 36), (702, 690, 28)])

    # ---- tail (curls up over the right cushion, fluff on the tip) ------
    tail = [(648, 736), (734, 722), (792, 684), (802, 628)]
    line(tail, 58, INK)
    line(tail, 44, GOLD_D)
    line([(734, 722), (792, 684), (802, 628)], 30, GOLD)
    cloud([(806, 614, 30), (832, 640, 22)])

    # ---- dog body ------------------------------------------------------
    ellipse(398, 724, 100, 92, GOLD, outline=7)        # haunches
    ellipse(626, 724, 100, 92, GOLD, outline=7)
    ellipse(512, 606, 156, 192, GOLD, outline=7)       # torso
    ellipse(512, 644, 98, 152, CREAM)                  # cream chest
    for sx in (-1, 1):                                 # chest ruff scallops
        for i in range(4):
            ellipse(512 + sx * (58 + i * 6), 520 + i * 44, 30, 26, CREAM)
    # front legs, neat and side by side
    for lx in (446, 522):
        rrect(lx, 668, lx + 56, 802, 26, GOLD_L, outline=6)

    # ---- torn cushion casing: jagged shells flanking the crater --------
    # stuffing bursts over the torn edge first; the fabric shell overlaps it
    cloud([(338, 686, 36), (392, 666, 40), (434, 692, 32)])
    cloud([(686, 686, 36), (632, 666, 40), (590, 692, 32)])
    left_shell = [(308, 822), (314, 734), (348, 770), (344, 694),
                  (394, 740), (402, 676), (438, 730), (450, 822)]
    right_shell = [(1024 - x, y) for x, y in reversed(left_shell)]
    for shell in (left_shell, right_shell):
        poly(shell, TERRA, outline=6)
    # fabric creases + one pale lining flap folded outward
    line([(344, 720), (356, 796)], 6, TERRA_D)
    line([(402, 706), (404, 792)], 6, TERRA_D)
    line([(680, 720), (668, 796)], 6, TERRA_D)
    line([(622, 706), (620, 792)], 6, TERRA_D)
    poly([(314, 734), (348, 770), (344, 694), (330, 752)], CREAM, outline=5)
    poly([(710, 734), (676, 770), (680, 694), (694, 752)], CREAM, outline=5)

    ellipse(474, 810, 46, 28, CREAM, outline=6)        # front paws
    ellipse(550, 810, 46, 28, CREAM, outline=6)
    ellipse(332, 826, 68, 32, GOLD_L, outline=6)       # hind paws
    ellipse(692, 826, 68, 32, GOLD_L, outline=6)
    for px, top in ((474, 798), (550, 798), (332, 812), (692, 812)):
        for dx in (-16, 16):                           # toe lines
            line([(px + dx, top), (px + dx, top + 24)], 5, INK)

    # ---- head ----------------------------------------------------------
    for sx in (-1, 1):                                 # floppy ears
        ear = [(512 + sx * 92, 248), (512 + sx * 146, 276),
               (512 + sx * 176, 348), (512 + sx * 184, 440),
               (512 + sx * 162, 508), (512 + sx * 118, 534),
               (512 + sx * 88, 492), (512 + sx * 76, 368)]
        poly(ear, GOLD_D, outline=7)
        inner = [(512 + sx * 112, 320), (512 + sx * 150, 360),
                 (512 + sx * 152, 452), (512 + sx * 118, 486),
                 (512 + sx * 102, 400)]
        poly(inner, GOLD)
    ellipse(512, 362, 158, 142, GOLD, outline=7)       # skull
    ellipse(424, 428, 62, 52, GOLD_L)                  # cheeks
    ellipse(600, 428, 62, 52, GOLD_L)
    ellipse(512, 270, 96, 58, GOLD_L)                  # forehead sheen
    ellipse(512, 440, 90, 64, CREAM, outline=5)        # muzzle
    ellipse(512, 408, 36, 25, NOSE)                    # nose
    ellipse(500, 399, 11, 7, (120, 112, 124))          # nose highlight
    line([(512, 430), (512, 452)], 6, INK)             # philtrum
    # small closed smug smile, one corner lifted higher
    arc(478, 446, 36, 26, math.radians(8), math.radians(96), 7, INK)
    arc(548, 440, 36, 26, math.radians(84), math.radians(176), 7, INK)
    for sx in (-1, 1):                                 # big innocent eyes
        ex = 512 + sx * 66
        ellipse(ex, 348, 19, 26, NOSE)
        ellipse(ex - 6, 338, 7, 9, IVORY)
        ellipse(ex + 6, 358, 4, 5, IVORY)
        arc(ex, 318, 30, 16, math.radians(195), math.radians(345),
            8, GOLD_D)                                 # relaxed brows
    ellipse(404, 404, 26, 15, BLUSH)                   # blush
    ellipse(620, 404, 26, 15, BLUSH)
    # incriminating tufts: one on top of the head, one on the left ear
    cloud([(512, 216, 30), (486, 232, 20), (540, 232, 20)])
    cloud([(344, 506, 24), (370, 526, 17)])

    # ---- fluff spilling over the seat and floor ------------------------
    cloud([(300, 830, 46), (238, 856, 42)])
    cloud([(724, 830, 46), (786, 856, 42)])
    cloud([(512, 884, 50), (436, 900, 42), (590, 900, 42),
           (512, 922, 44)])
    cloud([(176, 892, 54), (252, 918, 48), (120, 934, 42)])
    cloud([(848, 892, 54), (772, 918, 48), (904, 934, 42)])
    for x, y, r in ((300, 902, 20), (724, 902, 20), (452, 940, 18),
                    (580, 946, 16), (210, 842, 16), (818, 842, 16)):
        cloud([(x, y, r), (x + r * 0.8, y + r * 0.3, r * 0.65)])
    # the evidence: fluffy paw prints trailing from the spill to the dog
    for cx, cy, s in ((848, 968, 1.35), (766, 944, 1.28), (692, 972, 1.2),
                      (630, 958, 1.12)):
        paw_print(cx, cy, s)


def downsample():
    out = bytearray(W * H * 3)
    area = SS * SS
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            base = (y * SS * SW + x * SS) * 3
            for dy in range(SS):
                row = base + dy * SW * 3
                for dx in range(SS):
                    i = row + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            j = (y * W + x) * 3
            out[j] = r // area
            out[j + 1] = g // area
            out[j + 2] = b // area
    return bytes(out)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3]
                   for y in range(H))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    draw()
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, downsample())
    # read-back verification: signature, IHDR dimensions, size cap
    with open(path, "rb") as f:
        head = f.read(33)
    assert head[:8] == b"\x89PNG\r\n\x1a\n", "bad PNG signature"
    assert head[12:16] == b"IHDR", "first chunk is not IHDR"
    width, height = struct.unpack(">II", head[16:24])
    assert (width, height) == (1024, 1024), (width, height)
    assert head[24] == 8 and head[25] == 2, "expected 8-bit truecolor"
    assert size <= 1024 * 1024, size
    assert os.path.getsize(path) == size, "file size mismatch on disk"
    print(f"wrote {path}: {width}x{height}, {size} bytes")


if __name__ == "__main__":
    main()
