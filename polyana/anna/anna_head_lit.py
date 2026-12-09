
# Освещённый рендер головы Анны для сравнения вариантов текстуры/материала кожи.
import bpy, math, os
from mathutils import Vector

def _lit_head_mat(name, image, skin=False):
    src = bpy.data.materials["Anna_Head_mat"]
    old = bpy.data.materials.get(name)
    if old: bpy.data.materials.remove(old)
    m = src.copy(); m.name = name; nt = m.node_tree; L = nt.links
    nt.nodes["Image Texture"].image = bpy.data.images[image]
    if not skin: return m
    bsdf = nt.nodes["Principled BSDF"]
    att = nt.nodes.new("ShaderNodeAttribute"); att.attribute_type = 'GEOMETRY'; att.attribute_name = "is_head_skin"
    # рассеяние в коже
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 0.6
    L.new(att.outputs["Fac"], mul.inputs[0]); L.new(mul.outputs[0], bsdf.inputs["Subsurface Weight"])
    bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.4, 0.25)
    bsdf.inputs["Subsurface Scale"].default_value = 0.0025
    # процедурные поры: Вороной (мелкие ямки) + шум, только на коже
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.feature = 'F1'; vor.inputs["Scale"].default_value = 1100.0
    vor.inputs["Randomness"].default_value = 1.0
    L.new(tc.outputs["Object"], vor.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.0; mr.inputs["From Max"].default_value = 0.35
    mr.inputs["To Min"].default_value = 0.0; mr.inputs["To Max"].default_value = 1.0
    L.new(vor.outputs["Distance"], mr.inputs["Value"])
    noi = nt.nodes.new("ShaderNodeTexNoise"); noi.inputs["Scale"].default_value = 2500.0; noi.inputs["Detail"].default_value = 2.0
    L.new(tc.outputs["Object"], noi.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMath"); mix.operation = 'MULTIPLY_ADD'
    L.new(noi.outputs["Fac"], mix.inputs[0]); mix.inputs[1].default_value = 0.25; L.new(mr.outputs["Result"], mix.inputs[2])
    hm = nt.nodes.new("ShaderNodeMath"); hm.operation = 'MULTIPLY'
    L.new(mix.outputs[0], hm.inputs[0]); L.new(att.outputs["Fac"], hm.inputs[1])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.7; bump.inputs["Distance"].default_value = 0.0005
    L.new(hm.outputs[0], bump.inputs["Height"])
    nm = nt.nodes["Normal Map"]; L.new(nm.outputs["Normal"], bump.inputs["Normal"])
    L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m

def render_lit(variants, out_dir, res=1200, samples=96, cam_az=30, cam_el=4, dist=0.62, lens=85, target=(0.0, -0.03, 1.455)):
    """variants: [(имя, картинка_головы, skin:bool)]"""
    os.makedirs(out_dir, exist_ok=True)
    sc = bpy.context.scene; r = sc.render
    rig = bpy.data.objects["Anna_Rig"]; body = bpy.data.objects["Anna_Body"]
    saved = dict(camera=sc.camera, engine=r.engine, rx=r.resolution_x, ry=r.resolution_y, rp=r.resolution_percentage,
                 world=sc.world, fp=r.filepath, ff=r.image_settings.file_format, samples=sc.cycles.samples,
                 den=sc.cycles.use_denoising, pose=rig.data.pose_position, film=r.film_transparent,
                 hide={o.name: o.hide_render for o in sc.objects},
                 slots=[(s.link, s.material) for s in body.material_slots])
    keep = {"Anna_Body", "Anna_Eye.L", "Anna_Eye.R", "Anna_Cornea.L", "Anna_Cornea.R"}
    world = bpy.data.worlds.get("_lit_world") or bpy.data.worlds.new("_lit_world"); world.use_nodes = True
    bg = world.node_tree.nodes.get("Background"); bg.inputs["Color"].default_value = (0.18, 0.18, 0.2, 1); bg.inputs["Strength"].default_value = 0.35
    made = []
    def light(name, power, size, loc, color=(1, 1, 1)):
        ld = bpy.data.lights.new(name, 'AREA'); ld.energy = power; ld.size = size; ld.color = color
        o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); made.append(o); return o
    t = Vector(target)
    light("_key", 28, 0.5, t + Vector((-0.55, -0.75, 0.45)), (1.0, 0.95, 0.9))
    light("_fill", 7, 1.0, t + Vector((0.8, -0.6, 0.1)), (0.9, 0.95, 1.0))
    light("_rim", 22, 0.4, t + Vector((0.4, 0.8, 0.5)))
    cd = bpy.data.cameras.new("_lit_cam"); cd.lens = lens; cd.clip_start = 0.01
    cam = bpy.data.objects.new("_lit_cam", cd); sc.collection.objects.link(cam); made.append(cam)
    a, e = math.radians(cam_az), math.radians(cam_el)
    cam.location = t + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
    cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
    files = []
    try:
        rig.data.pose_position = 'REST'
        for o in sc.objects:
            if o.type == 'MESH' and o.name not in keep: o.hide_render = True
        sc.camera = cam; sc.world = world; r.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
        r.resolution_x = res; r.resolution_y = res; r.resolution_percentage = 100; r.film_transparent = False
        r.image_settings.file_format = 'PNG'
        hidx = [i for i, m in enumerate(body.data.materials) if m and m.name == "Anna_Head_mat"][0]
        for name, image, skin in variants:
            mat = _lit_head_mat("_lit_" + name, image, skin)
            for i, s in enumerate(body.material_slots):
                if i == hidx: s.link = 'OBJECT'; s.material = mat
            path = os.path.join(out_dir, f"lit_{name}.png"); r.filepath = path
            bpy.ops.render.render(write_still=True); files.append(path)
            s = body.material_slots[hidx]; s.material = None; s.link = 'DATA'
    finally:
        s = body.material_slots
        for sl, (lk, mt) in zip(body.material_slots, saved["slots"]):
            if sl.link == 'OBJECT': sl.material = None
            sl.link = lk
            if lk == 'OBJECT': sl.material = mt
        rig.data.pose_position = saved["pose"]
        for o in sc.objects:
            if o.name in saved["hide"]: o.hide_render = saved["hide"][o.name]
        sc.camera = saved["camera"]; sc.world = saved["world"]; r.engine = saved["engine"]
        r.resolution_x, r.resolution_y, r.resolution_percentage = saved["rx"], saved["ry"], saved["rp"]
        r.filepath = saved["fp"]; r.image_settings.file_format = saved["ff"]; r.film_transparent = saved["film"]
        sc.cycles.samples, sc.cycles.use_denoising = saved["samples"], saved["den"]
        for o in made:
            d = o.data; bpy.data.objects.remove(o)
            (bpy.data.cameras if isinstance(d, bpy.types.Camera) else bpy.data.lights).remove(d)
        for n in [v[0] for v in variants]:
            m = bpy.data.materials.get("_lit_" + n)
            if m: bpy.data.materials.remove(m)
    return files
