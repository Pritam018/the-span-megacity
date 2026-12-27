"""The megastructures: terraced arcologies, sky bridges and the unfinished ring."""
import math
import random
from mathutils import Vector
from .lib import Mesh, place
from .look import M
from .world import ARCOS, FOOT, TREES

C = Vector((0, 3400, -150))
R = 1650


def ring_point(t, radial=0.0, depth=0.0):
    r = R + radial
    return Vector((C.x + r * math.cos(t), C.y + depth, C.z + r * math.sin(t)))


def arcology(rng, x, y, height, radius, central=False):
    g = Mesh()
    mats = [M[k] for k in ("arco", "concrete", "leaf", "steel", "hull", "amber", "warm")]
    g.prism((0, 0, 0), radius * 1.5, radius * 1.34, 18, 8, 1)
    z, r = 18.0, radius
    while z < height * 0.8 and r > 18:
        th = rng.uniform(46, 74)
        g.prism((0, 0, z), r, r * 0.95, th, 8, 0)
        for i in range(16):
            a = math.tau * i / 16 + math.pi / 8
            k = 0.975 if i % 2 == 0 else 0.905
            g.box((math.cos(a) * r * k, math.sin(a) * r * k, z + th / 2), (7, 2.6, th + 5), 4, a)
        g.prism((0, 0, z + th - 1.6), r * 0.975, r * 0.975, 1.0, 8, 6)
        g.prism((0, 0, z + th), r * 1.08, r * 1.1, 3.5, 8, 1)
        for _ in range(int(r * 0.7)):
            a, rr = rng.uniform(0, math.tau), r * rng.uniform(0.86, 0.99)
            s = rng.uniform(0.6, 1.25)
            place(rng.choice(TREES), "g", (x + math.cos(a) * rr, y + math.sin(a) * rr, z + th + 3.5),
                  (0, 0, a), (s, s, s))
        z += th + 3.5
        r *= 0.84
    g.prism((0, 0, z), r * 0.75, r * 0.45, (height - z) * 0.55, 8, 4)
    g.prism((0, 0, z + (height - z) * 0.55), r * 0.2, 1.2, (height - z) * 0.45, 8, 3)
    g.box((0, 0, height), (4, 4, 4), 5)
    for i in range(4):
        a = math.tau * i / 4 + math.pi / 4
        p0, p1, p2 = (radius * 1.75, 0), (radius * 1.1, height * 0.22), (radius * 0.55, height * 0.55)
        prev = None
        for j in range(13):
            u = j / 12
            rr, zz = [(1 - u) ** 2 * p0[k] + 2 * u * (1 - u) * p1[k] + u * u * p2[k] for k in (0, 1)]
            q = (math.cos(a) * rr, math.sin(a) * rr, zz)
            if prev:
                g.strut(prev, q, 8 - 4 * u, 4)
            prev = q
    if central:
        hz, hr = height * 0.74, radius * 1.3
        for i in range(72):
            a = math.tau * i / 72
            c, s = math.cos(a), math.sin(a)
            g.box((c * hr, s * hr, hz), (16, hr * math.tau / 72 - 1.2, 11), 4, a)
            g.box((c * (hr + 8.4), s * (hr + 8.4), hz), (0.8, 9, 1.4), 6, a)
            if i % 9 == 0:
                g.strut((0, 0, hz + 40), (c * hr, s * hr, hz), 2.2, 3)
                g.box((c * hr, s * hr, hz + 8), (3, 3, 3), 5)
    place(g.data("arco", mats), "arco", (x, y, 0))


