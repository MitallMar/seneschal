"""Blender 5.2.1. Swap three packed maps only, re-open, audit and render."""
import bpy,sys,json,hashlib
import numpy as np
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'spitter01'),str(HERE.parents[2]/'tools/capture01')]
import light,model,blender_capture,frame
from out import export
sha=lambda b:hashlib.sha256(b).hexdigest()
dest,mode,*extra=sys.argv[sys.argv.index('--')+1:]
d=Path(dest)
s=bpy.context.scene
rig=bpy.data.objects['Spitter']
def sign():
    def buf(c,k,count,t='f'):
        b=np.empty(len(c)*count,dtype=t)
        c.foreach_get(k,b)
        return b.tobytes()
    data={}
    for o in s.objects:
        if o.type!='MESH':continue
        m=o.data
        b=buf(m.vertices,'co',3)+buf(m.loops,'vertex_index',1,'i')+buf(m.polygons,'loop_start',1,'i')
        b+=buf(m.uv_layers.active.data,'uv',2)+buf(m.color_attributes['Wash'].data,'color',4)
        b+=str([[(g.group,g.weight)for g in v.groups]for v in m.vertices]).encode()
        if m.shape_keys:
            for k in m.shape_keys.key_blocks:b+=k.name.encode()+buf(k.data,'co',3)
        data[o.name]=sha(b)
    data['rest']=sha(str([(b.name,b.parent.name if b.parent else '',list(map(list,b.matrix_local)))for b in rig.data.bones]).encode())
    for a in bpy.data.actions:
        curves=[(f.data_path,f.array_index,[(k.interpolation,*k.co,*k.handle_left,*k.handle_right)for k in f.keyframe_points])
                for l in a.layers for st in l.strips for ch in st.channelbags for f in ch.fcurves]
        data[a.name]=sha(str(curves).encode())
    assert len(bpy.data.actions)==8 and len(rig.data.bones)==10 and s.render.fps==60
    return data
def maps():
    return {i.name:sha(i.packed_file.data) for i in bpy.data.images if i.name.startswith('M6_')}
if mode in ('save','pilot'):
    before=sign()
    for item in ['Hide','ORM','Relief']:
        target=bpy.data.images['M6_'+item]
        new=bpy.data.images.load(str(d/(item+'.png')),check_existing=False)
        new.colorspace_settings.name=target.colorspace_settings.name
        new.pack()
        new.filepath='//M6_'+item+'.png'
        target.user_remap(new)
        bpy.data.images.remove(target)
        new.name='M6_'+item
    assert before==sign()
    if mode=='save':
        assert not (d/'Spitter.blend').exists()
        bpy.ops.wm.save_as_mainfile(filepath=str(d/'Spitter.blend'),compress=True)
if mode in ('check','base'):
    ver={'geometry':sign(),'maps':maps(),'poses':{}}
    if mode=='check':
        assert ver['maps']=={'M6_'+p:sha((d/(p+'.png')).read_bytes())for p in ['Hide','Relief','ORM']}
        export(d,rig,True)
    obs=sorted((o for o in s.objects if o.type=='MESH'),key=lambda o:o.name)
    for name in model.LENGTHS:
        model.activate(rig,name)
        h=hashlib.sha256()
        for f in range(model.LENGTHS[name]+1):
            s.frame_set(f+1)
            g=bpy.context.evaluated_depsgraph_get()
            for o in obs:h.update(model.evaluated(o,g).astype('<f').tobytes())
        ver['poses'][name]=h.hexdigest()
    (d/'scene.json').write_text(json.dumps(ver,indent=2))
if mode in ('pilot','preview','render'):
    out=d/('studio' if mode=='render' else 'trial'); out.mkdir()
    light.device(s)
    s.render.use_compositing=False
    s.render.resolution_percentage=100
    s.render.resolution_x=s.render.resolution_y=1184 if mode=='render' else 768
    s.render.film_transparent=True
    s.render.use_persistent_data=True
    s.cycles.samples=36 if mode=='render' else 12
    s.cycles.max_bounces=4
    model.activate(rig,'Spit')
    configs=[
        ('all',80,35,17,1.79,(0,-.08,.717)),('bud',0,33,49,1.59,(0,-.08,.70)),
        ('mouth',80,15,12,.84,(0,-.55,1.23)),('sac',75,38,12,.84,(.343,.037,.692)),
        ('foot',0,32,31,1.23,(0,-.04,.215)),('neck',80,111,12,1.49,(0,-.12,.813)),
        ('fold',111,38,12,.84,(.343,.037,.692)),('shut',0,15,12,.84,(0,-.55,1.16)),
        ('back',4,194,30,1.88,(0,-.08,.72)),('side',100,67,23,1.75,(0,-.08,.707))]
    for tag,tick,az,el,span,focus in configs:
        if extra and tag not in extra:continue
        s.frame_set(tick+1)
        light.aim(s,az,el,span,focus)
        p=out/(tag+'.png')
        light.render(s,p)
        snap=blender_capture.snapshot(s,scene_id='Valve01',take=d.name+'-'+tag,seconds=tick/60,
            conditions=dict(light='Valve01 studio',exposure=s.view_settings.exposure,post=s.view_settings.view_transform,
                            warmup=0,lod=0,clip='Spit',samples=s.cycles.samples),objects=['Spitter'])
        frame.save(p,snap)
print('LOOK OK',mode,d.name)
