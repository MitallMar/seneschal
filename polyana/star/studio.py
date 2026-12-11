"""Сцена для морской звезды: свет, камеры, рендер. Запуск в фоне Blender.

  blender -b --python studio.py -- clay      # глина по base.npz
  blender -b --python studio.py -- skin      # готовая кожа по skin.npz
"""
import bpy, sys, math
from pathlib import Path
import numpy as np
from mathutils import Vector

ROOT = Path(r'C:\Polyana\Blender\star')
MODE = 'clay'
if '--' in sys.argv:
    for a in sys.argv[sys.argv.index('--') + 1:]:
        if a in ('clay', 'skin'):
            MODE = a
SRC = ROOT / ('base.npz' if MODE == 'clay' else 'skin.npz')

# ---------- сцена ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.name = 'Морская звезда • 150 мм'
s.unit_settings.system = 'METRIC'
s.unit_settings.length_unit = 'MILLIMETERS'
s.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type = 'OPTIX'
    prefs.refresh_devices()
    for dev in prefs.devices:
        dev.use = dev.type == 'OPTIX'
    if any(dev.use for dev in prefs.devices):
        s.cycles.device = 'GPU'
except Exception as e:
    print('gpu', e)
s.cycles.samples = 14
s.cycles.use_denoising = True
s.cycles.max_bounces = 5
s.view_settings.view_transform = 'AgX'
s.view_settings.look = 'AgX - Medium High Contrast'
s.view_settings.exposure = -0.55
s.render.image_settings.media_type = 'IMAGE'
s.render.image_settings.file_format = 'PNG'
s.render.image_settings.color_mode = 'RGB'
s.render.film_transparent = False
s.world = bpy.data.worlds.new('Сумерки')
s.world.use_nodes = True
bg = s.world.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (0.05, 0.055, 0.06, 1)
bg.inputs['Strength'].default_value = 1.0


def obj(name, data, coll):
    o = bpy.data.objects.new(name, data)
    coll.objects.link(o)
    return o


def aim(o, pos, target):
    o.location = Vector(pos) * 0.001
    o.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()


def light(name, pos, size, power, color, shape='RECTANGLE', ratio=1.0, target=(-10, -10, 4)):
    a = bpy.data.lights.new(name, 'AREA')
    a.energy = power
    a.shape = shape
    a.size = size * 0.001
    if shape == 'RECTANGLE':
        a.size_y = a.size * ratio
    a.color = color
    o = obj(name, a, setup)
    aim(o, pos, target)
    return o


