"""Sent by tools/call. op, device, stage, target and audit are supplied by run.py."""
import os
import json
import runpy
import sys
import time
from pathlib import Path
import numpy as np

assert os.getpid() == target and not bpy.app.background and bpy.app.version == (5, 2, 1)
root = Path(os.environ['ORC_OUT'])
base = root.parent / 'base.blend'
snapshot = root / (device + '_snapshot.blend')
label = device + '_' + stage
D, C = bpy.data, bpy.context
s = C.scene
result = {}
views = ['Front', 'Quarter', 'Profile']
if op in ('identity', 'open'):
    assert not D.filepath
else:
    assert Path(D.filepath) in (base, snapshot, root / 'CPU_snapshot.blend')
    assert s.camera.name == 'Front' and s.frame_current == 1 and s.cycles.device == 'CPU'
    obj = D.objects['F02 | Orc']

def load(path):
    assert bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False) == {'FINISHED'}
    assert Path(bpy.data.filepath) == path
    bpy.context.view_layer.update()
    result['path'] = bpy.data.filepath

def save(path):
    assert not path.exists()
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path), copy=True, relative_remap=False) == {'FINISHED'}

def check():
    assert not D.libraries and not D.texts and not bpy.utils.blend_paths(absolute=True, packed=False)
    assert not s.render.use_persistent_data and not s.render.use_border
    fmt = s.render.image_settings
    assert (fmt.file_format, fmt.color_mode, fmt.color_depth) == ('PNG', 'RGBA', '8')
    assert all(D.objects[v].data.type == 'ORTHO' and abs(D.objects[v].data.ortho_scale-1.22)<1e-6 for v in views)
    argv = sys.argv
    try:
        sys.argv = [audit, str(root / (label + '.live.json'))]
        inv = runpy.run_path(audit)
    finally:
        sys.argv = argv
    raw = inv['raw'].reshape(-1, 3)
    distances = np.linalg.norm(inv['evaluated'].reshape(-1, 3) - raw, axis=1)
    result.update(height=float(np.ptp(raw[:,2])), moved=int(np.count_nonzero(distances)),
                  lo=float(distances.min()), hi=float(distances.max()))

def render():
    prefs = C.preferences.addons['cycles'].preferences
    if device == 'GPU':
        if op == 'warm':
            prefs.compute_device_type = 'OPTIX'
            prefs.get_devices_for_type('OPTIX')
            for d in prefs.devices:
                d.use = d.type == 'OPTIX' and 'RTX 5070 Ti' in d.name
        enabled = [(d.type, d.name) for d in prefs.devices if d.use]
        assert prefs.compute_device_type == 'OPTIX' and prefs.has_active_device()
        assert enabled == [('OPTIX', 'NVIDIA GeForce RTX 5070 Ti')], enabled
        result['enabled'] = enabled
    result['frames'] = []
    previous = s.render.filepath
    try:
        s.cycles.device = device
        for view in (views[:1] if op == 'warm' else views):
            path = root / (label + '_' + view + '.png')
            assert not path.exists() and s.cycles.device == device
            s.camera = D.objects[view]
            s.render.filepath = str(path)
            assert bpy.ops.render.render(write_still=True) == {'FINISHED'}
            assert path.stat().st_size > 0
            result['frames'].append([view, s.cycles.device])
    finally:
        s.camera, s.cycles.device, s.render.filepath = D.objects['Front'], 'CPU', previous

start = time.perf_counter()
if op == 'identity':
    result.update(pid=os.getpid(), build=bpy.app.build_hash.decode(), version=bpy.app.version_string,
                  port=bpy.types.orc_bridge.port, path=D.filepath, gui=not bpy.app.background)
elif op == 'open':
    load(base)
elif op == 'snapshot':
    save(snapshot)
elif op == 'edit':
    assert not obj.modifiers
    mod = obj.modifiers.new('Probe', 'DISPLACE')
    mod.direction, mod.mid_level, mod.strength = 'NORMAL', 0, .005 * height
    assert mod.texture is None
    C.view_layer.update()
elif op == 'rollback':
    load(snapshot)
elif op == 'check':
    check()
elif op == 'save':
    save(root / (label + '.blend'))
elif op in ('render', 'warm'):
    render()
elif op == 'quit':
    bpy.app.timers.register(lambda: (bpy.ops.wm.quit_blender(), None)[1], first_interval=.3)
else:
    raise ValueError(op)
result['ms'] = (time.perf_counter()-start)*1000
print('ORC_RESULT', json.dumps(result))
