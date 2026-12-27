"""Sky, aerial haze and procedural PBR materials. Palette roles: ground = dawn haze,
hero = pale weathered ceramic and concrete, accent = amber work lights only."""
import bpy
from .lib import NT

HORIZON = (0.50, 0.43, 0.45, 1)
ZENITH = (0.075, 0.135, 0.28, 1)
GLOW = (1.0, 0.50, 0.22)
HAZE_DENSITY = 0.00021
M = {}
G = {}


def _group(name, inputs, outputs):
    g = bpy.data.node_groups.new(name, "ShaderNodeTree")
    for n, t in inputs:
        g.interface.new_socket(n, in_out="INPUT", socket_type=t)
    for n, t in outputs:
        g.interface.new_socket(n, in_out="OUTPUT", socket_type=t)
    nt = NT(g)
    return g, nt, nt.n("NodeGroupInput"), nt.n("NodeGroupOutput")


def sky_group():
    g, nt, gi, go = _group("Sky", [("Dir", "NodeSocketVector")], [("Color", "NodeSocketColor"),
                                                               ("Sun", "NodeSocketFloat")])
    d = nt.vmath("NORMALIZE", gi.outputs[0])
    sun = nt.n("ShaderNodeCombineXYZ", {0: 0.5, 1: 0.8, 2: 0.15})
    sun.name = "sun"
    z = nt.xyz(d)["Z"]
    t = nt.math("POWER", nt.math("MAXIMUM", z, 0.0), 0.5)
    base = nt.mix(t, HORIZON, ZENITH)
    s = nt.math("MAXIMUM", nt.vmath("DOT_PRODUCT", d, sun.outputs[0]), 0.0)
    glow = nt.add(nt.mul(nt.math("POWER", s, 5.0), 0.42), nt.mul(nt.math("POWER", s, 48.0), 0.9))
    glow = nt.mul(glow, nt.sub(1.0, nt.mul(t, 0.7)))
    col = nt.vmath("ADD", base, nt.vmath("SCALE", GLOW, s=glow))
    nt.set(go.inputs[0], col)
    nt.set(go.inputs[1], s)
    return g


def haze_group():
    g, nt, gi, go = _group("Haze", [("Shader", "NodeSocketShader")], [("Shader", "NodeSocketShader")])
    geo = nt.n("ShaderNodeNewGeometry")
    dist = nt.n("ShaderNodeCameraData").outputs["View Distance"]
    z = nt.math("MAXIMUM", nt.xyz(geo.outputs["Position"])["Z"], 0.0)
    low = nt.math("EXPONENT", nt.mul(z, -1 / 400.0))
    amount = nt.n("ShaderNodeValue")
    amount.name = "amount"
    amount.outputs[0].default_value = 1.0
    k = nt.mul(nt.add(0.2, nt.mul(low, 0.8)), nt.mul(amount.outputs[0], HAZE_DENSITY))
    f = nt.sub(1.0, nt.math("EXPONENT", nt.mul(nt.mul(dist, k), -1.0)))
    lp = nt.n("ShaderNodeLightPath")
    vis = nt.math("MAXIMUM", lp.outputs["Is Camera Ray"], lp.outputs["Is Glossy Ray"])
    f = nt.mul(nt.math("MINIMUM", f, 0.95), vis)
    view = nt.vmath("SCALE", geo.outputs["Incoming"], s=-1.0)
    v = nt.xyz(view)
    sky = nt.n("ShaderNodeGroup", node_tree=G["sky"])
    nt.set(sky.inputs[0], nt.comb(v["X"], v["Y"], 0.025))
    em = nt.n("ShaderNodeEmission", {"Color": sky.outputs[0], "Strength": 0.93})
    mix = nt.n("ShaderNodeMixShader", {0: f, 1: gi.outputs[0], 2: em.outputs[0]})
    nt.set(go.inputs[0], mix.outputs[0])
    return g


def new(name):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    m.node_tree.nodes.clear()
    m.cycles.emission_sampling = "NONE"
    M[name] = m
    return NT(m.node_tree)


