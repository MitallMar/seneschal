"""Photograph GLBs after a clean import, using only two CPU threads."""
from pathlib import Path
import math
import argparse
import sys
import bpy
from mathutils import Vector, Matrix, Euler


def stage(samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 3
    s.cycles.diffuse_bounces = 2
    s.cycles.glossy_bounces = 2
    s.render.threads_mode='FIXED'
    s.render.threads=2
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    s.world = bpy.data.worlds.new('Cool skylight')
    s.view_settings.exposure = -1.02
    nodes = s.world.node_tree.nodes
    links = s.world.node_tree.links
    bg=nodes['Background']
    bg.inputs['Color'].default_value=(.395,.475,.603,1)
    bg.inputs['Strength'].default_value=.82
    # Keep studio colours out of the metallic response.
    camera_bg = nodes.new('ShaderNodeBackground')
    camera_bg.inputs['Color'].default_value=(.029,.048,.060,1)
    shader = nodes.new('ShaderNodeMixShader')
    ray = nodes.new('ShaderNodeLightPath')
    links.new(ray.outputs['Is Camera Ray'],shader.inputs[0])
    links.new(bg.outputs[0],shader.inputs[1])
    links.new(camera_bg.outputs[0],shader.inputs[2])
    links.new(shader.outputs[0],nodes['World Output'].inputs['Surface'])
    for name,power,color,pos,height,width in (
        ('Linen',67,(1.,.90,.79),(-.78,-1.05,1.05),1.25,.78),
        ('Steel',37,(.6,.75,1.),(.78,-.95,.36),1.9,.26),
        ('Leather',18,(1.,.56,.28),(.9,-.35,-.65),1.1,.42),
        ('Contour',62,(.67,.82,1.),(-.78,.53,.74),1.6,.68)):
        light = bpy.data.lights.new(name,'AREA')
        light.energy=power
        light.color=color
        light.shape='RECTANGLE'
        light.size=width
        light.size_y=height
        o=bpy.data.objects.new(name, light)
        s.collection.objects.link(o)
        o.location=pos
        o.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    data = bpy.data.cameras.new('Studio')
    data.type = 'ORTHO'
    data.clip_end = 10
    s.camera = bpy.data.objects.new('Studio',data)
    s.collection.objects.link(s.camera)
    s.camera.location=(0,-2.5,0)
    s.camera.rotation_euler=Vector((0,1,0)).to_track_quat('-Z','Y').to_euler()
    return s


def load(root, key, location, pivot, angles, scale=1):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.import_scene.gltf(filepath=str(root/(key+'.glb')))
    items = [o for o in bpy.context.selected_objects if o.type=='MESH']
    assert len(items)==1
    obj=items[0]
    transform = Euler(tuple(math.radians(a) for a in angles),'XYZ').to_matrix().to_4x4()
    obj.matrix_world = (Matrix.Translation(Vector(location)) @ transform @
                        Matrix.Scale(scale,4) @ Matrix.Translation(-Vector(pivot)))
    return obj


def photo(root, out, which, samples, size):
    s=stage(samples)
    low=which.endswith('_lod')
    mode=which.removesuffix('_lod')
    suffix='_lod' if low else ''
    width, height=size,size
    if mode=='hilt':
        load(root,'E02'+suffix,(0,0,0),(0,0,.0),(4,31,-16))
        framing=.368
    elif mode=='boss':
        load(root,'E11'+suffix,(0,0,0),(0,-.091,.02),(6,-13,28))
        framing=.309
    elif mode=='trim':
        load(root,'E11'+suffix,(0,0,0),(-.159,-.071,.183),(23,3,14))
        framing=.242
    elif mode=='grip':
        load(root,'E11'+suffix,(0,0,0),(0,-.032,-.033),(-13,-12,135))
        framing=.401
    elif mode=='E02':
        load(root,'E02'+suffix,(0,0,0),(0,0,.33),(-3,45,5))
        framing=.775
    elif mode in ('E11','rear'):
        angle=(3,-2,7) if mode=='E11' else (-10,-7,154)
        load(root,'E11'+suffix,(0,0,0),(0,-.077,-.09),angle)
        framing=.795
    elif mode=='duo':
        load(root,'E11'+suffix,(-.31,0,0),(0,-.078,-.09),(2,0,8))
        load(root,'E11'+suffix,(.31,0,0),(0,-.078,-.09),(-3,0,156))
        load(root,'E02'+suffix,(0,0,0),(0,0,.330),(1,0,-13))
        framing=1.235
        height=round(size*.86)
    elif mode=='turn':
        for j in range(4):
            load(root,'E11'+suffix,(-.785+j*.517,0,0),(0,-.078,-.09),(0,0,90*j))
            load(root,'E02'+suffix,(-.785+j*.517,0,-.47),(0,0,.330),(0,90,90*j))
        framing=2.15
        height=round(size*.57)
    else:
        raise ValueError(mode)
    s.camera.data.ortho_scale=framing
    s.render.resolution_x=width
    s.render.resolution_y=height
    s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG'
    s.render.filepath=str(out/(which+'.png'))
    bpy.ops.render.render(write_still=True)
    print('PREVIEW',s.render.filepath,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('input',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('shots',nargs='+')
    parser.add_argument('--size',type=int,default=875)
    parser.add_argument('--samples',type=int,default=8)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.output.mkdir(exist_ok=True,parents=True)
    for mode in args.shots:
        photo(args.input,args.output,mode,args.samples,args.size)
