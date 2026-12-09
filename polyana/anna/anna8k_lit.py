
# anna8k_lit.py — освещённый рендер головы новой Анны (временные свет и камера; кожа с рассеянием).
import bpy, math, os
from mathutils import Vector

def _skin_sss(mat, on=True, weight=0.5, scale=0.003):
    b = [n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    b.inputs["Subsurface Weight"].default_value = weight if on else 0.0
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.4, 0.25)
    b.inputs["Subsurface Scale"].default_value = scale

def render_lit8k(name, out_dir, res=1100, samples=96, cam_az=30, cam_el=4, dist=0.62, lens=85, target=(0.0, -0.04, 1.45), show=("Anna8K_Body",)):
    os.makedirs(out_dir, exist_ok=True)
    sc = bpy.context.scene; r = sc.render; rig = bpy.data.objects.get("Anna8K_Rig")
    sv = dict(cam=sc.camera, eng=r.engine, rx=r.resolution_x, ry=r.resolution_y, rp=r.resolution_percentage, fp=r.filepath, film=r.film_transparent,
              cm=r.image_settings.color_mode, samples=sc.cycles.samples, den=sc.cycles.use_denoising, world=sc.world,
              hide={o.name: o.hide_render for o in sc.objects}, pose=rig.data.pose_position if rig else None)
    made = []
    try:
        if rig: rig.data.pose_position = 'REST'
        for o in sc.objects: o.hide_render = o.name not in show
        t = Vector(target)
        def area(nm, power, size, offs):
            ld = bpy.data.lights.new(nm, 'AREA'); ld.energy = power; ld.size = size
            lo = bpy.data.objects.new(nm, ld); sc.collection.objects.link(lo); lo.location = t + Vector(offs)
            lo.rotation_euler = (t - lo.location).to_track_quat('-Z', 'Y').to_euler(); made.append(lo); return lo
        area("_k8", 28, 0.5, (-0.55, -0.75, 0.45)); area("_f8", 7, 1.0, (0.8, -0.6, 0.1)); area("_r8", 22, 0.4, (0.4, 0.7, 0.35))
        w = bpy.data.worlds.get("_grey8k") or bpy.data.worlds.new("_grey8k"); w.use_nodes = True
        bg = w.node_tree.nodes.get("Background"); bg.inputs[0].default_value = (0.18, 0.18, 0.18, 1); bg.inputs[1].default_value = 0.35
        sc.world = w
        cd = bpy.data.cameras.new("_c8"); cd.lens = lens; cd.clip_start = 0.01; cam = bpy.data.objects.new("_c8", cd); sc.collection.objects.link(cam); made.append(cam)
        a = math.radians(cam_az); e = math.radians(cam_el)
        cam.location = t + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
        cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler(); sc.camera = cam
        r.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
        r.resolution_x = r.resolution_y = res; r.resolution_percentage = 100; r.film_transparent = False; r.image_settings.color_mode = 'RGB'
        path = os.path.join(out_dir, name + ".png"); r.filepath = path; bpy.ops.render.render(write_still=True)
    finally:
        sc.camera = sv["cam"]; r.engine = sv["eng"]; r.resolution_x = sv["rx"]; r.resolution_y = sv["ry"]; r.resolution_percentage = sv["rp"]
        r.filepath = sv["fp"]; r.film_transparent = sv["film"]; r.image_settings.color_mode = sv["cm"]; sc.cycles.samples = sv["samples"]; sc.cycles.use_denoising = sv["den"]; sc.world = sv["world"]
        for o in sc.objects:
            if o.name in sv["hide"]: o.hide_render = sv["hide"][o.name]
        if rig: rig.data.pose_position = sv["pose"]
        for o in made:
            d = o.data; bpy.data.objects.remove(o)
            if isinstance(d, bpy.types.Light): bpy.data.lights.remove(d)
            elif isinstance(d, bpy.types.Camera): bpy.data.cameras.remove(d)
    return path