def finish(nt, shader):
    h = nt.n("ShaderNodeGroup", node_tree=G["haze"])
    nt.set(h.inputs[0], shader)
    out = nt.n("ShaderNodeOutputMaterial")
    nt.set(out.inputs["Surface"], h.outputs[0])


def bsdf(nt, **kw):
    return nt.n("ShaderNodeBsdfPrincipled", {k.replace("_", " "): v for k, v in kw.items()}).outputs[0]


def bump(nt, height, strength, distance, normal=None):
    inp = {"Height": height, "Strength": strength, "Distance": distance}
    if normal is not None:
        inp["Normal"] = normal
    return nt.n("ShaderNodeBump", inp).outputs[0]


def rgb(c, k=1.0):
    return (c[0] * k, c[1] * k, c[2] * k, 1)


def facade(name, c1, c2, floor, bay, lit_frac, ribbon=False):
    """Weathered wall with recessed reflective glazing, rain streaks and a few lit rooms."""
    nt = new(name)
    tc = nt.n("ShaderNodeTexCoord")
    p, nn = tc.outputs["Object"], nt.xyz(tc.outputs["Normal"])
    s = nt.xyz(p)
    u = nt.sub(nt.mul(s["X"], nn["Y"]), nt.mul(s["Y"], nn["X"]))
    ub, vb = nt.math("DIVIDE", u, bay), nt.math("DIVIDE", s["Z"], floor)
    fu, fv = nt.math("FRACT", ub), nt.math("FRACT", vb)
    side = nt.math("LESS_THAN", nt.math("ABSOLUTE", nn["Z"]), 0.5)
    wu = nt.math("GREATER_THAN", fu, 0.04 if ribbon else 0.16)
    wv = nt.mul(nt.math("GREATER_THAN", fv, 0.3), nt.math("LESS_THAN", fv, 0.84))
    win = nt.mul(nt.mul(wu, wv), side)
    rnd = nt.n("ShaderNodeObjectInfo").outputs["Random"]
    cell = nt.comb(nt.math("FLOOR", ub), nt.math("FLOOR", vb), nt.mul(rnd, 91.7))
    wn = nt.n("ShaderNodeTexWhiteNoise", {"Vector": cell}, noise_dimensions="3D")
    lit = nt.mul(nt.math("LESS_THAN", wn.outputs["Value"], lit_frac), win)
    base = nt.mix(nt.smooth(nt.noise(p, 0.035), 0.35, 0.65), c1, c2)
    base = nt.mix(nt.mul(rnd, 0.6), base, rgb(c2, 0.7))
    streak = nt.smooth(nt.noise(nt.vmath("MULTIPLY", p, (0.35, 0.35, 0.018)), 1.0, 4.0), 0.48, 0.72)
    base = nt.mix(nt.mul(streak, 0.55), base, (0.09, 0.075, 0.062, 1))
    col = nt.mix(win, base, (0.028, 0.045, 0.07, 1))
    nrm = bump(nt, nt.sub(nt.math("LESS_THAN", fv, 0.07), win), 0.7, 0.35)
    nrm = bump(nt, nt.noise(p, 1.6), 0.25, 0.08, nrm)
    warm = nt.mix(nt.math("FRACT", nt.mul(wn.outputs["Value"], 57.0)), (1.0, 0.46, 0.15, 1), (1.0, 0.82, 0.6, 1))
    finish(nt, bsdf(nt, Base_Color=col, Roughness=nt.sub(0.78, nt.mul(win, 0.71)),
                    Metallic=nt.mul(win, 0.75), Normal=nrm, Emission_Color=warm,
                    Emission_Strength=nt.mul(lit, 1.0)))


