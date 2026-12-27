"""Mesh and node helpers shared by every part."""
import math
import bpy
from mathutils import Vector

# vertex index = x + 2y + 4z
BOXF = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]


class Mesh:
    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def add(self, verts, faces, mat=0):
        n = len(self.v)
        self.v += verts
        self.f += [tuple(i + n for i in f) for f in faces]
        self.m += [mat] * len(faces)

    def box(self, c, s, mat=0, rz=0.0):
        hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
        ca, sa = math.cos(rz), math.sin(rz)
        self.add([(c[0] + x * ca - y * sa, c[1] + x * sa + y * ca, c[2] + z)
                  for z in (-hz, hz) for y in (-hy, hy) for x in (-hx, hx)], BOXF, mat)

    def prism(self, c, r0, r1, h, n=8, mat=0):
        pts = []
        for r, z in ((r0, c[2]), (r1, c[2] + h)):
            for i in range(n):
                a = math.pi / n + math.tau * i / n
                pts.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a), z))
        faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        faces += [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
        self.add(pts, faces, mat)

    def strut(self, a, b, r, mat=0):
        a, b = Vector(a), Vector(b)
        if (b - a).length < 1e-3:
            return
        z = (b - a).normalized()
        x = z.orthogonal().normalized()
        y = z.cross(x)
        self.add([tuple(p + x * r * sx + y * r * sy) for p in (a, b)
                  for sy in (-1, 1) for sx in (-1, 1)], BOXF, mat)

    def data(self, name, mats):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for m in mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", self.m)
        me.update()
        return me


def place(me, name, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    o = bpy.data.objects.new(name, me)
    o.location, o.rotation_euler, o.scale = loc, rot, scale
    bpy.context.scene.collection.objects.link(o)
    return o


class NT:
    """Small wrapper to write shader trees as expressions."""

    def __init__(self, tree):
        self.t = tree

    def set(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        else:
            sock.default_value = v

    def n(self, kind, inputs=None, **props):
        nd = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(nd, k, v)
        for k, v in (inputs or {}).items():
            self.set(nd.inputs[k], v)
        return nd

    def math(self, op, a, b=None):
        nd = self.n("ShaderNodeMath", operation=op)
        self.set(nd.inputs[0], a)
        if b is not None:
            self.set(nd.inputs[1], b)
        return nd.outputs[0]

    def mul(self, a, b):
        return self.math("MULTIPLY", a, b)

    def add(self, a, b):
        return self.math("ADD", a, b)

    def sub(self, a, b):
        return self.math("SUBTRACT", a, b)

    def vmath(self, op, a, b=None, s=None):
        nd = self.n("ShaderNodeVectorMath", operation=op)
        self.set(nd.inputs[0], a)
        if b is not None:
            self.set(nd.inputs[1], b)
        if s is not None:
            self.set(nd.inputs["Scale"], s)
        return nd.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH") else "Vector"]

    def mix(self, fac, a, b):
        nd = self.n("ShaderNodeMix", data_type="RGBA")
        for i, v in ((0, fac), (6, a), (7, b)):
            self.set(nd.inputs[i], v)
        return nd.outputs[2]

    def xyz(self, v):
        return self.n("ShaderNodeSeparateXYZ", {0: v}).outputs

    def comb(self, x, y, z):
        return self.n("ShaderNodeCombineXYZ", {0: x, 1: y, 2: z}).outputs[0]

    def noise(self, vec, scale, detail=3.0, rough=0.6):
        return self.n("ShaderNodeTexNoise", {"Vector": vec, "Scale": scale, "Detail": detail,
                                             "Roughness": rough}).outputs["Fac"]

    def smooth(self, v, lo, hi):
        nd = self.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        for i, x in enumerate((v, lo, hi)):
            self.set(nd.inputs[i], x)
        return nd.outputs[0]
