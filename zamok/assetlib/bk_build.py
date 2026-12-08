# bk_build.py — деревья BlenderKit в библиотеке растительности (06.12.2026, задача 6а — проба)
# Скачано с согласия пользователя (06.12 ~14:55): White Willow (Andrei Petrukovich, blend 1K — макс. текстура 1024)
# и Silver Birch Tree (Andrei Petrukovich, resolution_2K). Лицензия BlenderKit royalty-free (коммерческое использование можно).
# Источник — C:\Seneshal\Assets\downloads\blenderkit\<id>\<id>.blend (картинки внутри упакованы).
# trees(): переносит деревья в библиотеку — группа vp_bk_trees (только стволы с узлом листвы, низ на нуле, без родителя-пустышки),
# заготовки листьев — vp_bk_parts (в рассев не идут); упакованные картинки -> Assets\textures\flora\bk_<id>\, пути относительные.
# Повторный вызов не дублирует. Шаг flora_build: 'bk_trees'.
# 06.12 (задача 6б, «берёза с желтизной»): variants() — ранняя осень. У берёзы в узле листвы есть вход Autumn: набор листьев
# из коллекции Autumn_leaves вместо зелёной leaves. bk_silver_birch — набор bk_birch_early (3 зелёных + 1 жёлтый: желтизна прядями),
# bk_silver_birch_b — исходный набор Autumn (2 жёлтых + 1 зелёный: заметно пожелтевшая), тот же ствол. Ива — зелёная, как в файле.
import bpy, os, sys
from mathutils import Matrix, Vector
BUILD = r'C:\Seneshal\Assets\build'
if BUILD not in sys.path:
    sys.path.insert(0, BUILD)
import tree_lib as TL

DL = r'C:\Seneshal\Assets\downloads\blenderkit'
TEX = r'C:\Seneshal\Assets\textures\flora'
TREES = {'white_willow': dict(main='White_willow', name='bk_white_willow', author='Andrei Petrukovich', res='1K'),
         'silver_birch': dict(main='Silver birch', name='bk_silver_birch', author='Andrei Petrukovich', res='2K')}


def _sub(name, parent):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in parent.children: parent.children.link(c)
    return c


def trees():
    TL._flora_guard()
    root = bpy.data.collections['veg_protos']
    grp = _sub('vp_bk_trees', root); parts = _sub('vp_bk_parts', root)
    lib_dir = os.path.dirname(bpy.data.filepath); out = {}
    for k, T in TREES.items():
        if bpy.data.objects.get(T['name']) is not None:
            out[k] = 'уже есть'; continue
        path = os.path.join(DL, k, k + '.blend')
        before_img = set(bpy.data.images)
        with bpy.data.libraries.load(path) as (src, dst):
            dst.objects = list(src.objects)
        objs = [o for o in dst.objects if o is not None]
        main = next(o for o in objs if o.name.startswith(T['main']))
        # снять родителя-пустышку, сохранив положение; низ ствола — на ноль
        for o in objs:
            if o.type != 'EMPTY':
                mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
        me = main.data
        me.transform(main.matrix_basis); main.matrix_basis = Matrix.Identity(4)
        zmin = min(v.co.z for v in me.vertices)
        me.transform(Matrix.Translation(Vector((0, 0, -zmin)))); me.update()
        main.name = T['name']; me.name = T['name']
        grp.objects.link(main)
        for o in objs:
            if o is main or o.type == 'EMPTY': continue
            o.name = T['name'] + '_part_' + o.name
            parts.objects.link(o)
        for o in objs:
            if o.type == 'EMPTY': bpy.data.objects.remove(o)
        # упакованные картинки -> файлы в Assets\textures\flora\bk_<id>
        d = os.path.join(TEX, 'bk_' + k); os.makedirs(d, exist_ok=True); n = 0
        for img in set(bpy.data.images) - before_img:
            if img.packed_file is None: continue
            base = bpy.path.clean_name(os.path.splitext(os.path.basename(img.filepath or img.name))[0]) + os.path.splitext(img.filepath or img.name)[1]
            fp = os.path.join(d, base)
            with open(fp, 'wb') as f: f.write(img.packed_file.data)
            img.unpack(method='REMOVE'); img.filepath = bpy.path.relpath(fp, start=lib_dir); img.reload(); n += 1
        main['species'] = k; main['source'] = 'BlenderKit, ' + T['author'] + ', ' + T['res']; main['H'] = round(main.dimensions.z, 2)
        out[k] = dict(faces=len(me.polygons), dims=[round(v, 2) for v in main.dimensions], images=n,
                      mods=[(m.type, m.node_group.name if m.type == 'NODES' and m.node_group else '') for m in main.modifiers])
    # заготовки листьев не должны попадать в кадр: прячем их, а не группу
    for o in parts.objects:
        o.hide_render = True; o.hide_viewport = True
    return out


def _set_in(o, name, val):
    m = o.modifiers[0]
    for it in m.node_group.interface.items_tree:
        if getattr(it, 'in_out', None) == 'INPUT' and it.name == name:
            getattr(m.properties.inputs, it.identifier).value = val; return
    raise KeyError(name)


def variants():
    TL._flora_guard()
    parts = bpy.data.collections['vp_bk_parts']; grp = bpy.data.collections['vp_bk_trees']
    b = bpy.data.objects['bk_silver_birch']; P = 'bk_silver_birch_part_'
    early = bpy.data.collections.get('bk_birch_early') or bpy.data.collections.new('bk_birch_early')
    if early.name not in parts.children: parts.children.link(early)
    for nm in ('leaves_green', 'leaves_green2', 'leaves_green3', 'leaves_yellow'):
        o = bpy.data.objects[P + nm]
        if o.name not in early.objects: early.objects.link(o)
    _set_in(b, 'Autumn', True); _set_in(b, 'Autumn_leaves', early)
    bb = bpy.data.objects.get('bk_silver_birch_b')
    if bb is None:
        bb = b.copy(); bb.name = 'bk_silver_birch_b'; grp.objects.link(bb)
    _set_in(bb, 'Autumn', True); _set_in(bb, 'Autumn_leaves', bpy.data.collections['Autumn'])
    bb['source'] = b.get('source', '') + '; осенний набор листьев'
    # 06.12 ~16:00 (6б, время кадра): прореженная ива — отдельное дерево bk_white_willow_light (густота листвы 0.5 вместо 0.8,
    # тот же ствол); кадр с ивами BK шёл 24-26 с вместо ~7. Проба 0.8/0.5/0.35/0.25: ниже 0.5 время почти не падает,
    # а крона просвечивает. Полная ива bk_white_willow — как в файле BlenderKit (0.8), для крупных планов.
    w = bpy.data.objects['bk_white_willow']; _set_in(w, 'Density', 0.8)
    wl = bpy.data.objects.get('bk_white_willow_light')
    if wl is None:
        wl = w.copy(); wl.name = 'bk_white_willow_light'; grp.objects.link(wl)
    _set_in(wl, 'Density', 0.5); wl['source'] = w.get('source', '') + '; листва прорежена до 0.5'
    return sorted(o.name for o in grp.objects)


_trees_orig = trees
def trees():
    out = _trees_orig(); out['variants'] = variants(); return out