def hull(name, c1, c2, px, pz):
    """Large ceramic-metal plating: panel seams, per-plate tone, vertical grime."""
    nt = new(name)
    p = nt.n("ShaderNodeTexCoord").outputs["Object"]
    s = nt.xyz(p)
    a = nt.math("DIVIDE", nt.add(s["X"], nt.mul(s["Y"], 0.6)), px)
    b = nt.math("DIVIDE", s["Z"], pz)
    seam = nt.math("MAXIMUM", nt.math("LESS_THAN", nt.math("FRACT", a), 0.035),
                   nt.math("LESS_THAN", nt.math("FRACT", b), 0.04))
    wn = nt.n("ShaderNodeTexWhiteNoise", {"Vector": nt.comb(nt.math("FLOOR", a), nt.math("FLOOR", b), 3.0)},
              noise_dimensions="3D").outputs["Value"]
    col = nt.mix(wn, c1, c2)
    wp = nt.n("ShaderNodeNewGeometry").outputs["Position"]
    grime = nt.smooth(nt.noise(nt.vmath("MULTIPLY", wp, (0.09, 0.09, 0.006)), 1.0, 5.0, 0.7), 0.45, 0.75)
    col = nt.mix(nt.mul(grime, 0.6), col, (0.10, 0.085, 0.07, 1))
    col = nt.mix(seam, col, (0.035, 0.035, 0.04, 1))
    nrm = bump(nt, nt.mul(seam, -1.0), 0.8, 0.7)
    nrm = bump(nt, nt.noise(p, 0.5), 0.3, 0.4, nrm)
    rough = nt.add(0.3, nt.mul(nt.noise(p, 0.06), 0.45))
    finish(nt, bsdf(nt, Base_Color=col, Roughness=rough, Metallic=0.35, Normal=nrm))


def surface(name, c1, c2, rough, metal=0.0, scale=0.15, bumpd=0.3):
    nt = new(name)
    p = nt.n("ShaderNodeNewGeometry").outputs["Position"]
    col = nt.mix(nt.smooth(nt.noise(p, scale, 5.0), 0.35, 0.65), c1, c2)
    nrm = bump(nt, nt.noise(p, scale * 8), 0.4, bumpd)
    finish(nt, bsdf(nt, Base_Color=col, Roughness=rough, Metallic=metal, Normal=nrm))


def glow(name, color, strength):
    nt = new(name)
    finish(nt, nt.n("ShaderNodeEmission", {"Color": color, "Strength": strength}).outputs[0])


def water():
    nt = new("water")
    p = nt.n("ShaderNodeNewGeometry").outputs["Position"]
    clock = nt.n("ShaderNodeValue")
    clock.name = "time"
    off = nt.comb(nt.mul(clock.outputs[0], 1.6), nt.mul(clock.outputs[0], 0.9), 0.0)
    q = nt.vmath("ADD", p, off)
    dist = nt.n("ShaderNodeCameraData").outputs["View Distance"]
    fade = nt.math("DIVIDE", 1.0, nt.add(1.0, nt.mul(dist, 1 / 500.0)))
    n1 = bump(nt, nt.noise(nt.vmath("MULTIPLY", q, (0.07, 0.11, 0.1)), 1.0, 3.0), fade, 1.4)
    n2 = bump(nt, nt.noise(q, 0.55, 2.0), nt.mul(fade, 0.6), 0.25, n1)
    finish(nt, bsdf(nt, Base_Color=(0.008, 0.02, 0.024, 1), Roughness=0.045, IOR=1.33, Normal=n2))


