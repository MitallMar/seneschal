import bpy as b, bmesh, sys, numpy as np
from pathlib import Path
from math import *
from mathutils import Vector
D=b.data
S=b.context.scene
out=Path(D.filepath).parent
final=sys.argv[-1]=='final'
b.context.preferences.filepaths.save_version=0
def coll(name):
 if name not in D.collections:
  S.collection.children.link(D.collections.new(name))
 return D.collections[name]
def move(o,c):
 for x in list(o.users_collection): x.objects.unlink(o)
 coll(c).objects.link(o)
def mat(name,c,m,r):
 a=D.materials.new(name); a.use_nodes=True;a.diffuse_color=(*c,1)
 nt=a.node_tree;n=nt.nodes;bs=n.get('Principled BSDF')
 def node(typ,x,y):
  o=n.new('ShaderNode'+typ);o.location=(x,y);return o
 def link(x,k,y,l):nt.links.new(x.outputs[k],y.inputs[l])
 bs.inputs['Metallic'].default_value=m
 uv=node('TexCoord',-1200,0)
 noise=node('TexNoise',-970,210);noise.inputs['Scale'].default_value=34;noise.inputs['Detail'].default_value=6
 link(uv,'Object',noise,'Vector')
 ramp=node('ValToRGB',-620,320)
 for el,p,f in zip(ramp.color_ramp.elements,[.24,.74],[.82,1.08]):
  el.position=p;el.color=(*[x*f for x in c],1)
 link(noise,0,ramp,0);link(ramp,0,bs,'Base Color')
 rr=node('MapRange',-580,30);rr.inputs[3].default_value=r-.09;rr.inputs[4].default_value=r+.09
 link(noise,0,rr,0);link(rr,0,bs,'Roughness')
 fine=node('TexNoise',-900,-220);fine.inputs['Scale'].default_value=1150 if m<.6 else 520
 link(uv,'Object',fine,'Vector')
 bump=node('Bump',-300,-180);bump.inputs['Distance'].default_value=.00012 if m<.6 else .000026
 bump.inputs['Strength'].default_value=.55;link(fine,0,bump,'Height');link(bump,0,bs,'Normal')
 if name in ['Wine','Thread']:
  bs.inputs['Sheen Weight'].default_value=.105
 if name in ['Wine','Thread','Steel','Edge','Leather']:
  tex=node('TexWave',-800,-620);tex.bands_direction='Z';tex.inputs['Scale'].default_value=510 if m<.6 else 370
  tex.inputs['Distortion'].default_value=2.2 if m<.6 else 7
  link(uv,'Object',tex,'Vector')
  second=node('Bump',-90,-430);second.inputs['Strength'].default_value=.31 if m<.6 else .14
  second.inputs['Distance'].default_value=.00013 if m<.6 else .000018
  link(tex,0,second,'Height');link(bump,0,second,'Normal');link(second,0,bs,'Normal')
 return a
for name,c,m,r in [
 ('Steel',(.265,.302,.345),.96,.325),('Edge',(.55,.58,.6),1,.21),('Dark',(.063,.053,.041),.88,.38),('Mail',(.18,.19,.2),.98,.32),
 ('Gold',(.62,.31,.078),.91,.32),('Bright',(.82,.51,.19),.93,.26),('Thread',(.72,.394,.103),.48,.46),('Ochre',(.39,.163,.025),.67,.42),
 ('Garnet',(.19,.012,.008),.37,.2),('Wine',(.105,.003,.008),0,.68),('Piping',(.093,.016,.009),0,.6),('Under',(.012,.009,.008),0,.79),
 ('Void',(.001,.001,.001),0,.98),('Leather',(.052,.019,.009),0,.54),('Slate',(.016,.022,.03),0,.81)]:mat(name,c,m,r)
def mail(ob,g):
 n={'Neck':96,'Skirt':120}.get(g,48)
 a=np.array([v.co[:] for v in ob.data.vertices]).reshape(-1,n,3)
 length=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=2).mean(axis=1))]
 verts=[]
 for i,h in enumerate(np.arange(.002,length[-1],.00435)):
  j=np.searchsorted(length,h)-1
  row=a[j]+(a[j+1]-a[j])*(h-length[j])/(length[j+1]-length[j])
  nr=round(np.linalg.norm(np.roll(row,-1,0)-row,axis=1).sum()/.008)
  u=(np.arange(nr)+.5*(i%2))*n/nr
  ix=u.astype(int);off=(u-ix)[:,None]
  def sample(v):return v[ix]*(1-off)+v[(ix+1)%n]*off
  def unit(v):return v/np.linalg.norm(v,axis=1,keepdims=True)
  x=unit(sample(np.roll(row,-1,0)-row));z=unit(sample(a[j+1]-a[j]));y=unit(np.cross(x,z));z=np.cross(y,x)
  p=sample(row)+.0034*y
  verts.append(np.stack([p,x,z*.834+y*.552*(-1)**i,y*.834-z*.552*(-1)**i],axis=1))
 p,x,z,y=np.concatenate(verts).transpose(1,0,2)
 k,l=12,5
 t=np.arange(k)[None,:,None,None]*tau/k;w=np.arange(l)[None,None,:,None]*tau/l
 v=p[:,None,None,:]+(x[:,None,None,:]*np.cos(t)+z[:,None,None,:]*np.sin(t))*(.00455+.00088*np.cos(w))+y[:,None,None,:]*.00088*np.sin(w)
 ids=np.arange(len(p)*k*l,dtype=np.int32).reshape(-1,k,l)
 f=np.stack([ids,np.roll(ids,-1,1),np.roll(ids,(-1,-1),(1,2)),np.roll(ids,-1,2)],axis=-1).ravel()
 me=D.meshes.new(g+' rings');me.vertices.add(ids.size);me.vertices.foreach_set('co',v.astype('f').ravel())
 me.loops.add(len(f));me.loops.foreach_set('vertex_index',f);me.polygons.add(ids.size);me.polygons.foreach_set('loop_start',np.arange(0,len(f),4,dtype=np.int32));me.update()
 me.polygons.foreach_set('use_smooth',np.ones(ids.size,dtype=bool));link=D.objects.new(g+' | Links',me);coll(g).objects.link(link);me.materials.append(D.materials['Mail'])
 print('RINGS',g,len(p))
