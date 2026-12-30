"""Measure continuity, height, beat, target contact and apparent size independently."""
import sys,json
import numpy as np
from pathlib import Path
import cv2
sys.path.insert(0,str(Path(__file__).resolve().parent))
import motion as M
from motion import A

def stats(root,prev):
    g,b,data=A.parts(root/'flight2')
    old=A.GLB(prev/'Trident09.glb')
    assert all(old.doc[k]==g.doc[k] for k in ['nodes','skins','materials','meshes','images','textures'])
    assert g.bin[:b['preservedBytes']]==old.bin[:b['preservedBytes']]
    poses={name:A.frames(g,name,np.arange(n+1)/60.) for name,n in b['clips'].items()}
    report={'sha':b['sha'],'seams':{},'projection':{}}
    def points(m):return np.vstack([A.locate(a,m) for a in data.values()])
    p0=points(poses['Hover'][0])
    for name in poses:
        e=float(np.max(np.linalg.norm(points(poses[name][-1])-p0,axis=1)))
        if name=='Dive':e=max(e,float(np.max(np.linalg.norm(points(poses[name][0])-p0,axis=1))))
        report['seams'][name]=e
        assert e<.002
    q=poses['Hover']
    height=q[:,1,1,3]
    report['airY']=[float(height.min()),float(height.max())]
    for side in ['L','R']:
        allpts=[]
        for m in q:
            p=A.locate(data['Membrane.'+side],m)
            allpts.append((p-m[1,:3,3])@m[1,:3,:3])
        x=np.stack(allpts)
        period=b['beat']
        step=float(np.max(np.linalg.norm(x[period:]-x[:-period],axis=2)))
        assert step<.002
        pk=np.ptp(x[:period,:,1],axis=0)
        report[side]=dict(beatError=step,travelMM=float(pk.max()))
    jaw=[]
    for m in poses['Dive']:
        def act(label,tip):
            z=m[g.names.index(label)]
            return z[:3,:3]@tip+z[:3,3]
        a=act('Jaw.L',np.array([25.,-60.,254.]))
        c=act('Jaw.R',np.array([-25.,-60.,254.]))
        jaw.append(float(np.linalg.norm(a-c)))
    report['jawBonesMM']=[min(jaw),max(jaw)]
    move=poses['Dive'][:,1,:3,3]
    report['attack']=dict(retreatMM=float(move[:,2].min()),riseMM=float(move[:,1].max()),
        maxVelocity=float(np.linalg.norm(np.diff(move,axis=0),axis=1).max()*.06),
        pitchDegrees=float(np.degrees(np.arcsin(-poses['Dive'][:,1,1,2])).max()))
    # Check the moment of contact on the original triangles, independent of marker placement.
    m=poses['Dive'][56];x=A.locate(data['Body'],m)
    ref=np.array(b['target'])
    p,f,j,w=data['Body']
    sting=g.names.index('Sting')
    mask=(j[:,0]==sting)&(w[:,0]>.98)
    tip=x[x[:,1].argmin()]
    err=float(np.linalg.norm(tip-ref))
    other=float(x[~mask,1].min()-ref[1])
    assert err<.001 and other>2.
    report['contact']={'tipMM':tip.tolist(),'errorMM':err,'otherAbovePlaneMM':other}
    # Angular projections use the same orthographic camera axes as the stage.
    for depth in [16,32]:
        full=[]
        for angle in [0,90,180,270]:
            d=M.axis(y=angle)@np.asarray([-1.,1.46,1.])
            d/=np.linalg.norm(d)
            right=np.cross([0,1,0],d);right/=np.linalg.norm(right)
            up=np.cross(d,right)
            for f,m in zip([0,35,56],poses['Dive'][[0,35,56]]):
                xy=points(m)@np.column_stack([right,up])
                full.append(np.ptp(xy,axis=0)*1.08/depth)
                for light in [0,1]:
                    image=cv2.imread(str(root/'scale'/f'{depth}-{angle}-{light}-{f}.png'))
                    assert image.shape==(1080,1920,3) and np.std(image)>3.
        report['projection'][str(depth)]=[np.min(full,0).tolist(),np.max(full,0).tolist()]
    print(json.dumps(report,indent=2));M.dump(root/'stats.json',report)
if __name__=='__main__':stats(*map(Path,sys.argv[1:3]))
