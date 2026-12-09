
# Рендер ракурсов головы Анны «только текстура» (свечение, без света) для перерисовки и проекции.
# Запуск в Blender: exec(open(path).read()); render_views([...], out_dir)
import bpy, json, math, os
from mathutils import Vector

def _emit_mat(name, image, uvmap):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = uvmap
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images[image]; tx.interpolation = 'Cubic'
    em = nt.nodes.new("ShaderNodeEmission"); out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(uv.outputs[0], tx.inputs["Vector"]); nt.links.new(tx.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs[0])
    return m

def _emit_eye():
    src = bpy.data.materials["Anna_Eye"]
    m = bpy.data.materials.get("_emit_eye")
    if m: bpy.data.materials.remove(m)
    m = src.copy(); m.name = "_emit_eye"; nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]; col = bsdf.inputs["Base Color"].links[0].from_socket
    em = nt.nodes.new("ShaderNodeEmission"); out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
    nt.links.new(col, em.inputs["Color"]); nt.links.new(em.outputs[0], out.inputs[0])
    return m

def render_views(views, out_dir, res=1536, ortho_scale=0.22, center=(0.0, -0.02, 1.46), dist=1.0, samples=16, head_image="anna_head_basecolor"):
    """views: [(имя, азимут°, высота°)], азимут 0 = спереди (камера на -Y), +90 = её левый бок (+X)."""
    os.makedirs(out_dir, exist_ok=True)
    sc = bpy.context.scene; r = sc.render; vs = sc.view_settings
    rig = bpy.data.objects["Anna_Rig"]; body = bpy.data.objects["Anna_Body"]
    eyes = [bpy.data.objects[n] for n in ("Anna_Eye.L", "Anna_Eye.R")]
    keep = {body.name} | {e.name for e in eyes}
    saved = dict(camera=sc.camera, engine=r.engine, rx=r.resolution_x, ry=r.resolution_y, rp=r.resolution_percentage,
                 film=r.film_transparent, vt=vs.view_transform, look=vs.look, exp=vs.exposure, gam=vs.gamma,
                 world=sc.world, fp=r.filepath, ff=r.image_settings.file_format, cm=r.image_settings.color_mode,
                 dith=r.dither_intensity, samples=sc.cycles.samples, den=sc.cycles.use_denoising,
                 fw=sc.cycles.filter_width, pose=rig.data.pose_position,
                 hide={o.name: o.hide_render for o in sc.objects},
                 slots={o.name: [(s.link, s.material) for s in o.material_slots] for o in [body] + eyes})
    world = bpy.data.worlds.get("_black_world") or bpy.data.worlds.new("_black_world")
    world.use_nodes = True; bg = world.node_tree.nodes.get("Background")
    if bg: bg.inputs["Color"].default_value = (0, 0, 0, 1); bg.inputs["Strength"].default_value = 0
    cam_data = bpy.data.cameras.new("_view_cam"); cam_data.type = 'ORTHO'; cam_data.ortho_scale = ortho_scale
    cam_data.clip_start = 0.01; cam_data.clip_end = 10; cam_data.sensor_fit = 'AUTO'
    cam = bpy.data.objects.new("_view_cam", cam_data); sc.collection.objects.link(cam)
    m_body = _emit_mat("_emit_body", "anna_basecolor", "UVMap")
    m_head = _emit_mat("_emit_head", head_image, "UV_Head")
    m_eye = _emit_eye()
    info = []
    try:
        rig.data.pose_position = 'REST'
        for o in sc.objects:
            if o.type in ('MESH', 'CURVE', 'SURFACE', 'META', 'FONT', 'VOLUME', 'GPENCIL', 'GREASEPENCIL') and o.name not in keep:
                o.hide_render = True
        for i, s in enumerate(body.material_slots):
            s.link = 'OBJECT'; s.material = m_head if (body.data.materials[i] and body.data.materials[i].name == "Anna_Head_mat") else m_body
        for e in eyes:
            for s in e.material_slots: s.link = 'OBJECT'; s.material = m_eye
        sc.world = world; sc.camera = cam
        r.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = False; sc.cycles.filter_width = 1.0
        r.resolution_x = res; r.resolution_y = res; r.resolution_percentage = 100
        r.film_transparent = True; r.dither_intensity = 0
        vs.view_transform = 'Standard'; vs.look = 'None'; vs.exposure = 0; vs.gamma = 1
        r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'
        c = Vector(center)
        for name, az, el in views:
            a, e_ = math.radians(az), math.radians(el)
            cam.location = c + Vector((math.sin(a) * math.cos(e_), -math.cos(a) * math.cos(e_), math.sin(e_))) * dist
            cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
            bpy.context.view_layer.update()
            path = os.path.join(out_dir, f"view_{name}.png"); r.filepath = path
            bpy.ops.render.render(write_still=True)
            info.append({"name": name, "az": az, "el": el, "file": path, "matrix_world": [list(row) for row in cam.matrix_world],
                         "ortho_scale": ortho_scale, "res": res})
        with open(os.path.join(out_dir, "views.json"), "w") as f:
            json.dump({"center": list(center), "dist": dist, "views": info}, f, indent=1)
    finally:
        rig.data.pose_position = saved["pose"]
        for o in sc.objects:
            if o.name in saved["hide"]: o.hide_render = saved["hide"][o.name]
        for on, lst in saved["slots"].items():
            o = bpy.data.objects[on]
            for s, (lk, mt) in zip(o.material_slots, lst):
                if s.link == 'OBJECT': s.material = None
                s.link = lk
                if lk == 'OBJECT': s.material = mt
        sc.camera = saved["camera"]; sc.world = saved["world"]; r.engine = saved["engine"]
        r.resolution_x, r.resolution_y, r.resolution_percentage = saved["rx"], saved["ry"], saved["rp"]
        r.film_transparent = saved["film"]; r.dither_intensity = saved["dith"]
        vs.view_transform, vs.look, vs.exposure, vs.gamma = saved["vt"], saved["look"], saved["exp"], saved["gam"]
        r.filepath = saved["fp"]; r.image_settings.file_format = saved["ff"]; r.image_settings.color_mode = saved["cm"]
        sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.filter_width = saved["samples"], saved["den"], saved["fw"]
        bpy.data.objects.remove(cam); bpy.data.cameras.remove(cam_data)
    return info
