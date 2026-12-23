"""Blender background, hold-out views for geometry inspection. No files written to Single."""
import sys
from pathlib import Path
import bpy
from mathutils import Vector
base=Path(__file__).resolve().parent.parent/'pixal01/render.py'
prefix=base.read_text(encoding='utf8').split('axes=')[0]
root=Path('outputs/gear07round').resolve()
for i in range(1,8):
    dest=root/f'case{i}'
    for name,d in [('one',root.parent/'gear07pixal'/dest.name),('two',dest)]:
        sys.argv[-1]=str(d)
        exec(prefix)
        cam.data.ortho_scale*=1.24
        for key,xyz in [('front',(0.75,-1,.3)),('rear',(-.75,1,.3))]:
            cam.location=center+Vector(xyz)*4
            cam.rotation_euler=(-Vector(xyz)).to_track_quat('-Z','Y').to_euler()
            sc.render.filepath=str(dest/(name+'-'+key+'.png'))
            bpy.ops.render.render(write_still=True)
