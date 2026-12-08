"""assetlib - своя библиотека ассетов Сенешаля (с 05.12.2026).
Строит ассеты в отдельной сцене LIB_build, помечает их как ассеты и пишет
в C:\Seneshal\Assets\seneshal_assets.blend (текстуры - в C:\Seneshal\Assets\textures).
UV везде в метрах: U - поперёк (по окружности), V - вдоль длины детали.
Атрибут граней piece_rnd (0..1) - случайный сдвиг и тон каждой детали в материале.
"""
import bpy, bmesh, math, random, os
from mathutils import Vector, Matrix, noise

LIB_DIR = r"C:\Seneshal\Assets"
LIB_FILE = os.path.join(LIB_DIR, "seneshal_assets.blend")
TEX_DIR = os.path.join(LIB_DIR, "textures")
SCENE = "LIB_build"
CATS = {
    "Реквизит/Хозяйство": "6f1d1c3e-0a51-4c8e-9d3a-5a1e00000001",
    "Реквизит/Стройка": "6f1d1c3e-0a51-4c8e-9d3a-5a1e00000002",
    "Реквизит/Порядок и власть": "6f1d1c3e-0a51-4c8e-9d3a-5a1e00000003",
    "Реквизит/Ворота и дорога": "6f1d1c3e-0a51-4c8e-9d3a-5a1e00000004",
    "Реквизит/Мелочь": "6f1d1c3e-0a51-4c8e-9d3a-5a1e00000005",
}

# ---------------- сцена ----------------
def build_scene():
    sc = bpy.data.scenes.get(SCENE)
    if sc is None:
        main = bpy.data.scenes[0] if bpy.context.window is None else bpy.context.window.scene
        sc = bpy.data.scenes.new(SCENE)
        sc.world = main.world
        sc.render.engine = 'CYCLES'
        sc.cycles.device = main.cycles.device
        sc.view_settings.view_transform = main.view_settings.view_transform
        sc.view_settings.look = main.view_settings.look
    return sc

def new_coll(name, sc):
    old = bpy.data.collections.get(name)
    if old:
        for o in list(old.all_objects):
            d = o.data
            bpy.data.objects.remove(o)
            if isinstance(d, bpy.types.Mesh) and d.users == 0:
                bpy.data.meshes.remove(d)
        bpy.data.collections.remove(old)
    c = bpy.data.collections.new(name)
    sc.collection.children.link(c)
    return c

# ---------------- сетка ----------------
class MB:
    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.verify()
        self.rl = self.bm.faces.layers.float.new("piece_rnd")
        self.rr = self.bm.faces.layers.float.new("piece_r"); self.cur_r = 0.0
    def face(self, vs, uvs, mi=0, rnd=0.0, smooth=False):
        try:
            f = self.bm.faces.new(vs)
        except ValueError:
            return None
        f.material_index = mi; f.smooth = smooth; f[self.rl] = rnd; f[self.rr] = self.cur_r
        for l, u in zip(f.loops, uvs):
            l[self.uv].uv = u
        return f
    def obj(self, name, mats, coll, bevel=0.0, recalc=True):
        if not name.startswith("lib_"): name = "lib_" + name
        if recalc:
            bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me); self.bm.free()
        for m in mats:
            me.materials.append(m)
        o = bpy.data.objects.new(name, me)
        coll.objects.link(o)
        if bevel > 0:
            b = o.modifiers.new("bevel", 'BEVEL'); b.width = bevel; b.segments = 2
            b.limit_method = 'ANGLE'; b.angle_limit = math.radians(65); b.harden_normals = False
        return o

def _perp(t):
    a = Vector((0, 0, 1)) if abs(t.z) < 0.95 else Vector((1, 0, 0))
    n = t.cross(a); n.normalize(); return n

def tube(mb, pts, r, segs=8, mi=0, cap=True, rnd=None, smooth=True, jitter=0.0, seed=0.0):
    """труба по точкам; r - число или функция от доли длины t (0..1)"""
    pts = [Vector(p) for p in pts]; n = len(pts)
    acc = [0.0]
    for i in range(1, n):
        acc.append(acc[-1] + (pts[i] - pts[i - 1]).length)
    L = acc[-1] or 1e-6
    rnd = random.random() if rnd is None else rnd
    ou, ov = rnd * 3.7, rnd * 11.3
    nrm = _perp((pts[1] - pts[0]).normalized())
    rings = []
    for i in range(n):
        if i == 0: t = pts[1] - pts[0]
        elif i == n - 1: t = pts[-1] - pts[-2]
        else: t = pts[i + 1] - pts[i - 1]
        t.normalize()
        nrm = nrm - t * nrm.dot(t); nrm.normalize(); b = t.cross(nrm)
        rr = r(acc[i] / L) if callable(r) else r
        ring = []
        for k in range(segs):
            a = 2 * math.pi * k / segs
            jj = 1.0 + (jitter * noise.noise(Vector((math.cos(a) * 1.3 + seed, math.sin(a) * 1.3, acc[i] * 4.0))) if jitter else 0.0)
            ring.append(mb.bm.verts.new(pts[i] + (nrm * math.cos(a) + b * math.sin(a)) * rr * jj))
        rings.append((ring, rr))
    for i in range(n - 1):
        (r0, rr0), (r1, rr1) = rings[i], rings[i + 1]
        c0 = 2 * math.pi * rr0
        for k in range(segs):
            k2 = (k + 1) % segs
            u0 = ou + k / segs * c0; u1 = ou + (k + 1) / segs * c0
            mb.face((r0[k], r0[k2], r1[k2], r1[k]),
                    ((u0, ov + acc[i]), (u1, ov + acc[i]), (u1, ov + acc[i + 1]), (u0, ov + acc[i + 1])), mi, rnd, smooth)
    if cap:
        for idx in (0, n - 1):
            ring, rr = rings[idx]
            mb.face(ring, [(ou + rr * math.cos(2 * math.pi * k / segs), ov + rr * math.sin(2 * math.pi * k / segs)) for k in range(segs)], mi, rnd, False)
    return rings

def beam(mb, a, b, w, h, mi=0, up=(0, 0, 1), rnd=None):
    """брус прямоугольного сечения w (поперёк, вдоль side) x h (вдоль up)"""
    a = Vector(a); b = Vector(b); t = b - a; L = t.length; t.normalize()
    s = t.cross(Vector(up))
    if s.length < 1e-4: s = _perp(t)
    s.normalize(); u = s.cross(t)
    rnd = random.random() if rnd is None else rnd
    ou, ov = rnd * 3.7, rnd * 11.3
    hw, hh = w / 2, h / 2
    cs = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
    v0 = [mb.bm.verts.new(a + s * x + u * y) for x, y in cs]
    v1 = [mb.bm.verts.new(b + s * x + u * y) for x, y in cs]
    off = [0, w, w + h, 2 * w + h, 2 * w + 2 * h]
    for k in range(4):
        k2 = (k + 1) % 4
        mb.face((v0[k], v0[k2], v1[k2], v1[k]),
                ((ou + off[k], ov), (ou + off[k + 1], ov), (ou + off[k + 1], ov + L), (ou + off[k], ov + L)), mi, rnd)
    mb.face(list(reversed(v0)), [(ou, ov), (ou, ov + h), (ou + w, ov + h), (ou + w, ov)], mi, rnd)
    mb.face(v1, [(ou, ov), (ou + w, ov), (ou + w, ov + h), (ou, ov + h)], mi, rnd)

def helix(mb, center, axis, radius, length, turns, r_rope, mi=0, segs=6, start=0.0):
    """обмотка верёвкой вокруг оси"""
    c = Vector(center); ax = Vector(axis).normalized(); p = _perp(ax); q = ax.cross(p)
    n = max(8, int(turns * 14))
    pts = []
    for i in range(n + 1):
        f = i / n; a = start + f * turns * 2 * math.pi
        pts.append(c + ax * (f - 0.5) * length + (p * math.cos(a) + q * math.sin(a)) * radius)
    tube(mb, pts, r_rope, segs, mi, cap=True, rnd=random.random())
    return pts

def stone(mb, center, size, rotz, mi=0, rough=0.22, roundness=0.35, cuts=3, rot=None, smooth=True):
    """бутовый или тёсаный камень: деформированный куб"""
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.subdivide_edges(tmp, edges=tmp.edges[:], cuts=cuts, use_grid_fill=True)
    sx, sy, sz = size; R = (rot if rot is not None else Matrix.Rotation(rotz, 3, 'Z')); c = Vector(center)
    rnd = random.random(); off = Vector((rnd * 37.1, rnd * 21.7, rnd * 13.3)); m = min(sx, sy, sz)
    for v in tmp.verts:
        p = v.co.copy()
        linf = max(abs(p.x), abs(p.y), abs(p.z)); l2 = p.length
        if l2 > 0: p = p * ((linf / l2) ** roundness)
        q = Vector((p.x * sx, p.y * sy, p.z * sz))
        d = (noise.noise(p * 2.0 + off) + 0.3 * noise.noise(p * 5.5 + off)) * rough * m
        nn = Vector((p.x / sx, p.y / sy, p.z / sz))
        if nn.length > 0: nn.normalize()
        v.co = c + R @ (q + nn * d)
    vm = {v: mb.bm.verts.new(v.co) for v in tmp.verts}
    for f in tmp.faces:
        vs = [vm[v] for v in f.verts]
        mb.face(vs, [(vv.co.x, vv.co.y) for vv in vs], mi, rnd, smooth)
    tmp.free()

def bucket(mb, base, mi_wood, mi_iron, h=0.30, r0=0.145, r1=0.17, tilt=None, handle_up=True):
    """деревянное ведро на обручах; base - центр дна"""
    random.seed(int(base[0] * 100 + base[1] * 37))
    T = (tilt or Matrix.Identity(3)); B = Vector(base)
    rnd = random.random(); segs = 18; th = 0.012
    def P(x, y, z): return B + T @ Vector((x, y, z))
    outer = [[P(math.cos(2 * math.pi * k / segs) * (r0 + (r1 - r0) * z / h), math.sin(2 * math.pi * k / segs) * (r0 + (r1 - r0) * z / h), z) for k in range(segs)] for z in (0.0, h)]
    inner = [[P(math.cos(2 * math.pi * k / segs) * (r0 - th + (r1 - r0) * z / h), math.sin(2 * math.pi * k / segs) * (r0 - th + (r1 - r0) * z / h), z) for k in range(segs)] for z in (0.03, h)]
    vo = [[mb.bm.verts.new(p) for p in ring] for ring in outer]
    vi = [[mb.bm.verts.new(p) for p in ring] for ring in inner]
    c = 2 * math.pi * r1
    for k in range(segs):
        k2 = (k + 1) % segs; u0 = k / segs * c; u1 = (k + 1) / segs * c
        mb.face((vo[0][k], vo[0][k2], vo[1][k2], vo[1][k]), ((u0, 0), (u1, 0), (u1, h), (u0, h)), mi_wood, rnd, True)
        mb.face((vi[0][k2], vi[0][k], vi[1][k], vi[1][k2]), ((u1, 0), (u0, 0), (u0, h), (u1, h)), mi_wood, rnd, True)
        mb.face((vo[1][k], vo[1][k2], vi[1][k2], vi[1][k]), ((u0, 0), (u1, 0), (u1, th), (u0, th)), mi_wood, rnd, False)
    mb.face(list(reversed(vo[0])), [(r1 * math.cos(2 * math.pi * k / segs), r1 * math.sin(2 * math.pi * k / segs)) for k in range(segs)], mi_wood, rnd)
    mb.face(vi[0], [(r1 * math.cos(2 * math.pi * k / segs), r1 * math.sin(2 * math.pi * k / segs)) for k in range(segs)], mi_wood, rnd)
    for zz in (0.05, h - 0.05):
        rr = r0 + (r1 - r0) * zz / h + 0.004
        tube(mb, [P(math.cos(2 * math.pi * k / 24) * rr, math.sin(2 * math.pi * k / 24) * rr, zz) for k in range(25)], 0.0045, 4, mi_iron, cap=False, smooth=True)
    hz = h + (0.13 if handle_up else 0.0)
    pts = [P(math.cos(math.pi * i / 10) * (r1 + 0.008), 0, h - 0.02 + (hz - h + 0.02) * math.sin(math.pi * i / 10)) for i in range(11)]
    tube(mb, pts, 0.005, 5, mi_iron, cap=True)
    return P(0, 0, hz)

# ---------------- материалы ----------------
def _img(folder, key):
    d = os.path.join(TEX_DIR, folder)
    for fn in os.listdir(d):
        if key.lower() in fn.lower():
            return bpy.data.images.load(os.path.join(d, fn), check_existing=True)
    return None

def _mean(img):
    import numpy as np
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32); img.pixels.foreach_get(a)
    a = a.reshape(-1, 4)[::97, :3]
    if img.colorspace_settings.name.lower().startswith('srgb'):
        a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    return a.mean(axis=0)

_MEANS = {}
def img_mat(name, folder, target, size_m=1.0, coord='UV', box_blend=0.3, nor=1.0, rough_mul=1.0,
            hue_var=0.02, val_var=0.25, sat=1.0, rebuild=False):
    """фото-материал: цвет подогнан к target (линейный RGB среднего), сдвиг и тон по piece_rnd"""
    m = bpy.data.materials.get(name)
    if m and not rebuild: return m
    if m is None: m = bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    N = lambda t, x, y: (lambda n: (setattr(n, "location", (x, y)), n)[1])(nt.nodes.new(t))
    out = N("ShaderNodeOutputMaterial", 900, 0); bs = N("ShaderNodeBsdfPrincipled", 600, 0); L(bs.outputs[0], out.inputs[0])
    at = N("ShaderNodeAttribute", -1200, -300); at.attribute_type = 'GEOMETRY'; at.attribute_name = "piece_rnd"
    if coord == 'UV':
        co = N("ShaderNodeUVMap", -1200, 0).outputs[0]
    else:
        co = N("ShaderNodeTexCoord", -1200, 0).outputs["Object"]
    sh = N("ShaderNodeVectorMath", -1000, 0); sh.operation = 'MULTIPLY_ADD'
    L(co, sh.inputs[0]); sh.inputs[1].default_value = (1, 1, 1)
    cmb = N("ShaderNodeCombineXYZ", -1150, -150)
    m1 = N("ShaderNodeMath", -1300, -150); m1.operation = 'MULTIPLY'; m1.inputs[1].default_value = 7.31; L(at.outputs["Fac"], m1.inputs[0])
    m2 = N("ShaderNodeMath", -1300, -250); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = 3.17; L(at.outputs["Fac"], m2.inputs[0])
    L(m1.outputs[0], cmb.inputs[0]); L(m2.outputs[0], cmb.inputs[1]); L(cmb.outputs[0], sh.inputs[2])
    mp = N("ShaderNodeMapping", -850, 0)
    su, sv = (size_m if isinstance(size_m, (tuple, list)) else (size_m, size_m))
    mp.inputs["Scale"].default_value = (1.0 / su, 1.0 / sv, 1.0 / su); L(sh.outputs[0], mp.inputs[0])
    def tex(key, x, y, non_color):
        im = _img(folder, key)
        if im is None: return None
        if non_color: im.colorspace_settings.name = 'Non-Color'
        n = N("ShaderNodeTexImage", x, y); n.image = im
        if coord != 'UV': n.projection = 'BOX'; n.projection_blend = box_blend
        L(mp.outputs[0], n.inputs[0]); return n
    dif = tex("diff", -600, 200, False); rgh = tex("rough", -600, -100, True); nrm = tex("nor_gl", -600, -400, True)
    if dif.image.name not in _MEANS: _MEANS[dif.image.name] = _mean(dif.image)
    mean = _MEANS[dif.image.name]
    lum = 0.2126 * float(mean[0]) + 0.7152 * float(mean[1]) + 0.0722 * float(mean[2])
    eff = [lum + sat * (float(mean[i]) - lum) for i in range(3)]   # среднее после насыщенности
    k = [target[i] / max(1e-4, eff[i]) for i in range(3)]
    hs = N("ShaderNodeHueSaturation", -300, 200); hs.inputs["Saturation"].default_value = sat; L(dif.outputs[0], hs.inputs["Color"])
    # тон детали: value 1 +- val_var, hue +- hue_var
    mv = N("ShaderNodeMapRange", -600, 450); mv.inputs[3].default_value = 1 - val_var; mv.inputs[4].default_value = 1 + val_var; L(at.outputs["Fac"], mv.inputs[0]); L(mv.outputs[0], hs.inputs["Value"])
    mh = N("ShaderNodeMapRange", -600, 650); mh.inputs[3].default_value = 0.5 - hue_var; mh.inputs[4].default_value = 0.5 + hue_var; L(at.outputs["Fac"], mh.inputs[0]); L(mh.outputs[0], hs.inputs["Hue"])
    mul = N("ShaderNodeMix", 0, 200); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1.0
    L(hs.outputs[0], mul.inputs[6]); mul.inputs[7].default_value = (k[0], k[1], k[2], 1)
    L(mul.outputs[2], bs.inputs["Base Color"])
    rm = N("ShaderNodeMath", -300, -100); rm.operation = 'MULTIPLY'; rm.inputs[1].default_value = rough_mul; rm.use_clamp = True
    L(rgh.outputs[0], rm.inputs[0]); L(rm.outputs[0], bs.inputs["Roughness"])
    nm = N("ShaderNodeNormalMap", -300, -400); nm.inputs["Strength"].default_value = nor; L(nrm.outputs[0], nm.inputs["Color"]); L(nm.outputs[0], bs.inputs["Normal"])
    if coord != 'UV':
        nm.space = 'OBJECT' if False else 'TANGENT'
    return m