def bridge(a, b, z, width):
    a, b = Vector((*a, z)), Vector((*b, z))
    d = b - a
    ln = d.length
    g = Mesh()
    mats = [M[k] for k in ("hull", "wall_cool", "steel", "warm", "amber")]
    g.box((0, 0, 0), (ln, width, 4), 0)
    g.box((0, 0, -8), (ln, width * 0.62, 12), 1)
    g.box((0, 0, -15), (ln, width * 0.75, 1.6), 0)
    for side in (-1, 1):
        y = side * width * 0.36
        x, up = -ln / 2, True
        while x < ln / 2 - 24:
            g.strut((x, y, -16 if up else -40), (x + 24, y, -40 if up else -16), 1.1, 2)
            g.strut((x, y, -16), (x, y, -40), 0.8, 2)
            x, up = x + 24, not up
        g.strut((-ln / 2, y, -40), (ln / 2, y, -40), 2.2, 2)
        g.strut((-ln / 2, side * width / 2, 4.5), (ln / 2, side * width / 2, 4.5), 0.35, 2)
        for k in range(int(ln / 16)):
            px = -ln / 2 + k * 16
            g.strut((px, side * width / 2, 2), (px, side * width / 2, 4.5), 0.2, 2)
            g.box((px, side * (width / 2 + 0.3), 0), (1.4, 0.5, 0.7), 3 if k % 9 else 4)
    place(g.data("bridge", mats), "bridge", (a + b) / 2, (0, 0, math.atan2(d.y, d.x)))


def ring_module(rng):
    g = Mesh()
    mats = [M[k] for k in ("hull", "hull_dark", "steel", "warm", "amber")]
    g.box((0, 0, 0), (104, 78, 73), 1)
    for s in (-1, 1):
        for xi in range(3):
            for zi in range(2):
                if rng.random() < 0.1:
                    continue
                d = rng.uniform(3, 11)
                g.box((-35 + 35 * xi, s * (39 + d / 2), -18 + 36 * zi), (33.4, d, 34.6),
                      0 if rng.random() < 0.86 else 1)
                if rng.random() < 0.5:
                    g.box((-35 + 35 * xi + rng.uniform(-6, 6), s * (39 + d + 1), -18 + 36 * zi),
                          (rng.uniform(8, 20), 2, rng.uniform(5, 18)), rng.choice((0, 1, 2)))
        for yi in range(2):
            for zi in range(2):
                d = rng.uniform(3, 11)
                g.box((s * (52 + d / 2), -19.5 + 39 * yi, -18 + 36 * zi), (d, 37.6, 34.6), 0)
        for _ in range(rng.randint(1, 4)):
            g.box((rng.uniform(-45, 45), s * 50.5, rng.uniform(-33, 33)), (rng.uniform(5, 14), 2.4, 1.2), 3)
        for x in (-49, 49):
            g.strut((x, s * 54, -37), (x, s * 54, 37), 2.4, 2)
    for z in (-36.5, 36.5):
        for s in (-1, 1):
            g.box((s * 66, 0, z), (6, 106, 3.5), 2)
            g.box((0, s * 51, z), (138, 6, 3.5), 2)
    for _ in range(10):
        g.box((rng.uniform(64, 72), rng.uniform(-35, 35), rng.uniform(-30, 30)),
              (rng.uniform(4, 16), rng.uniform(4, 14), rng.uniform(4, 16)), rng.choice((0, 1, 2)))
    return g.data("ringmod", mats)


