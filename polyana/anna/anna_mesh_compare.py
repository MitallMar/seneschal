
# anna_mesh_compare.py — сравнение вариантов сетки Анны с 8K-видами и между собой (Workbench).
import bpy, numpy as np, os, math, bmesh
from mathutils import Vector
OUT = r"C:\Polyana\Blender\_ref\anna\astra8k_check\p2cmp"
ASTRA = r"C:\Polyana\Blender\_ref\anna\astra8k_check"

def world_co(ob, rest=True):
    rig = bpy.data.objects.get("Anna_Rig"); old = rig.data.pose_position if rig else None
    if rig and rest: rig.data.pose_position = 'REST'; bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); oe = ob.evaluated_get(dg); me = oe.to_mesh()
    c = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", c); oe.to_mesh_clear()
    if rig and rest: rig.data.pose_position = old
    M = np.array(ob.matrix_world); return c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]

def loose_parts(ob):
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
    seen = np.zeros(len(bm.verts), bool); parts = []
    for v in bm.verts:
        if seen[v.index]: continue
        st = [v]; seen[v.index] = True; idx = []
        while st:
            x = st.pop(); idx.append(x.index)
            for e in x.link_edges:
                y = e.other_vert(x)
                if not seen[y.index]: seen[y.index] = True; st.append(y)
        parts.append(idx)
    nm = sum(1 for e in bm.edges if not e.is_manifold); bm.free(); return parts, nm

def find_eyes(ob, B=None, parts=None):
    if B is None: B = world_co(ob, rest=False)
    if parts is None: parts, _ = loose_parts(ob)
    eyes = []
    for idx in parts:
        if not (50 <= len(idx) <= 140): continue
        P = B[idx]; c = P.mean(0); ext = np.ptp(P, 0)
        if 1.43 < c[2] < 1.50 and abs(c[0]) < 0.05 and 0.02 < ext.max() < 0.045 and ext[1] > 0.012:
            eyes.append(P[np.argmin(P[:, 1])])
    eyes = sorted(eyes, key=lambda p: -p[0])
    return eyes  # [her left (+x), her right]

def _render(show, cam_setup, path, res, transparent=False, rest=True):
    sc = bpy.context.scene; r = sc.render; rig = bpy.data.objects.get("Anna_Rig"); s = sc.display.shading
    sv = dict(cam=sc.camera, eng=r.engine, rx=r.resolution_x, ry=r.resolution_y, rp=r.resolution_percentage, fp=r.filepath,
              film=r.film_transparent, cm=r.image_settings.color_mode, hide={o.name: o.hide_render for o in sc.objects},
              pose=rig.data.pose_position if rig else None, light=s.light, ct=s.color_type, sc_=tuple(s.single_color), cav=s.show_cavity,
              vt=sc.view_settings.view_transform, look=sc.view_settings.look)
    cd = bpy.data.cameras.new("_cmpcam"); cam = bpy.data.objects.new("_cmpcam", cd); sc.collection.objects.link(cam)
    try:
        if rig and rest: rig.data.pose_position = 'REST'
        for o in sc.objects: o.hide_render = o.name not in show
        cam_setup(cam, cd); sc.camera = cam
        r.engine = 'BLENDER_WORKBENCH'; r.resolution_x = res[0]; r.resolution_y = res[1]; r.resolution_percentage = 100
        r.film_transparent = transparent; r.image_settings.color_mode = 'RGBA'
        s.light = 'STUDIO'; s.color_type = 'SINGLE'; s.single_color = (0.75, 0.72, 0.70); s.show_cavity = True
        sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
        r.filepath = path; bpy.ops.render.render(write_still=True)
    finally:
        sc.camera = sv["cam"]; r.engine = sv["eng"]; r.resolution_x = sv["rx"]; r.resolution_y = sv["ry"]; r.resolution_percentage = sv["rp"]
        r.filepath = sv["fp"]; r.film_transparent = sv["film"]; r.image_settings.color_mode = sv["cm"]
        for o in sc.objects:
            if o.name in sv["hide"]: o.hide_render = sv["hide"][o.name]
        if rig: rig.data.pose_position = sv["pose"]
        s.light = sv["light"]; s.color_type = sv["ct"]; s.single_color = sv["sc_"]; s.show_cavity = sv["cav"]
        sc.view_settings.view_transform = sv["vt"]; sc.view_settings.look = sv["look"]
        bpy.data.objects.remove(cam); bpy.data.cameras.remove(cd)
    return path

def persp(target, az, el, dist, lens=85):
    def f(cam, cd):
        cd.lens = lens; cd.clip_start = 0.01; t = Vector(target); a = math.radians(az); e = math.radians(el)
        d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        cam.location = t + d * dist; cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
    return f

def ortho_front(cx, cz, scale):
    def f(cam, cd):
        cd.type = 'ORTHO'; cd.ortho_scale = scale; cd.clip_start = 0.01; cd.clip_end = 10
        cam.location = (cx, -1.0, cz); cam.rotation_euler = (math.radians(90), 0, 0)
    return f

def ortho_az(az, scale=1.8, center=(0, 0, 0.82)):
    def f(cam, cd):
        cd.type = 'ORTHO'; cd.ortho_scale = scale; cd.clip_start = 0.01; cd.clip_end = 10
        a = math.radians(az); d = Vector((math.sin(a), -math.cos(a), 0)); t = Vector(center)
        cam.location = t + d * 2.0; cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
    return f

def load_rgba(p):
    im = bpy.data.images.load(p, check_existing=False); w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)[::-1]

def save_rgb(arr, path):
    s4 = np.concatenate([np.clip(arr, 0, 1), np.ones(arr.shape[:2] + (1,), np.float32)], axis=2)[::-1]
    out = bpy.data.images.new("_tmp_s", arr.shape[1], arr.shape[0], alpha=False)
    out.pixels.foreach_set(np.ascontiguousarray(s4).ravel()); out.filepath_raw = path; out.file_format = 'PNG'; out.save(); bpy.data.images.remove(out)
