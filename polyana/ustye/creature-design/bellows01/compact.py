"""Fit and independently reopen three or four targets taken from the pressure bake."""
import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import *
from review import BVHTree,bvh_hits
from audit import tree
keys=[0,145,161,174]
def weights(f):
    a,b,c=first_three(f)
    if len(keys)==4:return (a,b,c)
    if f<186:return (a,b,c,0.)
    q=ease(keys[4])[1]
    return (0.,0.,max(0.,(c-q)/(1-q)),min(c/q,(1-c)/(1-q)))
def first_three(f):
    # Life cycle between the four samples. On return use only collapsed and basis.
    load,jet=ease(f)
    if f<=153 or f>=186:
        return load,0.,jet
    q=ease(keys[2])[1]
    fill=max(0.,1-jet/q)
    pressed=max(0.,(jet-q)/(1-q))
    return fill,1-fill-pressed,pressed
def create(root,ar,dest):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.name='Плевун | Формы по расчёту'
    setup(s)
    s.camera.data.ortho_scale=1.36
    s.render.resolution_x=1440;s.render.resolution_y=1104
    mat=palette()
    n,m=int(ar['n']),int(ar['m'])
    ob=as_mesh('Плевун | Формы из Cloth',ar['xyz'][0],face_list(n,m))
    put_rest(ob,surface(n,m),True)
    ob.data.materials.append(mat[0])
    ob.shape_key_add(name='Basis')
    for i,title in enumerate(['Набор давления','Перехват','Сжатие','Расправление'][:len(keys)-1]):
        key=putkey(ob,title,ar['xyz'][keys[i+1]])
        setkeys(key,'value',[(f+1,weights(f)[i]) for f in range(END+1)])
    anime_linear(ob.data.shape_keys)
    smooth_mesh(ob)
    fixed_parts(mat)
    s.render.use_compositing=False
    for tick in keys:s.timeline_markers.new('Образец '+str(tick+1),frame=1+tick)
    bpy.context.view_layer.objects.active=ob
    ob.select_set(True)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view=area.spaces.active
            view.overlay.show_overlays=False
            view.shading.color_type='MATERIAL'
            view.region_3d.view_perspective='CAMERA'
            view.region_3d.view_camera_zoom=5
    s.frame_set(1)
    s.render.filepath='//compact/pose-'
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
def verify(ar,dest):
    bpy.ops.wm.open_mainfile(filepath=str(dest),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    n,m=int(ar['n']),int(ar['m'])
    obj=next(o for o in s.objects if o.type=='MESH' and o.data.shape_keys)
    assert len(obj.data.shape_keys.key_blocks)==len(keys)
    axis=np.array(s.camera.matrix_world.inverted())[:2,:3]
    scale=1440/1.36*359/1158/441
    ref=ar['xyz']
    obj.modifiers[0].levels=0
    data=[]
    for f in range(271):
        s.frame_set(f+1)
        dg=bpy.context.evaluated_depsgraph_get()
        data.append(verts(obj.evaluated_get(dg).data))
    data=np.array(data)
    obj.modifiers[0].levels=2
    dg=bpy.context.evaluated_depsgraph_get()
    hard=[tree(o,dg) for o in s.objects if o.type=='MESH' and o!=obj]
    contacts=[]
    for f in range(271):
        s.frame_set(f+1)
        dg=bpy.context.evaluated_depsgraph_get()
        t=tree(obj,dg)
        if any(t.overlap(h) for h in hard) or t.overlap(t):contacts.append(f)
    out=dict(keys=keys,samples=271,intersections=contacts,
        seam=float(abs(data[0]-data[-1]).max()),socket=float(abs(data[:,:n]-data[:1,:n]).max()),
        landmark_error=float(np.linalg.norm(data[keys]-ref[keys],axis=2).max()),
        max_length_difference=float(abs((data@D).max(axis=1)-(ref@D).max(axis=1)).max()))
    others=[i for i in range(END+1) if i not in keys]
    projected=np.linalg.norm((data[others]-ref[others])@axis.T,axis=2)*scale
    for height in (150,200,250,300):
        err=projected*height
        out[height]=dict(mean=float(err.mean()),p95=float(np.percentile(err,95)),
            worst_p95=float(np.percentile(err,95,axis=1).max()),worst=float(np.max(err)),
            worst_tick=int(others[np.unravel_index(err.argmax(),err.shape)[0]]))
    dest.with_suffix('.json').write_text(json.dumps(out,indent=2))
    print('FIT',out)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    root=Path(args[0]);ar=np.load(root/args[1]/'solution.npz')
    if 'release' in args:keys.append(213)
    dest=root/args[2]/('Compact4.blend' if len(keys)==5 else 'Compact.blend')
    if not dest.exists():create(root,ar,dest)
    verify(ar,dest)