# ---------- материалы ----------
def plain(name, color, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    pr = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    pr.inputs['Base Color'].default_value = (*color, 1)
    pr.inputs['Roughness'].default_value = rough
    return m


# ---------- меш ----------
def make_sand():
    """Грунт: песок Poly Haven 03, 4K, из локальной папки _tex/star."""
    tex_dir = Path(r'C:\Polyana\Blender\_tex\star')
    files = {'diff': tex_dir / 'sand_03_diff_4k.jpg',
             'rough': tex_dir / 'sand_03_rough_4k.jpg',
             'nor': tex_dir / 'sand_03_nor_gl_4k.jpg'}
    if not all(f.is_file() for f in files.values()):
        return plain('Фон • графит', (0.06, 0.065, 0.07), 0.85)
    m = bpy.data.materials.new('Грунт • Sand 03 / Poly Haven')
    m.use_nodes = True
    nd = m.node_tree.nodes
    ln = m.node_tree.links.new
    pr = next(n for n in nd if n.type == 'BSDF_PRINCIPLED')
    tc = nd.new('ShaderNodeTexCoord')
    tc.location = (-1250, 0)
    mp = nd.new('ShaderNodeMapping')
    mp.location = (-1030, 0)
    mp.inputs['Scale'].default_value = (6.0, 6.0, 6.0)
    mp.inputs['Location'].default_value = (0.31, 0.17, 0.0)
    ln(tc.outputs['Object'], mp.inputs[0])

    def tex(key, y):
        im = bpy.data.images.load(str(files[key]))
        im.pack()
        if key != 'diff':
            im.colorspace_settings.name = 'Non-Color'
        t = nd.new('ShaderNodeTexImage')
        t.location = (-800, y)
        t.image = im
        ln(mp.outputs[0], t.inputs[0])
        return t.outputs[0]

    hs = nd.new('ShaderNodeHueSaturation')
    hs.location = (-470, 420)
    hs.inputs['Saturation'].default_value = 0.55
    hs.inputs['Value'].default_value = 0.62
    ln(tex('diff', 430), hs.inputs['Color'])
    ln(hs.outputs[0], pr.inputs['Base Color'])
    ln(tex('rough', 110), pr.inputs['Roughness'])
    nm = nd.new('ShaderNodeNormalMap')
    nm.location = (-430, -240)
    nm.space = 'OBJECT'
    nm.inputs['Strength'].default_value = 0.9
    ln(tex('nor', -220), nm.inputs['Color'])
    ln(nm.outputs[0], pr.inputs['Normal'])
    return m


src = np.load(SRC)
V = src['V'].astype('f') * 0.001
F = src['F'].astype('i')
me = bpy.data.meshes.new('Звезда')
me.vertices.add(len(V))
me.vertices.foreach_set('co', V.ravel())
me.loops.add(F.size)
me.loops.foreach_set('vertex_index', F.ravel())
me.polygons.add(len(F))
me.polygons.foreach_set('loop_start', np.arange(0, F.size, 3, dtype='i'))
me.polygons.foreach_set('use_smooth', np.ones(len(F), dtype=bool))
me.update()

coll_animal = bpy.data.collections.new('01  •  Звезда')
s.collection.children.link(coll_animal)
setup = bpy.data.collections.new('02  •  Фотостудия')
s.collection.children.link(setup)

if MODE == 'clay':
    mat = plain('Глина', (0.52, 0.40, 0.28), 0.62)
else:
    # цвет из вершин + мелкий шум в шероховатость и бамп
    mat = bpy.data.materials.new('Кожа • оранжевая морская звезда')
    mat.use_nodes = True
    nd = mat.node_tree.nodes
    ln = mat.node_tree.links.new
    pr = next(n for n in nd if n.type == 'BSDF_PRINCIPLED')
    pr.inputs['Specular IOR Level'].default_value = 0.22
    pr.inputs['Subsurface Weight'].default_value = 0.0
    pr.inputs['Subsurface Radius'].default_value = (0.9, 0.45, 0.25)
    pr.inputs['Subsurface Scale'].default_value = 0.004
    col = nd.new('ShaderNodeVertexColor')
    col.layer_name = 'Pigment'
    col.location = (-700, 300)
    ln(col.outputs[0], pr.inputs['Base Color'])
    tc = nd.new('ShaderNodeTexCoord')
    tc.location = (-1200, 0)
    for scale, dist, strength, yy in ((4200, 0.00007, 0.35, -300), (900, 0.00016, 0.30, -120)):
        n = nd.new('ShaderNodeTexNoise')
        n.location = (-980, yy)
        n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = 4.0
        n.inputs['Roughness'].default_value = 0.62
        ln(tc.outputs['Object'], n.inputs[0])
        b = nd.new('ShaderNodeBump')
        b.location = (-560, yy)
        b.inputs['Distance'].default_value = dist
        b.inputs['Strength'].default_value = strength
        ln(n.outputs['Factor'], b.inputs['Height'])
        prev = pr.inputs['Normal'].links[0].from_socket if pr.inputs['Normal'].is_linked else None
        if prev:
            ln(prev, b.inputs['Normal'])
        ln(b.outputs[0], pr.inputs['Normal'])
        if yy == -300:
            mr = nd.new('ShaderNodeMapRange')
            mr.location = (-760, 60)
            mr.inputs[3].default_value = 0.52
            mr.inputs[4].default_value = 0.78
            ln(n.outputs['Factor'], mr.inputs[0])
            ln(mr.outputs[0], pr.inputs['Roughness'])
    mat.use_nodes = True
    if MODE == 'skin' and 'C' in src:
        attr = me.color_attributes.new(name='Pigment', type='FLOAT_COLOR', domain='POINT')
        C = np.asarray(src['C'], 'f')
        attr.data.foreach_set('color', np.column_stack((C, np.ones(len(C), 'f'))).ravel())
        me.color_attributes.active_color = attr
me.materials.append(mat)
star = obj('Звезда  •  Скульпт', me, coll_animal)
print('SIZE', tuple(round(v * 1000, 1) for v in star.dimensions), len(me.vertices), len(me.polygons))

# ---------- свет ----------
light('Окно', (-120, -160, 265), 210, 1.25, (1, .94, .86), 'DISK', target=(-5, -5, 6))
light('Отражатель', (185, -150, 120), 190, 0.55, (.77, .88, 1), 'DISK', target=(0, 0, 5))
light('Контровой', (65, 200, 165), 170, 1.25, (1, .955, .88), 'RECTANGLE', .6, target=(0, 0, 6))
light('Заполняющий', (10, -190, 55), 200, 0.40, (.8, .89, 1), 'RECTANGLE', .45, target=(0, 0, 4))
_n_low = light('Низ', (0, -40, -150), 220, 0.95, (1, .95, .9), 'DISK', target=(0, 0, 6))
_n_low.hide_render = True

# ---------- фон ----------
floor_me = bpy.data.meshes.new('Подиум')
verts = [(-3000, -3000, 0), (3000, -3000, 0), (3000, 3000, 0), (-3000, 3000, 0)]
floor_me.from_pydata(verts, [], [(0, 1, 2, 3)])
floor_me.update()
floor_me.materials.append(make_sand())
obj('Подиум', floor_me, setup)

# ---------- камеры ----------
def camera(name, pos, target, lens):
    a = bpy.data.cameras.new(name)
    a.lens = lens
    a.clip_start = 0.001
    a.clip_end = 12
    o = obj(name, a, setup)
    aim(o, pos, target)
    return o


CAMS = [
    ('01  •  Вид сверху', (0, 0, 430), (0, 0, 6), 80),
    ('02  •  Три четверти', (150, -215, 155), (0, 0, 6), 65),
    ('03  •  Профиль', (0, -310, 42), (0, 0, 8), 90),
    ('04  •  Макро', (72, -98, 125), (10, -10, 6), 58),
    ('05  •  Низ', (0, 0, -235), (0, 0, 7), 85),
]
cams = [camera(n, p, t, l) for n, p, t, l in CAMS]


def render(cam, w, h, path, samples=14, hide_floor=False):
    floor_ob = bpy.data.objects['Подиум']
    floor_ob.hide_render = hide_floor
    bpy.data.objects['Низ'].hide_render = not hide_floor
    s.camera = cam
    s.render.resolution_x = w
    s.render.resolution_y = h
    s.cycles.samples = samples
    s.render.filepath = str(Path(path).resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    tag = 'c' if MODE == 'clay' else 'f'
    final = 'final' in sys.argv
    size = 1200 if final else 760
    samples = 48 if final else 14
    out = ROOT / 'outputs' if final else ROOT
    out.mkdir(parents=True, exist_ok=True)
    for i, c in enumerate(cams):
        render(c, size, size, out / f'{tag}{i}.png', samples=samples, hide_floor=(i == 4))
    if final:
        import numpy as _np
        span = 2 * float(_np.hypot(V[:, 0], V[:, 1]).max()) * 1000
        star['Размах, мм'] = round(span, 1)
        star['Окраска'] = 'Pigment • цвет в вершинах'
        star['Иглы'] = 'геометрия, сдвиг вершин по нормали'
        for ob in setup.objects:
            ob.hide_select = True
        s.camera = cams[0]
        bpy.context.view_layer.objects.active = star
        star.select_set(True)
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(r'C:\Polyana\Blender\star.blend')), compress=True)
        print('SAVED blend')
    print('DONE', MODE)






