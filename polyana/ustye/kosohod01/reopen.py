"""Audit clean Blender glTF import, packed game file and separated sculpt."""
from pathlib import Path
import bpy,sys
sys.path.insert(0,str(Path(__file__).parent))
from core import *

def prop(items,k,n,dtype='f'):
    dst=np.empty(n*len(items),dtype)
    items.foreach_get(k,dst)
    return dst.reshape(-1,n)

def clean(work,receiver,tag,glb):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.fps=30
    s.render.fps_base=1.
    assert bpy.ops.import_scene.gltf(filepath=str(glb),bone_heuristic='BLENDER',merge_vertices=False)=={'FINISHED'}
    rig,=[o for o in s.objects if o.type=='ARMATURE']
    ob,=[o for o in s.objects if o.type=='MESH' and any(t.type=='ARMATURE' for t in o.modifiers)]
    mesh=ob.data
    names,_,_,anim=arrays(receiver,tag)
    assert len(mesh.uv_layers)==1 and len(mesh.materials)==1
    assert set(rig.data.bones.keys())==set(names)
    assert set(anim)==set(bpy.data.actions.keys())
    g,b=decode(glb)
    q=g['meshes'][0]['primitives'][0]
    vtx=q['attributes']
    loc=buf(g,b,vtx['POSITION'])@ROT*1000
    f=buf(g,b,vtx['JOINTS_0'])[:,0]
    vertices=prop(mesh.vertices,'co',3)*1000.
    assert len(loc)==len(vertices) and len(mesh.polygons)*3==len(buf(g,b,q['indices']))
    assert norm(loc-vertices).max()<.001
    assert all(len(v.groups)==1 and v.groups[0].weight==1. for v in mesh.vertices)
    n=prop(mesh.corner_normals,'vector',3)
    assert abs(norm(n)-1.).max()<.0001
    assert len([im for im in bpy.data.images if list(im.size)==[2048,2048] and im.packed_file])==3
    assert not bpy.data.libraries
    # glTF importer creates NLA tracks for clip selection.
    for track in rig.animation_data.nla_tracks:track.mute=True
    peaks={}
    for act in bpy.data.actions:
        clip=anim[act.name]
        rig.animation_data.action=act
        rig.animation_data.action_slot=act.slots[0]
        errors=[]
        assert abs(4*(act.frame_range[1]-act.frame_range[0])+1-len(clip['B']))<.01
        for i in range(0,len(clip['B']),4):
            s.frame_set(int(act.frame_range[0])+i//4)
            deps=bpy.context.evaluated_depsgraph_get()
            mesh=ob.evaluated_get(deps).data
            a=prop(mesh.vertices,'co',3)*1000.
            ref=mv(clip['D'][i,f],loc)+clip['P'][i,f]
            errors.append(float(norm(a-ref).max()))
        peaks[act.name]=dict(count=len(errors),frame=int(np.argmax(errors)),max_mm=max(errors))
        assert max(errors)<.015,(act.name,max(errors))
    return dict(sha=digest(glb),poses=peaks,triangles=len(mesh.polygons),maps=3,bones=len(names))

def scene(path,base):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    high=path.stem.endswith('-master')
    book=read(base/('master.json' if high else 'parts.json'))
    objs=[o for o in s.objects if o.type=='MESH' and o.name!='Floor']
    assert len(objs)==(len(book['parts']) if high else 1)
    assert s.camera and all(im.packed_file for im in bpy.data.images if im.source=='FILE')
    assert len([im for im in bpy.data.images if list(im.size)==[4096,4096] and im.packed_file])==3
    assert not bpy.data.libraries
    count=0
    for ob in objs:
        me=ob.data
        count+=len(me.polygons)
        assert np.isfinite(prop(me.uv_layers['Atlas'].data,'uv',2)).all()
        coords=prop(me.vertices,'co',3)
        assert np.isfinite(coords).all() and coords[:,2].min()>-.00001
        assert np.all(np.bincount(prop(me.loops,'edge_index',1,'i').ravel(),minlength=len(me.edges))==2)
        if high:
            a=me.attributes
            offset=prop(a['Bed_mm'].data,'value',1)+prop(a['Cut_mm'].data,'value',1)
            p=prop(a['Base'].data,'vector',3)+prop(a['Axis'].data,'vector',3)*offset*.001
            assert norm(coords-p).max()<.000001
        else:
            assert len(ob.vertex_groups)==34 and len(bpy.data.actions)==(4 if path.stem.startswith('K01') else 3)
    assert count==sum(p['faces'] for p in book['parts'])
    return dict(sha=digest(path),triangles=count,objects=len(objs),maps=3)

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    work,receiver,root,build,dest=map(Path,args[:5])
    result={}
    if args[5]=='glb':
        for f in sorted(root.glob('*/*.glb')):
            result[f.stem]=clean(work,receiver,f.stem,f)
            print('GLB PASS',f.stem,result[f.stem]['poses'],flush=True)
        assert len(result)==6
    else:
        for f in sorted(root.glob('*/*.blend')):
            result[f.stem]=scene(f,build/f.stem[:3])
            print('BLEND PASS',f.stem,result[f.stem]['triangles'],flush=True)
        assert len(result)==4
    write(dest,result)
