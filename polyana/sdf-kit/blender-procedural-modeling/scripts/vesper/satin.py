"""Alternate satin finish for Vesper. Run on the original scene in Blender 5.2."""
import bpy as b
from pathlib import Path
import sys
from math import atan2
D, S = b.data, b.context.scene
out = Path(D.filepath).parent / 'Satin'
out.mkdir(exist_ok=True)
final = sys.argv[-1] == 'final'
b.context.preferences.filepaths.save_version = 0
for name, rough, strength in [('Steel', .535, 1), ('Edge', .396, .66), ('Mail', .438, 0), ('Gold', .417, 0), ('Bright', .36, 0)]:
    tree = D.materials[name].node_tree
    def find(kind):
        return next(n for n in tree.nodes if n.type == kind)
    def node(kind, label, x, y):
        n = tree.nodes.new('ShaderNode'+kind)
        n.label = label
        n.location = x, y
        return n
    link = tree.links.new
    rr = find('MAP_RANGE')
    rr.inputs[3].default_value = rough - .16
    rr.inputs[4].default_value = rough + .16
    if not strength:
        continue
    bs = find('BSDF_PRINCIPLED')
    uv = find('TEX_COORD').outputs['Object']
    ramp = find('VALTORGB').color_ramp
    for el, fac in zip(ramp.elements, (.61, 1.135)):
        el.color = (*(c*fac for c in ((.154,.173,.19) if name=='Steel' else (.365,.39,.41))), 1)
    prev = None
    # Object-space grain, fine pitting and softer irregular hammer marks.
    for i, (title, freq, depth, stretch) in enumerate([
        ('Planishing', 126, .00138, (1,1,1)),
        ('Grain', 960, .00032, (1,1,1)),
        ('Abrasive strokes', 1740, .00019, (.14,.21,1))]):
        y = -260 - 360*i
        vec = node('VectorMath', title,-970,y)
        vec.operation = 'MULTIPLY'
        vec.inputs[1].default_value = stretch
        link(uv,vec.inputs[0])
        noise = node('TexNoise',title,-730,y)
        link(vec.outputs[0], noise.inputs['Vector'])
        noise.inputs['Scale'].default_value = freq
        noise.inputs['Detail'].default_value = 2.4
        noise.inputs['Roughness'].default_value = .51
        bump = node('Bump',title,-490+i*190,y)
        bump.inputs['Strength'].default_value = .72*strength
        bump.inputs['Distance'].default_value = depth
        link(noise.outputs[0], bump.inputs['Height'])
        if prev is not None:
            link(prev, bump.inputs['Normal'])
        prev = bump.outputs[0]
    link(prev,bs.inputs['Normal'])
    for n in list(tree.nodes):
        if n.type in {'TEX_WAVE','TEX_NOISE','BUMP'} and not n.label and n.location.y < 0:
            tree.nodes.remove(n)
# Restore alignment of adjacent octagonal sections on the visor beads.
for ob in S.objects:
    if ob.name.startswith(('Helm | Ocular rolls', 'Helm | Medial crest')):
        vertices = ob.data.vertices
        rows = 81 if 'Ocular' in ob.name else 51
        assert len(vertices) % (rows*8) == 0
        for start in range(0,len(vertices),rows*8):
            for j in range(1,rows,2):
                k = start + j*8
                coords = [vertices[k+i].co.copy() for i in range(8)]
                for i in range(8):
                    vertices[k+i].co = coords[(i+4)%8]
        ob.data.update()
prefs = b.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.get_devices()
for dev in prefs.devices:
    dev.use = dev.type == 'OPTIX'
if not any(d.use for d in prefs.devices):
    S.cycles.device = 'CPU'
if final:
    b.ops.wm.save_as_mainfile(filepath=str(out/'Vesper_1390_Satin.blend'),compress=True)
else:
    S.cycles.samples = 10
for name, w, h in [('Vesper',1440,2160),('Portrait',1560,1560),('Front',960,1440),('Side',960,1440),('Reverse',960,1440)]:
    if not final and name not in ('Vesper','Portrait'):
        continue
    S.camera = D.objects[name]
    loc = S.camera.location
    D.objects['Sweep'].rotation_euler.z = atan2(loc.x,-loc.y)
    S.render.resolution_x,S.render.resolution_y = (w,h) if final else (w//2,h//2)
    S.render.filepath = str(out/(name+'.png' if final else name+'-proof.png'))
    b.ops.render.render(write_still=True)
