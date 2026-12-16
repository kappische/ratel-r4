# Builds every Ratel R4 game asset procedurally in Blender and exports one GLB.
# Coordinates below are written in the game's (three.js) frame: x left, y up, z forward.
import bpy, bmesh, math, sys
from mathutils import Vector, Matrix, Euler, noise

OUT = sys.argv[-1] if sys.argv[-1].endswith('.glb') else '/home/claude/blender/assets.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
PI = math.pi
C = Matrix.Rotation(math.radians(90), 4, 'X'); Ci = C.inverted()
def B(x, y, z): return Vector((x, -z, y))
def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]

MATS = {}
def mat(name, hexc, rough=0.6, metal=0.0, emit=None, es=1.0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    bs = m.node_tree.nodes.get('Principled BSDF')
    if bs is None:
        bs = m.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
        out = m.node_tree.nodes.get('Material Output') or m.node_tree.nodes.new('ShaderNodeOutputMaterial')
        m.node_tree.links.new(bs.outputs[0], out.inputs[0])
    bs.inputs['Base Color'].default_value = (*lin(hexc), 1)
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    if emit:
        bs.inputs['Emission Color'].default_value = (*lin(emit), 1)
        bs.inputs['Emission Strength'].default_value = es
    MATS[name] = m
    return m

PAINT = mat('Paint', '#e0672a', 0.42, 0.25)
DARK = mat('Dark', '#262421', 0.8, 0.1)
CAGE = mat('Cage', '#2c2d30', 0.38, 0.7)
STEEL = mat('Steel', '#8e9399', 0.3, 0.85)
GUN = mat('GunMetal', '#383a3f', 0.36, 0.75)
SEAT = mat('Seat', '#3f3228', 0.85)
RUBBER = mat('Rubber', '#1b1a19', 0.93)
RIM = mat('Rim', '#b7bbc0', 0.28, 0.85)
LAMP = mat('Lamp', '#fff4d6', 0.2, 0.0, '#ffe7a3', 3.0)
TAIL = mat('Tail', '#5a0d0d', 0.3, 0.0, '#ff2a1a', 0.6)
BARREL = mat('Barrel', '#2e3034', 0.32, 0.8)
BRASS = mat('Brass', '#d1a54d', 0.3, 0.9)
AMMO = mat('Ammo', '#5b4c3a', 0.75, 0.2)
JERRY = mat('Jerry', '#b8352a', 0.5, 0.3)
SPRING = mat('Spring', '#e8b230', 0.4, 0.6)
SUIT = mat('Suit', '#ff7a1a', 0.7)
VEST = mat('Vest', '#3b3631', 0.85)
PANTS = mat('Pants', '#4a4640', 0.9)
BOOT = mat('Boot', '#2a221c', 0.8)
SKIN = mat('Skin', '#c68e6a', 0.7)
GOGGLE = mat('Goggle', '#1a2430', 0.1, 0.6)
GLOVE = mat('Glove', '#2b2622', 0.8)
ROCKS = [mat('Rock1', '#b4653f', 0.95), mat('Rock2', '#9c5236', 0.95), mat('Rock3', '#c47c52', 0.95)]
CACTUS = mat('Cactus', '#5c7a3a', 0.8)
SPINE = mat('Flower', '#e64d6f', 0.6)
BUSH = mat('Bush', '#87894c', 1.0)
WOOD = mat('Wood', '#93683f', 0.9)
WOODD = mat('WoodDark', '#6b4a2c', 0.9)
DRUM = mat('Drum', '#b2392a', 0.45, 0.45)
DRUM2 = mat('Drum2', '#2f5f7a', 0.45, 0.45)
SAND = mat('Sandbag', '#b59a6a', 1.0)
TRED = mat('TargetRed', '#d8322a', 0.55)
TWHITE = mat('TargetWhite', '#f3ead9', 0.6)
DRONE = mat('DroneBody', '#2c2e33', 0.35, 0.6)
DORANGE = mat('DroneBand', '#ff7a1a', 0.4, 0.2, '#ff5a00', 0.6)
DEYE = mat('DroneEye', '#ff3020', 0.2, 0.0, '#ff2010', 4.0)
PROP = mat('Prop', '#151515', 0.5)


class Part:
    def __init__(self, name, sharp=32):
        self.name = name; self.bm = bmesh.new(); self.mats = []; self.sharp = sharp
    def mi(self, m):
        if m not in self.mats: self.mats.append(m)
        return self.mats.index(m)
    def xf(self, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
        R = C @ Euler(rot, 'ZYX').to_matrix().to_4x4() @ Ci
        S = Matrix.Diagonal((scale[0], scale[2], scale[1], 1))
        return Matrix.Translation(B(*loc)) @ R @ S
    def _paint(self, verts, m):
        i = self.mi(m)
        faces = {f for v in verts for f in v.link_faces}
        for f in faces: f.material_index = i; f.smooth = True
        return faces
    def box(self, size, loc, m, rot=(0, 0, 0), bevel=0.0, seg=2):
        r = bmesh.ops.create_cube(self.bm, size=1.0, matrix=self.xf(loc, rot, size))
        vs = r['verts']; self._paint(vs, m)
        if bevel > 0:
            bv = min(bevel, min(size) * 0.45)
            edges = list({e for v in vs for e in v.link_edges})
            bmesh.ops.bevel(self.bm, geom=edges, offset=bv, offset_type='OFFSET', segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True, material=-1)
        return vs
    def cyl(self, r1, r2, h, loc, m, rot=(0, 0, 0), seg=16, scale=(1, 1, 1)):
        r = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=h, matrix=self.xf(loc, rot, scale))
        self._paint(r['verts'], m); return r['verts']
    def sphere(self, rad, loc, m, seg=14, rings=9, scale=(1, 1, 1), rot=(0, 0, 0)):
        r = bmesh.ops.create_uvsphere(self.bm, u_segments=seg, v_segments=rings, radius=rad, matrix=self.xf(loc, rot, scale))
        self._paint(r['verts'], m); return r['verts']
    def ico(self, rad, loc, m, sub=2, scale=(1, 1, 1), rot=(0, 0, 0)):
        r = bmesh.ops.create_icosphere(self.bm, subdivisions=sub, radius=rad, matrix=self.xf(loc, rot, scale))
        self._paint(r['verts'], m); return r['verts']
    def tube(self, a, b, rad, m, seg=10):
        a = Vector(a); b = Vector(b); d = b - a; L = d.length
        Rb = Vector((0, 0, 1)).rotation_difference(B(*d).normalized()).to_matrix().to_4x4()
        M = Matrix.Translation(B(*((a + b) / 2))) @ Rb
        r = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=seg, radius1=rad, radius2=rad, depth=L, matrix=M)
        self._paint(r['verts'], m); return r['verts']
    def ring(self, center, radius, tube_r, rot, m, n=16, seg=8):
        R = Euler(rot, 'ZYX').to_matrix(); c = Vector(center)
        pts = [c + R @ Vector((math.cos(i / n * 2 * PI) * radius, math.sin(i / n * 2 * PI) * radius, 0)) for i in range(n)]
        for i in range(n): self.tube(pts[i], pts[(i + 1) % n], tube_r, m, seg)
        return pts
    def raw(self, verts3, faces, m):
        vs = [self.bm.verts.new(B(*p)) for p in verts3]
        i = self.mi(m)
        for f in faces:
            try:
                face = self.bm.faces.new([vs[k] for k in f]); face.material_index = i; face.smooth = True
            except ValueError: pass
        return vs
    def revolve(self, profile, m, n=32, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
        # profile: list of (x, r) around the three-x axis, closed loop
        R = Euler(rot, 'ZYX').to_matrix(); L = Vector(loc)
        verts = []
        for i in range(n):
            a = i / n * 2 * PI
            for (x, r) in profile:
                verts.append(tuple(L + R @ (Vector((x, r * math.cos(a), r * math.sin(a))) * scale)))
        P = len(profile); faces = []
        for i in range(n):
            j = (i + 1) % n
            for k in range(P):
                k2 = (k + 1) % P
                faces.append((i * P + k, j * P + k, j * P + k2, i * P + k2))
        return self.raw(verts, faces, m)
    def done(self):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        lim = math.radians(self.sharp)
        for e in self.bm.edges:
            if len(e.link_faces) == 2 and e.calc_face_angle(0) > lim: e.smooth = False
        me = bpy.data.meshes.new(self.name); self.bm.to_mesh(me); self.bm.free()
        for m in self.mats: me.materials.append(m)
        ob = bpy.data.objects.new(self.name, me); bpy.context.scene.collection.objects.link(ob)
        return ob


def tire(p, loc=(0, 0, 0), rot=(0, 0, 0), s=1.0, lugs=True):
    prof = [(-0.21, 0.29), (-0.215, 0.37), (-0.205, 0.43), (-0.17, 0.465), (-0.06, 0.475), (0.06, 0.475), (0.17, 0.465), (0.205, 0.43), (0.215, 0.37), (0.21, 0.29), (0.0, 0.285)]
    p.revolve(prof, RUBBER, 34, loc, rot, s)
    if lugs:
        R = Euler(rot, 'ZYX').to_matrix()
        for i in range(22):
            a = i / 22 * 2 * PI; xo = 0.08 if i % 2 else -0.08
            q = Vector(loc) + R @ (Vector((xo, 0.478 * math.cos(a), 0.478 * math.sin(a))) * s)
            p.box((0.17 * s, 0.06 * s, 0.13 * s), tuple(q), RUBBER, rot=(a, 0, 0), bevel=0.012)

# ---------------- buggy body ----------------
b = Part('Body')
b.box((1.7, 0.48, 3.9), (0, -0.1, 0), DARK, bevel=0.07)
for s in (1, -1):
    b.box((0.14, 0.42, 2.2), (s * 0.87, 0.13, 0.02), PAINT, bevel=0.05)
    b.box((0.04, 0.08, 2.0), (s * 0.945, 0.22, 0.02), DARK, bevel=0.015)
b.box((1.76, 0.3, 1.45), (0, 0.32, 1.33), PAINT, rot=(0.08, 0, 0), bevel=0.08, seg=3)
b.box((0.72, 0.1, 1.15), (0, 0.49, 1.27), PAINT, rot=(0.08, 0, 0), bevel=0.045)
for i in range(4): b.box((0.42, 0.025, 0.06), (0.55 * (1 if i % 2 else -1), 0.485, 0.95 + (i // 2) * 0.22), DARK, rot=(0.08, 0, 0), bevel=0.01)
b.box((1.62, 0.44, 0.1), (0, 0.1, 2.07), DARK, bevel=0.03)
for i in range(-2, 3): b.box((0.06, 0.32, 0.05), (i * 0.26, 0.12, 2.13), STEEL, bevel=0.012)
b.tube((-0.92, -0.1, 2.24), (0.92, -0.1, 2.24), 0.065, CAGE, 12)
for s in (1, -1):
    b.tube((s * 0.55, -0.1, 2.24), (s * 0.55, -0.06, 2.06), 0.05, CAGE)
    b.sphere(0.07, (s * 0.92, -0.1, 2.24), CAGE, 10, 6)
b.box((1.4, 0.06, 0.6), (0, -0.32, 1.95), STEEL, rot=(-0.5, 0, 0), bevel=0.02)
for s in (1, -1):
    b.cyl(0.17, 0.17, 0.12, (s * 0.62, 0.34, 2.06), CAGE, rot=(PI / 2, 0, 0), seg=18)
    b.cyl(0.13, 0.13, 0.03, (s * 0.62, 0.34, 2.125), LAMP, rot=(PI / 2, 0, 0), seg=18)
    b.cyl(0.05, 0.05, 0.03, (s * 0.85, 0.22, 2.1), LAMP, rot=(PI / 2, 0, 0), seg=10)
# fenders: arched segments around each wheel
for x in (1, -1):
    for z in (1, -1):
        cx, cy, cz, R = x * 1.05, -0.42, z * 1.45, 0.7
        angs = [math.radians(a) for a in range(18, 163, 12)]
        pts = [(cy + R * math.sin(a), cz + R * math.cos(a)) for a in angs]
        for i in range(len(pts) - 1):
            (y0, z0), (y1, z1) = pts[i], pts[i + 1]
            dy, dz = y1 - y0, z1 - z0; L = math.hypot(dy, dz)
            b.box((0.58, 0.05, L + 0.025), (cx, (y0 + y1) / 2, (z0 + z1) / 2), PAINT, rot=(math.atan2(-dy, dz), 0, 0), bevel=0.018)
        if z < 0: b.box((0.5, 0.36, 0.03), (cx, -0.62, cz - 0.66), RUBBER, bevel=0.01)
# cockpit
for s in (1, -1):
    b.box((0.5, 0.12, 0.52), (s * 0.42, 0.2, 0.05), SEAT, bevel=0.045)
    b.box((0.5, 0.66, 0.13), (s * 0.42, 0.53, -0.24), SEAT, rot=(-0.14, 0, 0), bevel=0.05)
    for t in (1, -1): b.box((0.07, 0.5, 0.14), (s * 0.42 + t * 0.23, 0.5, -0.2), SEAT, rot=(-0.14, 0, 0), bevel=0.03)
    b.box((0.3, 0.17, 0.11), (s * 0.42, 0.98, -0.31), SEAT, rot=(-0.14, 0, 0), bevel=0.045)
b.box((1.6, 0.26, 0.28), (0, 0.47, 0.64), DARK, bevel=0.06)
for i, gx in enumerate((0.3, 0.52, -0.3)): b.cyl(0.05, 0.05, 0.02, (gx, 0.52, 0.49), LAMP if i == 1 else STEEL, rot=(PI / 2 - 0.3, 0, 0), seg=12)
b.ring((0.42, 0.66, 0.46), 0.17, 0.022, (-0.9, 0, 0), DARK, 18, 6)
b.tube((0.42, 0.66, 0.46), (0.42, 0.45, 0.7), 0.03, CAGE)
for a in (0, PI): b.tube((0.42, 0.66, 0.46), (0.42 + math.cos(a) * 0.16, 0.66 + math.sin(a) * 0.16 * math.cos(-0.9), 0.46 + math.sin(a) * 0.16 * math.sin(-0.9)), 0.018, DARK)
cage = [((0.82, 0.3, 0.74), (0.7, 1.36, 0.42)), ((-0.82, 0.3, 0.74), (-0.7, 1.36, 0.42)), ((0.7, 1.36, 0.42), (-0.7, 1.36, 0.42)),
        ((0.82, 0.3, -0.45), (0.76, 1.42, -0.45)), ((-0.82, 0.3, -0.45), (-0.76, 1.42, -0.45)), ((0.76, 1.42, -0.45), (-0.76, 1.42, -0.45)),
        ((0.7, 1.36, 0.42), (0.76, 1.42, -0.45)), ((-0.7, 1.36, 0.42), (-0.76, 1.42, -0.45)), ((0.76, 1.42, -0.45), (0.82, 0.38, -1.95)), ((-0.76, 1.42, -0.45), (-0.82, 0.38, -1.95)),
        ((0.82, 0.3, 0.74), (0.82, 0.3, -0.45)), ((-0.82, 0.3, 0.74), (-0.82, 0.3, -0.45)), ((0.76, 1.42, -0.45), (-0.82, 0.32, -0.45))]
joints = set()
for a, c in cage:
    b.tube(a, c, 0.046, CAGE, 12); joints.add(a); joints.add(c)
for j in joints: b.sphere(0.062, j, CAGE, 12, 7)
b.box((1.1, 0.1, 0.13), (0, 1.45, 0.4), DARK, bevel=0.03)
for i in range(4): b.box((0.19, 0.08, 0.03), (-0.39 + i * 0.26, 1.45, 0.47), LAMP, bevel=0.01)
for s in (1, -1):
    b.tube((s * 0.72, 1.1, 0.5), (s * 0.95, 1.12, 0.52), 0.02, CAGE, 6)
    b.box((0.16, 0.11, 0.03), (s * 1.02, 1.12, 0.52), STEEL, bevel=0.012)
# bed
b.box((1.7, 0.08, 1.55), (0, 0.29, -1.25), DARK, bevel=0.02)
for s in (1, -1): b.box((0.08, 0.24, 1.55), (s * 0.86, 0.42, -1.25), PAINT, bevel=0.025)
b.box((1.7, 0.34, 0.08), (0, 0.36, -2.03), PAINT, bevel=0.03)
for s in (1, -1): b.box((0.24, 0.1, 0.05), (s * 0.66, 0.4, -2.08), TAIL, bevel=0.015)
tire(b, (0, 0.22, -2.22), (0, PI / 2, 0), 0.8, lugs=False)
b.cyl(0.2, 0.2, 0.22, (0, 0.22, -2.22), RIM, rot=(PI / 2, 0, 0), seg=14)
b.tube((-0.62, -0.18, -1.55), (-0.55, -0.18, -2.18), 0.065, STEEL)
b.cyl(0.11, 0.11, 0.45, (-0.62, -0.2, -1.4), STEEL, rot=(PI / 2, 0, 0), seg=14)
b.box((0.13, 0.4, 0.3), (-1.0, 0.16, -0.25), JERRY, bevel=0.03)
b.box((0.05, 0.06, 0.12), (-1.0, 0.39, -0.2), JERRY, bevel=0.01)
b.cyl(0.11, 0.14, 0.7, (0, 0.65, -1.25), GUN, seg=14)
b.done()

# ---------------- wheel ----------------
w = Part('Wheel', 40)
tire(w)
w.cyl(0.29, 0.29, 0.36, (0, 0, 0), RIM, rot=(0, 0, PI / 2), seg=24)
w.cyl(0.22, 0.22, 0.38, (0, 0, 0), DARK, rot=(0, 0, PI / 2), seg=20)
for i in range(6):
    a = i / 6 * 2 * PI
    w.box((0.4, 0.05, 0.06), (0, 0.13 * math.cos(a), 0.13 * math.sin(a)), RIM, rot=(a + PI / 2, 0, 0), bevel=0.01)
w.cyl(0.09, 0.11, 0.42, (0, 0, 0), STEEL, rot=(0, 0, PI / 2), seg=14)
for i in range(6):
    a = i / 6 * 2 * PI
    for sx in (1, -1): w.cyl(0.018, 0.018, 0.03, (sx * 0.215, 0.065 * math.cos(a), 0.065 * math.sin(a)), STEEL, rot=(0, 0, PI / 2), seg=6)
w.done()

# ---------------- coil spring (unit height along y) ----------------
sp = Part('Spring', 60)
turns, per, ring, R, rr = 7, 14, 6, 0.075, 0.017
pts = [Vector((math.cos(t / per * 2 * PI) * R, -0.5 + t / (turns * per), math.sin(t / per * 2 * PI) * R)) for t in range(turns * per + 1)]
verts, faces = [], []
for i, p in enumerate(pts):
    a = i / per * 2 * PI
    radial = Vector((math.cos(a), 0, math.sin(a))); tang = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
    bin_ = tang.cross(radial).normalized()
    for k in range(ring):
        t = k / ring * 2 * PI
        verts.append(tuple(p + (radial * math.cos(t) + bin_ * math.sin(t)) * rr))
for i in range(len(pts) - 1):
    for k in range(ring):
        k2 = (k + 1) % ring
        faces.append((i * ring + k, i * ring + k2, (i + 1) * ring + k2, (i + 1) * ring + k))
sp.raw(verts, faces, SPRING)
sp.cyl(0.03, 0.03, 1.0, (0, 0, 0), STEEL, seg=8)
sp.done()

# ---------------- turret ----------------
t = Part('TurretBase')
t.cyl(0.27, 0.27, 0.1, (0, 0, 0), GUN, seg=24)
t.cyl(0.21, 0.25, 0.08, (0, 0.08, 0), GUN, seg=24)
for s in (1, -1): t.box((0.06, 0.42, 0.3), (s * 0.2, 0.21, 0), GUN, bevel=0.025)
t.cyl(0.05, 0.05, 0.48, (0, 0.33, 0), STEEL, rot=(0, 0, PI / 2), seg=12)
t.done()

g = Part('Gun')
g.box((0.3, 0.3, 0.62), (0, 0, 0.04), GUN, bevel=0.04)
g.box((0.08, 0.05, 0.5), (0, 0.175, 0.02), DARK, bevel=0.01)
for z in (-0.05, 0.25): g.box((0.04, 0.09, 0.03), (0, 0.24, z), DARK, bevel=0.008)
g.ring((0, 0.31, 0.1), 0.055, 0.01, (0, 0, 0), STEEL, 14, 5)
g.cyl(0.1, 0.1, 0.18, (0, 0.02, -0.33), DARK, rot=(PI / 2, 0, 0), seg=16)
g.box((0.26, 0.3, 0.36), (-0.3, -0.06, -0.02), AMMO, bevel=0.03)
g.box((0.27, 0.04, 0.2), (-0.3, 0.1, -0.02), DARK, bevel=0.01)
for i in range(4): g.box((0.05, 0.03, 0.06), (-0.19 + i * 0.012, 0.03 + i * 0.03, 0.04), BRASS, rot=(0, 0, 0.4), bevel=0.008)
for s in (1, -1):
    g.tube((s * 0.12, 0, -0.26), (s * 0.12, 0, -0.45), 0.028, CAGE)
    g.cyl(0.035, 0.035, 0.12, (s * 0.12, 0.0, -0.5), RUBBER, rot=(PI / 2, 0, 0), seg=10)
g.tube((0.14, 0, -0.45), (-0.14, 0, -0.45), 0.032, DARK)
g.cyl(0.12, 0.12, 0.22, (0, 0.02, 0.42), GUN, rot=(PI / 2, 0, 0), seg=20)
g.done()

br = Part('Barrels')
for i in range(3):
    a = i / 3 * 2 * PI
    br.cyl(0.032, 0.032, 1.05, (math.cos(a) * 0.065, math.sin(a) * 0.065, 0.52), BARREL, rot=(PI / 2, 0, 0), seg=10)
br.cyl(0.022, 0.022, 1.05, (0, 0, 0.52), STEEL, rot=(PI / 2, 0, 0), seg=8)
for z, rad in ((0.06, 0.11), (0.62, 0.11), (1.0, 0.115)): br.cyl(rad, rad, 0.06, (0, 0, z), GUN, rot=(PI / 2, 0, 0), seg=18)
br.done()

# ---------------- person (origin at feet; limbs at joints) ----------------
pb = Part('P_Body', 40)
pb.box((0.42, 0.2, 0.26), (0, 0.98, 0), PANTS, bevel=0.06)
pb.box((0.46, 0.56, 0.28), (0, 1.28, 0), SUIT, bevel=0.09, seg=3)
pb.box((0.5, 0.32, 0.31), (0, 1.3, 0.005), VEST, bevel=0.06)
for s in (1, -1): pb.box((0.1, 0.12, 0.05), (s * 0.12, 1.26, 0.17), VEST, bevel=0.02)
pb.box((0.36, 0.4, 0.16), (0, 1.3, -0.22), VEST, bevel=0.05)
pb.cyl(0.07, 0.08, 0.12, (0, 1.6, 0), SKIN, seg=12)
pb.sphere(0.15, (0, 1.75, 0.01), SKIN, 16, 10, scale=(0.95, 1.05, 1))
hv = pb.sphere(0.172, (0, 1.78, -0.005), SUIT, 18, 12, scale=(1, 0.92, 1.05))
for v in [v for v in hv if v.co.z < 1.735]: pb.bm.verts.remove(v)
pb.box((0.3, 0.03, 0.1), (0, 1.735, 0.16), SUIT, rot=(-0.25, 0, 0), bevel=0.012)
pb.box((0.3, 0.06, 0.05), (0, 1.82, 0.155), DARK, bevel=0.015)
for s in (1, -1): pb.cyl(0.045, 0.045, 0.04, (s * 0.07, 1.82, 0.18), GOGGLE, rot=(PI / 2, 0, 0), seg=12)
pb.done()
for side, s in (('L', 1), ('R', -1)):
    lg = Part('P_Leg' + side, 40)
    lg.cyl(0.085, 0.075, 0.46, (0, -0.22, 0), PANTS, seg=12)
    lg.box((0.13, 0.12, 0.06), (0, -0.45, 0.07), VEST, bevel=0.025)
    lg.cyl(0.07, 0.065, 0.4, (0, -0.65, 0), PANTS, seg=12)
    lg.box((0.17, 0.15, 0.3), (0, -0.85, 0.05), BOOT, bevel=0.045)
    lg.done()
    ar = Part('P_Arm' + side, 40)
    ar.sphere(0.095, (0, 0, 0), SUIT, 12, 8)
    ar.cyl(0.07, 0.064, 0.3, (0, -0.17, 0), SUIT, seg=12)
    ar.cyl(0.06, 0.055, 0.28, (0, -0.44, 0), SUIT, seg=12)
    ar.box((0.1, 0.12, 0.11), (0, -0.62, 0.01), GLOVE, bevel=0.035)
    ar.done()

# ---------------- rocks ----------------
for k in range(3):
    r = Part('Rock%d' % (k + 1), 26)
    vs = r.ico(1.0, (0, 0, 0), ROCKS[k], sub=3)
    off = Vector((k * 3.1, k * 1.7, k * 5.3))
    for v in vs:
        p = v.co.copy()
        n1 = noise.noise(p * 1.1 + off); n2 = noise.noise(p * 2.7 + off * 2)
        v.co = p * (1 + 0.28 * n1 + 0.09 * n2)
        if v.co.z < -0.25: v.co.z = -0.25 + (v.co.z + 0.25) * 0.25
        v.co.x *= 1 + 0.15 * k; v.co.z *= 0.8 - 0.06 * k
    r.done()

# ---------------- cacti ----------------
def ribcyl(p, rad, h, base, m, n=16):
    verts, faces = [], []
    rings = 6
    for j in range(rings + 1):
        y = base[1] + h * j / rings
        for i in range(n):
            a = i / n * 2 * PI; rr2 = rad * (1 - 0.13 * (0.5 + 0.5 * math.cos(8 * a)))
            verts.append((base[0] + math.cos(a) * rr2, y, base[2] + math.sin(a) * rr2))
    for j in range(rings):
        for i in range(n):
            i2 = (i + 1) % n
            faces.append((j * n + i, j * n + i2, (j + 1) * n + i2, (j + 1) * n + i))
    p.raw(verts, faces, m)
    p.sphere(rad * 0.94, (base[0], base[1] + h, base[2]), m, n, 8, scale=(1, 0.8, 1))
for k, arms in ((1, ((0.32, 1.1, 0.75), (-0.3, 1.5, 0.6))), (2, ((0.28, 0.8, 0.5),))):
    c = Part('Cactus%d' % k, 50)
    H0 = 3.0 if k == 1 else 1.9
    ribcyl(c, 0.26 if k == 1 else 0.22, H0, (0, 0, 0), CACTUS)
    for (ax, ay, ah) in arms:
        sgn = 1 if ax > 0 else -1
        c.tube((0, ay, 0), (sgn * 0.42, ay + 0.05, 0), 0.13, CACTUS, 12)
        c.sphere(0.13, (sgn * 0.42, ay + 0.05, 0), CACTUS, 12, 8)
        ribcyl(c, 0.14, ah, (sgn * 0.42, ay + 0.05, 0), CACTUS, 12)
    c.sphere(0.07, (0.05, H0 + 0.2, 0.05), SPINE, 8, 6)
    c.done()

bu = Part('Bush', 30)
for i, (x, y, z, r) in enumerate(((0, 0.35, 0, 0.5), (0.4, 0.28, 0.1, 0.38), (-0.35, 0.3, -0.12, 0.4), (0.1, 0.32, 0.38, 0.35), (-0.1, 0.55, -0.1, 0.33))):
    vs = bu.ico(r, (x, y, z), BUSH, sub=1)
    for v in vs:
        v.co += Vector((noise.noise(v.co * 3 + Vector((i, 0, 0))) * 0.08,) * 3)
bu.done()

# ---------------- props ----------------
d = Part('PropDrum', 40)
d.cyl(0.36, 0.36, 0.9, (0, 0.47, 0), DRUM, seg=22)
for y in (0.06, 0.32, 0.62, 0.9): d.cyl(0.375, 0.375, 0.04, (0, y, 0), DRUM, seg=22)
d.cyl(0.05, 0.05, 0.03, (0.18, 0.935, 0.08), STEEL, seg=8)
d.done()
d2 = Part('PropDrum2', 40)
d2.cyl(0.36, 0.36, 0.9, (0, 0.47, 0), DRUM2, seg=22)
for y in (0.06, 0.32, 0.62, 0.9): d2.cyl(0.375, 0.375, 0.04, (0, y, 0), DRUM2, seg=22)
d2.done()
cr = Part('PropCrate')
cr.box((1.1, 1.1, 1.1), (0, 0.55, 0), WOOD, bevel=0.04)
for s in (1, -1):
    for ax in ('x', 'z'):
        for t2 in (1, -1):
            if ax == 'x': cr.box((0.1, 1.12, 0.06), (t2 * 0.5, 0.55, s * 0.54), WOODD, bevel=0.01)
            else: cr.box((0.06, 1.12, 0.1), (s * 0.54, 0.55, t2 * 0.5), WOODD, bevel=0.01)
    cr.box((1.12, 0.1, 0.06), (0, 0.55, s * 0.54), WOODD, rot=(0, 0, 0.78), bevel=0.01)
cr.done()

# ---------------- target ----------------
tb = Part('TargetBase', 40)
for (x, y, z, rot) in ((-0.28, 0.1, 0, 0.1), (0.28, 0.1, 0.02, -0.08), (0, 0.27, 0, 0.0)):
    tb.box((0.55, 0.2, 0.36), (x, y, z), SAND, rot=(0, rot, 0), bevel=0.08, seg=3)
tb.done()
tp = Part('TargetPlate', 40)
tp.cyl(0.045, 0.045, 1.3, (0, 0.65, 0), CAGE, seg=10)
tp.box((0.2, 0.12, 0.06), (0, 1.3, -0.05), CAGE, bevel=0.015)
for k, (rad, m) in enumerate(((0.62, TWHITE), (0.5, TRED), (0.36, TWHITE), (0.22, TRED), (0.09, TWHITE))):
    tp.cyl(rad, rad, 0.05 if k == 0 else 0.008, (0, 1.5, 0 if k == 0 else 0.026 + k * 0.004), m, rot=(PI / 2, 0, 0), seg=32)
tp.done()

# ---------------- drone ----------------
dr = Part('DroneBody', 40)
dr.sphere(0.42, (0, 0, 0), DRONE, 20, 12, scale=(1, 0.62, 1))
dr.ring((0, 0, 0), 0.43, 0.045, (PI / 2, 0, 0), DORANGE, 20, 8)
dr.sphere(0.09, (0, -0.02, 0.38), DEYE, 10, 8)
for k in range(4):
    a = k * PI / 2 + PI / 4; ax, az = math.cos(a) * 0.7, math.sin(a) * 0.7
    dr.tube((ax * 0.45, 0.02, az * 0.45), (ax, 0.04, az), 0.035, DRONE, 8)
    dr.cyl(0.07, 0.07, 0.12, (ax, 0.05, az), DRONE, seg=12)
for s in (1, -1):
    dr.tube((s * 0.22, -0.2, 0.2), (s * 0.3, -0.42, 0.22), 0.018, CAGE, 6)
    dr.tube((s * 0.22, -0.2, -0.2), (s * 0.3, -0.42, -0.22), 0.018, CAGE, 6)
    dr.tube((s * 0.3, -0.42, 0.32), (s * 0.3, -0.42, -0.32), 0.02, CAGE, 6)
dr.done()
ro = Part('DroneRotor', 40)
ro.box((0.62, 0.012, 0.07), (0, 0, 0), PROP, rot=(0.25, 0, 0), bevel=0.005)
ro.cyl(0.04, 0.04, 0.05, (0, 0, 0), STEEL, seg=10)
ro.done()


# ---------------- Vesper GT coupe (original design) ----------------
CPAINT = mat('CoupePaint', '#8ec9ea', 0.32, 0.35)
GLASS = mat('Glass', '#18222c', 0.08, 0.3)
CAL = mat('Caliper', '#c8352b', 0.4, 0.3)
def superring(cx, yb, yt, hw, z, n=28, e=3.2):
    yc, b = (yb + yt) / 2, (yt - yb) / 2
    pts = []
    for i in range(n):
        a = i / n * 2 * PI
        c, s_ = math.cos(a), math.sin(a)
        x = hw * math.copysign(abs(c) ** (2 / e), c); y = yc + b * math.copysign(abs(s_) ** (2 / e), s_)
        pts.append((cx + x, y, z))
    return pts
def loft(p, rings, m):
    n = len(rings[0]); verts = [v for r in rings for v in r]; faces = []
    for j in range(len(rings) - 1):
        for i in range(n):
            i2 = (i + 1) % n
            faces.append((j * n + i, j * n + i2, (j + 1) * n + i2, (j + 1) * n + i))
    faces.append(tuple(range(n - 1, -1, -1))); last = (len(rings) - 1) * n; faces.append(tuple(last + i for i in range(n)))
    return p.raw(verts, faces, m)
def interp(keys, z):
    keys = sorted(keys)
    if z <= keys[0][0]: return keys[0][1:]
    if z >= keys[-1][0]: return keys[-1][1:]
    for a, b in zip(keys, keys[1:]):
        if a[0] <= z <= b[0]:
            t = (z - a[0]) / (b[0] - a[0]); t = t * t * (3 - 2 * t)
            return tuple(av + (bv - av) * t for av, bv in zip(a[1:], b[1:]))
WZ, WR, WY = 1.25, 0.45, -0.15   # axle z, arch radius, wheel centre height
cb = Part('CoupeBody', 34)
# body stations: (z, half width, bottom, top)
BK = [(-2.12, 0.72, -0.22, 0.16), (-2.0, 0.84, -0.28, 0.25), (-1.7, 0.92, -0.3, 0.3), (-1.2, 0.93, -0.3, 0.29), (-0.6, 0.88, -0.3, 0.26),
      (0.2, 0.87, -0.3, 0.25), (0.7, 0.88, -0.3, 0.22), (1.2, 0.89, -0.3, 0.16), (1.7, 0.86, -0.29, 0.1), (2.0, 0.76, -0.27, 0.03), (2.16, 0.56, -0.22, -0.04)]
rings = []
z = -2.12
while z <= 2.16 + 1e-6:
    hw, yb, yt = interp(BK, z)
    for az in (WZ, -WZ):
        dz = z - az
        if abs(dz) < WR: yb = max(yb, WY + math.sqrt(WR * WR - dz * dz) * 0.92)
    rings.append(superring(0, yb, yt, hw, z)); z += 0.06
loft(cb, rings, CPAINT)
for az in (WZ, -WZ): cb.box((1.1, 0.34, 0.95), (0, -0.1, az), DARK, bevel=0.05)
cb.box((1.5, 0.08, 3.6), (0, -0.28, 0), DARK, bevel=0.03)
# glass cabin + painted roof
CK = [(-1.02, 0.66, 0.30), (-0.85, 0.64, 0.58), (-0.5, 0.62, 0.68), (-0.1, 0.62, 0.70), (0.2, 0.64, 0.64), (0.62, 0.72, 0.27)]
crings = []
z = -1.02
while z <= 0.62 + 1e-6:
    hw, yt = interp([(k[0], k[1], k[2]) for k in CK], z)
    crings.append(superring(0, 0.18, yt, hw, z, 24, 3.6)); z += 0.05
loft(cb, crings, GLASS)
cb.box((1.08, 0.045, 0.78), (0, 0.705, -0.32), CPAINT, bevel=0.02)
for s in (1, -1):
    cb.box((0.03, 0.3, 0.02), (s * 0.885, 0.0, -0.15), DARK)
    cb.box((0.06, 0.16, 0.42), (s * 0.9, 0.02, -0.78), DARK, bevel=0.02)
    for k in range(3): cb.box((0.02, 0.02, 0.38), (s * 0.935, -0.03 + k * 0.05, -0.78), STEEL)
    cb.tube((s * 0.66, 0.3, 0.48), (s * 0.84, 0.34, 0.5), 0.018, DARK, 6)
    cb.box((0.13, 0.08, 0.1), (s * 0.88, 0.35, 0.5), CPAINT, bevel=0.03)
    cb.box((0.3, 0.045, 0.06), (s * 0.55, 0.05, 2.02), LAMP, rot=(0, s * 0.35, 0), bevel=0.012)
    cb.box((0.32, 0.07, 0.07), (s * 0.55, 0.05, 2.0), DARK, rot=(0, s * 0.35, 0), bevel=0.015)
cb.box((0.95, 0.16, 0.08), (0, -0.16, 2.08), DARK, bevel=0.04)
for k in range(4): cb.box((0.9, 0.012, 0.02), (0, -0.21 + k * 0.035, 2.12), STEEL)
cb.box((1.4, 0.06, 0.04), (0, 0.13, -2.1), TAIL, bevel=0.012)
cb.box((1.2, 0.12, 0.12), (0, -0.22, -2.04), DARK, bevel=0.03)
for x in (-0.12, 0.12): cb.cyl(0.05, 0.05, 0.16, (x, -0.2, -2.08), STEEL, rot=(PI / 2, 0, 0), seg=14)
for k in range(5): cb.box((0.7, 0.012, 0.05), (0, 0.305, -1.35 - k * 0.1), DARK)
for s in (1, -1): cb.box((0.05, 0.26, 0.12), (s * 0.55, 0.42, -1.78), DARK, rot=(-0.2, 0, 0), bevel=0.015)
cb.box((1.55, 0.04, 0.3), (0, 0.56, -1.82), DARK, rot=(0.08, 0, 0), bevel=0.015)
for s in (1, -1): cb.box((0.02, 0.14, 0.34), (s * 0.78, 0.55, -1.82), DARK)
cb.done()
cw = Part('CoupeWheel', 40)
cprof = [(-0.13, 0.25), (-0.135, 0.29), (-0.125, 0.33), (-0.1, 0.345), (0.1, 0.345), (0.125, 0.33), (0.135, 0.29), (0.13, 0.25), (0.0, 0.245)]
cw.revolve(cprof, RUBBER, 36)
cw.cyl(0.25, 0.25, 0.2, (0, 0, 0), RIM, rot=(0, 0, PI / 2), seg=28)
cw.cyl(0.2, 0.2, 0.22, (0, 0, 0), DARK, rot=(0, 0, PI / 2), seg=24)
for i in range(5):
    a = i / 5 * 2 * PI
    cw.box((0.06, 0.2, 0.05), (0.09, 0.11 * math.cos(a), 0.11 * math.sin(a)), RIM, rot=(a, 0, 0), bevel=0.012)
    cw.box((0.06, 0.2, 0.05), (-0.09, 0.11 * math.cos(a), 0.11 * math.sin(a)), RIM, rot=(a, 0, 0), bevel=0.012)
cw.cyl(0.05, 0.05, 0.23, (0, 0, 0), STEEL, rot=(0, 0, PI / 2), seg=12)
cw.cyl(0.17, 0.17, 0.02, (0, 0, 0), STEEL, rot=(0, 0, PI / 2), seg=24)
cw.box((0.05, 0.1, 0.12), (0, 0.16, 0.04), CAL, bevel=0.015)
cw.done()

bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_apply=True, export_yup=True, export_materials='EXPORT')
print('EXPORTED', OUT, [o.name for o in bpy.data.objects])
