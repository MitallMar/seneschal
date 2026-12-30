"""Blender glTF export plus byte-level verification of morph/animation channels."""
import bpy,sys,json,struct,time,os
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import *
def export(out,rig,details=False):
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.objects.active=rig
    for ob in bpy.context.scene.objects:ob.select_set(ob.type in {'MESH','ARMATURE'})
    path=out/'Spitter.glb'
    bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,export_yup=True,
        export_skins=True,export_animations=True,export_animation_mode='ACTIONS',export_frame_range=False,
        export_all_influences=False,export_def_bones=True,export_force_sampling=True,export_frame_step=1,
        export_anim_slide_to_zero=True,export_optimize_animation_size=False,export_morph=True,export_morph_normal=True,
        export_try_sparse_sk=False,export_rest_position_armature=True,export_extras=False,export_tangents=details,
        export_vertex_color='ACTIVE')
    b=path.read_bytes()
    g=json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]])
    prim=[p for me in g['meshes']for p in me['primitives']]
    info={'output':path.name,'engine':bpy.app.version_string,
        'joints':[g['nodes'][k]['name']for k in g['skins'][0]['joints']],
        'meshes':[m['name'] for m in g['meshes']],
        'triangles':sum(g['accessors'][p['indices']]['count']//3 for p in prim),
        'vertices':sum(g['accessors'][p['attributes']['POSITION']]['count'] for p in prim),
        'morphs':sum(len(p.get('targets',[]))for p in prim),'clips':{},
        'images':[im['name'] for im in g.get('images',[])]}
    for a in g['animations']:
        chs=a['channels']
        d=[(g['nodes'][c['target']['node']]['name'],g['accessors'][a['samplers'][c['sampler']]['output']]['count'])for c in chs if c['target']['path']=='weights']
        info['clips'][a['name']]=[len(chs),d,max(g['accessors'][s['input']]['max'][0]for s in a['samplers'])]
    (out/'glb.json').write_text(json.dumps(info,indent=2))
    print('EXPORT',json.dumps(info))
    return info
def pilot(root,out):
    out.mkdir(exist_ok=False)
    s,r,parts,o=assemble(root,True)
    actions(r,{k:LENGTHS[k]for k in ['Idle','SpitLeft']})
    activate(r,'SpitLeft')
    s.frame_set(90)
    print('DRIVERS',list(k.value for k in o['Bellows.L'].data.shape_keys.key_blocks))
    export(out,r)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'check.blend'),compress=True)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    pilot(Path(args[0]),Path(args[0])/args[1])
