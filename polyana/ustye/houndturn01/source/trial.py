"""Calibrate and independently check a moving practice ball against imported skinned triangles."""
import math,sys,json
from pathlib import Path
import numpy as np
from trimesh.triangles import closest_point
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from ground import read_skin
root=Path(__file__).parent.parent
ver=sys.argv[2]
run=root/'50-trials'/('poses'+ver)
m,mat,markers,rest,basis=read_skin(run)
faces=np.fromfile(root/'50-trials'/('faces'+ver)/'indices.bin','<i4').reshape(-1,3)
assert faces.max()<len(rest) and len(faces)==26792
book=json.loads((root/('v'+ver)/'motion.json').read_text())['clips']
hz=m['hz'];assert hz==240.
stats={}
for name in book:
    if name.startswith(('step','leap')):
        offset,n=m['clips'][name]
        lo=(mat[offset:offset+n,:,1]@basis.T).min(1)
        events={e['name']:round(e['t']*hz) for e in book[name]['events']}
        air=lo>.005
        if name.startswith('step'):
            assert not air.any()
        else:
            assert air.any() and np.count_nonzero(np.diff(air.astype(int))==1)==1
            assert np.all(air[events['takeoff']+3:events['touch']-2])
            assert not air[:events['takeoff']].any() and not air[events['touch']:].any()
        stats[name]=dict(max_floor_clearance=float(lo.max()),seconds_over_5mm=int(air.sum())/hz,
            degrees=round(math.degrees(book[name]['root'][-1][-1])))
        print(name,round(lo.max()*1000,1),'mm clearance')
def rot(a):
    s,c=math.sin(a),math.cos(a)
    return np.array([[c,0,s],[0,1,0],[-s,0,c]])
phases=['prepare','miss','leapLeft180','prepare','strike']
segments=[];start=0;direction=0;pos=np.zeros(3)
for name in phases:
    a,n=m['clips'][name]
    segments.append((start,name,a,n,rot(direction),pos.copy()))
    t,x,z,yaw=book[name]['root'][-1]
    pos+=rot(direction)@np.array([x,0,z]);direction+=yaw;start+=n-1
end=start
def event(name,key):
    return round(hz*next(e['t'] for e in book[name]['events'] if e['name']==key))
hit=segments[4][0]+event('strike','contact')
passed=segments[1][0]+event('miss','pass')
radius=.27
def point_gap(pts,c):
    # Every triangle intersecting the sphere must overlap the axis-aligned bounding box.
    # An upper bound from the nearest vertex suffices for the actual nearest surface.
    vertices=pts-c
    approx=math.sqrt(np.min(np.einsum('ij,ij->i',vertices,vertices)))+.000005
    tri=faces
    for axis in (2,1,0):
        w=vertices[:,axis][tri]
        tri=tri[(w.min(1)<=approx)&(w.max(1)>=-approx)]
    q=closest_point(vertices[tri],np.zeros((len(tri),3)))
    l=np.linalg.norm(q,axis=1);k=np.argmin(l)
    return float(l[k]-radius),q[k]+c
ix=segments[4][2]+event('strike','contact')
pts=basis@mat[ix]
mid=markers[ix,4:6].mean(0)
lower,upper=-2.6,-1.84
for j in range(24):
    z=(lower+upper)*.5
    gap,contact=point_gap(pts,[mid[0],radius,z])
    if gap>0:lower=z
    else:upper=z
first=np.array([mid[0],radius,(lower+upper)*.5])
turn=segments[4]
dest=turn[4]@first+turn[5]
push=turn[4]@np.array([0.,0.,-1.])
def ease(t):
    t=min(1.,max(0.,t));return t*t*(3-2*t)
def target(t):
    s=t/hz
    if t<hit:
        # The lure escapes to the left before the first lunge, then passes the flank.
        side=ease((s-.27)/.74)
        around=ease((s-.67)/1.82)
        arrive=ease((s-1.42)/1.05)
        x=first[0]+(-1.28-first[0])*side+(dest[0]+1.28)*arrive
        return np.array([x,radius,first[2]+(dest[2]-first[2])*around])
    # Rolling target is knocked away along the final attack line.
    u=min(1,(t-hit)/hz/.56)
    return dest+push*(1.68*(1-(1-u)**3))
path=np.stack([target(i) for i in range(end+1)])
gaps=[];witness=None
for offset,name,a,n,R,P in segments:
    for j in range(n-1+int(name=='strike')):
        tick=offset+j
        center=R.T@(path[tick]-P)
        g,hit_point=point_gap(basis@mat[a+j],center)
        gaps.append(g)
        if tick==hit:witness=R@hit_point+P
gaps=np.array(gaps)
assert len(gaps)==end+1
print('pass',passed/hz,gaps[passed],'hit',hit/hz,gaps[hit],'tightest',gaps.min(),gaps.argmin()/hz)
for a,name,_,n,_,_ in segments:
    z=gaps[a:a+n];print(name,round(z.min(),4),z.argmin()/hz)
payload=dict(phases=phases,hz=hz,radius=radius,positions=path.round(8).tolist(),contact=hit/hz,miss=passed/hz,
    start=[s[0]/hz for s in segments],duration=end/hz,point=witness.tolist(),miss_gap_m=float(gaps[passed]),
    min_before_second_m=float(gaps[:turn[0]].min()),contact_gap_m=float(gaps[hit]),before_m=float(gaps[hit-1]),after_m=float(gaps[hit+1]))
assert np.min(gaps[:turn[0]])>.08
assert abs(gaps[hit])<.00001 and np.min(np.delete(gaps,hit))>.001
(root/('v'+ver)/'sequence.json').write_text(json.dumps(payload,separators=(',',':')))
(root/'review'/('flight'+ver+'.json')).write_text(json.dumps(dict(clips=stats,**{k:v for k,v in payload.items() if k!='positions'}),indent=2))
print('PASS',len(gaps),'poses')
