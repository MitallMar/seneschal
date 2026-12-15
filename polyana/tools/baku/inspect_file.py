"""Read-only inventory on reopen in clean Blender. Last argument is output JSON."""
import sys
import json
from hashlib import sha256
from pathlib import Path
import bpy
import numpy as np

D = bpy.data
scene = bpy.context.scene
ob = D.objects['F02 | Orc']
mesh = ob.data
ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data

def array(coll, key, size=1, dtype=np.float32):
    buf = np.empty(len(coll)*size, dtype=dtype)
    coll.foreach_get(key, buf)
    return buf

def digest(a):
    return sha256(a).hexdigest()

def fnv(a):
    h = 2166136261
    for b in a.tobytes():
        h = ((h ^ b) * 16777619) & 0xffffffff
    return h

def attributes(m):
    types = {'FLOAT':('value',1,np.float32), 'FLOAT_VECTOR':('vector',3,np.float32),
             'FLOAT2':('vector',2,np.float32), 'BOOLEAN':('value',1,np.bool_),
             'INT':('value',1,np.int32), 'INT32_2D':('value',2,np.int32),
             'INT16_2D':('value',2,np.int32), 'FLOAT_COLOR':('color',4,np.float32),
             'BYTE_COLOR':('color',4,np.float32)}
    return {a.name:[a.domain,a.data_type,digest(array(a.data,*types[a.data_type]))]
            for a in m.attributes}

def val(v):
    if isinstance(v, (float, int, str)) or v is None:
        return v
    if isinstance(v, bpy.types.ID):
        return v.name
    return list(v)

def fields(x, keys):
    return {k:val(getattr(x,k)) for k in keys.split() if hasattr(x,k)}

def node(n):
    detail = fields(n,'bl_idname image interpolation extension projection attribute_name attribute_type space uv_map noise_dimensions noise_type normalize distribution subsurface_method mute operation')
    detail['inputs'] = {i.identifier:val(i.default_value) for i in n.inputs if hasattr(i,'default_value')}
    if hasattr(n,'color_ramp'):
        r = n.color_ramp
        detail['ramp'] = [r.interpolation, r.color_mode, [(e.position,list(e.color)) for e in r.elements]]
    return detail

def material(m):
    nt = m.node_tree
    return dict(nodes={n.name:node(n) for n in nt.nodes},
                links=sorted([l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier] for l in nt.links))

def image(i):
    return [i.filepath,i.colorspace_settings.name,i.source,i.alpha_mode,
            digest(i.packed_file.data),list(i.size)]

raw = array(mesh.vertices,'co',3)
evaluated = array(ev.vertices,'co',3)
info = dict(
    objects={o.name:[o.type,o.data.name,o.hide_render,[list(row) for row in o.matrix_world],
                     fields(o.data,'type angle energy color size ortho_scale shift_x shift_y lens clip_start clip_end')]
             for o in D.objects},
    counts=[len(mesh.vertices),len(mesh.edges),len(mesh.polygons),len(mesh.loops)],
    attrs=attributes(mesh), raw=digest(raw), evaluated=digest(evaluated),
    fnv=[fnv(raw),fnv(evaluated),fnv(array(mesh.loops,'vertex_index',1,np.int32)),
         fnv(array(mesh.uv_layers.active.uv,'vector',2))],
    faces=digest(array(mesh.polygons,'loop_start',1,np.int32)),
    normals=digest(array(mesh.corner_normals,'vector',3)),
    uv={uv.name:digest(array(uv.uv,'vector',2)) for uv in mesh.uv_layers},
    active_uv=mesh.uv_layers.active.name,
    slots=[m.name for m in mesh.materials], materials={m.name:material(m) for m in D.materials},
    images={i.name:image(i) for i in D.images if i.type!='RENDER_RESULT'},
    modifiers=[fields(m,'name type direction mid_level strength texture show_render show_viewport') for m in ob.modifiers],
    rig=[len(D.armatures),len(D.shape_keys),len(D.actions)],
    scene=[scene.camera.name,scene.frame_current,scene.world.name,list(scene.world.color),
           fields(scene.cycles,'samples seed use_adaptive_sampling use_denoising device max_bounces use_animated_seed'),
           fields(scene.render,'engine resolution_x resolution_y resolution_percentage film_transparent'),
           fields(scene.view_settings,'view_transform look exposure gamma')])
with Path(sys.argv[-1]).open('x',encoding='utf8') as out:
    json.dump(info,out,indent=2,sort_keys=True)
print('Inventory',info['counts'],info['fnv'],info['modifiers'])
