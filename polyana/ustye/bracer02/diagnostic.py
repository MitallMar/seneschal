"""Same-camera comparison of transferred geometry, lattice and a constrained correction."""
from pathlib import Path
import numpy as np,sys,bpy
sys.path.insert(0,str(Path(__file__).parent))
from cage import Lattice
from arm import Body,read
from look import studio,view
from straps import pieces,modes
w,out=map(Path,sys.argv[-2:])
s=studio("clay",None)
def show(k,p,f,az,el):
    mesh=bpy.data.meshes.new(k)
    mesh.from_pydata((p/1000).tolist(),[],f.tolist())
    mesh.update()
    o=bpy.data.objects.new(k,mesh)
    s.collection.objects.link(o)
    view(s,out/('method_'+k+'.png'),az,el,.32,680,642)
    bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.meshes.remove(mesh)
z=np.load(w/'field/transfer.npz')
for k in ('female','naive','fitted'):show(k,z[k],z[k+'_f'],0,0)
b=Body(w/'base/orc_m')
v,f,names,_=pieces(w/'seat/raw.glb')
clip='Climb';t=10;tag='.R'
pose=b.g.pose(clip,[t/60.])[0]@b.ibm
p=b.local(tag,b.skin(pose),pose)
q=Lattice(b,tag,v,11.).sample(p,pose)
weights=np.asarray(read(w/'seat/straps.json')['clips'][clip][tag][t])
for name,pts in [('fixed',v),('lattice',q),('limited',v+np.einsum('k,ikj->ij',weights,modes(v,names)))]:
    show(name,pts,f,-40,21)
print('BR_DIAGNOSTIC',len(v),len(f))
