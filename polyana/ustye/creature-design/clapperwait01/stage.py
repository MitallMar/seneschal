"""Blender 5.2.1 / late-trigger volume study, self contained shape animation."""
import sys,json,math
from math import cos,sin,pi,radians
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'clappervolume01'))
from studio import create,body,rgb,material,palette,gpu,ease
sc=bpy.context.scene
O=Path(sys.argv[-1])
palette.update(rock='635f5a',skin='66625c',lip='a2543f',base='3c5853',pad='516a60',grit='837566',sand='cbb694',
               ivory='dab68a',peach='c18670',flake='494746',shale='76716a',nose='87453d',plum='7f3540')
def rock(m,scale,contrast,depth):
    nt=m.node_tree;nodes=nt.nodes;links=nt.links;p=nodes.get('Principled BSDF')
    p.inputs['Roughness'].default_value=.86 if scale<50 else .38
    tc=nodes.new('ShaderNodeTexCoord')
    noise=nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=scale
    noise.inputs['Detail'].default_value=4.5;noise.inputs['Roughness'].default_value=.71
    if m.name in ('skin','base','pad','lip'):
        attr=nodes.new('ShaderNodeAttribute');attr.attribute_name='rest_xyz'
        links.new(attr.outputs['Vector'],noise.inputs['Vector'])
    else:links.new(tc.outputs['Object'],noise.inputs['Vector'])
    ramp=nodes.new('ShaderNodeValToRGB')
    col=np.array(m.diffuse_color[:3])
    for elem,z,level in zip(ramp.color_ramp.elements,[.28,.72],[1-contrast,1+contrast]):
        elem.position=z;elem.color=tuple(col*level)+(1,)
    links.new(noise.outputs['Fac'],ramp.inputs[0]);links.new(ramp.outputs[0],p.inputs['Base Color'])
    bump=nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=depth;bump.inputs['Strength'].default_value=.47
    links.new(noise.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs[0],p.inputs['Normal'])
def bounds(data):
    v=data.reshape(-1,3)
    return (v.min(0),v.max(0))
def keys(obj,data):
    if len(data)==1:return
    key=obj.shape_key_add(name='Basis',from_mix=False)
    ks=obj.data.shape_keys;ks.use_relative=False
    key.interpolation='KEY_LINEAR'
    for i,verts in enumerate(data[1:],2):
        kf=obj.shape_key_add(name='F%03d'%i,from_mix=False)
        kf.interpolation='KEY_LINEAR';kf.data.foreach_set('co',(verts*.01).astype('f').ravel())
    for f,tm in [(1,0),(len(data),kf.frame)]:
        ks.eval_time=tm;ks.keyframe_insert('eval_time',frame=f)
    act=ks.animation_data.action
    for bag in act.layers[0].strips[0].channelbags:
        for fc in bag.fcurves:
            for kp in fc.keyframe_points:kp.interpolation='LINEAR'
def chips(mats):
    rng=np.random.default_rng(5156)
    verts=[];faces=[];mat=[]
    for i in range(940):
        x,y=rng.uniform(-55,83),rng.uniform(-57,57);d=math.hypot(x,y)
        if d<27.4 or abs(y)<5.2 and x>=0:continue
        size=rng.uniform(.09,.52)
        if i%7==0 and d>31:size=rng.uniform(.72,2.1)
        if i%21==0 and d>36:size=rng.uniform(1.7,4.6)
        material=rng.choice(['rock','shale','flake'])
        ox=len(verts);k=rng.integers(5,9)
        rot=rng.uniform(0,2*pi);q=rng.uniform(.47,.89);height=rng.uniform(.29,.82)
        z=.14*sin(.22*x+.13*y)*sin(.41*y-.21*x)+.07*cos(.36*x-.17*y)
        for h in range(2):
            for j in range(k):
                a=(j+rng.uniform(-.23,.23))*2*pi/k
                r=size*rng.uniform(.69,1.3)*(1.-h*.56)
                u,v=r*cos(a),r*q*sin(a)
                verts.append([x+u*cos(rot)-v*sin(rot),y+u*sin(rot)+v*cos(rot),z+size*(-.23 if h==0 else height*rng.uniform(.66,1.08))])
        for j in range(k):faces.append([ox+j,ox+(j+1)%k,ox+(j+1)%k+k,ox+k+j])
        faces.append(list(range(ox+k,ox+2*k)))
        mat.extend([material]*(k+1))
    stones=body('Сколы',np.array(verts),faces,mat,mats)
    for p in stones.data.polygons:p.use_smooth=False
