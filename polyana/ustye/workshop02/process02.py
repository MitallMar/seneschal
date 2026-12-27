"""Stages with selected inputs and compact failure reports. The mutable DI book is not a cache key."""
from base02 import *
from grading import bind,expand,measures,fitting_table
from ledger import Store,digest
from collections import Counter
import json,shutil,hashlib,struct,subprocess
from equipment.glb import Glb
from builder import settings,geometry
from PIL import Image
import numpy as np

def worker(job,root,spec):
    save(root/'input.json',spec)
    cmd=[BLENDER,'-b','-t','2','--factory-startup','--disable-autoexec','--python-exit-code','1',
         '--python',HERE/'backend02.py','--',job,root]
    log=root/'worker.log'
    with log.open('xb') as f:
        p=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,timeout=1400,creationflags=HIDDEN)
    lines=log.read_text('utf8',errors='replace')
    require(p.returncode==0 and 'W02_DONE '+job in lines,str(log)+' '+lines[-490:])

def copy(source,target):
    target.parent.mkdir(exist_ok=True,parents=True)
    require(not target.exists(),str(target))
    shutil.copyfile(source,target)
    require(sha(source)==sha(target),'transfer '+target.name)

def surface(path):
    g=Glb(path)
    require(len(g.nodes)==1 and not g.clips and not g.j.get('skins') and len(g.j['meshes'])==1,'one static mesh')
    p,=g.j['meshes'][0]['primitives']
    require(p.get('mode',4)==4 and 'targets' not in p and not p.get('extensions'),'static triangles')
    def key(i):
        a=g.arr(i)
        require(np.isfinite(a).all(),'invalid attribute')
        return [list(a.shape),str(a.dtype),hashlib.sha256(a.tobytes()).hexdigest()]
    attr={k:key(i) for k,i in p['attributes'].items()}
    common=dict(transform=g.world()[0,0].tolist(),position=attr['POSITION'],indices=key(p['indices']))
    require(len(g.j['images'])==3 and len(g.j['materials'])==1,'map count')
    return {'surface':digest(common),'layout':digest([common,attr]),'triangles':len(g.arr(p['indices']))//3}

def tint(source,target,color):
    require(len(color)==3 and all(type(x) in (float,int) and .05<=x<=1 for x in color),'tint range')
    g=Glb(source)
    m=g.j['materials'][0]['pbrMetallicRoughness']
    m['baseColorFactor']=[*color,1.]
    head=json.dumps(g.j,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
    head+=b' '*(-len(head)%4)
    target.parent.mkdir(exist_ok=True,parents=True)
    with target.open('xb') as stream:
        stream.write(struct.pack('<4sIII4s',b'glTF',2,28+len(head)+len(g.b),len(head),b'JSON'))
        stream.write(head+struct.pack('<I4s',len(g.b),b'BIN\0')+g.b)
    require(Glb(target).b==g.b and surface(source)==surface(target),'finish affected geometry')

def compose(path,raw,style):
    copy(raw.at('recipe.json'),path/'recipe.json')
    worker('coat',path,dict(raw=str(raw.path),palette=style))
    rec=read(path/'recipe.json')
    results={}
    for s in ('','_lod'):
        a,b=[surface(path/'coat'/(k+s+'.glb')) for k in ('steel','special')]
        require(a==b and a['triangles']==rec['checks']['raw'+s]['triangles'],'finish layout changed')
        results['lod' if s else 'detail']=a
    return results

def run_audit(root,raw):
    for name in ['recipe.json','raw.glb','raw_lod.glb']:
        copy(raw.at(name),root/name)
    worker('audit',root,{})
    return dict(amount=read(root/'geometry.json')['detail']['dimensions'],mount=read(root/'joint.json')['detail']['depth_9_mm'])

def coat_files(product):
    return {f:product.hashes['coat/'+f+'.glb'] for f in ('steel','special','steel_lod','special_lod')}

def finish_sample(root,coat,swatch):
    copy(coat.at('recipe.json'),root/'recipe.json')
    for f in coat_files(coat):
        inp=coat.at('coat/'+f+'.glb')
        dest=root/'coat'/(f+'.glb')
        tint(inp,dest,swatch)
    return coat.result

def buttons(root,coat):
    for f in ('steel','special'):
        name='coat/'+f+'.glb'
        copy(coat.at(name),root/name)
    worker('icons',root,{})
    for f in ('steel','special'):
        with Image.open(root/'coat'/(f+'.png')) as im:
            require(im.size==(768,768) and im.mode=='RGBA' and im.getchannel('A').getextrema()==(0,255),'icon')
            x,y,a,b=im.getbbox()
            require(min(x,y)>2 and max(a,b)<766,'cropped')
    return {'icons':2}

def check_contacts(root,rows):
    worker('fit',root,dict(poses=rows))
    result=read(root/'hold.json')
    require(len(result)==len(rows),'missing motion')
    n=0
    worst=[]
    for row in rows:
        rec=result[row['body']+'/'+row['lod']]
        require(rec['actor_sha']==row['actor'] and 'E11' not in rec['meshes'] and
                {'EQ13.L','E31','E18.L','E39','Body','E21'}<=set(rec['meshes']),'kit mismatch')
        for action,count in [('Grasp',241),('Watch',321)]:
            clip=rec['motions'][action]
            proof=clip['shields']['item']
            require(proof['sha']==row['sha'] and proof['control']>0 and clip['samples']==count and
                    clip['step']==.5 and proof['closest_grip_mm']<5,'incomplete motion test')
            n+=count
            for other,d in proof['crossings'].items():
                worst.append([d['max'],row['body'],row['lod'],action,other,d['first'],d['worst'],d['last']])
    if worst:
        save(root/'failures.json',sorted(worst,reverse=True))
        raise ValueError(f'{len(worst)} contacts, worst {max(worst)}')
    return dict(samples=n,contacts=0,controls=len(rows)*2)

C0=[HERE/'base02.py']
RAW=C0+[HERE/'builder.py',HERE/'stock.py',SH/'forms.py',E/'common.py',E/'primitives.py',E/'pipeline.py']
JOB=C0+[HERE/'backend02.py',E/'common.py']
AUDIT=JOB+[SH/'atelier.py',E/'backend.py',E/'audit.py']
COAT=JOB+[E/(f+'.py') for f in ('atlas','texture','patina','horn','backend','glb')]+[HERE/'pigment02.py',SH/'pigment.py',SH/'forms.py']
FIT=JOB+[SH/'wear.py',OUTFIT/'reading.py',OUTFIT/'base.py',E/'screen.py',E/'rig.py',E/'glb.py']

class Batch:
    def __init__(self,book,store=None):
        self.book=book
        self.store=store or Store()
        # A patch to the reporting or delivery command must not invalidate builds.
        # Pin the stage-specific Python wrapper as well as each external module.
        import inspect
        self.store.functions={k:digest([inspect.getsource(fn) for fn in functions]) for k,functions in {
            'raw':[settings,geometry], 'audit':[run_audit,worker],
            'coat':[compose,worker,surface], 'icons':[buttons,worker],
            'motion':[check_contacts,worker,self.contacts,surface],
            'dye':[surface,tint,finish_sample]}.items()}
        self.stages={}
        self.catalog=Catalog()
        self.m,self.actors=measures(self.catalog)
        self.store.environment.update(numpy=np.__version__)
        self.items={}
        self.proofs={}
        self.appearances={}
        self.coverage={}
        self.bindings={}
        self.table=fitting_table(book,self.m)
        require(book['schema']==2 and book['rig']==KIT,'unverified fitting kit')
        require(subprocess.check_output([SCULTA,'--version'],creationflags=HIDDEN).decode().strip()=='sculta 0.5.1','wrong Sculta')

    def make(self,name,grades='ABC',motion=True,icons=True):
        skin=self.book.get('skins',{}).get(name)
        key=skin['parent'] if skin else name
        r=expand(self.book,key)
        self.catalog.file(r['source'],'glb')
        from coverage02 import select
        mapping,self.coverage[name]=select(r,bind(r,self.m,self.book['profiles']),self.actors)
        self.items[name]=r
        self.bindings[name]=mapping
        self.appearances[name]=skin
        for size in grades:
            tag=name+'-'+size
            spec=settings(r,size)
            stock=RAW+([HERE/'wicker.py'] if r['shape']=='weave' else [])
            run=self.store.run
            raw=run('raw',tag,spec,stock,lambda p:geometry(spec,p),[SCULTA])
            audit=run('audit',tag,raw.hashes,AUDIT,lambda p:run_audit(p,raw),[BLENDER])
            layers=run('coat',tag,dict(raw=raw.hashes,palette=r['palette']),COAT,
                       lambda p:compose(p,raw,r['palette']),[BLENDER])
            final=layers
            if skin:
                final=run('dye',tag,dict(models=coat_files(layers),color=skin['color']),
                          [E/'glb.py'],lambda p:finish_sample(p,layers,skin['color']))
            images=None
            if icons and size=='A':
                images=run('icons',tag,{k:v for k,v in coat_files(final).items() if not k.endswith('_lod')},
                           JOB+[E/'icons.py'],lambda p:buttons(p,final),[BLENDER])
            self.stages[name,size]=(raw,audit,layers,final,images)
            if motion:
                import watch
                if any(watch.correction(r['code'],b) and g==size for b,g in mapping.items()):
                    watch.contacts(self,name,r,size,mapping,final)
                else:
                    self.contacts(name,r,size,mapping,final)

    def contacts(self,name,r,size,mapping,model):
        rows=[]
        for body in CODES:
            if mapping[body]!=size:continue
            for tag,suf in [('detail',''),('lod','_lod')]:
                file='coat/steel'+suf+'.glb'
                require(sha(ROOM/body/(tag+'.glb'))==self.actors[body][tag]['sha256'],'outfit drift')
                rows.append(dict(file=str(model.at(file)),body=body,lod=tag,sha=model.hashes[file],
                                 actor=self.actors[body][tag]['sha256'],code=r['code'],step=.5,
                                 geometry=model.result[tag]['surface']))
        if not rows:return
        inputs=dict(tests=[{k:v for k,v in row.items() if k not in ('file','sha')} for row in rows],
                    cant=r['cant'],clips=['Watch','Grasp'],frequency=120)
        entry=self.store.run('motion',name+'-'+size,inputs,FIT,lambda p:check_contacts(p,rows),[BLENDER])
        self.proofs[name,size]=entry
