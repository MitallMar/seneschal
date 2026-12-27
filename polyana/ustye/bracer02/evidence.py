"""Reduce full bench records to a small, comparable receipt. Fail closed."""
import json,sys,collections,math
from pathlib import Path
import numpy as np
from arm import save,read,sha,Glb,Body,TAGS,points
from glb import YUP
def summary(w,a):
    proof=read(w/'verified.json')
    proof['inputs']=read(w/'incoming.json')
    proof['rbf']=read(w/'field/rbf.json')
    assert all(not data.get('missing') for data in read(w/'mounts.json').values())
    proof['mounts']={}
    for key,data in read(w/'mounts.json').items():
        assert not data['missing']
        for k,edges in data['graph'].items():
            if k.startswith('Horn'):
                assert 'Hide_body' in edges and all('leaf' in j or j=='Hide_body' for j in edges)
        proof['mounts'][key]=len(data['graph'])
    for k in ('seat','crest'):
        for data in read(w/(k+'.parts.json')).values():
            assert not (data['loose'] or data['self_intersection'] or data['degenerate'])
    proof['motion']={}
    for name in ('cutfinal','finalmotion','controlmotion'):
        run=read(w/(name+'.json'))
        cases={}
        for key,d in run['results'].items():
            assert d['cases']==(2476 if run['rate']==2 else 1244) and len(d['byclip'])==6
            assert len(d['control'])==2 and min(d['control'])>0
            assert (len(d['fail'])==11 if key.startswith('flat33') else not d['fail'])
            cases[key]=dict(count=d['cases'],clips=d['byclip'],control=d['control'],failures=len(d['fail']),
                failed_samples=[[s['clip'],s['frame'],s['tag']] for s in d['fail']])
        proof['motion'][name]=cases
    proof['lattice']={}
    for name in ['seat22','seat11','seat22L','seatFlex','seatFlexL','crestFlex']:
        d=read(w/(name+'.json'));seq=d['frames'];assert len(seq)==1244
        assert all(row['hits'][0]==0 for row in seq)
        r=dict(spacing=d['pitch'],moving_only=d['mode']=='flex',nodes=d['cells'],ref_max_mm=max(v['shift'] for v in d['ref'].values()),
            n=len(seq),failures=sum(bool(t['hits'][1]) for t in seq),under=d['under'])
        for metric in seq[0]['metrics']:
            q=max(seq,key=lambda p:abs(p['metrics'][metric]))
            r[metric]=[round(q['metrics'][metric],5),q['clip'],q['frame'],q['tag']]
        proof['lattice'][name]=r
        print(name,r['failures'],'shell',r['shell'][0],'metal',r['brass'][0],r.get('rigid_max'))
    drive=read(w/'belts/dual/check.json');proof['straps']={}
    for name,v in drive['results'].items():
        assert len(v['rows'])==2476 and not v['hits'] and not v['loose'] and min(v['challenge'])>0
        data=np.asarray([r[3:] for r in v['rows']])
        assert data[:,0].max()<.109
        proof['straps'][name]=dict(count=len(data),hits=0,broken=0,control=v['challenge'],max_length_change=float(data[:,0].max()),
            before_mm=[float(np.median(data[:,2])),float(np.median(data[:,3])),float(data[:,4].max())],
            after_mm=[float(np.median(data[:,6])),float(np.median(data[:,7])),float(data[:,8].max())],
            min_observed_mm=float(data[:,5].min()))
    assert sha(a/'seat/plain.json')==sha(w/'belts/dual/nocage.json')
    assert sha(a/'seat/straps.json')==sha(w/'belts/dual/straps.json')
    comparison=read(w/'belts/dual/no-guide.json')
    for name,v in comparison['results'].items():
        assert len(v['rows'])==2476 and not v['hits'] and not v['loose'] and min(v['challenge'])>0
        data=np.asarray([r[3:] for r in v['rows']])
        first=drive['results'][name]['rows']
        assert [r[:3] for r in first]==[r[:3] for r in v['rows']]
        other=np.asarray([r[3:] for r in first])
        assert np.allclose(data[:,1:5],other[:,1:5],atol=.0002)
        proof['straps'][name]['plain_mm']=[float(np.median(data[:,6])),float(np.median(data[:,7])),float(data[:,8].max())]
        proof['straps'][name]['abs_difference_mm']=np.percentile(abs(other[:,6]-data[:,6]),[50,95,100]).round(5).tolist()
    proof['wrist']={}
    # The godot bench deck spans X [-850,850], Y [-3440,-760], Z [0,1000].
    # A positive global Z separation above the top surface for every vertex
    # excludes triangle contact at that sample, even beyond the finite deck.
    b=Body(w/'base/orc_m')
    table=read(a/'seat/straps.json')['clips']['Climb']
    for suit in ['seat','crest']:
        for lod in ['','_lod']:
            g=Glb(a/suit/('drive' if suit=='seat' else 'coat')/('steel'+lod+'.glb'))
            p,f=g.mesh()
            delta=None
            if suit=='seat':
                delta=np.array([g.arr(q['POSITION'])@YUP.T*1000 for q in g.j['meshes'][0]['primitives'][0]['targets']])
            best=[]
            for frame,gpose in enumerate(b.g.pose('Climb',np.arange(77)/120)@b.ibm):
                for tag in TAGS:
                    q=p
                    if delta is not None:
                        t=table[tag]
                        weights=(np.array(t[frame//2])+np.array(t[(frame+1)//2]))/16.
                        q=p+np.einsum('k,kij->ij',weights,delta)
                    world=points(b.frame(tag,gpose),q)
                    # Separating plane per triangle, including vertical face and sides.
                    vertices=np.stack([world[:,0]-850,-850-world[:,0],world[:,1]+760,-3440-world[:,1],
                                    world[:,2]-1000,-world[:,2]],axis=1)
                    distance=vertices[f].min(1).max(1).min()
                    best.append((round(float(distance),3),frame/2,tag))
            proof['wrist'][suit+lod]=list(min(best))
            assert min(best)[0]>0,min(best)
    print('BR_COMPARE',proof['straps'],proof['wrist'])
    for name,marker in [('gallery','BR_GALLERY_OK 176'),('checkroom3','BR_ROOM_OK'),('input2','BR_INPUT_OK'),('movie','BR_FILM_OK 586')]:
        assert (w/(name+'.exit')).read_text().strip()=='0'
        assert (w/(name+'.err')).stat().st_size==0
        assert marker in (w/(name+'.out')).read_text('utf8')
    proof['gallery']=dict(poses=176,clip=sha(a/'comparison.mp4'),fps=30,frames=586)
    return proof
if __name__=='__main__':
    w,a=map(Path,sys.argv[1:]);save(w/'evidence.json',summary(w,a))
