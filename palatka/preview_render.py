# Облачное превью: палатка (наши сетки) + каркас + два ложа, Cycles CPU.
import bpy, sys, math, os
import numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
T2, TENT, BED, OUT = argv[:4]
SHOTS = argv[4].split(',') if len(argv) > 4 else ['out', 'top', 'in']
ORIG = len(argv) > 5 and argv[5] == 'orig'
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def imp(p):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=p)
    return [o for o in bpy.data.objects if o not in before and o.type == 'MESH']


def img(p, cs):
    i = bpy.data.images.load(p, check_existing=True); i.colorspace_settings.name = cs; return i


def mat(name, d, base, uv='UV0', tiling=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(b.outputs[0], o.inputs[0])
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = uv
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (tiling, tiling, 1)
    nt.links.new(uvn.outputs[0], mp.inputs[0])
    def tex(f, cs):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(d + '/' + f, cs); nt.links.new(mp.outputs[0], t.inputs[0]); return t
    bc = tex(base + '_BC.tga', 'sRGB'); nt.links.new(bc.outputs[0], b.inputs['Base Color'])
    orm = tex(base + '_ORM.png', 'Non-Color'); sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(orm.outputs[0], sep.inputs[0]); nt.links.new(sep.outputs[1], b.inputs['Roughness'])
    n = tex(base + '_N_DX.png', 'Non-Color')
    sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(n.outputs[0], sp.inputs[0])
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; nt.links.new(sp.outputs[1], inv.inputs[1])
    cb = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sp.outputs[0], cb.inputs[0]); nt.links.new(inv.outputs[0], cb.inputs[1]); nt.links.new(sp.outputs[2], cb.inputs[2])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.uv_map = uv; nt.links.new(cb.outputs[0], nm.inputs[1]); nt.links.new(nm.outputs[0], b.inputs['Normal'])
    return m


# палатка
if ORIG:
    cloth = imp(TENT + '/Meshes/SK_TentCloth.fbx')[0]; uvname = cloth.data.uv_layers[0].name
    frame = imp(TENT + '/Meshes/SM_Frame.fbx')[0]
else:
    cloth = imp(T2 + '/SM_Tent2_Render.fbx')[0]; uvname = 'UV1'
    frame = imp(T2 + '/SM_Tent2_Frame.fbx')[0]
for s in cloth.material_slots:
    base = s.material.name.replace('Tent2_', '').split('.')[0]
    s.material = mat('C_' + base, TENT + '/Maps', base, uvname)
for s in frame.material_slots:
    base = s.material.name.replace('Tent2_', '').split('.')[0]
    s.material = mat('F_' + base, TENT + '/Maps', base, frame.data.uv_layers[0].name)
for p in cloth.data.polygons: p.use_smooth = True

# ложа: застеленное слева (−X), откинутое справа (+X), изголовье к задней стене (+Y), вход — −Y
beds = []
for f, x in (('SM_Bed_Made', -0.44), ('SM_Bed_TurnedDown', 0.44)):
    b = imp(BED + '/Meshes/%s.fbx' % f)[0]; b.location = (x, 0.20, 0.0); beds.append(b)
    for s in b.material_slots:
        base = s.material.name.split('.')[0]
        s.material = mat('B_' + base, BED + '/Maps', base, b.data.uv_layers[0].name)

# земля
bpy.ops.mesh.primitive_plane_add(size=14, location=(0, 0, 0))
g = bpy.context.object; gm = bpy.data.materials.new('ground'); gm.use_nodes = True
gb = gm.node_tree.nodes['Principled BSDF']; gb.inputs['Base Color'].default_value = (0.11, 0.085, 0.055, 1); gb.inputs['Roughness'].default_value = 0.95
g.data.materials.append(gm)

# свет: низкое солнце + небо
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 4.0; sun.angle = math.radians(2)
so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so); so.rotation_euler = (math.radians(58), 0, math.radians(35))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.65, 0.8, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.6

sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1100, 720
sc.view_settings.view_transform = 'AgX'


def cam(name, loc, look, lens=35, ortho=None):
    c = bpy.data.cameras.new(name); c.lens = lens; c.clip_start = 0.01
    if ortho: c.type = 'ORTHO'; c.ortho_scale = ortho
    o = bpy.data.objects.new(name, c); sc.collection.objects.link(o); o.location = loc
    d = np.array(look) - np.array(loc)
    o.rotation_euler = (math.atan2(math.hypot(d[0], d[1]), -d[2]), 0, math.atan2(d[1], d[0]) - math.pi / 2)
    return o


pre = 'orig_' if ORIG else ''
if 'out' in SHOTS:
    sc.camera = cam('c_out', (-3.4, -4.6, 1.5), (0, -0.2, 0.6), 30)
    sc.render.filepath = OUT + '/%s1_snaruzhi.png' % pre; bpy.ops.render.render(write_still=True)
if 'top' in SHOTS:
    cloth.hide_render = True
    sc.camera = cam('c_top', (0, 0, 6), (0, 0.0001, 0), ortho=3.6)
    sc.render.resolution_x, sc.render.resolution_y = 900, 1000
    sc.render.filepath = OUT + '/%s2_sverhu_bez_tkani.png' % pre; bpy.ops.render.render(write_still=True)
    cloth.hide_render = False
    sc.render.resolution_x, sc.render.resolution_y = 1100, 720
if 'in' in SHOTS:
    # изнутри, у изголовья, на задний правый нижний угол — видно, сходится ли стена с землёй
    sc.view_settings.exposure = 3.0; sc.cycles.samples = 32
    sc.camera = cam('c_in', (0.93, -0.75, 0.24), (1.12, 0.9, 0.0), 24)
    sc.render.filepath = OUT + '/%s3_iznutri_niz_steny.png' % pre; bpy.ops.render.render(write_still=True)
