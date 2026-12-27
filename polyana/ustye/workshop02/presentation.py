"""One checked camera recipe shared by every item. Results per item so additions cannot evict other proofs."""
from room02 import *
from process02 import *
from guardcheck import guard,clear_hammer
from equipment.glb import Glb,YUP
from reading import Actor
from coverage02 import directions
from guards import yaw
import numpy as np

def shots():
    rows=[]
    for person,body in enumerate(CODES):
        for lod in (False,True):
            def add(s,**opts):
                rows.append(dict(id=body+('_lod' if lod else '')+'_'+s,item='sample',person=person,lod=lod,frame=0,mode=0,az=0,el=0,size=2.57,**opts))
            add('rest')
            add('guard',guard=True,bake=True)
            add('style',guard=True,alt=True)
            if person==0:
                rows.append(dict(id='inside'+('_lod' if lod else ''),item='sample',mode=3,lod=lod))
                rows.append(dict(id='clay'+('_lod' if lod else ''),item='sample',mode=2,lod=lod,gray=True,matte=True,az=0,el=0))
                rows.append(dict(id='hand'+('_lod' if lod else ''),item='sample',mode=1,lod=lod,clip='Grasp',frame=60,az=135))
                rows.append(dict(id='open'+('_lod' if lod else ''),item='sample',mode=1,lod=lod,clip='Grasp',frame=18.5,az=135))
                if lod:
                    for m,k in [(4,'field16'),(5,'field32')]:
                        for suffix,params in [('',{}),('_white',{'mask':1}),('_black',{'mask':0})]:
                            rows.append(dict(id=k+suffix,item='sample',mode=m,lod=True,guard=True,**params))
    for f in (88.5,110.,127.):
        rows.append(dict(id='clear_'+str(f).replace('.','_'),item='sample',person=2,lod=False,mode=0,frame=f,bake=True))
    return rows

def audit_room(out,item,rows,images):
    peaks=dict(grip_mm=0,glove_mm=0)
    visibility={}
    origin=None
    for row in rows:
        k=row['id']
        rec=images[k]
        require(rec['resolution']==[650,864] and rec['guard']==row.get('guard',False),'screen sampling')
        body=CODES[row.get('person',0)]
        grade=item['bind'][body]
        if row.get('mode',0) in (2,3):continue
        require('Body' in rec['layers'] and 'E31' in rec['layers'] and 'E21' in rec['layers'],'outfit')
        tag='lod' if row['lod'] else 'detail'
        path=ROOM/body/(tag+'.glb')
        if origin!=path:
            a=Actor(path)
            g=a.g
            origin=path
        if row.get('guard'):
            p=clear_hammer(g,guard(g,yaw(item,body)),item.get('right',{}).get(body,0))
        else:
            p=g.pose(row.get('clip','Watch'),[row.get('frame',17)/60])[0]
            from watch import factor
            if row.get('clip','Watch')=='Watch':p=clear_hammer(g,p,item['correction'][row['person']]*factor(row['frame']))
        hook=p[g.names['ShieldHook']]
        placed=np.array(rec['placed']).T
        rot=YUP.T@hook[:3,:3]@directions(item)@YUP
        error=np.linalg.norm(placed[:,:3]-rot,ord=2)*1400+np.linalg.norm(placed[:,3]*1e3-YUP.T@hook[:3,3])
        peaks['grip_mm']=max(peaks['grip_mm'],float(error))
        if row.get('bake'):
            v=np.fromfile(out/(k+'_EQ13_L.bin'),dtype='<f4').reshape(-1,3)@YUP.T*1e3
            expected=a.items['EQ13.L'].pose(p@a.ibm)
            d=np.linalg.norm(v-expected,axis=1).max()
            peaks['glove_mm']=max(peaks['glove_mm'],float(d))
            hammer=np.fromfile(out/(k+'_E31.bin'),dtype='<f4').reshape(-1,3)@YUP.T*1e3
            diff=np.linalg.norm(hammer-a.items['E31'].pose(p@a.ibm),axis=1).max()
            require(diff<.12,'hammer pose '+str(diff))
            peaks['hammer_mm']=max(peaks.get('hammer_mm',0),float(diff))
        model=item['sizes'][grade]['models'][('special' if row.get('alt') else 'steel')+('_lod' if row['lod'] else '')]
        require(len(Glb(model).mesh()[1])==rec['triangles'] and rec['source']==model.name,'mismatched model')
    for dist in (16,32):
        def mask(t):
            with Image.open(out/f'field{dist}_{t}.png') as im:return np.asarray(im.convert('L'),dtype=int)
        visibility[str(dist)]=int((abs(mask('white')-mask('black'))>50).sum())
    require(min(visibility.values())>0 and peaks['glove_mm']<.35 and peaks['grip_mm']<.1,'Godot import '+str(peaks))
    return dict(images=len(rows),peaks=peaks,pixels=visibility)

def capture(dest,item,rows):
    install(dest/'stage',{'sample':item})
    obs=run(dest/'stage',dest/'photos',rows,'650x864')
    return audit_room(dest/'photos',item,rows,obs)

def views(batch,members):
    result={}
    rows=shots()
    for k,item in members.items():
        spec={x:v for x,v in item.items() if x!='sizes'}
        spec['sizes']={s:{**v,'models':{n:sha(f) for n,f in v['models'].items()}} for s,v in item['sizes'].items()}
        inputs=dict(shape=spec,shots=rows,actors={b:[batch.actors[b][tag]['sha256'] for tag in ('detail','lod')] for b in CODES},
                    display='650x864',graphics='OpenGL',driver=driver())
        result[k]=batch.store.run('view',k,inputs,[HERE/n for n in ('room02.py','presentation.py','coverage02.py','guardcheck.py','base02.py')]+
                                  [SH/'stand.py',SH/'shield.gd',SH/'project.godot',OUTFIT/'reading.py',E/'glb.py'],
                                  lambda p:capture(p,item,rows),[ENGINE,ENGINE.with_name(ENGINE.name.replace('_console',''))])
    return result

def driver():
    return subprocess.check_output(['nvidia-smi','--query-gpu=name,driver_version','--format=csv,noheader'],
                                  timeout=15,creationflags=HIDDEN).decode('utf8').strip()
