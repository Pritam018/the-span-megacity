"""River delta: water, quays, ten thousand instanced buildings, trees and far mountains."""
import math
import random
from mathutils import Vector, noise
from .lib import Mesh, place
from .look import M

ARCOS = [(-520, 1500, 620, 135), (430, 1750, 760, 145), (0, 2350, 990, 165),
         (-950, 2300, 520, 130), (900, 2600, 640, 130)]
FOOT = (1650, 3400)
TREES = []


def river(y):
    return 90 * math.sin(y / 420) + 40 * math.sin(y / 170)


def canal_y(x, k=0):
    return 310 + 620 * k - 50 * math.sin(x / 300)


def is_water(x, y):
    if abs(x - river(y)) < 105 + max(0, y - 2900) * 0.1:
        return True
    return abs(((y + 50 * math.sin(x / 300)) % 620) - 310) < 26


def terrain():
    S, x0, y0, nx, ny = 10, -2600, -900, 520, 570
    land = [[not is_water(x0 + (i + .5) * S, y0 + (j + .5) * S) for j in range(ny)] for i in range(nx)]
    g = Mesh()
    g.v = [(x0 + i * S, y0 + j * S, 3.0) for i in range(nx + 1) for j in range(ny + 1)]
    q = Mesh()
    for i in range(nx):
        for j in range(ny):
            if not land[i][j]:
                continue
            a = i * (ny + 1) + j
            g.f.append((a, a + ny + 1, a + ny + 2, a + 1))
            g.m.append(0)
            x, y = x0 + i * S, y0 + j * S
            for di, dj, c in ((-1, 0, (x, y + 5, 0, 1)), (1, 0, (x + S, y + 5, 0, 1)),
                              (0, -1, (x + 5, y, 1, 0)), (0, 1, (x + 5, y + S, 1, 0))):
                if 0 <= i + di < nx and 0 <= j + dj < ny and not land[i + di][j + dj]:
                    q.box((c[0], c[1], 0.2), (S if c[2] else 1.6, S if c[3] else 1.6, 6.4))
                    if (i * 7 + j) % 3 == 0:
                        q.box((c[0], c[1], 3.9), (0.5, 0.5, 0.5), 1)
    place(g.data("land", [M["ground"]]), "land")
    place(q.data("quay", [M["concrete"], M["warm"]]), "quay")
    w = Mesh()
    w.add([(-20000, -6000, 0), (20000, -6000, 0), (20000, 20000, 0), (-20000, 20000, 0)], [(0, 1, 2, 3)])
    place(w.data("water", [M["water"]]), "water")


def mountains():
    for ring, (rad, hgt) in enumerate(((7600, 520), (10500, 950))):
        g, n = Mesh(), 220
        for i in range(n + 1):
            a = math.pi * (-0.15 + 1.3 * i / n)
            h = hgt * max(0.12, 0.55 + noise.fractal((i * 0.035, ring * 7.3, 0), 1.0, 2.0, 6) * 0.55)
            c, s = math.cos(a), math.sin(a)
            g.v += [(rad * c, 1000 + rad * s, -5), ((rad + 500) * c, 1000 + (rad + 500) * s, h),
                    ((rad + 1400) * c, 1000 + (rad + 1400) * s, -5)]
        for i in range(n):
            a, b = i * 3, i * 3 + 3
            g.f += [(a, b, b + 1, a + 1), (a + 1, b + 1, b + 2, a + 2)]
            g.m += [0, 0]
        place(g.data("range%d" % ring, [M["rock"]]), "range%d" % ring)


def variant(rng, h, style, wall):
    g = Mesh()
    mats = [M[wall], M["roof"], M["concrete"], M["steel"], M["amber"]]
    if style == 0:
        g.box((0, 0, h * .4), (28, 24, h * .8))
        g.box((0, 0, h * .9), (19, 16, h * .2))
        for x in range(-12, 13, 6):
            for y in (-12.5, 12.5):
                g.box((x, y, h * .4), (0.7, 1.4, h * .8), 2)
        top, w = h, 9
    elif style == 1:
        g.prism((0, 0, 0), 16, 15, h * .86, 12)
        g.prism((0, 0, h * .86), 17.5, 17.5, 1.5, 12, 2)
        g.prism((0, 0, h * .86 + 1.5), 11, 9, h * .14, 12)
        top, w = h + 1.5, 6
    else:
        g.box((0, 0, h / 2), (36, 17, h))
        for k in range(1, int(h / 10.8)):
            g.box((0, 0, k * 10.8), (37.6, 18.8, 0.7), 2)
        top, w = h, 14
    g.box((0, 0, top + .5), (w * 1.7, w * 1.3, 1), 1)
    for _ in range(9):
        g.box((rng.uniform(-w, w) * .7, rng.uniform(-w, w) * .5, top + 2),
              (rng.uniform(1.5, 5), rng.uniform(1.5, 4), rng.uniform(1, 3.5)), rng.choice((1, 2, 3)))
    g.prism((rng.uniform(-4, 4), rng.uniform(-3, 3), top + 1), 2.6, 2.6, 4.5, 10, 3)
    if rng.random() < 0.6:
        x, y, t = rng.uniform(-5, 5), rng.uniform(-4, 4), top + rng.uniform(8, 22)
        g.strut((x, y, top), (x, y, t), 0.25, 3)
        g.box((x, y, t), (0.9, 0.9, 0.9), 4)
    return g.data("bld", mats)


