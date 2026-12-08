# flora_build.py — пересборка образцов растительности «Сенешаля».
#
# Работает ТОЛЬКО в файле C:\Seneshal\Assets\seneshal_flora.blend (там veg_protos — своя коллекция).
# В файле замка образцы подключены ссылкой, и пересобирать их там нельзя.
#
# Из окна Blender (файл растительности открыт), в консоли Python:
#   import sys; sys.path.insert(0, r'C:\Seneshal\Assets\build'); import flora_build as FB
#   FB.run('patches')                  # один шаг
#   FB.run('herbs', 'meadow')          # несколько шагов по порядку
#   FB.steps()                         # список шагов
# Фоном, без окна (из любого Blender, например через MCP в замке):
#   blender -b --factory-startup "C:\Seneshal\Assets\seneshal_flora.blend" --python-expr
#     "import sys; sys.path.insert(0, r'C:\Seneshal\Assets\build'); import flora_build as FB; FB.run('patches'); FB.save()"
# После сохранения библиотеки — в замке перезагрузить её (Outliner → Blender File → seneshal_flora.blend → Reload).
#
# Модули постройки (главные копии):
#   tree_lib.py        — свои деревья, кусты, тростник, рогоз, осока
#   herb_build.py      — свои травы и пятна луговой травы (из herb_lib.py замка)
#   veg_patch_build.py — пятна травы из Poly Haven (из veg_lib.py замка)
#   stone_build.py     — дорожные камешки (из road_lib.py замка)
#   field_build.py     — суслоны, овёс, всходы, стерня, комья пашни (06.12, задача 8)
#   edge_build.py      — крапива, спорыш, куртины у стен и обочин, стога на жерди (06.12, задача 7)
#   flower_build.py    — цветы и разнотравье ранней осени и их куртины (06.12.2026, задача 3а)
#   shore_build.py     — кубышка на воде, камни и плавник Poly Haven (06.12.2026, задача 4)

import bpy, sys, os, shutil, time, importlib

BUILD = r'C:\Seneshal\Assets\build'
BACKUP = r'C:\Seneshal\Assets_backup'
if BUILD not in sys.path:
    sys.path.insert(0, BUILD)

# шаг: (модуль, функция, что строит)
STEPS = {
    'trees':       ('tree_lib',        'build',        'свои деревья и кусты: vp_tr_dry, vp_tr_wet, vp_sh_dry, vp_sh_wet'),
    'water_herbs': ('tree_lib',        'build_herbs',  'тростник, рогоз, осока: vp_reed, vp_cattail, vp_sedge'),
    'herbs':       ('herb_build',      'build',        'свои травы: vp_h_cocksfoot, vp_h_timothy, vp_h_bent, vp_h_clover, vp_h_plantain, vp_h_dry'),
    'meadow':      ('herb_build',      'patches',      'пятна луговой травы vp_patch_mtall, vp_patch_mlow (берут свои травы и Poly Haven — после herbs)'),
    'patches':     ('veg_patch_build', 'patches',      'пятна травы vp_patch_tall, vp_patch_short (из Poly Haven vp_gm1, vp_gm2, vp_gb)'),
    'road_stones': ('stone_build',     'stone_protos', 'дорожные камешки vp_road_stones'),
    'flowers':     ('flower_build',    'build',        'цветы и разнотравье (3а): vp_f_plants — 12 видов по 3 варианта'),
    'flower_patches': ('flower_build', 'patches',      'куртины цветов vp_fl_meadow, vp_fl_ruderal, vp_fl_dry (после flowers; берут _merge из herb_build)'),
    'nuphar':      ('shore_build',     'nuphar',       'кубышка на воде vp_nuphar - пятна листьев ×5 (06.12, задача 4)'),
    'bk_trees':    ('bk_build',        'trees',        'деревья BlenderKit vp_bk_trees: ива белая, берёза повислая (06.12, задача 6а - проба); заготовки листьев - vp_bk_parts'),
    'shore_props': ('shore_build',     'props',        'камни и плавник Poly Haven vp_rocks, vp_driftwood (06.12, задача 4; импорт из Assets\\downloads\\polyhaven, повтор не дублирует)'),
    'edge_plants': ('edge_build',      'build',        'крапива и спорыш vp_e_plants (06.12, задача 7 — мелочи у стен и дорог)'),
    'edge_patches': ('edge_build',     'patches',      'куртины крапивы vp_e_nettle, ковёр обочин vp_e_wayside, гнёзда vp_e_wayplants (после edge_plants, herbs, flowers)'),
    'hay':         ('edge_build',      'hay',          'стога на жерди vp_e_hay ×4 (e_hay_3 — старый, потемневший; 06.12, задача 7)'),
    'field':       ('field_build',     'build',        'поле-пашня (06.12, задача 8): суслоны vp_fd_shock ×4, овёс vp_fd_oat, всходы vp_fd_sprt, стерня vp_fd_stub, комья vp_fd_clod'),
}