def ring(rng):
    mods = [ring_module(rng) for _ in range(6)]
    for i in range(51):
        t = math.radians(i * 2.5 + 1.25)
        place(rng.choice(mods), "ring%d" % i, ring_point(t), (0, -t, 0))
    g = Mesh()
    mats = [M[k] for k in ("steel", "hull", "amber", "warm")]
    corners = [(-55, -42), (55, -42), (55, 42), (-55, 42)]
    ends = [150, 143, 147, 139]
    panel = Mesh()
    panel.box((0, 0, 0), (1, 1, 1))
    panel = panel.data("panel", [M["hull"]])
    for deg in range(127, 150, 2):
        t0, t1 = math.radians(deg), math.radians(deg + 2)
        for k in range(4):
            a, b = corners[k], corners[(k + 1) % 4]
            if deg < ends[k]:
                g.strut(ring_point(t0, *a), ring_point(t1, *a), 4.2, 0)
            if deg < min(ends[k], ends[(k + 1) % 4]):
                g.strut(ring_point(t0, *a), ring_point(t0, *b), 2.4, 0)
                g.strut(ring_point(t0, *a), ring_point(t1, *b), 1.5, 0)
                g.strut(ring_point(t0, *b), ring_point(t1, *a), 1.5, 0)
        if deg < 141:
            g.strut(ring_point(t0), ring_point(t1), 11, 1)
        for s in (-1, 1):
            for x in (-36, 0, 36):
                if rng.random() < 0.85 - (deg - 127) / 18:
                    tm = (t0 + t1) / 2
                    place(panel, "p", ring_point(tm, x, s * 45), (0, -tm, 0), (34, 3, 55))
        if deg % 4 == 3:
            g.box(tuple(ring_point(t0, 40, -30)), (7, 7, 7), 3)
    for deg in (125, 138):
        t = math.radians(deg)
        rad = Vector((math.cos(t), 0, math.sin(t)))
        tan = Vector((-math.sin(t), 0, math.cos(t)))
        base = ring_point(t, 60, -20)
        top = base + rad * 95
        end = top + tan * 210 + rad * 25
        for off in (Vector((0, -7, 0)), Vector((0, 7, 0))):
            g.strut(base + off, top + off, 2.6, 1)
            g.strut(top + off, end + off, 2.2, 1)
            g.strut(top + off + rad * 26, end + off, 0.6, 0)
            for j in range(14):
                p = top.lerp(end, j / 14)
                g.strut(p + off, top.lerp(end, (j + 1) / 14) - off, 0.8, 1)
        g.strut(top, top + rad * 26, 2, 1)
        low = end + Vector((0, 0, -190))
        g.strut(end, low, 0.7, 0)
        g.box(tuple(low), (34, 22, 16), 1)
        for p in (top + rad * 28, end):
            g.box(tuple(p), (6, 6, 6), 2)
    for deg in range(8, 125, 9):
        g.box(tuple(ring_point(math.radians(deg), 62, -56)), (4.5, 4.5, 4.5), 2)
    for deg in (44, 76, 106):
        p = ring_point(math.radians(deg), 66)
        g.strut(p, (p.x * 1.05, p.y, 9000), 2.6, 0)
    place(g.data("ringtip", mats), "ringtip")


def pier(rng):
    g = Mesh()
    mats = [M[k] for k in ("concrete", "hull", "hull_dark", "steel", "warm", "amber")]
    for z, w, d, h, m in ((0, 380, 310, 70, 0), (70, 290, 230, 80, 1), (150, 220, 170, 60, 2)):
        g.box((0, 0, z + h / 2), (w, d, h), m)
        g.box((0, 0, z + h), (w + 14, d + 14, 6), 3)
        for k in range(int(w / 20)):
            x = -w / 2 + 10 + k * 20
            g.box((x, -d / 2 - 2, z + h / 2), (6, 5, h), (m + 1) % 3)
            for lz in range(8, h - 6, 11):
                if rng.random() < 0.28:
                    g.box((x + 10, -d / 2 - 0.3, z + lz), (7, 1, 1.6), 4)
        for _ in range(60):
            g.box((rng.uniform(-w, w) / 2, rng.uniform(-d, d) / 2, z + h + 6),
                  (rng.uniform(5, 20), rng.uniform(5, 18), rng.uniform(4, 14)), rng.choice((1, 2, 3)))
    for sx in (-1, 1):
        for sy in (-1, 1):
            g.strut((sx * 270, sy * 200, 0), (sx * 100, sy * 65, 290), 17, 1)
            g.strut((sx * 230, sy * 210, 0), (sx * 75, sy * 80, 210), 7, 3)
            g.box((sx * 270, sy * 200, 12), (60, 60, 24), 0)
            g.box((sx * 188, sy * 134, 150), (8, 8, 8), 5)
    place(g.data("pier", mats), "pier", (FOOT[0], FOOT[1], 0))


def build():
    rng = random.Random(21)
    for i, (x, y, h, r) in enumerate(ARCOS):
        arcology(rng, x, y, h, r, central=(i == 2))
    a, b, c, d, e = [(p[0], p[1]) for p in ARCOS]
    bridge(a, b, 320, 30)
    bridge(b, e, 240, 24)
    bridge(d, a, 200, 22)
    bridge(c, e, 410, 18)
    ring(rng)
    pier(rng)