for ob in list(S.objects):
 g,name,ma,kind=ob.name.split('|')
 move(ob,g);me=ob.data;assert all(isfinite(x) for v in me.vertices for x in v.co),ob.name;me.materials.append(D.materials[ma])
 if kind=='mail':mail(ob,g)
 bm=bmesh.new();bm.from_mesh(me)
 if name=='Visor':bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000025)
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 if kind in ('plate','cloth','mail') and sum(f.normal.x*f.calc_center_median().x+f.normal.y*f.calc_center_median().y for f in bm.faces)<0:
  bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
 for f in bm.faces:f.smooth=True
 bm.to_mesh(me);bm.free()
 if kind in ('plate','cloth','mail'):
  md=ob.modifiers.new('Lining','SOLIDIFY');md.thickness=.0022 if kind=='plate' else .0012;md.offset=-1
  if kind=='plate':
   md=ob.modifiers.new('Burnished edge','BEVEL');md.width=.00062;md.segments=3;md.harden_normals=True
 ob.name=g+' | '+name
b.ops.object.select_all(action='SELECT');b.ops.object.origin_set(type='ORIGIN_GEOMETRY',center='BOUNDS');b.ops.object.select_all(action='DESELECT')
studio='Studio'
def mesh(name,verts,faces):
 me=D.meshes.new(name);me.from_pydata(verts,[],faces);ob=D.objects.new(name,me);coll(studio).objects.link(ob);me.materials.append(D.materials['Slate'])
curve=[(-9,0),(3,0)]+[(3+cos(i*pi/40),1+sin(i*pi/40)) for i in range(-19,1)]+[(4,10)]
mesh('Sweep',[(x,y,z) for y,z in curve for x in [-9,9]],[(j,j+1,j+3,j+2) for j in range(0,len(curve)*2-2,2)])
S.world=D.worlds.new('Atelier');S.world.use_nodes=True;nt=S.world.node_tree
env=nt.nodes.new('ShaderNodeTexEnvironment');env.location=(-520,0);env.image=D.images.load(str(out/'studio_small_08_2k.hdr'));env.image.pack()
bg=nt.nodes.get('Background');bg.inputs[1].default_value= .18;nt.links.new(env.outputs[0],bg.inputs[0])
def aim(o,pos,z):
 o.location=pos;o.rotation_euler=(Vector((0,0,z))-o.location).to_track_quat('-Z','Y').to_euler()
for name,pos,power,w,h,c in [('Key',(-1.6,-2,2.7),125,1.2,2.3,(1,.86,.72)),('Strip',(1.5,-1,1.6),47,.36,2.1,(.68,.82,1)),('Rim',(.8,1,2.4),135,.55,2,(.79,.88,1)),('Left',(-1.1,.6,1.5),39,.3,1.8,(1,.68,.44))]:
 light=D.lights.new(name,'AREA');light.energy=power;light.shape='RECTANGLE';light.size=w;light.size_y=h;light.color=c
 ob=D.objects.new(name,light);coll(studio).objects.link(ob);aim(ob,pos,1.12)
S.render.engine='CYCLES';S.cycles.samples=36 if final else 5;S.cycles.use_denoising=True;S.cycles.max_bounces=5
cp=b.context.preferences.addons['cycles'].preferences;cp.compute_device_type='OPTIX';cp.get_devices()
for dev in cp.devices:dev.use=dev.type=='OPTIX'
if any(d.use for d in cp.devices):S.cycles.device='GPU'
S.view_settings.look='AgX - Medium High Contrast'
S.render.resolution_percentage=100
def camera(name,angle,z,dist,el,lens):
 ca=D.cameras.new(name);ca.lens=lens;ob=D.objects.new(name,ca);coll(studio).objects.link(ob);aim(ob,(dist*sin(radians(angle)),-dist*cos(radians(angle)),z+el),z);return ob
shots=[camera('Vesper',24,.94,5.25,.25,90),camera('Portrait',-32,1.48,2.45,.14,96),camera('Reverse',155,.94,5.25,.25,90),camera('Front',0,.94,5.25,.05,90),camera('Side',90,.94,5.25,.12,90)]
S.camera=shots[0];D.objects["Sweep"].rotation_euler.z=radians(24)
S.render.resolution_x,S.render.resolution_y=(1440,2160) if final else (600,900)
for screen in D.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   sp=area.spaces.active;sp.overlay.show_overlays=False;sp.region_3d.view_perspective='CAMERA';sp.shading.color_type='MATERIAL';sp.shading.show_cavity=True
b.ops.wm.save_as_mainfile(filepath=str(out/('Vesper_1390.blend' if final else 'test.blend')),compress=True)
for ob in shots:
 S.camera=ob; D.objects["Sweep"].rotation_euler.z=atan2(ob.location.x,-ob.location.y)
 if ob.name=='Portrait':S.render.resolution_x=S.render.resolution_y=1560 if final else 800
 elif ob!=shots[0]:S.render.resolution_x,S.render.resolution_y=(960,1440) if final else (480,720)
 S.render.filepath=str(out/(ob.name+'.png'));b.ops.render.render(write_still=True)