def camera(mode,f,write=False):
    cam=sc.camera
    if mode==0:
        u=ease(0,193,f);w=ease(203,277,f)
        cx=18.-15*u-3*w;cz=1.5+6.6*ease(192,247,f)-1.04*ease(267,310,f)
        az=15.-7.*u+10*w;tilt=28.+6*u+7*w
        span=109.-32.*u+4.0*ease(200,242,f)-11.*ease(261,316,f)
    elif mode==1:
        u=ease(139,274,f)
        cx=7.6-7.6*u;cz=1.6+3*u
        az=-12+20*u;tilt=65.-12*u;span=95.-8.*u-16*ease(265,322,f)
    else:
        cx=14;cz=5;az=1;tilt=9;span=55
    a,e=radians(az),radians(tilt)
    vec=Vector((sin(a)*cos(e),-cos(a)*cos(e),sin(e)))
    cam.location=Vector((cx*.01,0,cz*.01))+2.*vec
    cam.rotation_euler=vec.to_track_quat('Z','Y').to_euler()
    cam.data.ortho_scale=span*.01
    if write:
        cam.keyframe_insert('location',frame=f+1)
        cam.keyframe_insert('rotation_euler',frame=f+1)
        cam.data.keyframe_insert('ortho_scale',frame=f+1)
def powder():
    # Low-density falloff inside irregular expanding parcels. Units here are metres.
    rng=np.random.default_rng(16)
    for j in range(5):
        for h in range(3):
            start=[3.32,3.57,3.70,3.603,3.35][j]+.082+.058*h
            a=(2*j+1)*pi/5+(h-1)*.39+rng.uniform(-.107,.107)
            radius=rng.uniform(.193,.233)
            sweep=rng.uniform(.055,.122)
            height=rng.uniform(.068,.135)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1)
            obj=bpy.context.object;obj.name='Пыль %d.%d'%(j+1,h+1)
            obj.display_type='WIRE'
            mat=bpy.data.materials.new(obj.name);mat.use_nodes=True
            obj.data.materials.append(mat)
            nodes=mat.node_tree.nodes;links=mat.node_tree.links
            nodes.clear()
            coord=nodes.new('ShaderNodeTexCoord')
            dist=nodes.new('ShaderNodeVectorMath');dist.operation='LENGTH'
            links.new(coord.outputs['Object'],dist.inputs[0])
            fade=nodes.new('ShaderNodeMath');fade.operation='SUBTRACT';fade.inputs[0].default_value=1
            links.new(dist.outputs['Value'],fade.inputs[1]);fade.use_clamp=True
            noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=2.8
            noise.inputs['Detail'].default_value=3.0
            links.new(coord.outputs['Object'],noise.inputs['Vector'])
            mod=nodes.new('ShaderNodeMath');mod.operation='MULTIPLY'
            links.new(fade.outputs[0],mod.inputs[0]);links.new(noise.outputs['Fac'],mod.inputs[1])
            amt=nodes.new('ShaderNodeMath');amt.operation='MULTIPLY';links.new(mod.outputs[0],amt.inputs[0])
            fog=nodes.new('ShaderNodeVolumeScatter')
            fog.inputs['Color'].default_value=(.94,.76,.55,1);fog.inputs['Anisotropy'].default_value=.21
            links.new(amt.outputs[0],fog.inputs['Density'])
            outlet=nodes.new('ShaderNodeOutputMaterial')
            links.new(fog.outputs[0],outlet.inputs['Volume'])
            info=nodes.new('ShaderNodeObjectInfo')
            gain=nodes.new('ShaderNodeMath');gain.operation='MULTIPLY';gain.inputs[1].default_value=12
            links.new(info.outputs['Alpha'],gain.inputs[0]);links.new(gain.outputs[0],amt.inputs[1])
            if j+h==0:shared=mat
            else:
                obj.data.materials[0]=shared
            for dt,size,weight in [(-.02,.001,0),(0,.018,0),(.09,.044,16.),(.22,.063,12.),(.44,.082,5.),(.70,.099,2.),(.95,.11,0)]:
                f=1+round((start+dt)*60)
                d=radius+sweep*(1-math.exp(-max(dt,0)*5))
                obj.location=(cos(a)*d+.029*dt,sin(a)*d+.041*dt,.025+height*(1-math.exp(-dt*5.5))-.073*dt**2)
                obj.scale=(size*(1.+abs(sin(a))*.49),size*(1.+abs(cos(a))*.49),size*.87)
                obj.keyframe_insert('location',frame=f);obj.keyframe_insert('scale',frame=f)
                obj.color=(1,1,1,weight/16.);obj.keyframe_insert('color',frame=f)
            for dt,flag in [(-.04,True),(-.01,False),(.96,True)]:
                obj.hide_render=flag;obj.keyframe_insert('hide_render',frame=1+round((start+dt)*60))
            obj.hide_set(True)