def proc_mat(name, kind, rebuild=False):
    m = bpy.data.materials.get(name)
    if m and not rebuild: return m
    if m is None: m = bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    N = lambda t: nt.nodes.new(t)
    out = N("ShaderNodeOutputMaterial"); bs = N("ShaderNodeBsdfPrincipled"); L(bs.outputs[0], out.inputs[0])
    if kind == "rope":
        uv = N("ShaderNodeUVMap"); wv = N("ShaderNodeTexWave"); wv.wave_type = 'BANDS'; wv.bands_direction = 'DIAGONAL'
        wv.inputs["Scale"].default_value = 140.0; wv.inputs["Distortion"].default_value = 2.0; L(uv.outputs[0], wv.inputs[0])
        ns = N("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 60.0; L(uv.outputs[0], ns.inputs[0])
        cr = N("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.13, 0.10, 0.065, 1); cr.color_ramp.elements[1].color = (0.30, 0.25, 0.17, 1)
        mx = N("ShaderNodeMath"); mx.operation = 'MULTIPLY'; L(wv.outputs["Fac"], mx.inputs[0]); L(ns.outputs["Fac"], mx.inputs[1])
        L(mx.outputs[0], cr.inputs[0]); L(cr.outputs[0], bs.inputs["Base Color"])
        bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = 0.004; L(wv.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
        bs.inputs["Roughness"].default_value = 0.95
    elif kind == "iron":
        tc = N("ShaderNodeTexCoord"); ns = N("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 35.0; ns.inputs["Detail"].default_value = 8
        L(tc.outputs["Object"], ns.inputs[0])
        cr = N("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = 0.45; cr.color_ramp.elements[1].position = 0.7
        cr.color_ramp.elements[0].color = (0.028, 0.025, 0.022, 1); cr.color_ramp.elements[1].color = (0.16, 0.065, 0.025, 1)
        L(ns.outputs["Fac"], cr.inputs[0]); L(cr.outputs[0], bs.inputs["Base Color"])
        mr = N("ShaderNodeMapRange"); mr.inputs[3].default_value = 0.65; mr.inputs[4].default_value = 0.1; L(ns.outputs["Fac"], mr.inputs[0]); L(mr.outputs[0], bs.inputs["Metallic"])
        bs.inputs["Roughness"].default_value = 0.72
        bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.3; bp.inputs["Distance"].default_value = 0.002; L(ns.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
    elif kind == "mortar":
        tc = N("ShaderNodeTexCoord"); ns = N("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 18.0; ns.inputs["Detail"].default_value = 10
        L(tc.outputs["Object"], ns.inputs[0])
        cr = N("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.09, 0.085, 0.07, 1); cr.color_ramp.elements[1].color = (0.2, 0.185, 0.16, 1)
        L(ns.outputs["Fac"], cr.inputs[0]); L(cr.outputs[0], bs.inputs["Base Color"])
        bs.inputs["Roughness"].default_value = 0.95
        bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.5; bp.inputs["Distance"].default_value = 0.01; L(ns.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
    elif kind == "split":
        # колотая поверхность: волокна вдоль V, свежее (рыжевато-светлое) или выветренное (серое) по piece_rnd
        uv = N("ShaderNodeUVMap"); at = N("ShaderNodeAttribute"); at.attribute_type = 'GEOMETRY'; at.attribute_name = "piece_rnd"
        sep = N("ShaderNodeSeparateXYZ"); L(uv.outputs[0], sep.inputs[0])
        cmb = N("ShaderNodeCombineXYZ")
        mu = N("ShaderNodeMath"); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 70.0; L(sep.outputs[0], mu.inputs[0]); L(mu.outputs[0], cmb.inputs[0])
        mv = N("ShaderNodeMath"); mv.operation = 'MULTIPLY'; mv.inputs[1].default_value = 2.5; L(sep.outputs[1], mv.inputs[0]); L(mv.outputs[0], cmb.inputs[1])
        ad = N("ShaderNodeMath"); ad.operation = 'MULTIPLY'; ad.inputs[1].default_value = 17.0; L(at.outputs["Fac"], ad.inputs[0]); L(ad.outputs[0], cmb.inputs[2])
        fib = N("ShaderNodeTexNoise"); fib.inputs["Scale"].default_value = 1.0; fib.inputs["Detail"].default_value = 12; fib.inputs["Roughness"].default_value = 0.65; L(cmb.outputs[0], fib.inputs[0])
        big = N("ShaderNodeTexNoise"); big.inputs["Scale"].default_value = 9.0; big.inputs["Detail"].default_value = 4; L(uv.outputs[0], big.inputs[0])
        fresh = N("ShaderNodeValToRGB"); fresh.color_ramp.elements[0].color = (0.20, 0.11, 0.045, 1); fresh.color_ramp.elements[1].color = (0.46, 0.30, 0.15, 1)
        aged = N("ShaderNodeValToRGB"); aged.color_ramp.elements[0].color = (0.09, 0.08, 0.065, 1); aged.color_ramp.elements[1].color = (0.27, 0.24, 0.19, 1)
        mx = N("ShaderNodeMix"); mx.data_type = 'FLOAT'; mx.inputs[0].default_value = 0.35; L(fib.outputs["Fac"], mx.inputs[2]); L(big.outputs["Fac"], mx.inputs[3])
        L(mx.outputs[0], fresh.inputs[0]); L(mx.outputs[0], aged.inputs[0])
        sw = N("ShaderNodeMapRange"); sw.inputs[1].default_value = 0.55; sw.inputs[2].default_value = 0.75; L(at.outputs["Fac"], sw.inputs[0])
        col = N("ShaderNodeMix"); col.data_type = 'RGBA'; L(sw.outputs[0], col.inputs[0]); L(fresh.outputs[0], col.inputs[6]); L(aged.outputs[0], col.inputs[7])
        L(col.outputs[2], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.85
        bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.7; bp.inputs["Distance"].default_value = 0.006; L(fib.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
    elif kind == "end":
        # торец: годовые кольца вокруг сердцевины (UV торца = координаты от сердцевины, м), кора по краю (piece_r)
        uv = N("ShaderNodeUVMap"); at = N("ShaderNodeAttribute"); at.attribute_type = 'GEOMETRY'; at.attribute_name = "piece_rnd"
        ar = N("ShaderNodeAttribute"); ar.attribute_type = 'GEOMETRY'; ar.attribute_name = "piece_r"
        ln = N("ShaderNodeVectorMath"); ln.operation = 'LENGTH'; L(uv.outputs[0], ln.inputs[0])
        wn = N("ShaderNodeTexNoise"); wn.inputs["Scale"].default_value = 12.0; wn.inputs["Detail"].default_value = 6; L(uv.outputs[0], wn.inputs[0])
        d2 = N("ShaderNodeMath"); d2.operation = 'MULTIPLY_ADD'; d2.inputs[1].default_value = 0.016; L(wn.outputs["Fac"], d2.inputs[0]); L(ln.outputs["Value"], d2.inputs[2])
        rf = N("ShaderNodeMath"); rf.operation = 'MULTIPLY'; rf.inputs[1].default_value = 2 * 3.14159 * 220.0; L(d2.outputs[0], rf.inputs[0])
        sn = N("ShaderNodeMath"); sn.operation = 'SINE'; L(rf.outputs[0], sn.inputs[0])
        rg = N("ShaderNodeMapRange"); rg.inputs[1].default_value = 0.3; rg.inputs[2].default_value = 1.0; L(sn.outputs[0], rg.inputs[0])
        fresh = N("ShaderNodeValToRGB"); fresh.color_ramp.elements[0].color = (0.42, 0.27, 0.13, 1); fresh.color_ramp.elements[1].color = (0.25, 0.14, 0.06, 1)
        aged = N("ShaderNodeValToRGB"); aged.color_ramp.elements[0].color = (0.125, 0.108, 0.088, 1); aged.color_ramp.elements[1].color = (0.088, 0.075, 0.06, 1)
        L(rg.outputs[0], fresh.inputs[0]); L(rg.outputs[0], aged.inputs[0])
        sw = N("ShaderNodeMapRange"); sw.inputs[1].default_value = 0.55; sw.inputs[2].default_value = 0.75; L(at.outputs["Fac"], sw.inputs[0])
        col = N("ShaderNodeMix"); col.data_type = 'RGBA'; L(sw.outputs[0], col.inputs[0]); L(fresh.outputs[0], col.inputs[6]); L(aged.outputs[0], col.inputs[7])
        # тёмное ядро и кора по краю
        hr = N("ShaderNodeMapRange"); hr.inputs[1].default_value = 0.015; hr.inputs[2].default_value = 0.045; L(ln.outputs["Value"], hr.inputs[0])
        core = N("ShaderNodeMix"); core.data_type = 'RGBA'; L(hr.outputs[0], core.inputs[0]); core.inputs[6].default_value = (0.1, 0.065, 0.04, 1); L(col.outputs[2], core.inputs[7])
        bt = N("ShaderNodeMath"); bt.operation = 'SUBTRACT'; bt.inputs[1].default_value = 0.012; L(ar.outputs["Fac"], bt.inputs[0])
        bk = N("ShaderNodeMath"); bk.operation = 'GREATER_THAN'; L(d2.outputs[0], bk.inputs[0]); L(bt.outputs[0], bk.inputs[1])
        fin = N("ShaderNodeMix"); fin.data_type = 'RGBA'; L(bk.outputs[0], fin.inputs[0]); L(core.outputs[2], fin.inputs[6]); fin.inputs[7].default_value = (0.05, 0.04, 0.03, 1)
        L(fin.outputs[2], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.9
        # трещины-радиусы
        sp = N("ShaderNodeTexNoise"); sp.inputs["Scale"].default_value = 140.0; L(uv.outputs[0], sp.inputs[0])
        hb = N("ShaderNodeMath"); hb.operation = 'MULTIPLY_ADD'; L(sp.outputs["Fac"], hb.inputs[0]); hb.inputs[1].default_value = 1.5; L(sn.outputs[0], hb.inputs[2])
        bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.5; bp.inputs["Distance"].default_value = 0.003; L(hb.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
    elif kind == "water":
        bs.inputs["Base Color"].default_value = (0.006, 0.009, 0.008, 1); bs.inputs["Roughness"].default_value = 0.04
    elif kind == "straw_hair":
        hi = N("ShaderNodeHairInfo"); cr = N("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].color = (0.08, 0.065, 0.04, 1); cr.color_ramp.elements[1].color = (0.30, 0.24, 0.13, 1)
        L(hi.outputs["Random"], cr.inputs[0]); L(cr.outputs[0], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.7
    return m

def mats(rebuild=False):
    M = {}
    M["stone"] = img_mat("lib_stone_rubble", "rock_face_03", (0.235, 0.2, 0.158), 1.2, coord='OBJECT', nor=1.0, val_var=0.28, hue_var=0.015, sat=0.55, rebuild=rebuild)
    M["timber"] = img_mat("lib_timber_grey", "wood_planks_grey", (0.135, 0.118, 0.096), 1.5, nor=0.8, val_var=0.2, sat=1.2, rebuild=rebuild)
    M["oak"] = img_mat("lib_timber_dark", "wood_planks_grey", (0.10, 0.078, 0.058), 1.5, nor=0.8, val_var=0.15, sat=1.4, rebuild=rebuild)
    M["bark"] = img_mat("lib_bark", "tree_bark_03", (0.10, 0.085, 0.068), 0.5, nor=0.7, val_var=0.25, rebuild=rebuild)
    M["rod"] = img_mat("lib_rod_bark", "tree_bark_03", (0.075, 0.056, 0.04), 0.3, nor=0.5, val_var=0.3, hue_var=0.02, sat=0.55, rebuild=rebuild)
    M["straw"] = img_mat("lib_straw", "reed_roof_04", (0.27, 0.215, 0.13), (1.6, 5.4), nor=1.0, val_var=0.1, sat=1.0, rebuild=rebuild)
    M["split"] = proc_mat("lib_firewood_split", "split", rebuild)
    M["end"] = proc_mat("lib_firewood_end", "end", rebuild)
    M["rope"] = proc_mat("lib_rope", "rope", rebuild)
    M["iron"] = proc_mat("lib_iron", "iron", rebuild)
    M["mortar"] = proc_mat("lib_mortar", "mortar", rebuild)
    M["water"] = proc_mat("lib_water", "water", rebuild)
    M["hair"] = proc_mat("lib_straw_hair", "straw_hair", rebuild)
    return M


# ================= АССЕТЫ =================
def well(sc):
    """колодец: бутовое кольцо, вал с воротом, двускатная крыша, ведро на верёвке и ведро у края"""
    random.seed(11)
    c = new_coll("lib_well", sc); M = mats()
    # --- кладка кольца
    mb = MB(); r_in, r_out = 0.50, 0.80; rm = (r_in + r_out) / 2; th = r_out - r_in
    z = -0.30; top = 0.84
    while z < top - 0.05:
        h = random.uniform(0.11, 0.24)
        if top - (z + h) < 0.08: h = top - z
        a = random.uniform(0, 2 * math.pi); a_end = a + 2 * math.pi
        while a < a_end - 0.02:
            arc = random.uniform(0.16, 0.48) if random.random() < 0.8 else random.uniform(0.09, 0.14); da = arc / rm
            if a_end - (a + da) < 0.1 / rm: da = a_end - a
            am = a + da / 2; rr = rm + 0.02 + random.uniform(-0.012, 0.012)
            tilt = Matrix.Rotation(am + math.pi / 2, 3, 'Z') @ Matrix.Rotation(random.uniform(-0.12, 0.12), 3, 'Y') @ Matrix.Rotation(random.uniform(-0.05, 0.05), 3, 'X')
            stone(mb, (math.cos(am) * rr, math.sin(am) * rr, z + h / 2 + random.uniform(-0.012, 0.012)),
                  (da * rm * random.uniform(1.0, 1.08), th * random.uniform(1.0, 1.12), h * random.uniform(1.0, 1.1)), 0, 0,
                  rough=0.26, roundness=0.18, rot=tilt)
            a += da
        z += h
    # венец - плиты
    a = 0.3; a_end = a + 2 * math.pi
    while a < a_end - 0.02:
        arc = random.uniform(0.42, 0.62); da = arc / rm
        if a_end - (a + da) < 0.25 / rm: da = a_end - a
        am = a + da / 2; rr = rm + 0.015
        stone(mb, (math.cos(am) * rr, math.sin(am) * rr, top + 0.055), (da * rm * 0.95, th + 0.09, 0.11 * random.uniform(0.9, 1.1)),
              am + math.pi / 2, 0, rough=0.12, roundness=0.25)
        a += da
    # шахта ниже кольца (видно сверху)
    for i in range(10):
        zz = -0.30 - i * 0.2
        a = random.uniform(0, 6.3); a_end = a + 2 * math.pi
        while a < a_end - 0.02:
            arc = random.uniform(0.22, 0.38); da = arc / (r_in + 0.1)
            if a_end - (a + da) < 0.12 / (r_in + 0.1): da = a_end - a
            am = a + da / 2; rr = r_in + 0.1
            stone(mb, (math.cos(am) * rr, math.sin(am) * rr, zz - 0.1), (da * rr * 0.93, 0.2, 0.18), am + math.pi / 2, 0, rough=0.2, cuts=2)
            a += da
    ring = mb.obj("well_stones", [M["stone"]], c)
    # --- раствор в швах и вода
    mb = MB()
    tube(mb, [(0, 0, -0.30), (0, 0, top + 0.02)], r_out - 0.03, 40, 0, cap=False)
    tube(mb, [(0, 0, -2.3), (0, 0, top + 0.02)], r_in + 0.025, 40, 0, cap=False)
    mb.obj("well_mortar", [M["mortar"]], c, recalc=False)
    mb = MB(); tube(mb, [(0, 0, -2.25), (0, 0, -2.2)], r_in + 0.04, 32, 0, cap=True); mb.obj("well_water", [M["water"]], c)
    # --- дерево: столбы, конёк, укосины, стропила, тёс
    mb = MB(); X = 0.98
    for sx in (-1, 1):
        beam(mb, (sx * X, 0, -0.5), (sx * (X - 0.015), 0.01, 2.12), 0.16, 0.16, 0)
        beam(mb, (sx * X * 0.97, 0, 1.70), (sx * 0.55, 0, 2.10), 0.08, 0.08, 0, up=(0, 1, 0))
    beam(mb, (-1.18, 0, 2.17), (1.18, 0, 2.19), 0.12, 0.14, 0)
    ridge_z = 2.26; eave_y = 0.82; eave_z = 1.86
    for sy in (-1, 1):
        for x in (-1.05, 0.0, 1.05):
            beam(mb, (x, 0, ridge_z - 0.05), (x, sy * (eave_y + 0.05), eave_z - 0.05), 0.07, 0.08, 0, up=(0, -sy * 0.4, 1))
        n = 5; slope = Vector((0, sy * eave_y, eave_z - ridge_z)); sl = slope.length; dirv = slope.normalized()
        nrm_up = Vector((0, sy * (ridge_z - eave_z), eave_y)).normalized()
        for i in range(n):
            f = (i + 0.5) / n
            p = Vector((0, 0, ridge_z)) + dirv * (f * sl + 0.03) + nrm_up * (0.02 + 0.012 * (i % 2))
            jx = random.uniform(-0.04, 0.04)
            beam(mb, (-1.25 + jx, p.y, p.z), (1.25 + jx, p.y, p.z), sl / n + 0.05, 0.025, 0, up=nrm_up)
        # конёк - доска
        p = Vector((0, sy * 0.06, ridge_z + 0.05)) + nrm_up * 0.04
        beam(mb, (-1.27, p.y, p.z), (1.27, p.y, p.z), 0.18, 0.025, 0, up=nrm_up)
    mb.obj("well_timber", [M["timber"]], c, bevel=0.006)
    # --- вал (бревно без коры), рукоять
    mb = MB(); zr = 1.15
    tube(mb, [(-1.07, 0, zr), (-0.5, 0.004, zr + 0.003), (0.5, -0.003, zr), (1.07, 0, zr - 0.002)], 0.095, 14, 0, cap=True, jitter=0.04, seed=2.0)
    tube(mb, [(1.22, 0, 0.80), (1.42, 0, 0.80)], 0.028, 10, 0, cap=True)
    mb.obj("well_roller", [M["oak"]], c)
    mb = MB()
    tube(mb, [(1.04, 0, zr), (1.16, 0, zr), (1.16, 0, zr - 0.02), (1.16, 0, 0.82), (1.16, 0, 0.80), (1.24, 0, 0.80)], 0.017, 8, 0)
    bucket_top = bucket(mb, (0.15, -0.107, 0.40), 1, 0)
    bucket(mb, (math.cos(3.6) * 0.66, math.sin(3.6) * 0.66, top + 0.11), 1, 0, handle_up=False, tilt=Matrix.Rotation(0.06, 3, 'X'))
    mb.obj("well_bucket_iron", [M["iron"], M["timber"]], c)
    # --- верёвка: витки на валу и отвес к ведру
    mb = MB()
    helix(mb, (-0.05, 0, zr), (1, 0, 0), 0.107, 0.38, 9, 0.011, 0, 6, start=-math.pi / 2)
    tube(mb, [(0.14, -0.107, zr), (0.15, -0.107, zr - 0.2), (0.15, -0.107, bucket_top.z + 0.01)], 0.011, 6, 0)
    mb.obj("well_rope", [M["rope"]], c)
    return c


def preview_ground(sc, size=12.0):
    """земля только для превью - не входит в ассеты"""
    o = bpy.data.objects.get("LIB_preview_ground")
    if o is None:
        me = bpy.data.meshes.new("LIB_preview_ground"); bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size / 2); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new("LIB_preview_ground", me)
        m = bpy.data.materials.get("LIB_preview_ground") or bpy.data.materials.new("LIB_preview_ground")
        m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.06, 0.05, 0.035, 1)
        m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
        me.materials.append(m)
    if o.name not in sc.collection.objects: sc.collection.objects.link(o)
    return o


def haystack(sc, H=3.6, seed=5):
    """стог сена вокруг шеста, с вязками-жердями на макушке и подстилкой у основания"""
    random.seed(seed)
    c = new_coll("lib_haystack", sc); M = mats()
    prof = [(0.0, 1.32), (0.25, 1.50), (0.7, 1.60), (1.2, 1.58), (1.8, 1.40), (2.4, 1.08), (2.9, 0.72), (3.25, 0.40), (3.48, 0.17), (H, 0.0)]
    def R(z):
        for (z0, r0), (z1, r1) in zip(prof[:-1], prof[1:]):
            if z <= z1:
                t = (z - z0) / (z1 - z0); t = t * t * (3 - 2 * t)
                return r0 + (r1 - r0) * t
        return 0.0
    segs, rows = 72, 46
    lean = Vector((0.10, 0.03, 0))
    mb = MB(); grid = []; vs_acc = []; acc = 0.0; prev = None
    for j in range(rows + 1):
        z = H * (j / rows) ** 0.92
        p0 = Vector((R(z), 0, z))
        if prev is not None: acc += (p0 - prev).length
        prev = p0; vs_acc.append(acc)
        ring = []
        for k in range(segs):
            a = 2 * math.pi * k / segs; d = Vector((math.cos(a), math.sin(a), 0))
            r = R(z)
            q = Vector((d.x * 2.0, d.y * 2.0, z * 0.7))
            r += noise.noise(q * 0.8) * 0.10 * min(1, r * 2) + noise.noise(q * 3.0 + Vector((5, 1, 2))) * 0.035 * min(1, r * 2)
            r += noise.noise(Vector((a * 4.0, z * 0.25, 7.0))) * 0.03 * min(1, r * 2)          # потёки и пряди по склону
            if z < 0.18: r += (0.18 - z) * 0.5                                                   # осевшее у земли
            sag = -0.05 * noise.noise(Vector((a * 1.5, 3.0, 1.0))) * (z / H)
            ring.append(mb.bm.verts.new(d * r + Vector((0, 0, z + sag)) + lean * (z / H) ** 1.5))
        grid.append(ring)
    rmax = 1.6
    for j in range(rows):
        for k in range(segs):
            k2 = (k + 1) % segs; u0 = k / segs * 2 * math.pi * rmax; u1 = (k + 1) / segs * 2 * math.pi * rmax
            mb.face((grid[j][k], grid[j][k2], grid[j + 1][k2], grid[j + 1][k]),
                    ((u0, vs_acc[j] + 0.25), (u1, vs_acc[j] + 0.25), (u1, vs_acc[j + 1] + 0.25), (u0, vs_acc[j + 1] + 0.25)), 0, 0.0, True)
    top = mb.bm.verts.new(Vector((0, 0, H + 0.03)) + lean)
    for k in range(segs):
        k2 = (k + 1) % segs
        mb.face((grid[-1][k], grid[-1][k2], top), ((0, 0), (0.1, 0), (0.05, 0.1)), 0, 0.5, True)
    mb.face(list(reversed(grid[0])), [(math.cos(2 * math.pi * k / segs), math.sin(2 * math.pi * k / segs)) for k in range(segs)], 0, 0.5)
    stack = mb.obj("haystack_body", [M["straw"]], c)
    # пушок: торчащие стебли (частицы-волосы)
    ps_mod = stack.modifiers.new("straw", 'PARTICLE_SYSTEM'); ps = ps_mod.particle_system; st = ps.settings
    st.type = 'HAIR'; st.count = 4000; st.hair_length = 0.12; st.use_advanced_hair = True
    st.normal_factor = 0.035; st.factor_random = 0.055; st.tangent_factor = 0.0
    st.render_type = 'PATH'; st.display_percentage = 5
    st.root_radius = 1.0; st.tip_radius = 0.3; st.radius_scale = 0.0016
    st.child_type = 'NONE'; st.use_hair_bspline = False
    st.material_slot = "lib_straw"
    stack.data.materials.append(M["hair"]); st.material = 2
    st.length_random = 0.6
    # шест и вязки
    mb = MB()
    tube(mb, [(0, 0, -0.4), lean * 0.5 + Vector((0, 0, H * 0.5)), lean + Vector((0.03, 0.01, H + 0.6))], lambda t: 0.06 - 0.02 * t, 10, 0, jitter=0.06, seed=1.0)
    apex = lean + Vector((0, 0, H + 0.05))
    for phi in (0.4, 0.4 + math.pi / 2):
        for side in (1, -1):
            a = phi + (0 if side > 0 else math.pi)
            d = Vector((math.cos(a), math.sin(a), 0))
            pts = [apex - d * 0.35 + Vector((0, 0, 0.18))]
            for z in [H - 0.02 - i * 0.18 for i in range(9)]:
                pts.append(d * (R(z) + 0.035) + Vector((0, 0, z)) + lean * (z / H) ** 1.5)
            tube(mb, pts, lambda t: 0.028 - 0.01 * t, 7, 0, jitter=0.08, seed=a)
    mb.obj("haystack_poles", [M["bark"]], c)
    # подстилка - растащенное сено у основания
    mb = MB(); segs2, rings2 = 64, 6; g = []
    for j in range(rings2 + 1):
        rr = 1.45 + 0.85 * j / rings2; ring = []
        for k in range(segs2):
            a = 2 * math.pi * k / segs2; d = Vector((math.cos(a), math.sin(a), 0))
            rr2 = rr + noise.noise(Vector((a * 2, j * 0.3, 3))) * 0.35 * (j / rings2)
            zz = max(0.0, 0.09 * (1 - j / rings2) ** 1.5 + noise.noise(d * 3 + Vector((0, 0, j))) * 0.02) - 0.005
            ring.append(mb.bm.verts.new(d * rr2 + Vector((0, 0, zz))))
        g.append(ring)
    for j in range(rings2):
        for k in range(segs2):
            k2 = (k + 1) % segs2
            mb.face((g[j][k], g[j][k2], g[j + 1][k2], g[j + 1][k]), ((k * 0.15, 1.5 + j * 0.15), ((k + 1) * 0.15, 1.5 + j * 0.15), ((k + 1) * 0.15, 1.5 + (j + 1) * 0.15), (k * 0.15, 1.5 + (j + 1) * 0.15)), 0, 0.0, True)
    skirt = mb.obj("haystack_litter", [M["straw"]], c)
    ps2 = skirt.modifiers.new("straw", 'PARTICLE_SYSTEM').particle_system
    ps2.settings = st.copy(); ps2.settings.count = 1500; ps2.settings.hair_length = 0.08; ps2.settings.normal_factor = 0.015; ps2.settings.factor_random = 0.07
    skirt.data.materials.append(M["hair"])
    return c


def wattle(sc, length=3.0, height=1.05, seed=7, name="lib_wattle"):
    """плетень: колья и прутья, переплетённые змейкой; звено length м"""
    random.seed(seed)
    c = new_coll(name, sc); M = mats()
    n = int(round(length / 0.5)) + 1; xs = [-length / 2 + i * length / (n - 1) for i in range(n)]
    step = xs[1] - xs[0]
    mb = MB(); stakes = []
    for x in xs:
        top = height + random.uniform(0.08, 0.25); r = random.uniform(0.03, 0.042)
        dx, dy = random.uniform(-0.03, 0.03), random.uniform(-0.025, 0.025)
        y0 = random.uniform(-0.008, 0.008)
        pts = [(x, y0, -0.35), (x + dx * 0.3, y0 + dy * 0.3, 0.4), (x + dx, y0 + dy, top)]
        tube(mb, pts, lambda t, r=r: r * (1 - 0.15 * t), 8, 0, jitter=0.1, seed=x * 3)
        stakes.append((x, y0, dx, dy, top))
    mb.obj(name + "_stakes", [M["bark"]], c)
    mb = MB(); z = 0.08; row = 0
    while z < height:
        rw = random.uniform(0.010, 0.017); ph = row % 2
        x0 = xs[0] - random.uniform(0.04, 0.22); x1 = xs[-1] + random.uniform(0.04, 0.22)
        npts = int((x1 - x0) / 0.035) + 1; pts = []
        for i in range(npts):
            x = x0 + (x1 - x0) * i / (npts - 1)
            f = (x - xs[0]) / step
            cs = math.cos(math.pi * (f + ph))
            A = 0.03 + rw
            k = min(range(n), key=lambda q: abs(xs[q] - x)); sx = stakes[k]
            yy = sx[1] + sx[3] * (z / sx[4]) + A * math.copysign(abs(cs) ** 0.7, cs)
            zz = z + 0.012 * math.sin(x * 2.3 + row) + 0.006 * noise.noise(Vector((x * 2, row, 1)))
            pts.append((x + sx[2] * (z / sx[4]) * 0.3, yy, zz))
        thick_left = (row // 2) % 2 == 0
        tube(mb, pts, lambda t, rw=rw, tl=thick_left: rw * (1.0 - 0.45 * (t if tl else 1 - t)), 6, 0, jitter=0.05, seed=row)
        z += 1.55 * rw + random.uniform(0.0, 0.004); row += 1
    mb.obj(name + "_rods", [M["rod"]], c)
    return c


def scaffold(sc, bays=2, bay=2.4, levels=(1.95, 3.9, 5.85), decks=(0, 1), seed=3):
    """строительные леса у стены (стена - плоскость y=0, леса в сторону -y): стойки, ригели,
    пальцы в гнёзда стены, настил, укосины, вязки верёвкой, приставная лестница, ведро и камни на настиле"""
    random.seed(seed)
    c = new_coll("lib_scaffold", sc); M = mats()
    yo = -1.35; xs = [i * bay for i in range(bays + 1)]; H = levels[-1] + 0.95; X1 = xs[-1]
    poles = MB(); lash = MB(); deck = MB(); lad = MB()
    rs = 0.06
    std = []
    for x in xs:
        dx, dy = random.uniform(-0.04, 0.04), random.uniform(-0.03, 0.03)
        tube(poles, [(x, yo, -0.45), (x + dx * 0.5, yo + dy * 0.5, H * 0.5), (x + dx, yo + dy, H)], lambda t: rs - 0.015 * t, 10, 0, jitter=0.06, seed=x)
        std.append((x, dx, dy))
    def at_std(i, z): x, dx, dy = std[i]; f = (z + 0.45) / (H + 0.45); return Vector((x + dx * f, yo + dy * f, z))
    rl = 0.05
    for zl in levels:
        y = yo + rs + rl - 0.005
        pts = [(-0.35, y, zl + 0.01), (X1 * 0.5, y, zl - 0.025), (X1 + 0.35, y, zl + 0.005)]
        tube(poles, pts, lambda t: rl - 0.012 * t, 9, 0, jitter=0.06, seed=zl)
        for i in range(len(xs)):
            p = at_std(i, zl)
            helix(lash, p, (0, 0, 1), rs + 0.01, 0.16, 6, 0.0075, 0, 5)
            helix(lash, Vector((p.x, y, zl)), (1, 0, 0), rl + 0.009, 0.12, 4, 0.0075, 0, 5)
    # пальцы (поперечины в гнёзда стены)
    pl = 0.045; putlogs = []
    for zl in levels:
        for i in range(bays * 2 + 1):
            x = i * bay / 2 + random.uniform(-0.15, 0.15) + (0.25 if i == 0 else (-0.25 if i == bays * 2 else 0))
            z = zl + rl + pl - 0.01
            tube(poles, [(x, yo - 0.18, z), (x + random.uniform(-0.03, 0.03), 0.2, z + random.uniform(-0.02, 0.02))], pl, 8, 1, jitter=0.05, seed=x + zl)
            putlogs.append((x, z))
            helix(lash, Vector((x, yo + rs + rl, z - 0.02)), (0, 1, 0.3), pl + 0.01, 0.10, 3, 0.007, 0, 5)
    # настил
    for li in decks:
        zl = levels[li]; zt = zl + rl + 2 * pl + 0.012
        ys = [-1.18, -0.89, -0.60, -0.31]
        for y in ys:
            cut = random.uniform(X1 * 0.4, X1 * 0.6)
            for a, b in ((-0.2, cut + 0.2), (cut - 0.2, X1 + 0.2)):
                w = random.uniform(0.25, 0.3); zz = zt + random.uniform(0, 0.012)
                beam(deck, (a, y + random.uniform(-0.02, 0.02), zz), (b, y + random.uniform(-0.02, 0.02), zz + random.uniform(-0.01, 0.01)), w, 0.04, 0)
                zt += 0.0
        # бортовая жердь
        zr = zt + 1.0
        tube(poles, [(-0.2, yo - rs - 0.04, zr), (X1 * 0.5, yo - rs - 0.04, zr - 0.02), (X1 + 0.2, yo - rs - 0.04, zr)], 0.035, 8, 0, jitter=0.05, seed=zr)
        for i in range(len(xs)):
            helix(lash, at_std(i, zr) + Vector((0, -0.07, 0)), (0, 0, 1), rs + 0.012, 0.12, 5, 0.0075, 0, 5)
    # укосины снаружи
    for i in range(bays):
        a = at_std(i, 0.15) + Vector((0, -0.11, 0)); b = at_std(i + 1, levels[1] - 0.1) + Vector((0, -0.11, 0))
        if i % 2: a, b = at_std(i + 1, 0.15) + Vector((0, -0.11, 0)), at_std(i, levels[1] - 0.1) + Vector((0, -0.11, 0))
        tube(poles, [a, (a + b) / 2 + Vector((0, -0.01, 0)), b], 0.04, 8, 0, jitter=0.06, seed=i)
    mb_obj = poles.obj("scaffold_poles", [M["bark"], M["timber"]], c)
    deck.obj("scaffold_deck", [M["timber"]], c, bevel=0.005)
    lash.obj("scaffold_lashing", [M["rope"]], c)
    # приставная лестница на первый ярус
    lx = X1 - 0.75; top = Vector((lx, -1.05, levels[0] + 1.05)); bot = Vector((lx - 0.15, -2.3, 0.0))
    side = Vector((1, 0, 0)) * 0.24
    for sgn in (-1, 1):
        tube(lad, [bot + side * sgn, top + side * sgn], 0.032, 8, 0, jitter=0.05, seed=sgn)
    L = (top - bot).length; nr = int(L / 0.3)
    for i in range(1, nr):
        p = bot + (top - bot) * (i / nr)
        tube(lad, [p - side * 1.15, p + side * 1.15], 0.019, 6, 0)
    lad.obj("scaffold_ladder", [M["timber"]], c)
    # ведро и тёсаные камни на настиле
    zt = levels[0] + rl + 2 * pl + 0.05
    misc = MB()
    bucket(misc, (0.6, -0.5, zt), 1, 0)
    for k in range(3):
        stone(misc, (1.3 + k * 0.42, -0.75 + random.uniform(-0.05, 0.05), zt + 0.12), (0.38, 0.26, 0.22), random.uniform(-0.1, 0.1), 2, rough=0.04, roundness=0.03, cuts=2, smooth=False)
    stone(misc, (1.5, -0.72, zt + 0.12 + 0.235), (0.36, 0.25, 0.2), 0.3, 2, rough=0.04, roundness=0.03, cuts=2, smooth=False)
    misc.obj("scaffold_props", [M["iron"], M["timber"], M["stone"]], c)
    return c


def _board_half(mb, x0, x1, z0, z1, y0, y1, holes, top_notch, mi=0):
    """половина колодки: доска с полукруглыми вырезами (holes: [(x, r)]) по верхней или нижней кромке"""
    rnd = random.random()
    edge_z = z1 if top_notch else z0
    outline = []
    xs = sorted(holes)
    cur = x0
    pts = [(x0, edge_z)]
    for hx, hr in xs:
        pts.append((hx - hr, edge_z))
        for i in range(1, 12):
            a = math.pi - math.pi * i / 12
            dz = -math.sin(a) * hr if top_notch else math.sin(a) * hr
            pts.append((hx + math.cos(a) * hr, edge_z + dz))
        pts.append((hx + hr, edge_z))
    pts.append((x1, edge_z))
    other = z0 if top_notch else z1
    poly = pts + [(x1, other), (x0, other)]
    if not top_notch: poly = list(reversed(poly))
    front = [mb.bm.verts.new((x, y0, z)) for x, z in poly]
    back = [mb.bm.verts.new((x, y1, z)) for x, z in poly]
    ou, ov = rnd * 3, rnd * 7
    mb.face(front, [(ou + z, ov + x) for x, z in poly], mi, rnd)
    mb.face(list(reversed(back)), [(ou + z, ov + x) for x, z in reversed(poly)], mi, rnd)
    n = len(poly); t = abs(y1 - y0)
    for i in range(n):
        j = (i + 1) % n
        mb.face((front[i], back[i], back[j], front[j]), ((ou, ov + poly[i][0]), (ou + t, ov + poly[i][0]), (ou + t, ov + poly[j][0]), (ou, ov + poly[j][0])), mi, rnd)

def pillory(sc, seed=9):
    """позорный столб с колодками на двухступенчатом каменном подножии, с цепью и ошейником"""
    random.seed(seed)
    c = new_coll("lib_pillory", sc); M = mats()
    st = MB()
    # подножие: две ступени из тёсаных плит
    for (half, z0, h, n) in ((0.8, 0.0, 0.26, 3), (0.5, 0.26, 0.24, 2)):
        cell = 2 * half / n
        for i in range(n):
            for j in range(n):
                cx = -half + cell * (i + 0.5); cy = -half + cell * (j + 0.5)
                stone(st, (cx, cy, z0 + h / 2 - 0.02), (cell * 0.985, cell * 0.985, h + 0.04), random.uniform(-0.015, 0.015), 0, rough=0.04, roundness=0.03, cuts=2, smooth=False)
    st.obj("pillory_base", [M["stone"]], c)
    wd = MB(); zt = 0.50
    beam(wd, (0, 0, zt - 0.1), (0.008, 0.004, 1.86), 0.24, 0.24, 0)                         # столб
    beam(wd, (-0.72, 0, 1.86), (0.72, 0, 1.87), 0.16, 0.14, 0, up=(0, 0, 1))                 # нижняя перекладина
    for sx in (-1, 1):
        beam(wd, (sx * 0.62, 0, 1.79), (sx * 0.62, 0, 2.43), 0.11, 0.13, 0)                  # боковые стойки
        beam(wd, (sx * 0.06, 0, 1.40), (sx * 0.45, 0, 1.84), 0.08, 0.08, 0, up=(0, 1, 0))    # укосины
    beam(wd, (-0.74, 0, 2.43), (0.74, 0, 2.43), 0.16, 0.12, 0)                               # верхняя перекладина
    # колодки: две половины с вырезами под шею и руки
    holes = [(-0.33, 0.045), (0.0, 0.075), (0.33, 0.045)]
    zc = 2.13
    _board_half(wd, -0.57, 0.57, 1.93, zc, -0.04, 0.04, holes, True)
    _board_half(wd, -0.57, 0.57, zc + 0.004, 2.37, -0.04, 0.04, holes, False)
    # кровелька
    for sy in (-1, 1):
        a = Vector((0, sy * 0.02, 2.66)); b = Vector((0, sy * 0.36, 2.48))
        nrm = Vector((0, sy * 0.18, 0.34)).normalized()
        for k in range(3):
            f = (k + 0.5) / 3; pnt = a + (b - a) * f + nrm * (0.015 * (k % 2))
            beam(wd, (-0.86, pnt.y, pnt.z), (0.86, pnt.y, pnt.z), (b - a).length / 3 + 0.04, 0.025, 0, up=nrm)
    beam(wd, (-0.05, 0, 2.43), (-0.05, 0, 2.66), 0.08, 0.08, 0)
    beam(wd, (0.05, 0, 2.43), (0.05, 0, 2.66), 0.08, 0.08, 0)
    wd.obj("pillory_timber", [M["oak"]], c, bevel=0.008)
    # железо: петля, накладка с замком, скобы, цепь с ошейником
    ir = MB()
    for zz in (2.08, 2.20):
        beam(ir, (-0.62, -0.048, zz), (-0.40, -0.048, zz), 0.045, 0.006, 0, up=(0, -1, 0))
    beam(ir, (0.40, -0.05, 2.13), (0.62, -0.05, 2.13), 0.05, 0.006, 0, up=(0, -1, 0))
    beam(ir, (0.50, -0.07, 2.06), (0.50, -0.07, 2.16), 0.06, 0.035, 0, up=(0, -1, 0))        # замок
    tube(ir, [(0.48, -0.07, 2.16), (0.48, -0.07, 2.20), (0.52, -0.07, 2.20), (0.52, -0.07, 2.16)], 0.006, 6, 0)
    for zz in (0.9, 1.5):
        beam(ir, (-0.125, -0.02, zz), (0.125, -0.02, zz), 0.05, 0.008, 0, up=(0, -1, 0)) if False else None
    # кольцо на столбе и цепь
    ring_c = Vector((0, -0.135, 1.55))
    tube(ir, [ring_c + Vector((math.cos(a) * 0.045, -0.02 * 0, math.sin(a) * 0.045)) for a in [2 * math.pi * i / 16 for i in range(17)]], 0.008, 6, 0, cap=False)
    prev = ring_c + Vector((0, 0, -0.045)); links = 7
    for i in range(links):
        cz = prev.z - 0.04 - i * 0.0
        cen = Vector((0, -0.14 - 0.006 * i, prev.z - 0.035))
        rot = (i % 2) * math.pi / 2
        pts = []
        for k in range(17):
            a = 2 * math.pi * k / 16
            lx, lz = math.cos(a) * 0.016, math.sin(a) * 0.035
            pts.append(cen + Vector((lx * math.cos(rot), lx * math.sin(rot), lz)))
        tube(ir, pts, 0.0055, 6, 0, cap=False)
        prev = cen + Vector((0, 0, -0.035)) + Vector((0, 0, 0.012))
    col_c = prev + Vector((0, -0.02, -0.075))
    tube(ir, [col_c + Vector((math.cos(a) * 0.075, math.sin(a) * 0.075 * 0.35, math.sin(a) * 0.075)) for a in [2 * math.pi * i / 20 for i in range(21)]], 0.009, 6, 0, cap=False)
    ir.obj("pillory_iron", [M["iron"]], c)
    return c


# ================= ДРОВА =================
def _profile(R, kind, detail=1, irr=0.0):
    """сечение: список (x, z, тип ребра к следующей точке) от сердцевины.
    kind 1 - кругляк, 2/3/4/6 - доля; ('slab', f) - горбыль: сегмент круга, плоскость на расстоянии f*R от сердцевины.
    detail - множитель граней по окружности, irr - неровность (овальность, наплывы)"""
    pts = []; amp = 0.04 + 0.06 * irr
    ov = random.uniform(0.0, 0.09) * irr; ova = random.uniform(0, math.pi)
    def rad(a):
        r = R * (1 + amp * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, R * 50)))
                 + 0.5 * amp * irr * noise.noise(Vector((math.cos(a) * 5, math.sin(a) * 5, R * 31))))
        return r * (1 + ov * math.cos(2 * (a - ova)))
    if isinstance(kind, tuple):   # горбыль
        f = kind[1]; phi = math.acos(max(-0.9, min(0.95, f))); n = 12 * detail
        for i in range(n + 1):
            a = -phi + 2 * phi * i / n; rr = rad(a)
            pts.append((rr * math.cos(a), rr * math.sin(a), 'bark' if i < n else 'chord'))
        x0, z0 = pts[-1][0], pts[-1][1]; x1, z1 = pts[0][0], pts[0][1]; nc = 4 * detail
        for i in range(1, nc):
            t = i / nc
            pts.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, 'chord'))
        return pts
    if kind == 1:
        n = 14 * detail
        for i in range(n):
            a = 2 * math.pi * i / n; rr = rad(a)
            pts.append((rr * math.cos(a), rr * math.sin(a), 'bark'))
        return pts
    span = 2 * math.pi / kind * random.uniform(0.85, 1.12); a0 = -span / 2
    n = max(4, int(14 / kind) + 2) * detail
    for i in range(n + 1):
        a = a0 + span * i / n; rr = rad(a)
        pts.append((rr * math.cos(a), rr * math.sin(a), 'bark' if i < n else 'split'))
    r_in = R * random.uniform(0.0, 0.18)
    if r_in > 0.008:
        pts.append((r_in * math.cos(a0 + span), r_in * math.sin(a0 + span), 'split'))
        pts.append((r_in * math.cos(a0), r_in * math.sin(a0), 'split'))
    else:
        pts.append((random.uniform(-0.004, 0.004), random.uniform(-0.004, 0.004), 'split'))
    return pts

def piece(mb, pos, R, L, kind, rot, mis, extent=False, tilt=0.06, rnd=None, detail=1, irr=0.0, rings_n=None, knots=0, bendk=(1.0, 1.0), hewn=False):
    """полено (или горбыль). hewn - торцы рубленые топором (грани), а не пиленые. rot: Matrix 3x3, локальная ось Y - вдоль полена, сечение в XZ. mis = (кора, скол, торец).
    pos - точка, куда встаёт центр габарита. detail - грани x2/x3, irr - неровность: изгиб, сбег, наплывы по длине."""
    prof = _profile(R, kind, detail, irr)
    rnd = random.random() if rnd is None else rnd
    w = [rot @ Vector((x, 0, z)) for x, z, _ in prof]
    mnx = min(v.x for v in w); mxx = max(v.x for v in w); mnz = min(v.z for v in w); mxz = max(v.z for v in w)
    mny = min(v.y for v in w); mxy = max(v.y for v in w)
    c = Vector(((mnx + mxx) / 2, (mny + mxy) / 2, (mnz + mxz) / 2))
    P = Vector(pos) - c
    mb.cur_r = R
    m = rings_n or (4 if detail == 1 and irr == 0 else 3 + 3 * detail)
    tx, tz = random.uniform(-tilt, tilt), random.uniform(-tilt, tilt); tx2, tz2 = random.uniform(-tilt, tilt), random.uniform(-tilt, tilt)
    bx, bz = random.uniform(-1, 1) * 0.03 * L * irr * bendk[0], random.uniform(-1, 1) * 0.03 * L * irr * bendk[1]
    seed = rnd * 31.0; taper = random.uniform(0.0, 0.08) * irr
    bark_angs = [math.atan2(z, x) for x, z, typ in prof if typ == 'bark']
    kn = []
    for _ in range(knots):
        if not bark_angs: break
        kn.append((random.choice(bark_angs), random.uniform(0.1, 0.9), random.uniform(0.014, 0.034)))
    cx = sum(x for x, _, _ in prof) / len(prof); cz = sum(z for _, z, _ in prof) / len(prof)
    if hewn:
        def _fac():
            return [(random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5), random.uniform(0.0, 0.03)) for _ in range(random.randint(3, 5))]
        F0, F1 = _fac(), _fac()
    def dcut(F, x, z):
        return max(0.0, max(cc + a * (x - cx) + b * (z - cz) for a, b, cc in F))
    fine = detail >= 4
    rings = []
    for j in range(m):
        t = j / (m - 1); y = (t - 0.5) * L
        sct = 1 + irr * 0.06 * noise.noise(Vector((t * 2.5, seed, 0.3))) - taper * t
        off = Vector((bx, 0, bz)) * math.sin(math.pi * t)
        ring = []
        for i, (x, z, typ) in enumerate(prof):
            yy = y
            if j == 0: yy += tx * x + tz * z
            if j == m - 1: yy += tx2 * x + tz2 * z
            f = sct * (1 + irr * 0.06 * noise.noise(Vector((x / R * 1.7, z / R * 1.7, t * L * 6 + seed)))) if irr else 1.0
            if kn and (typ == 'bark' or prof[i - 1][2] == 'bark'):
                ang = math.atan2(z, x)
                for (ka, kt, ks) in kn:
                    da = (ang - ka + math.pi) % (2 * math.pi) - math.pi
                    dy = (t - kt) * L
                    g = math.exp(-(da * R / (ks * 1.8)) ** 2 - (dy / (ks * 2.6)) ** 2)
                    f *= 1 + g * ks / R * 0.9
            if fine and irr:
                f *= 1 + irr * 0.022 * noise.noise(Vector((x / R * 6.0, z / R * 6.0, t * L * 28 + seed)))
            xx, zz = x * f, z * f
            if hewn:
                s1 = L / 2 - dcut(F1, x, z); s0 = -L / 2 + dcut(F0, x, z)
                if yy > s1: yy = s1 - 0.004 * abs(noise.noise(Vector((x * 40, z * 40, seed))))
                if yy < s0: yy = s0 + 0.004 * abs(noise.noise(Vector((x * 40, z * 40, seed + 5))))
            if typ == 'chord':
                xx -= abs(noise.noise(Vector((z / R * 2.2, t * L * 1.5, seed)))) * 0.05 * R + abs(noise.noise(Vector((z / R * 9, t * L * 7, seed + 2)))) * 0.012 * R
            if 0 < j < m - 1 and (typ == 'split' or prof[i - 1][2] == 'split') and math.hypot(x, z) > 0.01:
                d = noise.noise(Vector((x * 30, y * 6, z * 30 + rnd * 9))) * 0.08 * R
                nx, nz = -z, x; ln = math.hypot(nx, nz) or 1
                xx += nx / ln * d; zz += nz / ln * d
            ring.append(mb.bm.verts.new(P + rot @ (Vector((xx, yy, zz)) + off)))
        rings.append((ring, y))
    np_ = len(prof); perim = [0.0]
    for i in range(np_):
        a = prof[i]; b = prof[(i + 1) % np_]; perim.append(perim[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    ou = rnd * 5.0
    for j in range(m - 1):
        (r0, y0), (r1, y1) = rings[j], rings[j + 1]
        for i in range(np_):
            k = (i + 1) % np_; typ = prof[i][2]
            mi = mis[0] if typ == 'bark' else mis[1]
            mb.face((r0[i], r0[k], r1[k], r1[i]), ((ou + perim[i], y0), (ou + perim[i + 1], y0), (ou + perim[i + 1], y1), (ou + perim[i], y1)),
                    mi, rnd, typ in ('bark', 'chord'))
    for idx in (0, m - 1):
        ring = rings[idx][0]
        if not hewn:
            mb.face(ring, [(x, z) for x, z, _ in prof], mis[2], rnd, False)
            continue
        F, sg = (F0, -1) if idx == 0 else (F1, 1)
        prev = ring; puv = [(x, z) for x, z, _ in prof]
        for scl in (0.72, 0.45, 0.2):
            inner = []; iuv = []
            for (x, z, _) in prof:
                xi = cx + (x - cx) * scl; zi = cz + (z - cz) * scl
                yi = sg * (L / 2 - dcut(F, xi, zi)) - sg * (0.004 * abs(noise.noise(Vector((xi * 35, zi * 35, seed + idx)))) + 0.006 * abs(noise.noise(Vector((xi * 9, zi * 9, seed + idx + 3)))))
                inner.append(mb.bm.verts.new(P + rot @ Vector((xi, yi, zi)))); iuv.append((xi, zi))
            for i in range(np_):
                k = (i + 1) % np_
                mb.face((prev[i], prev[k], inner[k], inner[i]), (puv[i], puv[k], iuv[k], iuv[i]), mis[2], rnd, False)
            prev, puv = inner, iuv
        cv = mb.bm.verts.new(P + rot @ Vector((cx, sg * (L / 2 - dcut(F, cx, cz)), cz)))
        for i in range(np_):
            k = (i + 1) % np_
            mb.face((prev[i], prev[k], cv), (puv[i], puv[k], (cx, cz)), mis[2], rnd, False)
    # обломанные сучки в наплывах
    for (ka, kt, ks) in kn:
        rr0 = R * (1 - taper * kt) * 1.0
        loc = Vector((math.cos(ka) * rr0, (kt - 0.5) * L, math.sin(ka) * rr0)) + Vector((bx, 0, bz)) * math.sin(math.pi * kt)
        dirl = Vector((math.cos(ka), random.uniform(-0.5, 0.5), math.sin(ka))).normalized()
        base = P + rot @ (loc - dirl * ks * 0.6); tip = P + rot @ (loc + dirl * random.uniform(0.008, 0.035))
        old = mb.cur_r; mb.cur_r = ks * 0.45
        tube(mb, [base, P + rot @ loc, tip], lambda tt, ks=ks: ks * (0.55 - 0.15 * tt), 7, mis[0], cap=True, jitter=0.15, seed=kt * 9)
        mb.cur_r = old
    return (mxx - mnx, mxz - mnz)

def slab(mb, a, b, up, R=0.15, f=0.45, mis=(0, 1, 2), bark_up=True, rnd=None, detail=3, rings=18, knots=None, hewn=False):
    """горбыль от a до b; up - нормаль к поверхности, на которую он ложится; bark_up - корой вверх"""
    a = Vector(a); b = Vector(b); Y = (b - a).normalized(); U = Vector(up)
    U = (U - Y * U.dot(Y)).normalized()
    X = U if bark_up else -U          # локальная +X - сторона коры
    Z = X.cross(Y)
    rot = Matrix((X, Y, Z)).transposed()
    th = R * (1 - f)                  # толщина горбыля
    piece(mb, (a + b) / 2 + U * th / 2, R * random.uniform(0.9, 1.1), (b - a).length, ('slab', f), rot, mis, tilt=0.03,
          detail=detail, irr=1.0, rings_n=rings, knots=(random.randint(2, 6) if knots is None else knots), bendk=(0.25, 1.2), rnd=rnd, hewn=hewn)

def _piece_extent(R, kind, rot):
    random.seed(random.random())
    return None

def _stack_row(mb, mis, x0, x1, yc, L, z0, H, rmin=0.065, rmax=0.13):
    """укладка ряда поленьев торцами наружу (ось вдоль Y) между x0 и x1 по 'карте высот'"""
    step = 0.02; nb = int((x1 - x0) / step); top = [z0] * nb; guard = 0
    while min(top) < H and guard < 2000:
        guard += 1
        b = min(range(nb), key=lambda i: top[i] + random.uniform(0, 0.03))
        R = random.uniform(rmin, rmax); kind = random.choice([2, 3, 3, 4, 4, 4, 6]) if R > 0.085 else random.choice([1, 2, 2])
        roll = random.uniform(0, 2 * math.pi); rot = Matrix.Rotation(roll, 3, 'Y') @ Matrix.Rotation(0, 3, 'Z')
        # габарит сечения
        prof = _profile(R, kind); w = [rot @ Vector((x, 0, z)) for x, z, _ in prof]
        wd = max(v.x for v in w) - min(v.x for v in w); ht = max(v.z for v in w) - min(v.z for v in w)
        nbw = max(1, int(wd / step))
        i0 = max(0, min(nb - nbw, b - nbw // 2)); i1 = i0 + nbw
        zb = max(top[i0:i1]) - ht * 0.12
        if zb + ht > H + 0.12: 
            for i in range(i0, i1): top[i] = H + 1
            continue
        xc = x0 + (i0 + i1) / 2 * step
        Ln = L * random.uniform(0.9, 1.08)
        random.setstate(random.getstate())
        piece(mb, (xc, yc + random.uniform(-0.03, 0.03), zb + ht / 2), R, Ln, kind, rot, mis, detail=2, irr=0.8, knots=random.choice([0, 0, 0, 1, 2]))
        for i in range(i0, i1): top[i] = zb + ht * 0.92

def _crib(mb, mis, xe, sgn, yc, L, z0, H):
    """клеть на конце ряда: слои поленьев накрест, sgn - в какую сторону от xe внутрь"""
    z = z0; layer = 0; half = L / 2
    while z < H - 0.05:
        R = random.uniform(0.08, 0.11); h = 0
        for k in range(2):
            kind = random.choice([2, 3, 4]); roll = random.uniform(0, 2 * math.pi)
            if layer % 2 == 0:   # вдоль X
                rot = Matrix.Rotation(-math.pi / 2, 3, 'Z') @ Matrix.Rotation(roll, 3, 'Y')
                pos = (xe + sgn * half * 0.95, yc + (k - 0.5) * L * 0.65, z + R * 0.85)
            else:                # вдоль Y
                rot = Matrix.Rotation(roll, 3, 'Y')
                pos = (xe + sgn * (0.07 + k * (L - 0.14)), yc, z + R * 0.85)
            piece(mb, pos, R, L * random.uniform(0.95, 1.05), kind, rot, mis, detail=2, irr=0.8, knots=random.choice([0, 1, 1, 2]))
            h = max(h, 2 * R * 0.8)
        z += h; layer += 1

def woodpile(sc, length=2.6, height=1.5, rows=2, shed=False, seed=21, name="lib_woodpile"):
    """поленница: ряды колотых дров на лагах, клети на концах; shed=False - сверху горбыль с камнями,
    shed=True - под односкатным навесом у стены (стена - плоскость y=0, поленница в сторону -y)"""
    random.seed(seed)
    c = new_coll(name, sc); M = mats()
    L = 0.42; gap = 0.04; depth = rows * L + (rows - 1) * gap
    yoff = -depth / 2 - 0.08 if shed else 0.0
    ycs = [yoff + (i - (rows - 1) / 2) * (L + gap) for i in range(rows)]
    mis = (0, 1, 2)
    wood = MB(); base = MB()
    # лаги
    for yc in ycs:
        for dy in (-0.12, 0.12):
            tube(base, [(-length / 2 - 0.1 + k * (length + 0.2) / 8, yc + dy + 0.03 * noise.noise(Vector((k * 0.6, yc + dy, 1))), 0.06 + 0.012 * noise.noise(Vector((k * 0.5, dy, 2)))) for k in range(9)],
                 lambda t: 0.065 - 0.012 * t, 18, 0, jitter=0.12, seed=yc + dy)
    z0 = 0.11
    for yc in ycs:
        _crib(wood, mis, -length / 2, 1, yc, L, z0, height)
        _crib(wood, mis, length / 2, -1, yc, L, z0, height)
        _stack_row(wood, mis, -length / 2 + L * 0.98, length / 2 - L * 0.98, yc, L, z0, height)
    wood.obj(name + "_logs", [M["bark"], M["split"], M["end"]], c)
    if not shed:
        # горбыль сверху корой вверх, внахлёст, и камни-гнёт
        top = height + 0.1; sl = MB()
        n = 6
        for i in range(n):
            y = ycs[0] - L / 2 - 0.06 + (depth + 0.12) * (i + 0.5) / n
            zz = top + (0.025 if i % 2 else 0.0)
            slab(sl, (-length / 2 - 0.2 + random.uniform(-0.18, 0.1), y + random.uniform(-0.03, 0.03), zz), (length / 2 + 0.2 + random.uniform(-0.1, 0.18), y + random.uniform(-0.05, 0.05), zz + random.uniform(-0.02, 0.03)),
                 (random.uniform(-0.03, 0.03), (0.06 if i % 2 else -0.06), 1), R=random.uniform(0.14, 0.24), f=random.uniform(0.62, 0.82))
        sl.obj(name + "_slabs", [M["bark"], M["split"], M["end"]], c)
        st = MB()
        for x in (-length * 0.3, length * 0.32):
            stone(st, (x, random.uniform(-0.1, 0.1), top + 0.13), (0.26, 0.22, 0.16), random.uniform(0, 3), 0, rough=0.28, roundness=0.4)
        st.obj(name + "_stones", [M["stone"]], c)
        base.obj(name + "_base", [M["bark"], M["timber"]], c)
    else:
        # навес: столбы спереди, лежень по стене, стропила, тёс вдоль ската
        yf = ycs[0] - L / 2 - 0.12; zf = height + 0.35; zb = height + 0.75; X = length / 2 + 0.12
        for sx in (-1, 1):
            beam(base, (sx * X, yf, -0.3), (sx * X, yf, zf), 0.14, 0.14, 1)
        beam(base, (-X - 0.15, yf, zf + 0.07), (X + 0.15, yf, zf + 0.07), 0.14, 0.14, 1)
        beam(base, (-X - 0.15, -0.07, zb), (X + 0.15, -0.07, zb), 0.12, 0.14, 1)
        n_r = 4
        for i in range(n_r):
            x = -X + 2 * X * i / (n_r - 1)
            beam(base, (x, -0.02, zb + 0.1), (x, yf - 0.25, zf + 0.1 - 0.08), 0.07, 0.09, 1, up=(0, (zb - zf) * 0.3, 1))
        a = Vector((0, 0.02, zb + 0.18)); b = Vector((0, yf - 0.35, zf + 0.05)); sl = (b - a)
        nrm = Vector((0, -(a.z - b.z), -(b.y - a.y))).normalized()
        if nrm.z < 0: nrm = -nrm
        # кровля из горбыля «в замок»: нижний ряд плоскостью вверх, верхний корой вверх поверх стыков
        sl = MB(); W = 0.21; nb = int((2 * X + 0.5) / W) + 1
        for i in range(nb):
            x = -X - 0.25 + i * W
            slab(sl, Vector((x + random.uniform(-0.02, 0.02), a.y + random.uniform(0, 0.06), a.z)), Vector((x + random.uniform(-0.03, 0.03), b.y - random.uniform(-0.04, 0.1), b.z)), nrm, R=random.uniform(0.14, 0.21), f=random.uniform(0.66, 0.78), bark_up=False)
        for i in range(nb - 1):
            x = -X - 0.25 + (i + 0.5) * W
            slab(sl, Vector((x + random.uniform(-0.02, 0.02), a.y + random.uniform(0, 0.05), a.z)) + nrm * 0.065, Vector((x + random.uniform(-0.03, 0.03), b.y - random.uniform(-0.05, 0.1), b.z)) + nrm * 0.065, nrm, R=random.uniform(0.14, 0.22), f=random.uniform(0.62, 0.78), bark_up=True)
        sl.obj(name + "_slabs", [M["bark"], M["split"], M["end"]], c)
        base.obj(name + "_base", [M["bark"], M["timber"]], c, bevel=0.004)
    return c


def axe(mb, mi_iron, mi_wood, eye, handle_dir, up_dir, scale=1.0, handle_len=0.7):
    """топор: лезвие смотрит против up_dir (вниз, в колоду), топорище вдоль handle_dir от проуха"""
    Z = Vector(handle_dir).normalized(); X = Vector(up_dir); X = (X - Z * X.dot(Z)).normalized(); Y = Z.cross(X)
    R = Matrix((X, Y, Z)).transposed(); E = Vector(eye)
    prof = [(-0.12, -0.075), (-0.09, -0.06), (-0.03, -0.028), (0.0, -0.026), (0.03, -0.024), (0.035, 0.0), (0.035, 0.026),
            (0.0, 0.03), (-0.03, 0.03), (-0.08, 0.042), (-0.125, 0.052), (-0.13, -0.01)]
    prof = [(x * scale, z * scale) for x, z in prof]
    def th(x): return (0.0015 + 0.017 * max(0.0, min(1.0, (x / scale + 0.12) / 0.09))) * scale
    f = [mb.bm.verts.new(E + R @ Vector((x, th(x), z))) for x, z in prof]
    b = [mb.bm.verts.new(E + R @ Vector((x, -th(x), z))) for x, z in prof]
    mb.face(f, [(x, z) for x, z in prof], mi_iron, 0.3)
    mb.face(list(reversed(b)), [(x, z) for x, z in reversed(prof)], mi_iron, 0.3)
    n = len(prof)
    for i in range(n):
        k = (i + 1) % n
        mb.face((f[i], b[i], b[k], f[k]), ((0, 0), (0.01, 0), (0.01, 0.01), (0, 0.01)), mi_iron, 0.3)
    hl = handle_len * scale
    pts = [E + R @ Vector((0.01 * scale, 0, -0.035 * scale))]
    for i in range(1, 7):
        t = i / 6
        pts.append(E + R @ Vector((0.01 * scale + 0.03 * math.sin(t * math.pi) * scale, 0, -0.035 * scale + hl * t)))
    tube(mb, pts, lambda t: (0.017 - 0.002 * math.sin(t * math.pi) + (0.004 if t > 0.92 else 0)) * scale, 8, mi_wood, cap=True)

def chopping(sc, seed=17, name="lib_chopping"):
    """место для колки: колода с топором, чурбаки, расколотые половинки, куча наколотых дров, щепа"""
    random.seed(seed)
    c = new_coll(name, sc); M = mats()
    mb = MB(); mis = (0, 1, 2)
    up = Matrix.Rotation(math.pi / 2, 3, 'X')          # ось полена -> вертикаль
    # колода
    piece(mb, (0, 0, 0.25), 0.30, 0.50, 1, up @ Matrix.Rotation(0.4, 3, 'Y'), mis, tilt=0.02, rnd=0.9, detail=2, irr=0.8)
    # чурбак на колоде? нет - рядом стоит чурбак и лежат
    piece(mb, (0.62, -0.25, 0.19), 0.16, 0.38, 1, up, mis, tilt=0.03, rnd=0.3, detail=2, irr=1.0)
    for (x, y, yaw, R) in ((-0.75, 0.2, 0.6, 0.15), (-0.55, 0.62, 1.9, 0.14), (0.1, 0.85, 0.2, 0.17), (-0.95, -0.35, 2.6, 0.13)):
        rot = Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(random.uniform(0, 6.3), 3, 'Y')
        piece(mb, (x, y, R * 0.95), R, random.uniform(0.36, 0.44), 1, rot, mis, detail=2, irr=1.0)
    # половинки расколотого чурбака
    for (x, y, roll) in ((0.55, 0.3, 0.0), (0.82, 0.48, math.pi)):
        rot = Matrix.Rotation(0.9, 3, 'Z') @ Matrix.Rotation(roll + math.pi / 2, 3, 'Y')
        piece(mb, (x, y, 0.09), 0.15, 0.4, 2, rot, mis, rnd=0.2, detail=2, irr=1.0)
    # куча наколотого
    cx, cy, rad = -0.2, -1.05, 0.85
    for i in range(70):
        a = random.uniform(0, 2 * math.pi); r = rad * math.sqrt(random.random())
        x, y = cx + r * math.cos(a) * 1.25, cy + r * math.sin(a)
        hgt = 0.42 * max(0.0, 1 - (r / rad) ** 2)
        R = random.uniform(0.06, 0.12); kind = random.choice([2, 3, 4, 4, 6])
        rot = Matrix.Rotation(random.uniform(0, 6.3), 3, 'Z') @ Matrix.Rotation(random.uniform(-0.35, 0.35), 3, 'X') @ Matrix.Rotation(random.uniform(0, 6.3), 3, 'Y')
        piece(mb, (x, y, hgt + R * 0.55), R, random.uniform(0.36, 0.45), kind, rot, mis, detail=2, irr=1.0)
    mb.obj(name + "_wood", [M["bark"], M["split"], M["end"]], c)
    # щепа и кора
    ch = MB()
    for i in range(320):
        a = random.uniform(0, 2 * math.pi); r = 0.32 + abs(random.gauss(0, 0.45))
        x, y = r * math.cos(a), r * math.sin(a)
        l = random.uniform(0.03, 0.13); w = random.uniform(0.012, 0.045); t = random.uniform(0.003, 0.009)
        yaw = random.uniform(0, 6.3); d = Vector((math.cos(yaw), math.sin(yaw), random.uniform(-0.15, 0.15))) * l / 2
        upv = (random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), 1)
        mi = 1 if random.random() < 0.8 else 0
        beam(ch, Vector((x, y, t / 2 + 0.002)) - d, Vector((x, y, t / 2 + 0.002)) + d, w, t, mi, up=upv)
    ch.obj(name + "_chips", [M["bark"], M["split"]], c)
    # топор, воткнутый в колоду
    ax = MB()
    axe(ax, 0, 1, (0.04, -0.03, 0.66), (0.86, -0.38, 0.33), (0.08, 0.04, 1), scale=1.35)
    ax.obj(name + "_axe", [M["iron"], M["oak"]], c)
    return c


# ================= ВОРОТА И ДОРОГА =================
def wheelguard(sc, seed=41, name="lib_wheelguard"):
    """отбойный камень у косяка ворот: сужается кверху, скруглён, слегка наклонён; щербины от колёс со стороны -x"""
    random.seed(seed); c = new_coll(name, sc); M = mats(); mb = MB()
    tmp = bmesh.new(); bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.subdivide_edges(tmp, edges=tmp.edges[:], cuts=49, use_grid_fill=True)
    H = 0.86; z0 = -0.28; off = Vector((random.uniform(0, 50), random.uniform(0, 50), 3.0))
    dents = [(random.uniform(0.08, 0.42), random.uniform(-0.09, 0.09), random.uniform(0.025, 0.055)) for _ in range(6)]
    for v in tmp.verts:
        p = v.co.copy(); t = p.z + 0.5
        linf = max(abs(p.x), abs(p.y), abs(p.z)); l2 = p.length
        if l2 > 0: p = p * ((linf / l2) ** 0.45)
        t2 = p.z + 0.5
        q = Vector((p.x * 0.40 * (1 - 0.32 * t2), p.y * 0.35 * (1 - 0.26 * t2), z0 + t2 * H))
        q.x += 0.045 * t2 * t2
        nn = Vector((p.x, p.y, p.z * 0.5)); nn = nn.normalized() if nn.length else Vector((0, 0, 1))
        q += nn * (noise.noise(p * 3.0 + off) * 0.014 + noise.noise(p * 9.0 + off) * 0.005 + noise.noise(p * 24.0 + off) * 0.0022
                   - max(0.0, noise.noise(p * 6.0 + off * 1.7) - 0.35) * 0.02)
        if q.x < 0:
            for hz, y0, r in dents:
                g = math.exp(-((q.z - hz) ** 2 + (q.y - y0) ** 2) / (r * r))
                q.x += g * r * 0.45
        v.co = q
    vm = {v: mb.bm.verts.new(v.co) for v in tmp.verts}
    for f in tmp.faces:
        vs = [vm[v] for v in f.verts]; mb.face(vs, [(vv.co.x, vv.co.z) for vv in vs], 0, 0.35, True)
    tmp.free()
    mb.obj(name + "_stone", [M["stone"]], c)
    return c


def worn_mat():
    """потёртое руками и поводьями дерево: без коры, лоснится, темнее"""
    m, nt, bs = _mat_new("lib_wood_worn"); L = nt.links.new; N = nt.nodes.new
    tc = N("ShaderNodeTexCoord"); mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2.0, 40.0, 40.0); L(tc.outputs["Object"], mp.inputs[0])
    n = N("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.0; n.inputs["Detail"].default_value = 8; L(mp.outputs[0], n.inputs[0])
    cr = N("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.06, 0.045, 0.03, 1); cr.color_ramp.elements[1].color = (0.15, 0.115, 0.08, 1)
    L(n.outputs["Fac"], cr.inputs[0]); L(cr.outputs[0], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.42
    bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.2; bp.inputs["Distance"].default_value = 0.002; L(n.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
    return m


def add_worn(m):
    """вставить в материал коры подмешивание стёртого дерева по атрибуту worn (если атрибута нет - 0)"""
    nt = m.node_tree
    if nt.nodes.get("worn_mix"): return m
    L = nt.links.new; N = nt.nodes.new
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    at = N("ShaderNodeAttribute"); at.attribute_type = 'GEOMETRY'; at.attribute_name = "worn"
    tc = N("ShaderNodeTexCoord"); mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2.0, 40.0, 40.0); L(tc.outputs["Object"], mp.inputs[0])
    n = N("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.0; n.inputs["Detail"].default_value = 8; L(mp.outputs[0], n.inputs[0])
    cr = N("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.07, 0.048, 0.03, 1); cr.color_ramp.elements[1].color = (0.17, 0.115, 0.066, 1); L(n.outputs["Fac"], cr.inputs[0])
    src = bs.inputs["Base Color"].links[0].from_socket
    mx = N("ShaderNodeMix"); mx.name = "worn_mix"; mx.data_type = 'RGBA'; L(at.outputs["Fac"], mx.inputs[0]); L(src, mx.inputs[6]); L(cr.outputs[0], mx.inputs[7]); L(mx.outputs[2], bs.inputs["Base Color"])
    if bs.inputs["Roughness"].is_linked:
        rs = bs.inputs["Roughness"].links[0].from_socket
        mr = N("ShaderNodeMix"); mr.data_type = 'FLOAT'; L(at.outputs["Fac"], mr.inputs[0]); L(rs, mr.inputs[2]); mr.inputs[3].default_value = 0.33; L(mr.outputs[0], bs.inputs["Roughness"])
    nmn = next((x for x in nt.nodes if x.type == 'NORMAL_MAP'), None)
    if nmn:
        k = nmn.inputs["Strength"].default_value
        st = N("ShaderNodeMath"); st.operation = 'MULTIPLY_ADD'; L(at.outputs["Fac"], st.inputs[0]); st.inputs[1].default_value = -k * 0.85; st.inputs[2].default_value = k
        L(st.outputs[0], nmn.inputs["Strength"])
    return m
def hitching(sc, seed=43, name="lib_hitching", span=2.6):
    """коновязь: два столба и жердь, вязки верёвкой, два железных кольца"""
    random.seed(seed); c = new_coll(name, sc); M = mats(); mb = MB(); mis = (0, 1, 2)
    up = Matrix.Rotation(math.pi / 2, 3, 'X')
    for sx in (-1, 1):
        piece(mb, (sx * span / 2, 0, 0.4), 0.11, 1.5, 1, up @ Matrix.Rotation(random.uniform(0, 6.3), 3, 'Y'), mis, tilt=0.08, detail=4, irr=0.9, knots=random.randint(2, 4), rings_n=44, hewn=True)
    zr = 1.21
    piece(mb, (0, 0, zr), 0.065, span + 0.6, 1, Matrix.Rotation(-math.pi / 2, 3, 'Z') @ Matrix.Rotation(random.uniform(0, 6.3), 3, 'Y'), mis, tilt=0.08, detail=4, irr=1.0, knots=random.randint(3, 6), bendk=(0.5, 1.0), rings_n=80, hewn=True)
    wood = mb.obj(name + "_wood", [M["bark"], M["split"], M["end"]], c)
    # потёртости: где вяжут поводья, кора стёрта до лоснящегося дерева (атрибут точек worn, мягкий край)
    me = wood.data; off = Vector((3.1, 7.7, 1.3)); vals = []
    for v in me.vertices:
        q = v.co; w = 0.0
        if abs(q.z - zr) < 0.12:
            for xr, hw in ((-0.55, 0.075), (0.62, 0.07), (0.08, 0.045)):
                d = abs(q.x - xr) + noise.noise(q * 25 + off) * 0.03
                w = max(w, min(1.0, max(0.0, (hw - d) / 0.03)))
            # сверху и спереди сильнее (поводья перекидывают через жердь)
            w *= 0.97 * min(1.0, max(0.0, 0.8 + (q.z - zr) * 6 - q.y * 3))
            w *= min(1.0, max(0.0, 0.9 + 0.6 * noise.noise(q * 60 + off * 2) + 0.3 * noise.noise(q * 14 + off * 3)))
        vals.append(w)
    a_ = me.attributes.new("worn", 'FLOAT', 'POINT'); a_.data.foreach_set("value", vals)
    add_worn(M["bark"])
    rp = MB()
    for sx in (-1, 1):
        helix(rp, (sx * span / 2, 0, zr), (1, 0.35 * sx, -0.6), 0.085, 0.14, 5, 0.007, 0, 12)
    rp.obj(name + "_rope", [M["rope"]], c)
    ir = MB()
    for x in (-0.55, 0.62):
        cz = zr - 0.065 - 0.045
        tube(ir, [Vector((x, 0, cz + 0.045))] + [Vector((x + math.sin(a) * 0.045, 0, cz + math.cos(a) * 0.045)) for a in [2 * math.pi * i / 48 for i in range(1, 49)]], 0.006, 14, 0, cap=False)
        tube(ir, [(x - 0.02, 0, zr - 0.06), (x - 0.02, 0, zr + 0.068), (x + 0.02, 0, zr + 0.068), (x + 0.02, 0, zr - 0.06)], 0.005, 8, 0)
    ir.obj(name + "_iron", [M["iron"]], c)
    # следы жизни: лошадей привязывают с -y; передние копыта ~0.5-0.9 м от жерди, задние ~2 м
    random.seed(seed + 7)
    prints = []
    for hx_ in (-0.75, 0.35, 1.1):
        for k in range(random.randint(5, 8)):
            yy = random.choice([random.uniform(-0.45, -0.95), random.uniform(-1.7, -2.25)])
            prints.append((hx_ + random.uniform(-0.35, 0.35), yy, random.uniform(-0.5, 0.5)))
    for k in range(5):
        prints.append((random.uniform(-1.6, 1.6), random.uniform(-0.3, 0.5), random.uniform(0, 6.3)))
    spots = [(-0.7 + random.uniform(-0.2, 0.2), -1.75, 0.24), (0.6, -1.65, 0.18)]
    hoof_pad(c, name + "_ground", 4.4, 3.6, (span / 2, 0.05), prints, mud_mat(), seed + 3, center=(0.0, -1.05), wet_k=0.35, spots=spots, wet_fall=0.12)
    dg = MB()
    dung_piles(dg, [(-0.9, -2.45, 11, 0.1), (0.45, -2.3, 8, 0.7), (1.35, -2.55, 6, 1.0), (-0.1, -1.4, 4, 0.9)], 0)
    dg.obj(name + "_dung", [dung_mat()], c)
    hy = MB()
    _straws(hy, (0.0, -0.35), (0.75, 0.14), 260, 0.008, 0, lmin=0.04, lmax=0.22)
    _straws(hy, (-0.9, -2.35), (0.25, 0.15), 70, 0.008, 0, lmin=0.03, lmax=0.12)
    hy.obj(name + "_hay", [hay_loose_mat()], c)
    return c

def _mat_new(name):
    m = bpy.data.materials.get(name)
    if m is None: m = bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); bs = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(bs.outputs[0], out.inputs[0])
    return m, nt, bs

def trough_inner_mat(zw):
    """выемка колоды: сухое серое дерево сверху, полоса тины у кромки воды, тёмное мокрое ниже (по высоте zw)"""
    m, nt, bs = _mat_new("lib_trough_inner"); L = nt.links.new; N = nt.nodes.new
    tc = N("ShaderNodeTexCoord"); sp = N("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sp.inputs[0])
    mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (3.0, 60.0, 60.0); L(tc.outputs["Object"], mp.inputs[0])
    fib = N("ShaderNodeTexNoise"); fib.inputs["Scale"].default_value = 1.0; fib.inputs["Detail"].default_value = 10; L(mp.outputs[0], fib.inputs[0])
    blot = N("ShaderNodeTexNoise"); blot.inputs["Scale"].default_value = 14.0; blot.inputs["Detail"].default_value = 6; L(tc.outputs["Object"], blot.inputs[0])
    dz = N("ShaderNodeMath"); dz.operation = 'SUBTRACT'; L(sp.outputs[2], dz.inputs[0]); dz.inputs[1].default_value = zw
    jit = N("ShaderNodeMath"); jit.operation = 'MULTIPLY_ADD'; jit.inputs[1].default_value = 0.05; jit.inputs[2].default_value = -0.025
    L(blot.outputs["Fac"], jit.inputs[0])
    dzj = N("ShaderNodeMath"); dzj.operation = 'ADD'; L(dz.outputs[0], dzj.inputs[0]); L(jit.outputs[0], dzj.inputs[1])
    dry = N("ShaderNodeValToRGB"); dry.color_ramp.elements[0].color = (0.05, 0.044, 0.035, 1); dry.color_ramp.elements[1].color = (0.13, 0.115, 0.09, 1); L(fib.outputs["Fac"], dry.inputs[0])
    wetc = N("ShaderNodeValToRGB"); wetc.color_ramp.elements[0].color = (0.025, 0.022, 0.016, 1); wetc.color_ramp.elements[1].color = (0.06, 0.05, 0.035, 1); L(fib.outputs["Fac"], wetc.inputs[0])
    alg = N("ShaderNodeValToRGB"); alg.color_ramp.elements[0].color = (0.018, 0.03, 0.01, 1); alg.color_ramp.elements[1].color = (0.05, 0.075, 0.02, 1); L(blot.outputs["Fac"], alg.inputs[0])
    # мокро: ниже кромки + 4 см
    wk = N("ShaderNodeMapRange"); wk.inputs[1].default_value = 0.045; wk.inputs[2].default_value = 0.0; L(dzj.outputs[0], wk.inputs[0])
    # тина: полоса от -6 до +2.5 см
    a1 = N("ShaderNodeMapRange"); a1.inputs[1].default_value = -0.075; a1.inputs[2].default_value = -0.03; L(dzj.outputs[0], a1.inputs[0])
    a2 = N("ShaderNodeMapRange"); a2.inputs[1].default_value = 0.028; a2.inputs[2].default_value = 0.0; L(dzj.outputs[0], a2.inputs[0])
    am = N("ShaderNodeMath"); am.operation = 'MULTIPLY'; L(a1.outputs[0], am.inputs[0]); L(a2.outputs[0], am.inputs[1])
    ab = N("ShaderNodeMapRange"); ab.inputs[1].default_value = 0.3; ab.inputs[2].default_value = 0.65; L(blot.outputs["Fac"], ab.inputs[0])
    am2 = N("ShaderNodeMath"); am2.operation = 'MULTIPLY'; L(am.outputs[0], am2.inputs[0]); L(ab.outputs[0], am2.inputs[1])
    am3 = N("ShaderNodeMath"); am3.operation = 'MAXIMUM'; L(am2.outputs[0], am3.inputs[0]); L(a2.outputs[0], am3.inputs[1])
    am4 = N("ShaderNodeMath"); am4.operation = 'MULTIPLY'; L(am3.outputs[0], am4.inputs[0]); L(a1.outputs[0], am4.inputs[1])
    mpc = N("ShaderNodeMapping"); mpc.inputs["Scale"].default_value = (1.2, 22.0, 22.0); L(tc.outputs["Object"], mpc.inputs[0])
    crk = N("ShaderNodeTexNoise"); crk.inputs["Scale"].default_value = 1.0; crk.inputs["Detail"].default_value = 4; L(mpc.outputs[0], crk.inputs[0])
    crm = N("ShaderNodeMapRange"); crm.inputs[1].default_value = 0.34; crm.inputs[2].default_value = 0.3; L(crk.outputs["Fac"], crm.inputs[0])
    dryc = N("ShaderNodeMix"); dryc.data_type = 'RGBA'; L(crm.outputs[0], dryc.inputs[0]); L(dry.outputs[0], dryc.inputs[6]); dryc.inputs[7].default_value = (0.012, 0.01, 0.008, 1)
    c1 = N("ShaderNodeMix"); c1.data_type = 'RGBA'; L(wk.outputs[0], c1.inputs[0]); L(dryc.outputs[2], c1.inputs[6]); L(wetc.outputs[0], c1.inputs[7])
    c2 = N("ShaderNodeMix"); c2.data_type = 'RGBA'; L(am2.outputs[0], c2.inputs[0]); L(c1.outputs[2], c2.inputs[6]); L(alg.outputs[0], c2.inputs[7])
    L(c2.outputs[2], bs.inputs["Base Color"])
    rr = N("ShaderNodeMapRange"); rr.inputs[3].default_value = 0.85; rr.inputs[4].default_value = 0.28; L(wk.outputs[0], rr.inputs[0]); L(rr.outputs[0], bs.inputs["Roughness"])
    hb = N("ShaderNodeMath"); hb.operation = 'MULTIPLY_ADD'; L(crm.outputs[0], hb.inputs[0]); hb.inputs[1].default_value = -0.8; L(fib.outputs["Fac"], hb.inputs[2])
    bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.8; bp.inputs["Distance"].default_value = 0.005; L(hb.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
    return m

def water_murky_mat():
    m, nt, bs = _mat_new("lib_water_murky"); L = nt.links.new; N = nt.nodes.new
    tc = N("ShaderNodeTexCoord")
    sc_ = N("ShaderNodeTexNoise"); sc_.inputs["Scale"].default_value = 7.0; sc_.inputs["Detail"].default_value = 8; L(tc.outputs["Object"], sc_.inputs[0])
    msk = N("ShaderNodeMapRange"); msk.inputs[1].default_value = 0.55; msk.inputs[2].default_value = 0.72; L(sc_.outputs["Fac"], msk.inputs[0])
    col = N("ShaderNodeMix"); col.data_type = 'RGBA'; L(msk.outputs[0], col.inputs[0])
    col.inputs[6].default_value = (0.022, 0.026, 0.014, 1); col.inputs[7].default_value = (0.06, 0.075, 0.025, 1)
    L(col.outputs[2], bs.inputs["Base Color"])
    rg = N("ShaderNodeMapRange"); rg.inputs[3].default_value = 0.03; rg.inputs[4].default_value = 0.5; L(msk.outputs[0], rg.inputs[0]); L(rg.outputs[0], bs.inputs["Roughness"])
    rp = N("ShaderNodeTexNoise"); rp.inputs["Scale"].default_value = 40.0; L(tc.outputs["Object"], rp.inputs[0])
    bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.08; bp.inputs["Distance"].default_value = 0.002; L(rp.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
    return m

def leaf_dry_mat():
    m, nt, bs = _mat_new("lib_leaf_dry"); L = nt.links.new; N = nt.nodes.new
    at = N("ShaderNodeAttribute"); at.attribute_type = 'GEOMETRY'; at.attribute_name = "piece_rnd"
    cr = N("ShaderNodeValToRGB"); e = cr.color_ramp.elements
    e[0].color = (0.32, 0.16, 0.03, 1); e[1].color = (0.12, 0.06, 0.02, 1); el = e.new(0.5); el.color = (0.38, 0.30, 0.05, 1)
    L(at.outputs["Fac"], cr.inputs[0]); L(cr.outputs[0], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.55
    return m

def mud_mat():
    """пятно мокрой вытоптанной земли: атрибуты точек wet (0..1) и mask (прозрачность края)"""
    m, nt, bs = _mat_new("lib_mud_wet"); L = nt.links.new; N = nt.nodes.new
    wet = N("ShaderNodeAttribute"); wet.attribute_type = 'GEOMETRY'; wet.attribute_name = "wet"
    msk = N("ShaderNodeAttribute"); msk.attribute_type = 'GEOMETRY'; msk.attribute_name = "mask"
    tc = N("ShaderNodeTexCoord")
    n1 = N("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 9.0; n1.inputs["Detail"].default_value = 10; L(tc.outputs["Object"], n1.inputs[0])
    n2 = N("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 60.0; n2.inputs["Detail"].default_value = 6; L(tc.outputs["Object"], n2.inputs[0])
    dry = N("ShaderNodeValToRGB"); dry.color_ramp.elements[0].color = (0.04, 0.032, 0.022, 1); dry.color_ramp.elements[1].color = (0.085, 0.068, 0.045, 1); L(n1.outputs["Fac"], dry.inputs[0])
    dk = N("ShaderNodeMix"); dk.data_type = 'RGBA'; dk.blend_type = 'MULTIPLY'; L(wet.outputs["Fac"], dk.inputs[0]); L(dry.outputs[0], dk.inputs[6]); dk.inputs[7].default_value = (0.42, 0.42, 0.42, 1)
    prt = N("ShaderNodeAttribute"); prt.attribute_type = 'GEOMETRY'; prt.attribute_name = "print"
    pm = N("ShaderNodeMath"); pm.operation = 'MULTIPLY'; pm.inputs[1].default_value = 0.7; L(prt.outputs["Fac"], pm.inputs[0])
    pk = N("ShaderNodeMix"); pk.data_type = 'RGBA'; L(pm.outputs[0], pk.inputs[0]); L(dk.outputs[2], pk.inputs[6]); pk.inputs[7].default_value = (0.032, 0.025, 0.016, 1)
    L(pk.outputs[2], bs.inputs["Base Color"])
    wm_ = N("ShaderNodeMath"); wm_.operation = 'MAXIMUM'; L(wet.outputs["Fac"], wm_.inputs[0]); L(prt.outputs["Fac"], wm_.inputs[1])
    rg = N("ShaderNodeMapRange"); rg.inputs[3].default_value = 0.9; rg.inputs[4].default_value = 0.03; L(wm_.outputs[0], rg.inputs[0]); L(rg.outputs[0], bs.inputs["Roughness"])
    al = N("ShaderNodeMath"); al.operation = 'MULTIPLY'; L(msk.outputs["Fac"], al.inputs[0]); al.inputs[1].default_value = 1.0
    L(al.outputs[0], bs.inputs["Alpha"])
    bh = N("ShaderNodeMath"); bh.operation = 'MULTIPLY_ADD'; L(n2.outputs["Fac"], bh.inputs[0]); bh.inputs[1].default_value = 0.6; L(n1.outputs["Fac"], bh.inputs[2])
    bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.004; L(bh.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
    return m

def hoof_pad(c, name, W, D, hole, prints, M_mud, seed=0, center=(0.0, 0.0), wet_k=1.0, ruts=(), spots=(), step=0.02, wet_fall=0.22):
    """пятно земли W x D: вытоптано, следы копыт, мокро у hole (прямоугольник |x|<hx, |y|<hy вокруг center),
    ruts - колеи [(x0, y0, x1, y1, ширина, глубина)], spots - мокрые пятна [(x, y, r)]"""
    random.seed(seed)
    nx, ny = int(W / step) + 1, int(D / step) + 1
    hx, hy = hole; cx0, cy0 = center; off = Vector((random.uniform(0, 40), random.uniform(0, 40), 1.0))
    bm = bmesh.new(); vs = []; WT = []; MK = []; PR = []
    for j in range(ny):
        row = []
        for i in range(nx):
            x = cx0 - W / 2 + i * step; y = cy0 - D / 2 + j * step
            p2 = Vector((x, y, 0))
            h = 0.007 + noise.noise(p2 * 3 + off) * 0.003 + noise.noise(p2 * 14 + off) * 0.0012
            depth = 0.0; rim = 0.0
            for (px, py, ang) in prints:
                u = (x - px) * math.cos(ang) + (y - py) * math.sin(ang); v = -(x - px) * math.sin(ang) + (y - py) * math.cos(ang)
                r = math.hypot(u / 0.062, v / 0.07)
                if r < 1.35:
                    inside = max(0.0, 1 - r ** 4)
                    frog = math.exp(-((u / 0.018) ** 2) - (((v + 0.02) / 0.035) ** 2)) if v < 0.03 else 0.0
                    heel = 1.0 if v > -0.05 else 0.6
                    depth = max(depth, inside * 0.02 * heel - frog * 0.009)
                    rim = max(rim, math.exp(-((r - 1.08) / 0.12) ** 2) * 0.006)
            rut_w = 0.0
            for (ax, ay, bx, by, rw, rd) in ruts:
                ab = Vector((bx - ax, by - ay, 0)); ap = Vector((x - ax, y - ay, 0)); t = max(0.0, min(1.0, ap.dot(ab) / ab.length_squared))
                d = (ap - ab * t).length + noise.noise(p2 * 4 + off) * 0.02
                fade = min(1.0, t * 6, (1 - t) * 6)
                if d < rw * 1.6:
                    prof = max(0.0, 1 - (d / (rw / 2)) ** 2) if d < rw / 2 else 0.0
                    ridge = math.exp(-((d - rw * 0.62) / (rw * 0.18)) ** 2)
                    dd = rd * (0.75 + 0.5 * noise.noise(Vector((x * 2, y * 2, 3)) + off))
                    depth = max(depth, prof * dd * fade); rim = max(rim, ridge * dd * 0.35 * fade)
                    rut_w = max(rut_w, prof * fade * min(1.0, max(0.0, 0.45 + noise.noise(p2 * 3 + off * 2))))
            h = h - depth + rim
            dx = max(0.0, abs(x - cx0) - hx); dy = max(0.0, abs(y - cy0) - hy); dist = math.hypot(dx, dy)
            w = wet_k * math.exp(-dist / wet_fall) * (0.55 + 0.45 * noise.noise(p2 * 6 + off))
            for (sx_, sy_, sr) in spots:
                dsp = math.hypot(x - sx_, y - sy_) + noise.noise(p2 * 9 + off) * sr * 0.35
                w = max(w, min(1.0, max(0.0, (sr - dsp) / (sr * 0.4))) * 0.9)
            w = max(w, rut_w * 0.9)
            pr = max(min(1.0, max(0.0, depth / 0.012)) * (1.0 if rut_w < 0.1 else 0.6), 0.0); PR.append(pr)
            w = min(1.0, max(0.0, w))
            rr = math.hypot((x - cx0) / (W / 2), (y - cy0) / (D / 2))
            mk = min(1.0, max(0.0, (1 - rr) * 3.2 + noise.noise(p2 * 2.2 + off) * 0.9))
            row.append(bm.verts.new((x, y, max(0.0008, h)))); WT.append(w); MK.append(mk)
        vs.append(row)
    for j in range(ny - 1):
        for i in range(nx - 1):
            f = bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i])); f.smooth = True
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    a = me.attributes.new("wet", 'FLOAT', 'POINT'); a.data.foreach_set("value", WT)
    a = me.attributes.new("mask", 'FLOAT', 'POINT'); a.data.foreach_set("value", MK)
    a = me.attributes.new("print", 'FLOAT', 'POINT'); a.data.foreach_set("value", PR)
    me.materials.append(M_mud)
    o = bpy.data.objects.new(name, me); c.objects.link(o)
    return o

def dung_mat():
    m, nt, bs = _mat_new("lib_dung"); L = nt.links.new; N = nt.nodes.new
    at = N("ShaderNodeAttribute"); at.attribute_type = 'GEOMETRY'; at.attribute_name = "piece_rnd"
    tc = N("ShaderNodeTexCoord"); mpf = N("ShaderNodeMapping"); mpf.inputs["Scale"].default_value = (1.0, 1.0, 4.0); L(tc.outputs["Object"], mpf.inputs[0])
    n = N("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 160.0; n.inputs["Detail"].default_value = 12; n.inputs["Distortion"].default_value = 3.0; L(mpf.outputs[0], n.inputs[0])
    cr = N("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.01, 0.009, 0.004, 1); cr.color_ramp.elements[1].color = (0.04, 0.036, 0.014, 1); L(n.outputs["Fac"], cr.inputs[0])
    old = N("ShaderNodeMix"); old.data_type = 'RGBA'; L(at.outputs["Fac"], old.inputs[0]); L(cr.outputs[0], old.inputs[6]); old.inputs[7].default_value = (0.038, 0.033, 0.023, 1)
    L(old.outputs[2], bs.inputs["Base Color"])
    rg = N("ShaderNodeMapRange"); rg.inputs[3].default_value = 0.6; rg.inputs[4].default_value = 0.95; L(at.outputs["Fac"], rg.inputs[0]); L(rg.outputs[0], bs.inputs["Roughness"])
    bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 1.0; bp.inputs["Distance"].default_value = 0.004; L(n.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
    return m

def dung_piles(mb, piles, mi=0):
    """кучки конского навоза: piles = [(x, y, n, свежесть 0..1)]; свежесть идёт в piece_rnd (0 - свежий, 1 - старый, сухой, рассыпанный)"""
    for (x, y, n, age) in piles:
        for k in range(n):
            a = random.uniform(0, 6.3); r = abs(random.gauss(0, 0.06 + 0.05 * age))
            rs = random.uniform(0.03, 0.042) * (1 - 0.3 * age)
            zc = rs * 0.7 + (0.02 if (k < n // 3 and age < 0.5) else 0.0) + 0.004
            stone(mb, (x + math.cos(a) * r, y + math.sin(a) * r, zc), (rs * 2.0, rs * 1.8, rs * 1.4 * (1 - 0.45 * age)), random.uniform(0, 6.3), mi, rough=0.7, roundness=0.6, cuts=5)
        # прикрепить «свежесть» к последним граням не нужно - piece_rnd задаётся случайно в stone; подкрашиваем ниже
def hay_loose_mat():
    m, nt, bs = _mat_new("lib_hay_loose"); L = nt.links.new; N = nt.nodes.new
    at = N("ShaderNodeAttribute"); at.attribute_type = 'GEOMETRY'; at.attribute_name = "piece_rnd"
    cr = N("ShaderNodeValToRGB"); e = cr.color_ramp.elements
    e[0].color = (0.05, 0.042, 0.028, 1); e[1].color = (0.24, 0.19, 0.10, 1); el = e.new(0.55); el.color = (0.13, 0.11, 0.07, 1)
    L(at.outputs["Fac"], cr.inputs[0]); L(cr.outputs[0], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.75
    return m

def _straws(mb, center, spread, n, z, mi, flat=True, lmin=0.05, lmax=0.2):
    for _ in range(n):
        x = center[0] + random.gauss(0, spread[0]); y = center[1] + random.gauss(0, spread[1])
        a = random.uniform(0, 2 * math.pi); l = random.uniform(lmin, lmax)
        d = Vector((math.cos(a), math.sin(a), 0)) * l / 2
        bend = Vector((-math.sin(a), math.cos(a), 0)) * random.uniform(-0.015, 0.015)
        zz = z + random.uniform(0, 0.006)
        p0 = Vector((x, y, zz)) - d; p1 = Vector((x, y, zz + (0 if flat else 0.004))) + bend; p2 = Vector((x, y, zz)) + d
        tube(mb, [p0, p1, p2], random.uniform(0.0007, 0.0014), 4, mi, cap=False, rnd=random.random())

def trough(sc, seed=47, name="lib_trough", L=2.0, R=0.3):
    """колода-поилка: половина бревна корой вниз, выдолблена теслом (неровно, с бороздками), торцы рубленые;
    вода мутная с тиной, травинками и листьями; вокруг вытоптанная мокрая земля со следами копыт, вёдра, просыпанное сено"""
    random.seed(seed); c = new_coll(name, sc); M = mats()
    mb = MB(); f = -0.3
    slab(mb, (-L / 2, 0, 0.0), (L / 2, 0, 0.0), (0, 0, 1), R=R, f=f, bark_up=False, rnd=0.93, detail=7, rings=88, knots=5, hewn=True)
    log = mb.obj(name + "_log", [M["bark"], M["split"], M["end"]], c)
    bpy.context.view_layer.update()
    top = max((log.matrix_world @ v.co).z for v in log.data.vertices)
    zf = top - 0.035; zw = zf - 0.075
    inner = trough_inner_mat(zw)
    # резец выемки: скруглённая коробка, неровная глубина, бороздки от тесла
    cm = MB(); tmp = bmesh.new(); bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.subdivide_edges(tmp, edges=tmp.edges[:], cuts=30, use_grid_fill=True)
    sx, sy, sz = L - 0.30, 0.40, 0.48; ctr = Vector((0, 0, zf + 0.03)); off = Vector((random.uniform(0, 50), random.uniform(0, 50), 2.0))
    for v in tmp.verts:
        p = v.co.copy(); linf = max(abs(p.x), abs(p.y), abs(p.z)); l2 = p.length
        if l2 > 0: p = p * ((linf / l2) ** 0.6)
        q = Vector((p.x * sx, p.y * sy, p.z * sz))
        nn = Vector((p.x / sx, p.y / sy, p.z / sz)); nn = nn.normalized() if nn.length else Vector((0, 0, -1))
        q.x += noise.noise(p * 2.0 + off) * 0.05 * abs(p.x) * 2
        q.y += noise.noise(p * 1.7 + off * 1.3) * 0.018
        q.z += noise.noise(p * 1.9 + off * 0.7) * 0.025 * (0.5 - p.z)
        dd, _pts = noise.voronoi(Vector((q.x * 9.0, q.y * 16.0, q.z * 16.0)) + off)
        q += nn * (dd[0] ** 1.6) * 0.016
        q += nn * noise.noise(q * 45 + off) * 0.0018
        v.co = ctr + q
    vm = {v: cm.bm.verts.new(v.co) for v in tmp.verts}
    for fc in tmp.faces:
        vs_ = [vm[v] for v in fc.verts]; cm.face(vs_, [(vv.co.x, vv.co.y) for vv in vs_], 0, 0.97, False)
    tmp.free()
    cut = cm.obj(name + "_cut", [inner], c)
    mod = log.modifiers.new("hollow", 'BOOLEAN'); mod.operation = 'DIFFERENCE'; mod.object = cut; mod.solver = 'EXACT'
    try: mod.material_mode = 'TRANSFER'
    except Exception: pass
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(log.evaluated_get(dg))
    log.modifiers.clear(); old = log.data; log.data = me; bpy.data.meshes.remove(old); me.name = name + "_log"
    bpy.data.objects.remove(cut)
    ii = [mm.name if mm else "" for mm in me.materials].index("lib_trough_inner")
    si = [mm.name if mm else "" for mm in me.materials].index("lib_firewood_split")
    for pl in me.polygons:
        if pl.material_index == si and pl.normal.z > 0.6: pl.material_index = ii
        if pl.material_index == ii: pl.use_smooth = True
    # вода
    wm = MB(); stone(wm, (0, 0, zw), (L - 0.34, 0.36, 0.004), 0, 0, rough=0.0, roundness=0.6, cuts=10)
    wm.obj(name + "_water", [water_murky_mat()], c)
    # плавающее: травинки, сено, листья
    fl = MB()
    _straws(fl, (0, 0), (0.5, 0.06), 70, zw + 0.0035, 0)
    lv = MB()
    for _ in range(9):
        x = random.uniform(-L / 2 + 0.4, L / 2 - 0.4); y = random.uniform(-0.1, 0.1); a = random.uniform(0, 6.3)
        ll = random.uniform(0.035, 0.065); ww = ll * random.uniform(0.45, 0.6); rnd = random.random(); vs_ = []
        for k in range(14):
            t = 2 * math.pi * k / 14; u = math.cos(t) * ll / 2; w_ = math.sin(t) * ww / 2 * (1 - 0.35 * math.cos(t))
            vs_.append(lv.bm.verts.new((x + u * math.cos(a) - w_ * math.sin(a), y + u * math.sin(a) + w_ * math.cos(a), zw + 0.003 + 0.004 * abs(math.sin(t)) * random.random())))
        lv.face(vs_, [(math.cos(2 * math.pi * k / 14), math.sin(2 * math.pi * k / 14)) for k in range(14)], 0, rnd, True)
    fl.obj(name + "_float_straw", [hay_loose_mat()], c)
    lv.obj(name + "_float_leaves", [leaf_dry_mat()], c, recalc=False)
    # подкладки
    ch = MB(); mis = (0, 1, 2)
    for x in (-L * 0.33, L * 0.33):
        piece(ch, (x, 0, 0.04), 0.07, 0.62, 2, Matrix.Rotation(random.uniform(-0.2, 0.2), 3, 'Z') @ Matrix.Rotation(math.pi / 2, 3, 'Y'), mis, detail=4, irr=0.9, knots=1, rings_n=28, hewn=True)
    ch.obj(name + "_chocks", [M["bark"], M["split"], M["end"]], c)
    # вытоптанная мокрая земля и следы копыт (лошади пьют с длинных сторон)
    prints = []
    for side in (-1, 1):
        for k in range(10 if side < 0 else 6):
            x = random.uniform(-1.3, 1.3); y = side * random.uniform(0.5, 1.15)
            ang = math.atan2(-y, -x * 0.25) - math.pi / 2 + random.uniform(-0.5, 0.5)
            prints.append((x, y, ang))
    hoof_pad(c, name + "_ground", 3.6, 2.8, (L / 2, 0.32), prints, mud_mat(), seed + 1)
    # просыпанное сено у концов
    hy = MB()
    for cx_, cy_ in ((L / 2 + 0.35, -0.35), (-L / 2 - 0.25, 0.45), (0.3, -0.55)):
        _straws(hy, (cx_, cy_), (0.14, 0.1), 320, 0.008, 0, lmin=0.04, lmax=0.2)
    _straws(hy, (0.2, 0.26), (0.5, 0.015), 25, top - 0.012, 0, lmin=0.05, lmax=0.14)
    hy.obj(name + "_hay", [hay_loose_mat()], c)
    # вёдра Poly Haven, если есть в сессии
    for (cn, loc, rot) in (("lib_ph_wooden_bucket_01", (0.75, -0.62, 0.0), (0, 0, 0.6)),
                           ("lib_ph_wooden_bucket_02", (-1.35, 0.55, 0.0), (0, 0, 1.9)),
                           ("lib_ph_wooden_bucket_01", (1.45, 0.55, 0.17), (0, math.pi / 2, 2.4))):
        src = bpy.data.collections.get(cn)
        if src is None: continue
        e = bpy.data.objects.new(name + "_" + cn.replace("lib_ph_", ""), None)
        e.instance_type = 'COLLECTION'; e.instance_collection = src; e.location = loc; e.rotation_euler = rot; e.empty_display_size = 0.2
        c.objects.link(e)
    return c

def tollbar(sc, seed=53, name="lib_tollbar"):
    """жердь-шлагбаум мостового сбора: две стойки с железным шкворнем, длинная жердь,
    противовес - камень в верёвочной обвязке, рогатина-упор на дальнем конце"""
    random.seed(seed); c = new_coll(name, sc); M = mats(); mb = MB(); mis = (0, 1, 2)
    up = Matrix.Rotation(math.pi / 2, 3, 'X'); zp = 1.05
    for sy in (-1, 1):
        piece(mb, (0, sy * 0.14, (1.32 - 0.4) / 2), 0.08, 1.72, 1, up @ Matrix.Rotation(random.uniform(0, 6.3), 3, 'Y'), mis, tilt=0.06, detail=4, irr=0.9, knots=random.randint(1, 3), rings_n=48, hewn=True)
    x0, x1 = -1.35, 4.55
    piece(mb, ((x0 + x1) / 2, 0, zp), 0.068, x1 - x0, 1, Matrix.Rotation(-math.pi / 2, 3, 'Z') @ Matrix.Rotation(random.uniform(0, 6.3), 3, 'Y'), mis,
          tilt=0.05, detail=4, irr=1.0, knots=random.randint(4, 8), bendk=(0.35, 1.0), rings_n=140, hewn=True)
    xr = 4.05
    piece(mb, (xr, 0, 0.32), 0.055, 1.26, 1, up @ Matrix.Rotation(random.uniform(0, 6.3), 3, 'Y'), mis, detail=4, irr=0.9, knots=2, rings_n=36, hewn=True)
    for sy in (-1, 1):
        rot = Matrix.Rotation(sy * 0.55, 3, 'X') @ up
        piece(mb, (xr, sy * 0.075, 1.0), 0.032, 0.3, 1, rot, mis, detail=3, irr=0.9, rings_n=16, hewn=True)
    mb.obj(name + "_wood", [M["bark"], M["split"], M["end"]], c)
    ir = MB()
    tube(ir, [(0, -0.26, zp), (0, 0.26, zp)], 0.016, 16, 0)
    ir.obj(name + "_iron", [M["iron"]], c)
    st = MB(); xs = -1.15
    stone(st, (xs, 0, zp - 0.5), (0.36, 0.30, 0.28), 0.3, 0, rough=0.25, roundness=0.4, cuts=10)
    st.obj(name + "_weight", [M["stone"]], c)
    rp = MB()
    helix(rp, (xs, 0, zp), (1, 0, 0), 0.08, 0.12, 4, 0.009, 0, 8)
    for dx in (-0.12, 0.12):
        tube(rp, [(xs + dx, 0, zp - 0.06), (xs + dx * 1.3, 0.01, zp - 0.4), (xs + dx * 1.2, 0, zp - 0.62), (xs, 0, zp - 0.66)], 0.009, 8, 0)
    tube(rp, [(xs - 0.19, -0.155, zp - 0.5), (xs, -0.17, zp - 0.5), (xs + 0.19, -0.155, zp - 0.5)], 0.009, 8, 0)
    tube(rp, [(xs - 0.19, 0.155, zp - 0.5), (xs, 0.17, zp - 0.5), (xs + 0.19, 0.155, zp - 0.5)], 0.009, 8, 0)
    rp.obj(name + "_rope", [M["rope"]], c)
    # дорога под жердью: колея вдоль y (колёса ~1.3 м), копыта посередине, грязь у стоек и у рогатины
    random.seed(seed + 5)
    ruts = [(1.75, -2.4, 1.78, 2.4, 0.18, 0.06), (3.05, -2.4, 3.02, 2.4, 0.18, 0.06),
            (1.95, -2.4, 1.9, 2.4, 0.13, 0.025), (2.85, -2.4, 2.95, 2.4, 0.13, 0.025)]
    prints = [(2.4 + random.gauss(0, 0.18), random.uniform(-2.2, 2.2), random.choice([0.0, math.pi]) + random.uniform(-0.3, 0.3)) for _ in range(26)]
    prints += [(random.uniform(-0.4, 0.5), random.uniform(-0.6, 0.6), random.uniform(0, 6.3)) for _ in range(5)]
    spots = [(0.0, 0.0, 0.42), (4.05, 0.0, 0.25), (1.76, -0.6, 0.3), (3.04, 0.9, 0.35), (2.4, -1.5, 0.25)]
    hoof_pad(c, name + "_ground", 6.4, 4.8, (0.05, 0.05), prints, mud_mat(), seed + 9, center=(1.5, 0.0), wet_k=0.0, ruts=ruts, spots=spots, step=0.025)
    dg = MB(); dung_piles(dg, [(2.55, 1.6, 7, 0.4), (2.2, -2.0, 5, 1.0)], 0); dg.obj(name + "_dung", [dung_mat()], c)
    hy = MB(); _straws(hy, (2.4, 0.3), (0.5, 1.2), 140, 0.008, 0, lmin=0.04, lmax=0.18); hy.obj(name + "_hay", [hay_loose_mat()], c)
    return c
