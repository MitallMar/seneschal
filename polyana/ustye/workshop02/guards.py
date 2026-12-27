"""Independent check of the supplementary guard pose."""
from process02 import *
def yaw(item,b):
    return item.get('angles',{}).get(b,-28)

def test(root,spec):
    save(root/'input.json',spec)
    with (root/'guard.log').open('xb') as f:
        p=subprocess.run([BLENDER,'-b','-t','2','--factory-startup','--disable-autoexec',
                          '--python-exit-code','1','--python',HERE/'guardcheck.py','--',root],
                         stdout=f,stderr=subprocess.STDOUT,timeout=450,creationflags=HIDDEN)
    log=(root/'guard.log').read_text('utf8',errors='replace')
    require(not p.returncode and 'GUARD_DONE 12' in log,log[-600:])
    data=read(root/'guard.json')
    bad={k:v['crossings'] for k,v in data.items() if v['crossings']}
    require(not bad,'guard contacts '+str(bad)[:310])
    return dict(poses=len(data),crossings=0)

def checks(batch,members):
    result={}
    for k,item in members.items():
        spec={'actors':{},'items':{}}
        keys={}
        for body in CODES:
            grade=item['bind'][body]
            model=batch.stages[k,grade][3]
            spec['actors'][body]={}
            spec['items'][body]={}
            for tag,suf in [('detail',''),('lod','_lod')]:
                actor=batch.actors[body][tag]['sha256']
                spec['actors'][body][tag]=actor
                field='coat/steel'+suf+'.glb'
                spec['items'][body][tag]=dict(angle=yaw(item,body),right=item.get('right',{}).get(body,0),code=batch.items[k]['code'],
                                              file=str(model.at(field)),sha=model.hashes[field])
                keys[body+tag]=[actor,yaw(item,body),item.get('right',{}).get(body,0),model.result[tag]['surface'],item['cant']]
        result[k]=batch.store.run('guard',k,keys,FIT+[HERE/'guardcheck.py',HERE/'guards.py',HERE/'coverage02.py'],
                                  lambda p:test(p,spec),[BLENDER])
    return result