def world():
    w = bpy.data.worlds.new("dawn")
    bpy.context.scene.world = w
    if w.node_tree is None:
        w.use_nodes = True
    w.node_tree.nodes.clear()
    nt = NT(w.node_tree)
    d = nt.n("ShaderNodeTexCoord").outputs["Generated"]
    sky = nt.n("ShaderNodeGroup", node_tree=G["sky"])
    nt.set(sky.inputs[0], d)
    col, s = sky.outputs[0], sky.outputs[1]
    v = nt.xyz(nt.vmath("NORMALIZE", d))
    den = nt.add(nt.math("MAXIMUM", v["Z"], 0.0), 0.1)
    cp = nt.comb(nt.math("DIVIDE", v["X"], den), nt.mul(nt.math("DIVIDE", v["Y"], den), 2.4), 0.0)
    cl = nt.noise(cp, 0.75, 9.0, 0.68)
    cover = nt.mul(nt.smooth(cl, 0.47, 0.74), nt.smooth(v["Z"], 0.015, 0.14))
    lit = nt.mix(nt.math("POWER", s, 3.0), (0.36, 0.30, 0.38, 1), (1.45, 0.66, 0.34, 1))
    col = nt.mix(nt.mul(cover, 0.85), col, lit)
    cam = nt.n("ShaderNodeLightPath").outputs["Is Camera Ray"]
    disc = nt.mul(nt.mul(nt.smooth(s, 0.99993, 0.99996), cam), nt.sub(1.0, nt.mul(cover, 0.8)))
    col = nt.vmath("ADD", col, nt.vmath("SCALE", (1.0, 0.62, 0.30), s=nt.mul(disc, 7.0)))
    fill = nt.add(1.0, nt.mul(nt.n("ShaderNodeLightPath").outputs["Is Diffuse Ray"], 0.7))
    bg = nt.n("ShaderNodeBackground", {"Color": col, "Strength": fill})
    out = nt.n("ShaderNodeOutputWorld")
    nt.set(out.inputs["Surface"], bg.outputs[0])
    w.cycles.sampling_method = "AUTOMATIC"


def setup():
    M.clear()
    G["sky"] = sky_group()
    G["haze"] = haze_group()
    world()
    water()
    facade("wall_warm", (0.40, 0.34, 0.28, 1), (0.27, 0.22, 0.19, 1), 3.6, 2.6, 0.07)
    facade("wall_cool", (0.25, 0.28, 0.31, 1), (0.14, 0.16, 0.19, 1), 3.4, 1.9, 0.05)
    facade("wall_pale", (0.55, 0.52, 0.47, 1), (0.36, 0.34, 0.32, 1), 4.0, 3.4, 0.08, True)
    facade("arco", (0.62, 0.58, 0.52, 1), (0.42, 0.39, 0.36, 1), 6.0, 4.2, 0.07, True)
    hull("hull", (0.55, 0.53, 0.50, 1), (0.40, 0.39, 0.38, 1), 18.0, 12.0)
    hull("hull_dark", (0.17, 0.17, 0.18, 1), (0.10, 0.10, 0.11, 1), 9.0, 7.0)
    surface("roof", (0.10, 0.095, 0.09, 1), (0.18, 0.165, 0.15, 1), 0.85, scale=0.2)
    surface("concrete", (0.30, 0.27, 0.24, 1), (0.17, 0.155, 0.14, 1), 0.8, scale=0.04)
    surface("ground", (0.085, 0.08, 0.075, 1), (0.16, 0.14, 0.12, 1), 0.75, scale=0.03)
    surface("steel", (0.07, 0.07, 0.078, 1), (0.14, 0.12, 0.10, 1), 0.42, 0.85, 0.08)
    surface("craft", (0.30, 0.32, 0.35, 1), (0.16, 0.17, 0.19, 1), 0.28, 0.9, 0.4, 0.05)
    surface("leaf", (0.045, 0.085, 0.022, 1), (0.11, 0.15, 0.04, 1), 0.85, scale=0.35, bumpd=0.8)
    surface("rock", (0.09, 0.085, 0.09, 1), (0.17, 0.15, 0.14, 1), 0.95, scale=0.004, bumpd=30)
    glow("amber", (1.0, 0.34, 0.03, 1), 7.0)
    glow("warm", (1.0, 0.58, 0.26, 1), 1.4)
    glow("engine", (0.35, 0.65, 1.0, 1), 12.0)
    return M


def set_sun(vec):
    n = G["sky"].nodes["sun"]
    for i in range(3):
        n.inputs[i].default_value = vec[i]


def set_haze(k):
    G["haze"].nodes["amount"].outputs[0].default_value = k


def set_time(t):
    M["water"].node_tree.nodes["time"].outputs[0].default_value = t
