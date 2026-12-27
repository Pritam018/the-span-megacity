"""Everything that moves: air lanes, river boats and the maglev."""
import math
import random
from mathutils import Vector
from .lib import Mesh, place
from .look import M
from .world import canal_y, river

CRAFT, BOATS, CARS, BARGES = [], [], [], []
LANES = [((-2200, 1150, 262), (2200, 1360, 262), 30, 70), ((2200, 1240, 392), (-2200, 1040, 392), 26, 90),
         ((-1800, 2120, 500), (1800, 1900, 500), 28, 60), ((-140, 150, 150), (-330, 2600, 300), 18, 45),
         ((620, 150, 112), (210, 2400, 232), 16, 55), ((-2000, 2900, 700), (2000, 2700, 640), 22, 80),
         ((900, 900, 465), (-900, 2900, 470), 20, 65)]
TRAIN_A, TRAIN_B = Vector((-520, 1500, 326)), Vector((430, 1750, 326))


def craft_mesh():
    g = Mesh()
    g.box((0, 0, 0), (11, 4.6, 2.4))
    g.box((6.8, 0, -0.2), (3, 3, 1.5))
    g.box((9.0, 0, -0.4), (1.6, 1.6, 0.8))
    g.box((-2.5, 0, 1.6), (5, 2, 1.1), 1)
    for s in (-1, 1):
        g.box((-2, s * 3.8, -0.2), (4.5, 3.2, 0.45))
        g.box((-2.5, s * 5.6, -0.2), (6, 1.3, 1.3), 1)
        g.box((-5.8, s * 5.6, -0.2), (0.5, 0.9, 0.9), 2)
    g.box((3, 0, 1.4), (0.5, 0.5, 0.5), 3)
    return g.data("craft", [M["craft"], M["steel"], M["engine"], M["amber"]])


def boat_mesh(rng):
    g = Mesh()
    ln = rng.uniform(22, 46)
    g.box((0, 0, 1.2), (ln, 8, 2.4))
    for k, w in enumerate((6.4, 4.4, 2.2)):
        g.box((ln / 2 + 1 + 2 * k, 0, 1.3), (2.05, w, 2.3))
    for s in (-1, 1):
        g.box((0, s * 4.05, 2.55), (ln, 0.25, 0.35), 1)
    g.box((-ln / 4, 0, 4), (9, 6, 3.2), 1)
    g.box((-ln / 4, 0, 4.3), (9.2, 6.2, 0.7), 2)
    for k in range(int(ln / 7)):
        g.box((-ln / 8 + k * 4.5, 0, 3.4), (3.6, 5.5, 1.9), 1)
    g.box((ln / 2, 0, 3.4), (0.5, 0.5, 0.5), 2)
    return g.data("boat", [M["craft"], M["roof"], M["warm"]])


def car_mesh():
    g = Mesh()
    g.box((0, 0, 0), (25, 6.4, 4.6))
    g.box((0, 0, 2.8), (22, 4.8, 1.2))
    g.box((0, 0, 0.4), (23, 6.6, 1.1), 1)
    g.box((0, 0, -2.8), (20, 4, 1.2), 2)
    return g.data("car", [M["hull"], M["warm"], M["steel"]])


def build():
    CRAFT.clear()
    BOATS.clear()
    CARS.clear()
    BARGES.clear()
    rng = random.Random(5)
    me = craft_mesh()
    for p0, p1, n, speed in LANES:
        a, d = Vector(p0), Vector(p1) - Vector(p0)
        side = Vector((-d.y, d.x, 0)).normalized()
        for _ in range(n):
            s = rng.uniform(0.7, 1.5)
            o = place(me, "c", scale=(s, s, s))
            o.rotation_euler = (0, -math.atan2(d.z, math.hypot(d.x, d.y)), math.atan2(d.y, d.x))
            off = side * rng.uniform(-30, 30) + Vector((0, 0, rng.uniform(-14, 14)))
            CRAFT.append((o, a + off, d.normalized(), d.length, rng.uniform(0, d.length),
                          speed * rng.uniform(0.92, 1.08)))
    boats = [boat_mesh(rng) for _ in range(4)]
    for _ in range(54):
        way = rng.choice((-1, 1))
        BOATS.append((place(rng.choice(boats), "boat"), rng.uniform(0, 5000), way, way * rng.uniform(18, 75),
                      rng.uniform(5, 14)))
    for i in range(12):
        way = 1 if i % 2 else -1
        o = place(rng.choice(boats), "barge", scale=(0.42, 0.42, 0.55))
        BARGES.append((o, -520 + i * 62 + rng.uniform(-20, 20), way, way * 13.0))
    car = car_mesh()
    d = TRAIN_B - TRAIN_A
    for _ in range(7):
        CARS.append(place(car, "car", rot=(0, 0, math.atan2(d.y, d.x))))


def update(t):
    for o, a, d, ln, off, speed in CRAFT:
        o.location = a + d * ((off + speed * t) % ln)
    for o, y0, way, lane, v in BOATS:
        y = -700 + (y0 + way * v * t) % 5000
        slope = (river(y + 1) - river(y - 1)) / 2
        o.location = (river(y) + lane, y, 0)
        o.rotation_euler = (0, 0, math.atan2(way, slope * way))
    for o, x0, way, off in BARGES:
        x = x0 + way * 5.0 * t
        o.location = (x, canal_y(x) + off, 0)
        o.rotation_euler = (0, 0, math.atan2(way * (canal_y(x + 1) - canal_y(x - 1)) / 2, way))
    d = TRAIN_B - TRAIN_A
    head = d.length * 0.3 + 70 * (t - 14.5)
    for i, o in enumerate(CARS):
        o.location = TRAIN_A + d.normalized() * ((head - i * 27) % d.length)
