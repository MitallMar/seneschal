"""Loaded in Blender by studio.py. A self-contained Asset Browser library for the study."""
from mathutils import Matrix
root=R/'Kit'
def prototype(k,meta,pack):
    number=meta['n']
    a=pack[k+'v'];f=pack[k+'f']
    # Coordinates are local. UV variation is independent of the wall and its compass heading.
    ids=np.full(len(a),number,'i')
    value=.818+.246*(number*.618%1)
    o=mesh(k,'Rack','ash',a,f,np.full(len(a),value,'f'),ids,np.full(len(a),.92,'f'),None)
    m=o.data;m.name='Quarry '+k
    c=np.empty((len(a),4),'f');c[:,:3]=np.clip(tint('ash',a,np.full(len(a),value),ids)*2.22,.16,1.);c[:,3]=1
    m.color_attributes['Stone'].data.foreach_set('color',c.ravel())
    o['quarry_id']=k
    o['bed_pitch_cm']=round(meta['nominal']*100)
    o['local_axis']='X'
    o['quarter_turns']=4
    m.materials[0]=stone_finish('Dressed')
    return o
def stone_finish(label):
    name='Kit · '+label
    prev=bpy.data.materials.get(name)
    if prev:return prev
    mat=material('ash').copy();mat.name=name
    for node in mat.node_tree.nodes:
        if node.type=='TEX_IMAGE' and node.image and node.image.name.startswith('Block_Color'):
            img=bpy.data.images.load(str(root/(label+'.jpg')),check_existing=True)
            if not img.packed_file:img.pack()
            node.image=img
    return mat
def make_library():
    import uuid
    out=root/'Browser';out.mkdir(exist_ok=True)
    pack=dict(np.load(root/'Blocks.npz'))
    records=json.loads((root/'Blocks.json').read_text())
    tiles=[]
    for i,(k,meta) in enumerate(records.items()):
        ob=prototype(k,meta,pack)
        ob.location=((i%6-2.5)*1.32,0,(1.5-i//6)*.92)
        ob.rotation_euler=(.26,0,-.24)
        tiles.append(ob)
    # Export an uncompressed, portable glTF rack at the authored scale.
    bpy.ops.object.select_all(action='DESELECT')
    for o in tiles:o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(root/'Blocks.glb'),use_selection=True,export_format='GLB',export_animations=False,export_vertex_color='ACTIVE')
    lights=[]
    for xyz,lux,col,w in [((-3.9,-4,4.7),534,(1,.9,.765),4),((.6,2.4,4),620,(.72,.84,1),2.6),((3.41,-4.63,.65),165,(.78,.86,1),4.6)]:
        lamp=bpy.data.lights.new('Soft box','AREA');lamp.shape='DISK';lamp.size=w;lamp.energy=lux;lamp.color=col
        obj=bpy.data.objects.new('Soft box',lamp);sc.collection.objects.link(obj)
        obj.location=xyz;obj.rotation_euler=(-Vector(xyz)).to_track_quat('-Z','Y').to_euler()
        lights.append(obj)
    lens=bpy.data.cameras.new('Register')
    lens.type='ORTHO';lens.ortho_scale=8.23
    cam=bpy.data.objects.new('Register',lens);sc.collection.objects.link(cam);sc.camera=cam
    cam.location=(0,-8,0);cam.rotation_euler=Vector((0,1,0)).to_track_quat('-Z','Y').to_euler()
    sc.render.resolution_x=2400;sc.render.resolution_y=1180;sc.cycles.samples=16;sc.render.film_transparent=True
    sc.render.image_settings.color_mode='RGBA'
    sc.render.filepath=str(root/'Index.png')
    bpy.ops.render.render(write_still=True)
    picture=bpy.data.images.load(str(root/'Index.png'))
    pixels=np.empty(len(picture.pixels),'f');picture.pixels.foreach_get(pixels)
    pixels=pixels.reshape(1180,2400,4)
    lines=['VERSION 1']
    keys=sorted(set(round(meta['nominal']*100) for meta in records.values()))
    cats={i:str(uuid.uuid5(uuid.NAMESPACE_URL,'dolya/quarry01/stone/'+str(i))) for i in keys}
    for size,uid in cats.items():lines.append(f'{uid}:Outpost/Ashlar/{size} cm:Ashlar {size} cm')
    (out/'blender_assets.cats.txt').write_text('\n'.join(lines)+'\n','utf8')
    for i,o in enumerate(tiles):
        xyz=o.location.copy();angle=o.rotation_euler.copy()
        o.location=(0,0,0);o.rotation_euler=(0,0,0)
        size=o['bed_pitch_cm']
        c=bpy.data.collections.new(f'Ashlar {size} cm {o.name}')
        folder('Rack').objects.unlink(o);c.objects.link(o)
        c.asset_mark();c.asset_data.catalog_id=cats[size]
        c.asset_data.description=f'Dressed stone {o.name} · {(size*10-12)} × 448 × 448 mm. Pivot at centre, length on X. Rotate X by 90 degrees.'
        for tag in ['кладка','камень','застава','ashlar','block','stone',o.name]:c.asset_data.tags.new(tag)
        # One Cycles image provides a distinct preview cropped at the true position.
        X=round(1200+xyz.x*2400/8.23);Y=round(590+xyz.z*2400/8.23)
        rgba=pixels[Y-118:Y+118:2,X-189:X+189:2].copy()
        preview=c.preview_ensure();preview.image_size=(rgba.shape[1],rgba.shape[0]);preview.image_pixels_float=rgba.ravel()
        p=bpy.data.objects.new('View '+o.name,None);folder('Rack').objects.link(p)
        p.instance_type='COLLECTION';p.instance_collection=c;p.location=xyz;p.rotation_euler=angle
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type=='VIEW_3D':
                sp=a.spaces.active;sp.overlay.show_overlays=False;sp.shading.type='MATERIAL';sp.region_3d.view_perspective='CAMERA'
    bpy.context.preferences.filepaths.save_version=0
    sc.render.filepath='//../Index.png'
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Quarry.blend'),compress=True)
    print('KIT_ASSETS',len(tiles))
def instances():
    pack=dict(np.load(root/'Blocks.npz'))
    ref=json.loads((root/'Blocks.json').read_text())
    records=json.loads((root/'Placement.json').read_text())
    meshes={}
    for key,meta in ref.items():
        o=prototype(key,meta,pack)
        meshes[key]=o.data
        bpy.data.objects.remove(o,do_unlink=True)
    light=stone_finish('Course')
    for i,row in enumerate(records):
        key=row['key']
        o=bpy.data.objects.new('%s · %s · %04d'%(row['group'][:2],key,i),meshes[key])
        folder(row['group']+' · Blocks').objects.link(o)
        mat=Matrix(row['linear']).to_4x4()
        mat.translation=Vector(row['xyz']);o.matrix_world=mat
        o['block']=key;o['side']=row['quarter']+1
        if row['stone']=='band':
            o.material_slots[0].link='OBJECT';o.material_slots[0].material=light
    print('RACK',len(meshes),len(records),flush=True)
