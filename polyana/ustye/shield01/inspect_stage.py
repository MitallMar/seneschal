"""Independent check of fully imported geometry, fixtures, motion, and visible screen area."""
import argparse, sys
from pathlib import Path
from bridge import ROOM, HERE, FAMILY, BASE, read, save, require, sha, Catalog
from stand import ORDER, CAST, stage, run
import numpy as np
from PIL import Image
from equipment.glb import YUP, Glb
sys.path.insert(0,str(HERE.parent/'outfit01'))
from reading import Actor

def shots():
    rows=[]
    for person in range(len(CAST)):
        for lod in (False,True):
            for code in ORDER:
                pref=code+'_'+CAST[person]+('_lod' if lod else '')
                def add(tail,**kw):
                    rows.append(dict(id=pref+tail,item=code,person=person,lod=lod,**kw))
                add('',bake=True) if code=='E12' else add('')
                if code!='E11':
                    add('_alt',alt=True)
                if person==0:
                    add('_back',mode=3)
                    add('_front',mode=2)
                    add('_profile',mode=2,az=90,el=0)
                    add('_gray',mode=2,az=0,el=0,gray=True,size=1.22)
                    add('_fist',mode=1,clip='Grasp',frame=60,az=135,bake=True)
                    add('_open',mode=1,clip='Grasp',frame=18.5,az=135)
                    if lod:
                        for f,view in [(16,4),(32,5)]:
                            k='_field'+str(f)
                            add(k,mode=view)
                            for colour in [0,1]:
                                add(k+'_'+str(colour),mode=view,mask=colour)
                            add(k+'_sun',mode=view,warm=True)
                        add('_high',mode=6)
                    else:
                        add('_clay',gray=True)
                        add('_from_side',az=63,el=12)
                        add('_bare',pack=False,az=136)
                        add('_warm',warm=True)
                        add('_guard',az=30,frame=89)
                if person==2 and code in ('E12','E36'):
                    add('_clear',frame=89,az=32,el=17,bake=True)
                    add('_clear2',frame=81.5,az=73,el=21)
    return rows

def visible(root,stem):
    a,b=[np.asarray(Image.open(root/(stem+'_'+str(i)+'.png')).convert('L'),dtype=int) for i in [0,1]]
    diff=np.abs(a-b)
    y,x=np.where(diff>50)
    require(len(x)>0,'invisible '+stem)
    return dict(pixels=len(x),width=int(np.ptp(x)+1),height=int(np.ptp(y)+1),
                center=[round(float(x.mean()),1),round(float(y.mean()),1)])

def audit(src,out,rows,obs):
    hits={}
    meshes={}
    for code in ORDER:
        meshes[code]=[]
        for lod in (False,True):
            if code=='E11':
                p=Catalog().file(BASE,'lod' if lod else 'glb')
            else:
                p=src/code/'coat'/('steel_lod.glb' if lod else 'steel.glb')
            meshes[code].append(len(Glb(p).mesh()[1]))
    a=None
    cache={}
    worst={key:[0,''] for key in ('pin_mm','corners_mm','glove_mm','old_mm')}
    def record(k,d,id):
        if float(d)>worst[k][0]:worst[k]=[float(d),id]
    bakes=0
    for row in rows:
        key=row['id']
        r=obs[key]
        body=CAST[row['person']]
        code=row['item']
        tag='lod' if row['lod'] else 'detail'
        require(r['triangles']==meshes[code][int(row['lod'])] and r['resolution']==[1920,1080],key+' / count')
        require(abs(r['frame']-row.get('frame',17))<.001,'wrong time')
        if row.get('mode',0) in (2,3):
            require(not r['layers'] and np.allclose(np.array(r['placed']).T,np.eye(4)[:3]),key+' / detached')
            continue
        require(set(['E18_L','E31','EQ13_L','Body'])<=set(r['layers']) and
                ('E21' in r['layers'])==row.get('pack',True),key+' / layers')
        if row.get('mode') in [4,5] and 'mask' not in row and not row.get('warm'):
            hits[key]=visible(out,key)
        path=ROOM/body/(tag+'.glb')
        if not a or a.g.path!=path:
            a=Actor(path)
            cache={}
        clip=row.get('clip','Watch')
        frame=row.get('frame',17)
        if (clip,frame) not in cache:
            cache[clip,frame]=a.g.pose(clip,[frame/60])[0]
        world=cache[clip,frame]
        pose=world[a.g.names['ShieldHook']]
        pin=pose[:3,3]@YUP
        record('pin_mm',np.linalg.norm(pin-np.array(r['sensor'][3])*1000),key)
        angle=0 if code=='E11' else np.deg2rad(read(src/code/'recipe.json')['cant'])
        ct,st=np.cos(angle),np.sin(angle)
        expected=YUP.T@pose[:3,:3]@np.array([[ct,0,st],[0,1,0],[-st,0,ct]])@YUP
        actual=np.array(r['placed']).T
        record('corners_mm',np.linalg.norm(expected-actual[:,:3],ord=2)*1100+
               np.linalg.norm(pin-actual[:,3]*1000),key)
        if not row.get('bake'):continue
        for mesh,metric in [('E11','old_mm'),('EQ13.L','glove_mm')]:
            data=out/(key+'_'+mesh.replace('.','_')+'.bin')
            v=np.fromfile(data,dtype='<f4').reshape(-1,3)@YUP.T*1000
            wanted=a.items[mesh].pose(world@a.ibm)
            record(metric,np.linalg.norm(wanted-v,axis=1).max(),key)
            bakes+=1
    print('Godot',len(obs),bakes,worst,flush=True)
    require(max(worst[k][0] for k in ('pin_mm','corners_mm','old_mm'))<.1,'transform changed')
    require(worst['glove_mm'][0]<.35 and bakes>=24,'check weights / interpolation')
    report=dict(frames=len(obs),controls=bakes,worst=worst,mesh=meshes,visibility=hits,
                observations_sha256=sha(out/'observations.json'))
    save(out/'proof.json',report)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('items',type=Path)
    p.add_argument('room',type=Path)
    p.add_argument('root',type=Path)
    p.add_argument('--review',action='store_true')
    a=p.parse_args()
    rows=shots()
    if a.review:
        require(rows==read(a.root/'requests.json'),'request set changed')
        obs=read(a.root/'observations.json')
    else:
        stage(a.items,a.room)
        obs=run(a.room,a.root,rows,'1920x1080')
        run(a.room,a.root/'keys',[],keys=True)
    audit(a.items,a.root,rows,obs)
