"""Cross section through the moving chest, from the same closed surfaces."""
from pathlib import Path
import numpy as np
from collections import defaultdict
import cv2 as cv
import json
from forms import ground,lerp,step
def faces(rows,materials):
    tris=[];ids=[]
    for j,f in enumerate(rows):
        for i in range(2,len(f)):
            tris.append([f[0],f[i-1],f[i]])
            ids.append(materials[j]=='hot')
    return np.array(tris),np.array(ids)
def slice_mesh(pos,plane,f):
    tri,hot=f
    signs=(pos[:,0]>=plane)[tri]
    crossing=signs.any(1)&(~signs.all(1))
    u=tri[crossing]
    pairs=np.stack([u,np.roll(u,-1,axis=1)],axis=-1)
    pairs=pairs[(pos[pairs[:,:,0],0]>=plane)!=(pos[pairs[:,:,1],0]>=plane)].reshape(-1,2,2)
    if not len(pairs):return []
    points={};edges=defaultdict(list)
    for (a,b),mark in zip(pairs,hot[crossing]):
        s,e=tuple(sorted(a)),tuple(sorted(b))
        for key in (s,e):
            if key in points:continue
            v,w=pos[list(key)]
            points[key]=lerp(v,w,(plane-v[0])/(w[0]-v[0]))
        edges[s].append((e,mark));edges[e].append((s,mark))
    seen=set();loops=[]
    for k in edges:
        if k in seen:continue
        p=[];m=[];u=k
        while u not in seen:
            seen.add(u);p.append(points[u])
            v,mark=edges[u][0]
            if v in seen and len(edges[u])>1:v,mark=edges[u][1]
            m.append(mark);u=v
        if len(p)>=3:loops.append((np.array(p),np.array(m)))
    return loops
class Section:
    def __init__(self,src,anim,out):
        self.floor=json.loads((src/'Measured.json').read_text('utf8'))['floor']
        rig=np.load(anim/'Readback.npz')
        self.x=rig['rat'][:,rig['limbs'].tolist().index('Thorax'),0,0]
        self.coords=dict(np.load(out/'Skin.npz'));self.faces={}
        for n,(f,m) in json.loads((out/'Faces.json').read_text()).items():
            if n not in ['Mouse','A','E']:continue
            if n=='Mouse':f=f[:35*24+2]
            self.faces[n]=faces(f,m)
    def draw(self,t,width=662,height=770):
        a=int(t);d=t-a
        plane=lerp(self.x[a],self.x[a+1],d)+.00003
        l=np.empty((height,width,3),'uint8');l[:]=(16,34,41)
        scale=29.2;ox=width/2;oy=height-179
        def screen(p):return np.rint(p[:,1:]*np.array([scale,-scale])+np.array([ox,oy])).astype('i')
        for x in range(-2,3):cv.line(l,(round(ox+x*scale*5),60),(round(ox+x*scale*5),oy),(30,54,60),1)
        for h in range(4):cv.line(l,(23,int(oy-h*5*scale)),(width-23,int(oy-h*5*scale)),(30,54,60),1)
        pp=np.zeros((181,3));pp[:,0]=plane;pp[:,1]=np.linspace((-ox+20)/scale,(ox-20)/scale,181)
        pp[:,2]=ground(pp,self.floor)
        cv.polylines(l,[screen(pp)],False,(118,160,169),2,cv.LINE_AA)
        for x,y in screen(pp)[::5]:cv.line(l,(x,y+3),(x-8,y+12),(62,97,103),1,cv.LINE_AA)
        for k in ['Mouse','A','E']:
            pose=lerp(self.coords[k][a],self.coords[k][a+1],d)
            for loop,hot in slice_mesh(pose,plane,self.faces[k]):
                loc=screen(loop);body=k=='Mouse'
                cv.fillPoly(l,[loc],(222,185,139) if body else (49,155,145),cv.LINE_AA)
                cv.polylines(l,[loc],True,(255,231,184) if body else (131,225,199),3,cv.LINE_AA)
                if not body:
                    for m,x,y in zip(hot,loc,np.roll(loc,-1,axis=0)):
                        if m:cv.line(l,x,y,(255,132,90),5,cv.LINE_AA)
        return l
