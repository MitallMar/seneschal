"""Assembly, extraction and proof. Mesh fragments are looked up by slot and version."""
from build import *
import itertools
from collections import Counter

def edition(store,assembled):
    def make(d):
        base=[BLENDER,'-b','-t','2','--factory-startup','--disable-autoexec']
        options=['--python-exit-code','1','--python',HERE/'worker.py','--']
        for k,cmd in [('create',base+options+[assembled.path,d]),('open',base+[d/'edit.blend']+options+['verify'])]:
            log=d/(k+'.log')
            with log.open('xb') as f:
                p=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,timeout=240,creationflags=HIDDEN)
            text=log.read_text('utf8',errors='replace')
            require(p.returncode==0 and 'SHIELD_MASTER_OK' in text and 'Traceback' not in text,text[-600:])
        joints=read(d/'joints.json')
        require(len(joints)==2 and all(len(t)==5 and min(t.values())>0 for t in joints.values()),'seam count')
        return dict(joints=10)
    return store.run('master',assembled.path.name,assembled.hashes,[HERE/'worker.py',HERE/'shelf.py',*CODE],make,[BLENDER])

def select(name):
    if name in PRESETS:return dict(PRESETS[name])
    card=read(Path(name))
    describe(card)
    return card
def assemble_one(store,card,dest):
    parts=prepare(store,card)
    product=assemble(store,card,parts)
    master=edition(store,product)
    require(not dest.exists(),'use a new folder')
    shutil.copytree(product.path,dest)
    for f in ['edit.blend','joints.json']:shutil.copyfile(master.at(f),dest/f)
    return parts
def extract(store,card,key,dest):
    require(key in PARTS,'unknown part '+key)
    slot=PARTS[key][0]
    card={**card,slot:key}
    parts=prepare(store,card,(slot,))
    fresh(dest)
    for l in LEVELS:shutil.copytree(parts[l,slot].path,dest/l)
    save(dest/'card.json',card)
def seal(dest,summary):
    files=inventory(dest)
    save(dest/'release.json',dict(files=files,digest=digest(files),job=summary['job']))
    return verify(dest)
def verify(dest):
    manifest=read(dest/'release.json')
    require(digest(manifest['files'])==manifest['digest'],'manifest changed')
    for f,sig in manifest['files'].items():
        file=(dest/f).resolve(strict=True)
        require(file.is_relative_to(dest.resolve()) and sha(file)==sig,'changed '+f)
    return dict(job=manifest['job'],files=len(manifest['files']),digest=manifest['digest'][:16])

def choices(c):
    form=describe(c)['shape']
    return {s:[k for k,p in PARTS.items() if s==p[0] and p[-1] in (form,'any') and
                      (s!='board' or k==c[s])] for s in SLOTS}
def pool(store,cards):
    # A single replacement compiles that group; no combinatorial generation.
    products={}
    table={}
    for slug,c in cards.items():
        byslot=table[slug]={}
        for slot,items in choices(c).items():
            byslot[slot]={}
            for key in items:
                card=dict(c,**{slot:key})
                pair=prepare(store,card,(slot,))
                byslot[slot][key]={}
                for level in LEVELS:
                    p=pair[level,slot]
                    products[p.key]=p
                    byslot[slot][key][level]=p.key
    return products,table
def check_pairs(store,products,table):
    pairs={}
    for byslot in table.values():
        for key in LEVELS:
            for a,b in [('board','face'),('board','rim'),('rim','ties'),('face','heart'),('board','hold')]:
                for x,y in itertools.product(byslot[a].values(),byslot[b].values()):
                    i,j=x[key],y[key]
                    pairs[i,j]=[str(products[q].at('part.glb')) for q in (i,j)]
    def prove(d):
        save(d/'pairs.json',list(pairs.values()))
        cmd=[BLENDER,'-b','-t','2','--factory-startup','--disable-autoexec','--python-exit-code','1',
             '--python',HERE/'paircheck.py','--',d]
        with (d/'run.log').open('xb') as f:
            p=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,timeout=300,creationflags=HIDDEN)
        log=(d/'run.log').read_text('utf8',errors='replace')
        require(not p.returncode and 'PAIRS_OK' in log,log[-560:])
        return read(d/'proof.json')
    return store.run('pairs','04',dict(keys=list(pairs),hashes={k:v.hashes['part.glb'] for k,v in products.items()}),
                     [HERE/'paircheck.py',HERE/'shelf.py',*CODE],prove,[BLENDER])

def matrix(store):
    products,table=pool(store,PRESETS)
    checked=check_pairs(store,products,table)
    # The long oval and the plank example deliberately use the same fitting dimensions.
    require(table['pleten']==table['sample'],'unexpected duplicate sizes')
    combinations=sum(int(np.prod([len(v) for v in table[k].values()])) for k in table if k!='sample')
    return products,table,dict(parts=len(PARTS),groups=len(products),combinations=combinations,**checked.result)

if __name__=='__main__':
    s=Store(WORK/'store')
    p,t,stats=matrix(s)
    print(s.close(stats))
