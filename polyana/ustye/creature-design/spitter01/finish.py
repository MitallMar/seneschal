"""Build the portable art rig. No simulation or external textures are needed at playback."""
import sys,time
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from light import *
from out import export
from mathutils.bvhtree import BVHTree
from mathutils.geometry import normal
def standard(folder):
    mat=bpy.data.materials.new('Venetchnik | M6-2')
    mat.use_nodes=True
    nd=mat.node_tree.nodes
    lk=mat.node_tree.links.new
    nd.clear()
    def node(t,x,y):
        a=nd.new('ShaderNode'+t)
        a.location=(x,y);return a
    def texture(name,y,noncolor=False):
        a=node('TexImage',-840,y)
        im=bpy.data.images.load(str(folder/(name+'.png')))
        im.name='M6_'+name
        if noncolor:im.colorspace_settings.name='Non-Color'
        im.pack()
        im.filepath='//M6_'+name+'.png'
        a.image=im
        a.extension='EXTEND'
        return a.outputs['Color']
    out=node('OutputMaterial',480,200)
    p=node('BsdfPrincipled',140,200)
    lk(p.outputs[0],out.inputs[0])
    p.inputs['Specular IOR Level'].default_value=.31
    base=texture('Hide',450)
    normal=texture('Relief',130,True)
    orm=texture('ORM',-205,True)
    norm=node('NormalMap',-344,39)
    norm.inputs['Strength'].default_value=.84
    sep=node('SeparateColor',-330,-229)
    lk(orm,sep.inputs['Color'])
    lk(sep.outputs['Green'],p.inputs['Roughness'])
    lk(sep.outputs['Blue'],p.inputs['Metallic'])
    lk(normal,norm.inputs['Color'])
    lk(norm.outputs['Normal'],p.inputs['Normal'])
    colour=node('VertexColor',-536,700);colour.layer_name='Wash'
    mix=node('MixRGB',-190,491)
    mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1.
    lk(base,mix.inputs[1]);lk(colour.outputs['Color'],mix.inputs[2])
    lk(mix.outputs[0],p.inputs['Base Color'])
    group=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
    group.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
    n=node('Group',-64,-380);n.node_tree=group
    lk(sep.outputs['Red'],n.inputs['Occlusion'])
    return mat
def occlusion(obs,parts,folder):
    # Short contact rays only. Do not imprint a resting sac on the moving neck.
    vertices=[];faces=[]
    for part in parts:
        if part.name.startswith('Bellows'):continue
        start=len(vertices)
        vertices.extend(part.v.tolist())
        faces.extend([tuple(start+i for i in f)for f in part.f])
    tree=BVHTree.FromPolygons(vertices,faces)
    rays=[]
    for i in range(24):
        a=i*2.39996323
        z=sqrt((i+.5)/24);r=sqrt(1-z*z)
        rays.append(Vector((r*cos(a),r*sin(a),z)))
    for p in parts:
        ob=obs[p.name]
        mesh=ob.data
        attr=mesh.color_attributes.new(name='Wash',type='FLOAT_COLOR',domain='POINT')
        values=[]
        for i,v in enumerate(mesh.vertices):
            point=v.co.copy();n=v.normal.copy()
            rot=n.to_track_quat('Z','Y')
            origin=point+n*.001
            occ=0.
            if p.name not in ('Teeth','Gums'):
                for d in rays:
                    pos,nn,face,dist=tree.ray_cast(origin,rot@d,.052)
                    if dist is not None:occ+=1.-dist/.052
            lum=(1.-min(.82,1.22*occ/24))**1.5
            if p.name=='Body':
                lum*=.90+.10*p.hues[i]
            if p.name in ('Horn','RootHorn'):
                lum*=.74+.28*p.hues[i]
            if p.name=='Teeth':lum=1.28
            if p.name.startswith('Hood'):lum*=p.hues[i]
            if p.name.startswith('Bellows'):lum=max(lum,.74)
            values.append((lum,lum*.98+.02*lum**1.8,lum*.91+.09*lum**1.6,1.))
        attr.data.foreach_set('color',np.asarray(values,dtype='f').ravel())
        mesh.color_attributes.active_color_index=0
def paint_obs(obs,ma):
    for k,obj in obs.items():
        obj.data.materials.clear()
        obj.data.materials.append(ma)
    for m in list(bpy.data.materials):
        if not m.users:bpy.data.materials.remove(m)
def review(root,out,folder,large=False):
    s,r,parts,o=assemble(root,False)
    mat=standard(folder)
    paint_obs(o,mat)
    occlusion(o,parts,folder)
    lighting(s,1080 if large else 704,22 if large else 14)
    out.mkdir(exist_ok=False)
    for desc,name,f,az,el in [('rest','Idle',0,40,17),('profile','Idle',0,90,8),('aim','Spit',86,35,18),
                ('empty','Spit',111,35,18),('top','SpitRight',91,28,49),('low','Wilt',160,36,19),
                ('back','Idle',8,165,22),('ground','Idle',0,10,49),('front','Spit',91,0,9)]:
        aim(s,az,el,1.94)
        set_pose(r,pose(name,f));bpy.context.view_layer.update()
        render(s,out/(desc+'.png'))
def master(root,out,folder,lite=False):
    s,r,parts,o=assemble(root,False,lite)
    out.mkdir(exist_ok=False)
    mat=standard(folder)
    paint_obs(o,mat)
    occlusion(o,parts,folder)
    actions(r,LENGTHS)
    activate(r,'Spit')
    lighting(s,1080,24)
    aim(s,39,19,2.1)
    s.render.filepath='//takes/Spitter-'
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            sp=a.spaces.active
            sp.overlay.show_overlays=False
            sp.shading.type='SOLID';sp.shading.color_type='TEXTURE'
            sp.shading.studio_light='paint.sl'
            sp.region_3d.view_perspective='CAMERA'
            sp.region_3d.view_camera_zoom=4
        if a.type=='PROPERTIES':a.spaces.active.context='DATA'
    for ob in s.objects:ob.select_set(ob==r)
    text=bpy.data.texts.new('О модели')
    text.write("""Плевун M6-2 | 1,40 м | 60 кадров/с
Откройте вид материала или рендер. Для просмотра выстрела нажмите пробел.
Сменить действие можно в Dope Sheet > Action Editor на скелете Spitter.
Idle — 1–271, Watch — 1–301. Spit, SpitLeft и SpitRight — 1–217.
Cancel — 1–169, Flinch — 1–67, Wilt — 1–169. Границу воспроизведения
задавайте по выбранному действию. Кадр 91 — начало выброса, 106 — конец.
Muzzle — центр зева, локальная ось Y направлена наружу.
Формы из Blender Cloth управляются свойствами костей Socket.L и Socket.R.
Inflate — наполнение, Gather — перехват, Empty — полное сокращение,
Unfold — расправление. Сумма весов одного мешка не должна превышать единицу.
Оригинальные карты встроены. Включение внешних скриптов не требуется.
""")
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Spitter.blend'),compress=True)
    if lite:
        # Combine only the rigid and skinned panels in the exported GLB.
        # In the saved .blend all panels remain individually editable.
        for ob in s.objects:ob.select_set(ob.type=='MESH' and ob.data.shape_keys is None)
        bpy.context.view_layer.objects.active=o['Body']
        bpy.ops.object.join()
    export(out,r,True)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    root=Path(args[0]);out=root/args[1];maps=root/args[2]
    if 'master' in args:master(root,out,maps,'lite' in args)
    else:review(root,out,maps,'large' in args)