def tree_mesh(rng, k):
    g = Mesh()
    g.strut((0, 0, 0), (0, 0, 4.5), 0.28, 1)
    for _ in range(5):
        g.strut((0, 0, 3), (rng.uniform(-2, 2), rng.uniform(-2, 2), rng.uniform(4.5, 7)), 0.1, 1)
    oct_faces = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    for _ in range(230):
        while True:
            p = [rng.uniform(-1, 1) for _ in range(3)]
            if sum(v * v for v in p) <= 1:
                break
        c = (p[0] * 3.0, p[1] * 3.0, 5.6 + p[2] * 2.5)
        pts = []
        for axis in range(3):
            for s in (1, -1):
                q = [c[i] + rng.uniform(-.25, .25) for i in range(3)]
                q[axis] += s * rng.uniform(0.2, 0.75)
                pts.append(tuple(q))
        g.add(pts, oct_faces, 0)
    return g.data("tree%d" % k, [M["leaf"], M["steel"]])


def blocked(x, y, top, clear):
    """True when a building here would swallow a camera."""
    return any(math.hypot(x - c[0], y - c[1]) < 55 and top + 15 > c[2] for c in clear)


def waterfront():
    """Lamp posts and railings along every canal."""
    g = Mesh()
    for k in range(-1, 6):
        for off in (-32, 32):
            prev = None
            for x in range(-1500, 1501, 14):
                y = canal_y(x, k) + off
                if is_water(x, y):
                    prev = None
                    continue
                if x % 28 == 0 or prev is None:
                    g.strut((x, y, 3), (x, y, 8.5), 0.14, 0)
                    g.box((x, y, 8.7), (0.7, 0.7, 0.35), 1)
                if prev:
                    g.strut((prev[0], prev[1], 4.1), (x, y, 4.1), 0.07, 0)
                    g.strut((x, y, 3), (x, y, 4.1), 0.07, 0)
                prev = (x, y)
    place(g.data("waterfront", [M["steel"], M["warm"]]), "waterfront")


def city(clear):
    rng = random.Random(7)
    heights = [14, 19, 25, 32, 40, 50, 62, 78, 98, 122, 150]
    var = {}
    for hi, h in enumerate(heights):
        for k in range(2):
            var[(hi, k)] = variant(rng, h, (hi + k) % 3, rng.choice(("wall_warm", "wall_cool", "wall_pale")))
    TREES[:] = [tree_mesh(rng, k) for k in range(3)]
    n = 0
    for gx in range(-2450, 2451, 45):
        for gy in range(-760, 4600, 45):
            x, y = gx + rng.uniform(-4, 4), gy + rng.uniform(-4, 4)
            if any(is_water(x + dx, y + dy) for dx in (-19, 0, 19) for dy in (-17, 0, 17)):
                continue
            if any(math.hypot(x - a[0], y - a[1]) < a[3] * 1.6 + 25 for a in ARCOS):
                continue
            if math.hypot(x - FOOT[0], y - FOOT[1]) < 470:
                continue
            h = 13 + rng.random() ** 2.4 * 55
            near = min(math.hypot(x - a[0], y - a[1]) for a in ARCOS)
            h += math.exp(-(near / 520) ** 2) * rng.random() ** 1.6 * 105
            if y < 700:
                h = min(h, 30 + max(0, y) * 0.05)
            if abs(x + 150) < 190 and abs(y - 1390) < 190:
                h = min(h, 130)
            hi = min(range(len(heights)), key=lambda i: abs(heights[i] - h))
            s = rng.uniform(0.82, 1.08)
            if blocked(x, y, heights[hi] + 25, clear):
                continue
            place(var[(hi, rng.randrange(2))], "b%d" % n, (x, y, 3),
                  (0, 0, rng.choice((0, 0, math.pi / 2)) + rng.uniform(-.03, .03)), (s, s, 1))
            n += 1
    for k in range(-1, 6):
        for xi in range(-1500, 1501, 14):
            for off in (-33, 33):
                y = canal_y(xi, k) + off
                if rng.random() < 0.3 and not is_water(xi, y):
                    s = rng.uniform(.6, 1.1)
                    place(rng.choice(TREES), "t", (xi, y, 3), (0, 0, rng.uniform(0, 6)), (s, s, s))


def dockyard():
    """Containers, gantries and lamps around the ring pier: human scale under the giant."""
    rng = random.Random(33)
    g = Mesh()
    for _ in range(420):
        a, r = rng.uniform(0, math.tau), rng.uniform(235, 465)
        x, y = FOOT[0] + math.cos(a) * r, FOOT[1] + math.sin(a) * r
        if is_water(x, y) or math.hypot(x - 1420, y - 3015) < 45:
            continue
        rz = rng.choice((0.0, math.pi / 2))
        for k in range(rng.randint(1, 3)):
            g.box((x, y, 4.4 + k * 2.7), (12, 2.6, 2.6), rng.choice((0, 0, 1, 2)), rz)
        if rng.random() < 0.09:
            g.strut((x + 9, y, 3), (x + 9, y, 24), 0.35, 1)
            g.box((x + 9, y, 24.5), (2.2, 2.2, 0.8), 3)
    place(g.data("dock", [M["concrete"], M["steel"], M["hull"], M["warm"]]), "dock")


def build(clear=()):
    terrain()
    mountains()
    city(clear)
    waterfront()
    dockyard()