def support(pts,topo):
    from mathutils.bvhtree import BVHTree
    frozen=[]
    for k in ['Stone','Throat','A','B','C','D','E']:
        p=np.load(O/'Bed.npz')['p'] if k=='Stone' else pts[k][0]
        frozen.append(BVHTree.FromPolygons(p.tolist(),topo[k][0]))
    def top(x,y):
        hits=(b.ray_cast((float(x),float(y),60.),(0,0,-1))[0]for b in frozen)
        return max(v.z for v in hits if v is not None)
    arms=np.load(O/'Bed.npz')
    # Correct only the pad and the bottom end of the ankle, with a fade across swing.
    cache={}
    mobile={k:None for k in ('A','E','Throat')}
    # Feed the tapered tail through the central aperture as the last ridges meet.
    for i in range(266,302):
        tail=pts['Mouse'][i,-360:].reshape(30,12,3)
        f=ease(266,275,i)*(1-ease(290,302,i))
        h=tail.mean(1)[:,2]
        w=np.clip((h-14.4)/2.5,0,1)
        w=f*w*w*(3-2*w)
        tail[:,:,:2]-=tail.mean(1)[:,None,:2]*w[:,None,None]
    for i,verts in enumerate(pts['Mouse'][:225]):
        if i>=199:
            for n in mobile:mobile[n]=BVHTree.FromPolygons(pts[n][i].tolist(),topo[n][0])
        offset=36*24+140
        for s in 'RL':
            offset+=3*140+48
            for part in ('Hind','Fore'):
                offset+=2*8*12
                foot=verts[offset:offset+140]
                co=arms['limbs'][i,arms['names'].tolist().index(part+s+'Paw'),0]
                key=tuple(np.round(co,5))
                if key not in cache:
                    cache[key]=min(float(z)-top(x,y) for x,y,z in foot)
                delta=cache[key]
                lift=1-ease(.34,.83,delta)
                release=1-ease(211 if part=='Fore' else 214,216 if part=='Fore' else 219,i)
                shift=(.004-delta)*lift*release
                foot[:,2]+=shift
                verts[offset-96:offset,2]+=np.repeat([0.,0.,.05,.26,.81,1.,1.,1.],12)*shift
                if part=='Fore' and 115<=i<=177:
                    for v in verts[offset-60:offset+140]:
                        if v[2]<2.6:
                            htop=top(*v[:2])
                            # Bend the ankle over the seam; retain plantar contact.
                            rxy=float(np.linalg.norm(v[:2]))
                            crest=1.012
                            htop=max(htop,crest-1.11*abs(rxy-7.51))
                            clear=.007
                            v[2]=max(v[2],htop+clear)
                if part=='Fore' and s=='R' and 154<i<163:
                    arc=.42*ease(154,159,i)*(1-ease(161,163,i))
                    foot[:,2]+=arc
                    verts[offset-96:offset,2]+=np.repeat([0.,0.,.04,.38,.84,1.,1.,1.],12)*arc
                if i>=199 and (part=='Hind' or i<217):
                    b=mobile[('A' if s=='L' else 'E') if part=='Hind' else 'Throat']
                    for v in verts[offset-50:offset+140]:
                        if v[2]>5:continue
                        hit=b.ray_cast((float(v[0]),float(v[1]),9.),(0,0,-1))[0]
                        if hit is not None and 0<hit.z+.015-v[2]<.7:
                            v[2]+=ease(199,203,i)*(hit.z+.015-v[2])
                offset+=140