# Ручные правки, которые повторяются после постройки (иначе пересборка их сотрёт).
# alder_2 — «палки над кронами» (06.12.2026, ночной ролик): голая кора в верхней половине кроны дальше 0.5 м
# от листьев или в верхних 15 см кроны. Убирает 82 грани коры; сверено: после пересборки + обрезки
# геометрия совпадает с той, что была в библиотеке, один в один.
TRIM = {'alder_2': dict(dist=0.5, top=0.15)}


def trim_bare_bark(o, dist=0.5, top=0.15):
    """убрать грани коры (материал bark*) в верхней половине кроны, дальше dist от листьев (leaf*) или в верхних top м кроны"""
    import bmesh
    from mathutils.kdtree import KDTree
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    mats = [m.name if m else '' for m in me.materials]
    lv = {v for f in bm.faces if mats[f.material_index].startswith('leaf') for v in f.verts}
    if not lv:
        bm.free(); return 0
    kd = KDTree(len(lv))
    for i, v in enumerate(lv):
        kd.insert(v.co, i)
    kd.balance()
    zs = [v.co.z for v in lv]; z0, z1 = min(zs), max(zs); mid = (z0 + z1) / 2
    kill = []
    for f in bm.faces:
        if not mats[f.material_index].startswith('bark'):
            continue
        c = f.calc_center_median()
        if c.z >= mid and (kd.find(c)[2] > dist or c.z > z1 - top):
            kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(me); bm.free(); me.update()
    return len(kill)


def _post_trees():
    return {n: trim_bare_bark(bpy.data.objects[n], **kw) for n, kw in TRIM.items() if bpy.data.objects.get(n)}


POST = {'trees': _post_trees}


def steps():
    for k, (m, f, d) in STEPS.items():
        print(f"{k:12s} {m}.{f}() — {d}")
    return list(STEPS)


def _check_file():
    vp = bpy.data.collections.get('veg_protos')
    if vp is None or vp.library is not None:
        raise RuntimeError("Открыт не файл растительности: нужен C:\\Seneshal\\Assets\\seneshal_flora.blend "
                           "(там veg_protos — своя коллекция, не ссылка)")


def _mod(name):
    m = importlib.import_module(name)
    return importlib.reload(m)


def run(*names):
    """выполнить шаги по порядку; вернуть словарь шаг -> что вернула функция постройки"""
    _check_file()
    out = {}
    for s in names:
        mn, fn, _ = STEPS[s]
        t = time.time()
        out[s] = getattr(_mod(mn), fn)()
        if s in POST:
            out[s + '_post'] = POST[s]()
        print(f"flora_build.run: {s} — {round(time.time() - t, 1)} с")
    return out


def save(backup=True):
    """сохранить файл растительности со сжатием; прежний — копией в Assets_backup"""
    _check_file()
    fp = bpy.data.filepath
    if backup and os.path.exists(fp):
        os.makedirs(BACKUP, exist_ok=True)
        shutil.copy2(fp, os.path.join(BACKUP, 'seneshal_flora_' + time.strftime('%Y-%m-%d_%H%M') + '.blend'))
    bpy.ops.wm.save_mainfile(compress=True)
    print("flora_build.save:", fp, round(os.path.getsize(fp) / 1048576, 1), "МБ")


def signature(colls):
    """отпечаток геометрии групп: для сверки «до/после» пересборки"""
    import numpy as np
    sig = {}
    for cn in colls:
        c = bpy.data.collections.get(cn)
        if c is None:
            sig[cn] = None
            continue
        rows = []
        for o in c.objects:
            if o.type != 'MESH':
                continue
            me = o.data
            co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
            s3 = co.reshape(-1, 3).sum(0) if len(co) else np.zeros(3)
            rows.append((len(me.vertices), len(me.polygons), round(float(s3[0]), 2), round(float(s3[1]), 2), round(float(s3[2]), 2),
                         tuple(sorted(m.name for m in me.materials if m))))
        sig[cn] = sorted(rows)
    return sig
