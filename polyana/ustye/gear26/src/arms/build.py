"""Create the two hand items and their distance meshes in an empty scene."""
from pathlib import Path
import math
import argparse
import sys
import time

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import finish


def configure():
    argv = sys.argv[sys.argv.index('--')+1:]
    parser = argparse.ArgumentParser()
    parser.add_argument('out',type=Path)
    parser.add_argument('--reuse',action='store_true',help='Use generated maps of the same version.')
    parser.add_argument('--only',choices=['E02','E11'])
    return parser.parse_args(argv)


def build(out, reuse=False, only=None):
    maps = out/'maps'
    maps.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.scene.render.engine = 'CYCLES'
    bpy.context.scene.cycles.device = 'CPU'
    bpy.context.scene.unit_settings.system = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = 1.
    bpy.context.scene.render.threads_mode = 'FIXED'
    bpy.context.scene.render.threads = 2
    for name in ('E02','E11'):
        if only and only!=name:
            continue
        if name=='E02':
            import sword as asset
        else:
            import shield as asset
        if not reuse:
            finish.Atlas(name).create(maps)
        for low in (False,True):
            b = asset.make(low,maps)
            b.export(out)
            if low:
                b.group.hide_viewport = True
                b.group.hide_render = True
            display = bpy.data.objects.new(b.name+' · grip',None)
            display.empty_display_type = 'PLAIN_AXES'
            display.empty_display_size = .029
            b.group.objects.link(display)
            for o in b.active:
                o.parent = display
            display.location = (-.333 if name=='E02' else .083,0,-.20 if name=='E02' else .162)
    scene = bpy.context.scene
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = None
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type=='VIEW_3D':
                space = a.spaces.active
                space.overlay.show_overlays = False
                space.region_3d.view_distance = 1.31
                space.region_3d.view_location = (0,0,.139)
                space.region_3d.view_rotation = Vector((.1,1,-.04)).to_track_quat('-Z','Y')
                space.region_3d.view_perspective = 'ORTHO'
                space.shading.type='SOLID'
                space.shading.color_type='TEXTURE'
                space.shading.show_cavity=True
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'arms.blend'),compress=True,relative_remap=False)


if __name__=='__main__':
    args = configure()
    start = time.perf_counter()
    build(args.out, args.reuse, args.only)
    print('BUILD OK', round(time.perf_counter()-start,2))
