"""An isolated artistic revision of Loop01. Run on a copy of the clean rig or its stand."""
from pathlib import Path
import sys,json,time,struct
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import bpy
import numpy as np
from pattern import BOX,W,H,L,LAB
from anatomy import trunk,organs
from form import Shell
from spine import CLIPS,RATE

def maps(folder):
    mat=bpy.data.materials.new('Petlya | living hide, ventral scutes and horn')
    mat.use_nodes=True
    nd=mat.node_tree.nodes; lk=mat.node_tree.links.new
    bs=nd.get('Principled BSDF');bs.inputs['Specular IOR Level'].default_value=.31
    images={}
    for i,name in enumerate(('Albedo','Normal','ORM')):
        path=folder/('Petlya_'+name+'.png')
        im=bpy.data.images.load(str(path),check_existing=False)
        if name!='Albedo':im.colorspace_settings.name='Non-Color'
        assert tuple(im.size)==(W,H)
        im.pack();im.filepath='//'+path.name
        node=nd.new('ShaderNodeTexImage');node.image=im
        node.location=(-850,410-i*355)
        images[name]=node
    lk(images['Albedo'].outputs[0],bs.inputs['Base Color'])
    normal=nd.new('ShaderNodeNormalMap');normal.location=(-470,50)
    normal.inputs['Strength'].default_value=.82
    lk(images['Normal'].outputs[0],normal.inputs['Color']);lk(normal.outputs['Normal'],bs.inputs['Normal'])
    channels=nd.new('ShaderNodeSeparateColor');channels.location=(-500,-240)
    lk(images['ORM'].outputs[0],channels.inputs['Color'])
    lk(channels.outputs[1],bs.inputs['Roughness']);lk(channels.outputs[2],bs.inputs['Metallic'])
    group=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
    group.interface.new_socket('Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
    group.nodes.new('NodeGroupInput');group.nodes.new('NodeGroupOutput')
    target=nd.new('ShaderNodeGroup');target.node_tree=group;target.location=(-186,-364)
    lk(channels.outputs[0],target.inputs['Occlusion'])
    return mat,images['Albedo'].image

def mapping(mesh,sh,scheme,albedo):
    uv=mesh.uv_layers.active
    raw=np.array(sh.uv,dtype='f')
    loopids=np.empty(len(mesh.loops),dtype='i')
    mesh.loops.foreach_get('vertex_index',loopids)
    tex=raw.copy()
    for part,(start,end,n) in sh.parts.items():
        x,y,w,h=BOX[part]
        mask=(loopids>=start)&(loopids<end)
        u=raw[mask,0];v=raw[mask,1]
        if part=='trunk':
            v=(v-.006)/.89
        else:v=(v-.925)/.070
        tex[mask]=np.stack(((x+w*u)/W,(y+h*v.clip(0,1))/H),axis=1)
    uv.data.foreach_set('uv',tex.ravel())
    # Vertex paint is a viewport fallback only. Material and GLB use the full atlas.
    vals=np.empty(W*H*4,np.float32);albedo.pixels.foreach_get(vals)
    rgb=vals.reshape((H,W,4))
    ids=np.column_stack(((tex[:,1]*H).astype(int),(tex[:,0]*W).astype(int)))
    swatch=np.ones((len(mesh.vertices),4),dtype='f')
    swatch[loopids,:]=rgb[ids[:,0],ids[:,1]]
    mesh.color_attributes['Pigment'].data.foreach_set('color',swatch.ravel())
    uv.name='Keratin'
    mesh.update()

def revise(path,mode):
    o=bpy.data.objects['Petlya'];mesh=o.data
    if mode=='matte':
        bs=mesh.materials[0].node_tree.nodes.get('Principled BSDF')
        bs.inputs['Roughness'].default_value=.72
        return
    if mode=='before':return
    sh=Shell().build()
    assert len(sh.v)==len(mesh.vertices) and len(sh.uv)==len(mesh.loops)
    v=np.empty(3*len(mesh.vertices),'f');mesh.vertices.foreach_get('co',v)
    v=v.reshape(-1,3)
    assert np.abs(v-np.array(sh.v)).max()<1e-6
    if mode=='shape':
        w=[]
        trunk(v,sh.s,32,w)
        organs(v,sh.parts)
        mesh.vertices.foreach_set('co',v.ravel())
        base=list(range(len(w)))
        for vg in o.vertex_groups:
            if vg.name.startswith('Coil_'):vg.remove(base)
        for i,row in enumerate(w):
            assert abs(sum(row.values())-1)<1e-6
            for key,wt in row.items():o.vertex_groups[key].add([i],wt,'REPLACE')
        mesh.update()
    mat,im=maps(path)
    mapping(mesh,sh,mode,im);mesh.materials[0]=mat
    bpy.context.view_layer.update()

def gltf(out):
    start=time.monotonic()
    path=out/'Petlya.glb'
    bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',export_yup=True,export_skins=True,
        export_animations=True,export_animation_mode='ACTIONS',export_frame_range=False,export_all_influences=False,
        export_force_sampling=True,export_frame_step=1,export_vertex_color='NONE',export_anim_slide_to_zero=True,
        export_optimize_animation_size=False,export_morph=False,export_rest_position_armature=True,export_extras=False)
    buf=path.read_bytes()
    doc=json.loads(buf[20:20+struct.unpack_from('<I',buf,12)[0]])
    prim=[p for m in doc['meshes'] for p in m['primitives']]
    clips={a['name']:max(doc['accessors'][s['input']]['max'][0] for s in a['samplers']) for a in doc['animations']}
    info=dict(blender=bpy.app.version_string,joints=len(doc['skins'][0]['joints']),clips=clips,
        images=[im['name'] for im in doc.get('images',[])],materials=doc['materials'],
        triangles=sum(doc['accessors'][p['indices']]['count']//3 for p in prim),
        attrs=list(prim[0]['attributes']),seconds=round(time.monotonic()-start,3))
    (out/'build.json').write_text(json.dumps(info,indent=2))
    print('BUILD',json.dumps(info))
    assert len(info['images'])==3 and all(abs(clips[k]-v/RATE)<.00001 for k,v in CLIPS.items())
    mat=info['materials'][0]
    assert 'occlusionTexture' in mat and 'metallicRoughnessTexture' in mat['pbrMetallicRoughness']
    assert all({'WEIGHTS_0','JOINTS_0','TEXCOORD_0'}<=set(p['attributes']) and 'COLOR_0' not in p['attributes'] for p in prim)

def main():
    cap,base,mode,target,task=sys.argv[sys.argv.index('--')+1:]
    sys.path.insert(0,cap)
    import render
    base=Path(base);out=base/target;out.mkdir(exist_ok=True,parents=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.render.use_compositing=False;scene.render.use_border=False;scene.render.use_multiview=False
    revise(base/'maps',mode)
    scene.frame_set(158 if task!='model' else 1);bpy.context.view_layer.update()
    if task=='model':
        bpy.ops.wm.save_as_mainfile(filepath=str(out/'Petlya.blend'),compress=True)
        (out/'parts.json').write_text(bpy.data.objects['Petlya']['sections'],encoding='utf8')
        gltf(out);return
    if task not in ('compare','film'):
        bpy.ops.wm.save_as_mainfile(filepath=str(out/'Stand.blend'),compress=True)
        if task=='stage':return
    is_test=task=='test'
    render.setup(scene,7 if is_test else 22,1000 if is_test else 1600,750 if is_test else 1200)
    shots=out/'shots';shots.mkdir(exist_ok=True)
    for name,i,cam,show in [('ready',1,'Noose',False),('grip',158,'Catch',True),('heel',158,'Palm',False)]:
        render.capture(scene,shots,name,i,cam,show,mode)
    if not is_test:
        render.capture(scene,shots,'front',154,'Front',True,mode)
if __name__=='__main__':main()