def setup(quick=False):
    global sc
    bpy.ops.wm.read_factory_settings(use_empty=True)
    import studio
    studio.scene=bpy.context.scene
    sc=bpy.context.scene;sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='CENTIMETERS'
    sc.frame_start=1;sc.frame_end=360;sc.render.fps=60
    m={k:material(k) for k in palette}
    for k in ['rock','skin','flake','shale']:rock(m[k],38,.46,.0017)
    for k in ['base','lip','pad']:rock(m[k],55,.21,.00065)
    topo=json.loads((O/'Faces.json').read_text('utf8'));pts=dict(np.load(O/'Wait.npz'))
    st=body('Stone',np.load(O/'Bed.npz')['p'],*topo['Stone'],m)
    chips(m)
    objs={}
    support(pts,topo)
    for k,p in pts.items():
        obj=body(k,p[0],*topo[k],m);objs[k]=obj
        if k not in ('Mouse','Grit'):
            attr=obj.data.attributes.new('rest_xyz','FLOAT_VECTOR','POINT')
            attr.data.foreach_set('vector',(p[0]*.01).ravel())
        if not quick:keys(obj,p)
    powder()
    sc.render.engine='CYCLES';sc.cycles.samples=8;sc.cycles.use_denoising=True
    sc.cycles.volume_step_rate=6.;sc.cycles.volume_max_steps=48;sc.cycles.volume_biased=True
    sc.cycles.max_bounces=2;sc.cycles.diffuse_bounces=1;sc.cycles.glossy_bounces=1
    sc.render.use_persistent_data=True
    sc.world=bpy.data.worlds.new('Studio');sc.world.use_nodes=True
    sky=sc.world.node_tree.nodes.get('Background')
    sky.inputs[0].default_value=(.51,.64,.79,1);sky.inputs[1].default_value=.36
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
    def light(name,pos,power,size,color):
        data=bpy.data.lights.new(name,type='AREA');data.energy=power;data.shape='DISK';data.size=size;data.color=color
        o=create(name,data);o.location=pos;o.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler()
        o.hide_set(True)
    light('Softbox',(-.54,-.54,.87),14,.55,(1,.91,.77))
    light('Dust rim',(.22,.62,.44),12,.32,(1,.77,.53))
    light('Bounce',(.54,-.29,.34),4.3,.51,(.63,.8,1))
    cam=create('Засада',bpy.data.cameras.new('Камера'))
    sc.camera=cam;cam.data.type='ORTHO';cam.data.clip_start=.01;cam.data.clip_end=30;cam.hide_set(True)
    for f,title in [(1,'Подход'),(79,'Край'),(101,'Шаги внутрь'),(176,'Пауза'),(201,'За спиной'),(220,'Подхват'),(239,'Зев'),(284,'Хлопок')]:
        sc.timeline_markers.new(title,frame=f)
    if not quick:
        for i in range(360):camera(0,i,True)
    sc.frame_set(1)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            s=area.spaces.active;s.shading.color_type='MATERIAL';s.overlay.show_overlays=False
            s.shading.show_cavity=True;s.shading.light='STUDIO'
            s.region_3d.view_distance=1.17;s.region_3d.view_location=(.14,0,.03)
            s.region_3d.view_perspective='CAMERA'
    sc.render.resolution_x=1920;sc.render.resolution_y=1080;sc.render.resolution_percentage=100
    if not quick:
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(O/'Ambush.blend'),compress=True)
    return objs,pts
