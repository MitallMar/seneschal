"""Blender background, factory startup and disabled scripts. No saves."""
from pathlib import Path
import bpy, json, os
root = Path('C:/Polyana')
out = Path(__file__).parent
files = sorted(p for group in ['00','Blender'] for p in (root/group).rglob('*.blend'))
for p in files:
    row = {'file': p.relative_to(root).as_posix()}
    try:
        if bpy.ops.wm.open_mainfile(filepath=str(p), load_ui=False, use_scripts=False) != {'FINISHED'}:
            raise RuntimeError('No load')
        if not p.samefile(bpy.data.filepath):
            raise RuntimeError('Unexpected file')
        row['paths'] = sorted(set(os.path.normpath(x) for x in bpy.utils.blend_paths(absolute=True, packed=False) if x and x!='//'))
    except Exception as exc:
        row['error'] = str(exc)
    with (out/'blends.jsonl').open('a', encoding='utf8') as f:
        print(json.dumps(row,ensure_ascii=False),file=f)
