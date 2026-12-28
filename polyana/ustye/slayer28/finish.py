import bpy,bmesh,sys,time,json,math,runpy,subprocess
from mathutils import Vector
from pathlib import Path
D,case,cli,mode=sys.argv[sys.argv.index('--')+1:]
D=Path(D)
work=D/case
src=Path(__file__).parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(src.parent.parent/'codex-skills/packages/equipment-workshop/scripts'))
from equipment.audit import gaps,ts
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    t=time.perf_counter()
    if case=='S':
        import io,contextlib
        with contextlib.redirect_stdout(io.StringIO()) as output:
            env=runpy.run_path(str(src/'S.py'),init_globals={'polish':mode=='finish'})
            if mode=='finish':runpy.run_path(str(src/'detailS.py'),init_globals=env)
        f=work/'geo.sculta'
        f.write_text(output.getvalue(),encoding='utf8')
        subprocess.run([cli,'eval','--strict','--scene','--out',str(work/'geo.glb'),str(f)],check=True,capture_output=False)
        bpy.ops.import_scene.gltf(filepath=str(work/'geo.glb'))
    else:
        env=runpy.run_path(str(src/'B.py'))
        if mode=='finish':runpy.run_path(str(src/'detailB.py'),init_globals=env)
    geo=time.perf_counter()-t
    obs=[o for o in bpy.context.scene.objects if o.type=='MESH']
    bpy.context.view_layer.update()
    for o in obs:
        if o.data.users>1:o.data=o.data.copy()
        m=o.data
        mat=o.matrix_world.copy()
        o.parent=None
        m.transform(mat)

        o.matrix_world=mat.Identity(4)
        bm=bmesh.new();bm.from_mesh(m)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000002)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        if bm.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
        if any(not e.is_manifold for e in bm.edges):print('OPEN',o.name)
        if case=='S':bmesh.ops.dissolve_limit(bm,angle_limit=.0005,verts=list(bm.verts),edges=list(bm.edges))
        bm.to_mesh(m);bm.free();m.update()
    bpy.context.view_layer.update()
    return obs,geo,time.perf_counter()-t
def finish(obs):
    mats=[]
    for name in ['Iron','Steel','Nickel','Leather']:
        mat=bpy.data.materials.new(name);mat.use_nodes=True
        nt=mat.node_tree;bs=nt.nodes.get('Principled BSDF')
        bs.inputs['Metallic'].default_value=.03 if name=='Leather' else .83
        for i,(suffix,key) in enumerate([('','Base Color'),('_rough','Roughness')]):
            tx=nt.nodes.new('ShaderNodeTexImage');tx.location=(-630,200-i*380)
            tx.image=bpy.data.images.load(str(D/(name+suffix+'.jpg')))
            if i:tx.image.colorspace_settings.name='Non-Color'
            tx.image.pack()
            nt.links.new(tx.outputs[0],bs.inputs[key])
            if i:
                norm=nt.nodes.new('ShaderNodeTexImage');norm.location=(-640,-560)
                norm.image=bpy.data.images.load(str(D/(name+'_normal.jpg')))
                norm.image.colorspace_settings.name='Non-Color';norm.image.pack()
                bump=nt.nodes.new('ShaderNodeNormalMap');bump.location=(-280,-320)
                nt.links.new(norm.outputs[0],bump.inputs['Color'])
                nt.links.new(bump.outputs[0],bs.inputs['Normal'])
        mats.append(mat)
    for o in obs:
        m=o.data;m.materials.clear()
        blade=o.name.startswith('Blade')
        hide=o.name.startswith(('Wrap','Grip')) and 'ferrule' not in o.name.lower()
        for mt in mats:m.materials.append(mt)
        uv=m.uv_layers.new(name='Surface')
        m.uv_layers.active=uv;uv.active_render=True
        for p in m.polygons:
            n=p.normal
            p.material_index=(0 if abs(n.y)>.9998 else 1) if blade else 3 if hide else 2
            if o.name.startswith(('Ring','Stud','GuardBead','PommelStep','GuardRelief')):p.material_index=1
            if o.name.startswith('GuardCheek') and abs(n.y)<.8:p.material_index=0
            axis=max(range(3),key=lambda j:abs(n[j]))
            for k in p.loop_indices:
                x,y,z=m.vertices[m.loops[k].vertex_index].co
                u,v=[(y,z),(x,z),(x,y)][axis]
                uv.data[k].uv=(u/.336+.5,(v-.39)/1.82) if blade else (u*4+.4,v*1.1+.2) if p.material_index==1 else (u*6+.45,v*6+.13)
        mod=o.modifiers.new('Edge break','BEVEL')
        mod.width=.00038 if hide else .00085 if blade else .00065
        mod.segments=3;mod.limit_method='ANGLE';mod.angle_limit=.36;mod.harden_normals=True
        mod=o.modifiers.new('Plane highlights','WEIGHTED_NORMAL');mod.keep_sharp=True
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]
    bpy.ops.export_scene.gltf(filepath=str(work/'Sword.glb'),use_selection=True,export_apply=True,export_format='GLB',export_image_format='AUTO')
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type=='VIEW_3D':
                space=a.spaces.active;v=space.region_3d
                v.view_distance=3.55;v.view_location=Vector((0,0,1.1))
                v.view_rotation=Vector((-.20,1,-.12)).to_track_quat('-Z','Y')
                space.shading.type='MATERIAL';space.overlay.show_overlays=False
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(work/'Sword.blend'))
if mode=='bench':
    times=[]
    for r in range(6):
        obs,g,t=build();times.append([g,t])
    (work/'bench.json').write_text(json.dumps(times))
else:
    obs,g,t=build()
    print('BUILD',g,t)
    if mode=='finish':
        start=time.perf_counter();finish(obs);print('FINISH',time.perf_counter()-start)
    parts={o.name:ts(o) for o in obs}
    print('GROUPS',gaps(parts))
    for k,(_,a,f) in parts.items():print('DIM',k,a.min(0).round(4),a.max(0).round(4),len(f))
