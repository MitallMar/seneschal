"""Light the actual finished GLBs and render the two common inventory icons."""
from pathlib import Path
import math
import sys
import bpy
from mathutils import Matrix, Vector as V
sys.dont_write_bytecode = True
root, scripts = sys.argv[sys.argv.index('--')+1:]
root = Path(root)
sys.path.insert(0,scripts)
from equipment.icons import weapons


def setup(model):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 32
    sc.cycles.max_bounces = 4
    sc.cycles.use_denoising = True
    pref = bpy.context.preferences.addons['cycles'].preferences
    try:
        pref.compute_device_type = 'OPTIX'
        pref.refresh_devices()
        for d in pref.devices:
            d.use = d.type == 'OPTIX'
        if any(d.use for d in pref.devices):
            sc.cycles.device = 'GPU'
    except (TypeError,RuntimeError):
        pass
    sc.world = bpy.data.worlds.new('Vault')
    sc.world.color = (.23,.29,.39)
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = -2.02
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    bpy.ops.import_scene.gltf(filepath=str(root/'coat'/model))
    sword, = [ob for ob in sc.objects if ob.type=='MESH']
    c = bpy.data.cameras.new('Plate')
    cam = bpy.data.objects.new('Plate',c)
    sc.collection.objects.link(cam)
    c.type = 'ORTHO'
    cam.location = (0,-5,0)
    cam.rotation_euler = (math.pi/2,0,0)
    sc.camera = cam
    bpy.ops.mesh.primitive_plane_add(size=7,location=(0,.127,0),rotation=(math.pi/2,0,0))
    plane=bpy.context.object
    mat=bpy.data.materials.new('Slate')
    plane.data.materials.append(mat)
    tree = mat.node_tree
    def node(t):
        return tree.nodes.new('ShaderNode'+t)
    bs = tree.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value=.92
    bs.inputs['Specular IOR Level'].default_value=.16
    coords=node('TexCoord').outputs['Object']
    rock=node('TexNoise')
    tree.links.new(coords,rock.inputs['Vector'])
    rock.inputs['Scale'].default_value=8.5
    rock.inputs['Detail'].default_value=9
    rock.inputs['Roughness'].default_value=.68
    ramp=node('ValToRGB')
    ramp.color_ramp.elements[0].position=.15
    ramp.color_ramp.elements[0].color=(.004,.008,.013,1)
    ramp.color_ramp.elements[1].position=.86
    ramp.color_ramp.elements[1].color=(.022,.039,.048,1)
    tree.links.new(rock.outputs[0],ramp.inputs[0])
    tree.links.new(ramp.outputs[0],bs.inputs['Base Color'])
    bump=node('Bump')
    bump.inputs['Strength'].default_value=.38
    bump.inputs['Distance'].default_value=.003
    tree.links.new(rock.outputs[0],bump.inputs['Height'])
    tree.links.new(bump.outputs[0],bs.inputs['Normal'])
    return sc, sword


def lamp(sc,pos,energy,width,height,color,aim=(0,0,0)):
    light=bpy.data.lights.new('Softbox','AREA')
    light.energy=energy
    light.shape='RECTANGLE'
    light.size,light.size_y=width,height
    light.color=color
    obj=bpy.data.objects.new('Softbox',light)
    sc.collection.objects.link(obj)
    obj.location=pos
    obj.rotation_euler=(V(aim)-V(pos)).to_track_quat('-Z','Y').to_euler()


def shoot(model,name,angle,tilt,roll,center,scale,w,h):
    sc, sword = setup(model+'.glb')
    def rot(t,a):
        return Matrix.Rotation(math.radians(t),4,a)
    tf = rot(angle,'Y') @ rot(tilt,'X') @ rot(roll,'Z')
    sword.matrix_world = tf @ Matrix.Translation((0,0,-center)) @ sword.matrix_world
    v = [sword.matrix_world@p.co for p in sword.data.vertices]
    if center>.45:
        xmin,xmax=min(p.x for p in v),max(p.x for p in v)
        zmin,zmax=min(p.z for p in v),max(p.z for p in v)
        sword.location += V((-(xmin+xmax)/2,0,-(zmin+zmax)/2))
    sword.location.y += .085-max(p.y for p in v)
    lamp(sc,(-.63,-.83,.87),66,1.08,.22,(1,.86,.65),(-.42,0,-.08))
    lamp(sc,(.48,-1.35,-.67),28,1.45,.21,(.69,.84,1))
    lamp(sc,(1.02,-.48,.65),42,.74,.16,(.8,.93,1),(.48,0,.2))
    lamp(sc,(-.96,-.24,-.78),24,.44,.17,(1,.59,.35),(-.62,0,-.15))
    lamp(sc,(.25,-1.97,.41),23,.48,1.6,(.95,.98,1))
    sc.camera.data.ortho_scale=scale
    sc.render.resolution_percentage=100
    sc.render.resolution_x,sc.render.resolution_y=w,h
    sc.render.filepath=str(root/(name+'.png'))
    bpy.ops.render.render(write_still=True)


shoot('steel','Skopa',65,-4,14,.56,1.91,2200,1060)
shoot('steel','Wings',24,-13,28,.078,.91,1440,1460)
shoot('special','Night',65,-4,14,.56,1.91,2200,1060)
weapons(root/'coat',44)
print('SKOPA_OK')
