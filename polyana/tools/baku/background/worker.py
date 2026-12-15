"""Single Blender process. Read one JSON request per line on stdin."""
import json
import runpy
import sys
from pathlib import Path
from time import perf_counter_ns

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[-1]).resolve()
BASE = OUT.parent / 'base.blend'
VIEWS = ('Front', 'Quarter', 'Profile')
if not __debug__ or not bpy.app.background or bpy.app.version != (5, 2, 1):
    raise RuntimeError('Expected Blender 5.2.1 background with Python assertions enabled')
assert not bpy.context.preferences.filepaths.use_scripts_auto_execute
bpy.context.preferences.use_preferences_save = False


def check_scene():
    s = bpy.context.scene
    c, r, v = s.cycles, s.render, s.view_settings
    assert (s.camera.name, s.frame_current, s.world.name) == ('Front', 1, 'Studio.001')
    assert all(abs(v - .35) < 1e-6 for v in s.world.color)
    assert set(bpy.data.objects.keys()) == {*VIEWS, 'Sun', 'Fill', 'Rim', 'F02 | Orc'}
    for name in VIEWS:
        cam = bpy.data.objects[name].data
        assert cam.type == 'ORTHO' and abs(cam.ortho_scale - 1.22) < 1e-6
    assert (c.device, c.samples, c.seed, c.max_bounces) == ('CPU', 16, 42, 4)
    assert not (c.use_adaptive_sampling or c.use_denoising or c.use_animated_seed)
    assert (r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage) == ('CYCLES', 768, 768, 100)
    assert r.film_transparent and not (r.use_persistent_data or r.use_border)
    i = r.image_settings
    assert (i.file_format, i.color_mode, i.color_depth) == ('PNG', 'RGBA', '8')
    assert (v.view_transform, v.look, v.exposure, v.gamma) == ('AgX', 'None', 0, 1)
    assert not (bpy.data.libraries or bpy.data.texts)
    assert not any(p and p != '//' for p in bpy.utils.blend_paths(absolute=True, packed=False))


def inspect(label):
    check_scene()
    old = sys.argv
    try:
        sys.argv = ['inspect', str(OUT / (label + '-live.json'))]
        inv = runpy.run_path(str(HERE.parent / 'inspect_file.py'))
    finally:
        sys.argv = old
    raw = inv['raw'].reshape(-1, 3).astype(float)
    delta = np.linalg.norm(inv['evaluated'].reshape(-1, 3) - raw, axis=1)
    height = float(np.ptp(raw[:, 2]))
    assert height == 1 and len(delta) == 27541
    changed = label.split('_')[1].startswith('B')
    assert np.all(abs(delta - (0.005 if changed else 0)) < 1e-7)
    return dict(height=height, moved=int((delta > 1e-7).sum()), low=float(delta.min()),
                high=float(delta.max()), fnv=inv['info']['fnv'])


def active_gpu():
    prefs = bpy.context.preferences.addons['cycles'].preferences
    enabled = [(d.name, d.type, d.id) for d in prefs.devices if d.use]
    assert prefs.compute_device_type == 'OPTIX' and len(enabled) == 1
    assert enabled[0][1] == 'OPTIX' and 'RTX 5070 Ti' in enabled[0][0]
    return enabled[0]


def render(dev, label, warm):
    check_scene()
    s = bpy.context.scene
    original_path = s.render.filepath
    frames = []
    try:
        s.cycles.device = dev
        for view in VIEWS[:1] if warm else VIEWS:
            device = active_gpu() if dev == 'GPU' else ['CPU']
            s.camera = bpy.data.objects[view]
            path = OUT / f'{label}_{view}.png'
            assert not path.exists()
            s.render.filepath = str(path)
            start = perf_counter_ns()
            status = bpy.ops.render.render(write_still=True)
            ms = (perf_counter_ns() - start) / 1e6
            assert status == {'FINISHED'} and s.cycles.device == dev and path.is_file()
            frames.append(dict(camera=view, device=device, ms=ms))
    finally:
        s.camera = bpy.data.objects['Front']
        s.render.filepath = original_path
        s.cycles.device = 'CPU'
    return frames


def step(op, dev='', stage='', height=None):
    if op == 'open':
        status = bpy.ops.wm.open_mainfile(filepath=str(BASE), load_ui=False, use_scripts=False)
        assert status == {'FINISHED'} and BASE.samefile(bpy.data.filepath)
        return bpy.data.filepath
    label = f'{dev}_{stage}'
    if op == 'gpu':
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'
        prefs.get_devices_for_type('OPTIX')
        for d in prefs.devices:
            d.use = d.type == 'OPTIX' and 'RTX 5070 Ti' in d.name
        return active_gpu()
    if op == 'check':
        return inspect(label)
    if op in ('warm', 'render'):
        return render(dev, label, op == 'warm')
    if op == 'save':
        check_scene()
        path = OUT / (label + '.blend')
        assert not path.exists()
        status = bpy.ops.wm.save_as_mainfile(filepath=str(path), copy=True, relative_remap=False)
        assert status == {'FINISHED'} and BASE.samefile(bpy.data.filepath)
        return path.name
    mods = bpy.data.objects['F02 | Orc'].modifiers
    if op == 'edit':
        assert not mods and height == 1
        probe = mods.new('Probe', 'DISPLACE')
        probe.direction = 'NORMAL'
        probe.mid_level = 0
        probe.strength = .005 * height
        assert probe.texture is None
        bpy.context.view_layer.update()
        return [probe.name, probe.direction, probe.mid_level, probe.strength]
    if op == 'rollback':
        assert len(mods) == 1 and mods[0].name == 'Probe' and mods[0].type == 'DISPLACE'
        mods.remove(mods[0])
        bpy.context.view_layer.update()
        return len(mods)
    raise ValueError(op)


def reply(**data):
    print('\nORC_REPLY ' + json.dumps(data), flush=True)


reply(version=bpy.app.version_string, build=bpy.app.build_hash.decode())
for line in sys.stdin:
    request = json.loads(line)
    if request['op'] == 'quit':
        break
    t0 = perf_counter_ns()
    result = step(**request)
    reply(internal=(perf_counter_ns() - t0) / 1e6, result=result)
