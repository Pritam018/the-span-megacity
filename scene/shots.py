"""Shot table: 11 shots, 960 frames at 24 fps. One steady move per shot.
cam(u) -> (position, target, lens in mm); sun(u) -> (azimuth from +Y toward +X, elevation)."""
import math
from mathutils import Vector
from .timing import FPS, LENGTHS, TOTAL, start
from .world import canal_y, river

def lerp(a, b, u):
    return Vector(a).lerp(Vector(b), u)


def ease(u):
    return u * u * (3 - 2 * u)


def move(p0, p1, t0, t1, lens0, lens1=None):
    l1 = lens0 if lens1 is None else lens1
    return lambda u: (lerp(p0, p1, u), lerp(t0, t1, u), lens0 + (l1 - lens0) * u)


def fixed(az, el):
    return lambda u: (az, el)


def canal(u):
    x = -440 + 85 * u
    return (Vector((x, canal_y(x), 12.5)), Vector((x + 260, canal_y(x + 260), 55)), 28)


def tip_orbit(u):
    tip = Vector((-1264, 3400, 911))
    a = math.radians(108 + 24 * u)
    return (tip + Vector((500 * math.cos(a), 500 * math.sin(a), 190)), tip + Vector((50, 0, -30)), 32)


def vertigo(u):
    subject = Vector((0, 2350, 880))
    axis = Vector((-60, 1050, 620)).normalized()
    dist = 520 + 930 * ease(u)
    return (subject - axis * dist, subject, 24 * dist / 520)


def S(name, cam, sun, ev=0.0, haze=1.0):
    return {"name": name, "cam": cam, "sun": sun, "ev": ev, "haze": haze}


SHOTS = [
    S("delta dawn", move((river(-470) + 10, -470, 20), (river(-320) + 10, -320, 28),
                             (0, 2300, 300), (0, 2300, 330), 24), fixed(68, 8)),
    S("the span", move((-150, 250, 125), (-150, 250, 260), (150, 2200, 60), (100, 3400, 860), 21), fixed(-96, 13)),
    S("canal district", canal, fixed(-100, 15), 0.25),
    S("arcology rise", move((95, 1300, 170), (95, 1300, 400), (430, 1750, 230), (430, 1750, 445), 38),
      fixed(-105, 14)),
    S("sky bridge", move((-175, 1380, 352), (-75, 1398, 344), (-70, 1640, 318), (80, 1668, 320), 30),
      fixed(102, 12)),
    S("air lanes", move((-780, 690, 432), (-735, 725, 430), (40, 2200, 420), (90, 2200, 425), 33, 58),
      fixed(66, 10)),
    S("ring foot", move((1400, 2985, 16), (1440, 3045, 24), (1655, 3400, 170), (1655, 3400, 480), 19),
      fixed(-122, 19), 0.15),
    S("open end", tip_orbit, fixed(-128, 15), 0.0, 0.8),
    S("vertigo", vertigo, fixed(-72, 13)),
    S("sunrise", move((0, -520, 165), (0, -270, 188), (0, 3400, 720), (0, 3400, 720), 36),
      lambda u: (7.5, 6.5 + 4.0 * u), -0.15),
    S("pull out", lambda u: (lerp((420, 300, 520), (820, -820, 1120), ease(u)),
                                 lerp((0, 2600, 380), (0, 2900, 430), u), 24), fixed(-80, 12), 0.0, 0.42),
]
for _shot, _n in zip(SHOTS, LENGTHS):
    _shot["n"] = _n


def locate(frame):
    for i, s in enumerate(SHOTS):
        if frame < s["n"]:
            return i, frame / (s["n"] - 1)
        frame -= s["n"]
    raise ValueError("frame out of range")
