"""Blender 5.2 batch entry point for E21 and EQ34. No source pixels are projected on the models."""
import argparse
import sys
from pathlib import Path
import bpy

sys.path.insert(0,str(Path(__file__).parent))
sys.dont_write_bytecode = True
from pattern import Pieces
from cut import pouch, pack_body, pack_pockets
from review import studio


def build(tag, directory, factor=1., skip=False):
    lod = tag.endswith('_lod')
    s = Pieces(tag,lod)
    if tag.startswith('E21'):
        from scroll import blanket
        pack_body(s)
        pack_pockets(s)
        for name, points, faces in s.parts:
            if not name.startswith(('Shoulder', 'Tab')):
                points[:] = [(x,y*1.126,z) for x,y,z in points]
        blanket(s)
        side = 512 if lod else 2048
        seed = 261221
    elif tag.startswith('EQ34'):
        pouch(s)
        side = 512 if lod else 1024
        seed = 261234
    else:
        raise ValueError(tag)
    ob = s.make_object(int(side*factor), directory / 'textures', seed, skip)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(directory/(tag+'.glb')), export_format='GLB', use_selection=True,
        export_normals=True, export_tangents=True, export_texcoords=True,
        export_yup=True, export_materials='EXPORT', export_image_format='AUTO',
        export_animations=False, export_skins=False, export_morph=False)
    return ob


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--ids',nargs='+',default=['E21','EQ34','E21_lod','EQ34_lod'])
    parser.add_argument('--reuse',action='store_true')
    parser.add_argument('--scale',type=float,default=1.)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.out.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1
    bpy.context.preferences.filepaths.save_version=0
    for tag in args.ids:
        ob = build(tag,args.out,args.scale,args.reuse)
        if tag.endswith('_lod'):
            ob.hide_render=True
            ob.hide_set(True)
        if tag.startswith('EQ34'):
            ob.location=(.424,.031,-.108)
    scene = studio(16, 1100)
    scene.camera.data.ortho_scale=.91
    scene.camera.location=(.54,1.42,.39)
    from review import aim
    aim(scene.camera,(.13,.08,.063))
    for o in scene.objects:
        if o.type in {'LIGHT','CAMERA'}:
            o.hide_set(True)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                space.shading.type='SOLID'
                space.shading.color_type='TEXTURE'
                space.shading.show_cavity=True
                space.overlay.show_overlays=False
                space.region_3d.view_distance=1.69
                space.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
                space.region_3d.view_location=(.13,.08,.063)
                space.region_3d.view_perspective='ORTHO'
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = bpy.data.objects[args.ids[0]]
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out/'leather.blend'),compress=True)


if __name__ == '__main__':
    main()
