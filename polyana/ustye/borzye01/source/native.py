"""Refresh only packed images or the main shader on untouched source rigs. Reopen, compare."""
import bpy,numpy as np,sys,json,hashlib
from pathlib import Path
src,dest=map(Path,sys.argv[-2:])
def sha(b):return hashlib.sha256(b).hexdigest()
def attrs(seq,name,n,dtype='f'):
    a=np.empty(len(seq)*n,dtype=dtype)
    seq.foreach_get(name,a)
    return a.tobytes()
def fingerprint():
    mesh,=[o for o in bpy.context.scene.objects if o.type=='MESH']
    rig,=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
    assert len(rig.data.bones)==32 and bpy.context.scene.render.fps==60
    m=mesh.data
    h=hashlib.sha256()
    for a in [attrs(m.vertices,'co',3),attrs(m.loops,'vertex_index',1,'i'),
              attrs(m.polygons,'loop_total',1,'i'),attrs(m.polygons,'material_index',1,'i'),
              *(attrs(uv.data,'uv',2) for uv in m.uv_layers)]:h.update(a)
    for v in m.vertices:h.update(repr((v.index,[(g.group,g.weight) for g in v.groups])).encode())
    for g in mesh.vertex_groups:h.update(g.name.encode())
    for b in rig.data.bones:
        h.update(repr((b.name,b.parent.name if b.parent else '',list(b.head_local),list(b.tail_local))).encode())
        h.update(np.asarray(b.matrix_local,dtype='f').tobytes())
    curves=hashlib.sha256();keys=0
    for act in sorted(bpy.data.actions,key=lambda a:a.name):
        for layer in act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for f in bag.fcurves:
                        curves.update(repr((act.name,f.data_path,f.array_index)).encode())
                        pts=f.keyframe_points;keys+=len(pts)
                        for field in ('co','handle_left','handle_right'):curves.update(attrs(pts,field,2))
                        curves.update(attrs(pts,'interpolation',1,'i'))
    assert keys>100000
    return dict(mesh_rig=h.hexdigest(),actions=len(bpy.data.actions),key_count=keys,curves=curves.hexdigest(),
                extra={i.name:sha(i.packed_file.data) for i in bpy.data.images if i.packed_file and i.name=='FlankerTail'})
def connect(mat,images):
    if not mat.use_nodes:mat.use_nodes=True
    t=mat.node_tree
    bs=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
    bs.location=(40,330)
    next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL').location=(421,330)
    def node(typ,x,y):
        a=t.nodes.new(typ);a.location=(x,y);return a
    nodes={}
    for key,y in [('albedo',540),('orm',205),('normal',-142)]:
        n=node('ShaderNodeTexImage',-770,y)
        n.image=images[key];nodes[key]=n
    normal=node('ShaderNodeNormalMap',-315,-142)
    sep=node('ShaderNodeSeparateColor',-315,205)
    link=t.links.new
    link(nodes['albedo'].outputs[0],bs.inputs['Base Color'])
    link(nodes['normal'].outputs[0],normal.inputs['Color']);link(normal.outputs[0],bs.inputs['Normal'])
    link(nodes['orm'].outputs[0],sep.inputs[0]);link(sep.outputs['Green'],bs.inputs['Roughness'])
    link(sep.outputs['Blue'],bs.inputs['Metallic'])
def open_scene(p):
    bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
stats={}
for name,source in [('Hound','Hound01/20-motion/v08/M/Hound.blend'),('Matron','Matron01/v08/M/Matron.blend'),('Flanker','Flanker01/v02/Flanker.blend')]:
    open_scene(src/source)
    before=fingerprint()
    outs=dest/name/(name+'.blend')
    assert not outs.exists()
    images={}
    for k in ['albedo','normal','orm']:
        f=dest/'maps'/(k+'.png')
        old=bpy.data.images.get(f.name)
        if old:old.name='Before_'+f.name
        im=bpy.data.images.load(str(f),check_existing=False)
        if k!='albedo':im.colorspace_settings.name='Non-Color'
        im.pack()
        if old:old.user_remap(im)
        images[k]=im
    if name=='Hound':connect(bpy.data.materials[name],images)
    bpy.ops.wm.save_as_mainfile(filepath=str(outs),compress=True)
    open_scene(outs)
    after=fingerprint()
    assert before==after,[(key,before[key],after[key]) for key in before if before[key]!=after[key]]
    for k in images:
        f=dest/'maps'/(k+'.png');im=bpy.data.images[f.name]
        assert im.packed_file and sha(im.packed_file.data)==sha(f.read_bytes())
        assert any(n.type=='TEX_IMAGE' and n.image==im and n.outputs[0].is_linked for n in bpy.data.materials[name].node_tree.nodes)
    stats[name]=after
    print('NATIVE PASS',name,after['actions'],after['key_count'],flush=True)
(dest.parent/'review/native.json').write_text(json.dumps(stats,indent=2))