def test():
    objs,pts=setup(True);gpu()
    sc.render.resolution_x=960;sc.render.resolution_y=540
    for v,i in [(0,0),(0,78),(0,133),(0,181),(0,213),(0,223),(0,232),(0,241),(0,250),(0,262),(0,286),(0,329),
                (1,185),(1,224),(1,249),(1,307),(2,181),(2,218)]:
        sc.frame_set(i+1)
        camera(v,i)
        for k,o in objs.items():
            o.data.vertices.foreach_set('co',(pts[k][i]*.01).ravel());o.data.update()
        sc.render.filepath=str(O/('T%d_%03d.png'%(v,i)))
        bpy.ops.render.render(write_still=True)
if '--probe' in sys.argv:test()
elif '--create' in sys.argv:setup()

def verify():
    from mathutils.bvhtree import BVHTree
    ref=dict(np.load(O/'Wait.npz'));arms=np.load(O/'Bed.npz')
    support(ref,json.loads((O/'Faces.json').read_text('utf8')))
    meshlist=[bpy.data.objects[k] for k in ['Stone','Throat','A','B','C','D','E']]
    graph=sc.evaluated_depsgraph_get() if hasattr(sc,'evaluated_depsgraph_get') else bpy.context.evaluated_depsgraph_get()
    sc.frame_set(1)
    trees=[BVHTree.FromObject(o,graph) for o in meshlist]
    def high(x,y):
        hits=[b.ray_cast((x/100,y/100,1),(0.,0.,-1))[0]for b in trees]
        return max(v.z*100 for v in hits if v is not None)
    # No blade may rise until the hindfeet have stepped in.
    zpath=[high(x,y) for y in [1.9,-1.9,2.72,-2.72] for x in np.arange(6,29,.1)]
    print('Walkway top',min(zpath),max(zpath))
    assert min(zpath)>-.65 and max(zpath)<2.5
    worst={k:0 for k in ref};gaps={}
    for i in range(360):
        sc.frame_set(i+1)
        for k,src in ref.items():
            obj=bpy.data.objects[k].evaluated_get(graph)
            pos=np.empty(len(obj.data.vertices)*3,'f')
            obj.data.vertices.foreach_get('co',pos)
            pos=pos.reshape(-1,3)*100
            worst[k]=float(max(worst[k],np.abs(pos-src[i]).max()))
            if k=='Mouse' and i<200:
                offset=36*24+10*14
                for s in 'RL':
                    offset+=10*14+6*8+2*10*14
                    for part in ('Hind','Fore'):
                        offset+=8*12*2
                        foot=pos[offset:offset+140];offset+=140
                        n=part+s+'Paw';co=arms['limbs'][:,arms['names'].tolist().index(n),0]
                        if np.linalg.norm(co[min(i+1,199)]-co[max(0,i-1)])>.0001:continue
                        key=(n,round(co[i][0],2))
                        if key in gaps:continue
                        assert abs(foot[:,0].mean()-co[i,0])<1.5
                        gaps[key]=min(float(z)-high(x,y) for x,y,z in foot)
    print('Supports count',len(gaps),'gap cm',min(gaps.values()),max(gaps.values()),'worst',sorted(gaps.items(),key=lambda g:-abs(g[1]))[:5])
    print('Vertex errors in cm',worst)
    assert max(abs(v) for v in gaps.values())<.045
    assert max(worst.values())<.002
    print('Mesh check OK')
def movie():
    gpu()
    sc.render.image_settings.file_format='JPEG'
    sc.render.image_settings.quality=98
    sc.cycles.samples=12
    sc.cycles.use_denoising=True
    sc.render.resolution_y=1080;sc.render.resolution_x=1920
    base=O/'Frames';base.mkdir(exist_ok=True)
    lo,hi=map(int,sys.argv[-3:-1])
    sc.camera.animation_data_clear();sc.camera.data.animation_data_clear()
    selected=set(json.loads((O/'Delta.json').read_text())) if '--delta' in sys.argv else range(lo,hi)
    for f in range(lo,hi):
        if f not in selected:continue
        file=base/('%04d.jpg'%f)
        if file.exists():raise RuntimeError('frame exists '+str(f))
        view,i=(0,float(f)) if f<360 else (1,95+(f-360)*.5)
        sc.frame_set(int(i)+1,subframe=float(i%1))
        camera(view,i)
        sc.render.filepath=str(file)
        bpy.ops.render.render(write_still=True)
if '--audit' in sys.argv:verify()
elif '--output' in sys.argv:movie()
