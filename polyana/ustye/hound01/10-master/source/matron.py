"""M2-3 transfer test at the M2-1 rig's local scale. Uniform actor factor is 3.21/2.25."""
import bpy,sys
import numpy as np
from pathlib import Path
out=Path(sys.argv[sys.argv.index('--')+1]).resolve();out.mkdir(parents=True,exist_ok=True)
def ease(a,b,x):
    r=np.clip((x-a)/(b-a),0,1)
    return r*r*(3.-2*r)
def g(x,c,w):return np.exp(-((x-c)/w)**2)

target=1.54*2.25/3.21
for o in bpy.context.scene.objects:
    if o.type!='MESH':continue
    a=np.empty(3*len(o.data.vertices),'f');o.data.vertices.foreach_get('co',a); a=a.reshape((-1,3))
    x,y,z=a.copy().T
    part=o.name.split('.')[0]
    chest=ease(-.16,.228,y)*ease(.76,.536,y)
    head=ease(.565,.743,y)
    if part in ('Head','Jaw','Ear'):head=np.ones_like(y);chest=0
    if part in ('Body','Head','Jaw','Ear','Ridge','Plate'):
        a[:,0]=x*(1+.27*chest+.13*head+.08*g(y,-.39,.24))
        a[:,2]=z+chest*((target-1.04)/.28)*(z-.76)+head*.10*(z-.81)
        if part=='Plate':
            # Stockier roots, steeper tips and more pronounced shoulder flare.
            a[:,0]=x*(1.275+.061*ease(.515,.21,y))
            a[:,2]=z+.038+.053*ease(.372,.098,y)
            a[:,1]=y+.052*ease(.370,.13,y)
        if part=='Ridge':
            # A missing crescent behind the summit, cut unevenly across the crest.
            notch=g(y,.116,.041)*g(x,0,.039)*ease(.994,1.038,z)
            a[:,2]-=notch*(.018+.005*np.sin(318*x))
            a[:,0]*=1.17
    elif part=='Fore':
        a[:,0]=x*(1+.10*ease(.158,.468,z)+.15*ease(.468,.704,z)+.02*ease(.704,.948,z))
        a[:,1]=y+.086*(y-.309)*ease(.286,.704,z)
        a[:,2]=z+.029*ease(.704,.948,z)
    elif part=='Hind':
        a[:,0]=x*(1+.083*ease(.350,.771,z))
    o.data.vertices.foreach_set('co',a.ravel());o.data.update()
    o['ActorScale']=3.21/2.25
body=bpy.data.objects['Body'].data
height=max(v.co.z for v in body.vertices if .2<v.co.y<.46)
print('M2_MATRON',height,height*3.21/2.25)
assert abs(height-target)<.00001
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Hound.blend'),compress=True)
