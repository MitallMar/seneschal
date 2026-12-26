"""One E18 design across all body profiles. Run with an unused output directory."""
import json,sys,subprocess,struct,time,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'gearparts01'))
from parts import Mount,sha,SC,steps,LEAVES
def design(p,low):
    m=Mount(p,low)
    L=p['arm'];lo=L*(.197 if max(p['circumference'][0])>440 else .144);hi=L*p['end']
    m.band('cuff','Hide','body',lo,hi,-109,108,0,4.8,8,7 if low else 12)
    for k,z in enumerate([lo,hi-5]):
        m.band('rim','Edge','hem'+str(k),z,z+5,-96,95,4.15,1.8)
    for side in (-1,1):
        a=side*101
        if not low:
            m.band('rim','Iron','welt'+str(side+1),lo+9,hi-9,a-2.6,a+2.6,4.3,1.45,0,10)
            for i,z in enumerate(steps(lo+12,hi-12,14)):
                if any(abs(z-b)<11 for b in [lo+26,hi-28]):continue
                m.band('stitch','Edge','st'+str(side+1)+'x'+str(i),z-2.25,z+2.25,a-1.6,a+1.6,5.25,1.25,0,1)
    for j,z in enumerate([lo+26,hi-28]):
        key=str(j);w=p['strap']
        # The two ends anchor on leather. The clasp bridges the open inner face.
        for i,(start,end) in enumerate([(77,121),(143,283)]):
            m.band('strap','Wrap','strap'+key+str(i),z-w*.5,z+w*.5,start,end,4.,3.4,1.6,2)
        m.band('strap','Wrap','bridge'+key,z-w*.5,z+w*.5,116,150,3.7,2.4,0,1)
        m.clasp(key,z,132,7.3,w)
        m.band('strap','Hide','tail'+key,z-w*.43,z+w*.43,142,201,6.6,2.7,3,1)
        m.band('keeper','Iron','loop'+key,z-w*.61,z+w*.61,155,162,6.5,4.5,1.4,2)
        for s in (-1,1):m.stud('anchor'+key+str(s+1),z,s*85,7.1,3.7)
    for i,(start,end,a,span,h) in enumerate([(6,5,0,51,10.6),(14,26,50,43,8.5),(24,12,-51,45,8.9)]):
        m.leaf('leaf'+str(i),i,lo+start,hi-end,a,span,4.23,h*p['crest'])
    return m
def run(p,out):
    out.mkdir(exist_ok=False,parents=True)
    t0=time.perf_counter();r=dict(slug='hound',shape='hound',tier=1,title='Гончая',profile=p,donor=LEAVES['donor'],anchors_mm={'wrist':[0,0,0],'elbow':[0,0,p['arm']]},checks={})
    for suffix in ('','_lod'):
        m=design(p,bool(suffix))
        k='raw'+suffix
        src=out/(k+'.sculta');src.write_text(m.program(),encoding='utf8',newline='\n')
        dst=out/(k+'.glb')
        x=subprocess.run([SC,'eval','--strict','--scene','--no-fs','--out',dst,src],capture_output=True,encoding='utf8')
        if x.returncode:raise ValueError(x.stderr[:600])
        b=dst.read_bytes();doc=json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]])
        meta={x['name']:x['extras']['sculta'] for x in doc['nodes']}
        bad=[n for n,t in meta.items() if not t['watertight'] or t['components']!=1 or t['non_manifold_edges']]
        assert not bad and set(meta)==set(m.parts),bad
        r['checks'][k]=dict(triangles=sum(t['tris'] for t in meta.values()),source=sha(src),glb=sha(dst))
        r['parts'+suffix]=m.book;r['shells']=m.shells
    (out/'recipe.json').write_text(json.dumps(r,ensure_ascii=False,indent=1),encoding='utf8')
    print(p['name'],[c['triangles'] for c in r['checks'].values()],round(time.perf_counter()-t0,3))
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('sizes',type=Path);a.add_argument('out',type=Path);a.add_argument('names',nargs='+')
    for key,v in dict(ease=3.1,end=.61,crest=1.,strap=17.,layer=0.).items():a.add_argument('--'+key,type=float,default=v)
    a.add_argument('--bump',action='store_true');args=a.parse_args()
    for k in args.names:
        p=json.loads((args.sizes/(k+'.json')).read_text('utf8'))
        p.update(ease=args.ease,end=args.end,strap=args.strap,crest=args.crest,layer=args.layer)
        if args.bump:p['protrusions']=[[0,p['arm']*.39,6,25,24]]
        if not(2<=p['ease']<=9 and .565<=p['end']<=.655 and 13<=p['strap']<=20 and .75<=p['crest']<=1.28 and 0<=p['layer']<=25):raise ValueError('outside pilot range')
        run(p,args.out/k)
