"""Quarry rack for usable ashlar. A closed Sculta billet, four independently
dressed long faces, one shared local mesh. Units are metres."""
from stone import *
from math import sqrt
from wear import refine,tooling,norm
import hashlib
folder=R/'Kit'
shapes=[(.46,5),(.69,6),(.92,8),(1.15,5)]
def sample(n,nominal):
    g=random.Random(926753+n*151)
    length=nominal-.012
    width=.448
    # Analytic shoulder at each end of a rounded section. A radius is chosen
    # for each arris, not globally for the family.
    radii=[g.uniform(.016,.043) for i in range(4)]
    shoulder=[g.uniform(.019,.032),g.uniform(.018,.035)]
    slope=g.uniform(-.041,.041)
    sections=[]
    marks=[(-length/2,shoulder[0]),(-length/2+.009,shoulder[0]*.39),(-length/2+shoulder[0],.0035)]
    for j in range(1,round(nominal/.157)):
        marks.append(((length-.069)*(j/round(nominal/.157)-.5),0))
    marks+= [(length/2-shoulder[1],.0035),(length/2-.009,shoulder[1]*.39),(length/2,shoulder[1])]
    for z,b in marks:
        row=[]
        for i in range(4):
            r=max(.008,radii[i]+.0048*sin(14*z+n+i*5)-.38*b)
            a=i*pi*.5
            cx=cos(a+pi/4)*sqrt(2)*(width*.5-r-b)
            cy=sin(a+pi/4)*sqrt(2)*(width*.5-r-b)
            for j in range(4):
                t=a+j*pi/6
                row.append((cx+r*cos(t),cy+r*sin(t)))
        sections.append((z,row))
    return loft(sections)+' | rot(0,90,0) | flat()'
def chipped(a,f,number):
    a=a.astype('d')
    rng=random.Random(7101+number*203)
    length=np.ptp(a[:,0])
    # Subdivide each main face across the dressing marks. Preserve the joints
    # and keep the four shoulders independent.
    c=np.ones(len(a))
    for j in range(3):
        a,f,_,c=refine(a,f,np.zeros(len(a),'i'),c,.209)
    source=a.copy()
    # Broad staggered cuts along the arrises, either side can be turned out.
    for j in range(4):
        sy=1 if j in [0,3] else -1
        sz=1 if j<2 else -1
        for q in range(rng.randrange(1,4)):
            x=rng.uniform(-.45,.45)*length
            radius=rng.uniform(.049,.116)
            d=rng.uniform(.012,.053) if number%4!=0 else rng.uniform(.008,.025)
            t=np.exp(-((a[:,0]-x)/radius)**2-((sy*a[:,1]-.224)/.068)**2-((sz*a[:,2]-.224)/.068)**2)
            a[:,1]-=sy*t*d*rng.uniform(.45,.99)
            a[:,2]-=sz*t*d*rng.uniform(.48,.97)
    sculpt=tooling(a,number*11.43)
    a+=sculpt
    # A shallow depression or ridge from a different pass of the mason's point.
    for j in range(4):
        axis=1+j%2
        q=1 if j<2 else -1
        d=np.clip((q*a[:,axis]-.112)/.106,0,1)
        a[:,axis]+=d*.00177*np.cos(a[:,0]*13.94+2.6*j+number*.38)*np.sin(a[:,3-axis]*24.31+number)
    def face(p):
        return norm(np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]))
    before=face(source)
    for _ in range(14):
        hit=(face(a)*before).sum(1)<.25
        if not hit.any():break
        sel=np.unique(f[hit])
        a[sel]=(a[sel]+source[sel])*.5
    assert np.min((face(a)*before).sum(1))>.20
    # Each course has a strict bounding envelope (otherwise rotating could open a seam).
    a-=.5*(a.max(0)+a.min(0))
    a*=np.array([length,.448,.448])/np.ptp(a,axis=0)
    return a.astype('f'),f.astype('i')
def closed(a,f):
    edges=np.stack([f,np.roll(f,1,axis=1)],axis=2).reshape(-1,2)
    assert np.all(np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)[1]==2)
    assert len(simple(a,f))==len(f)
    vol=np.sum(np.einsum('ij,ij->i',a[f[:,0]],np.cross(a[f[:,1]],a[f[:,2]])))/6
    assert vol>0
def generate():
    folder.mkdir(exist_ok=True,parents=True)
    records={};code=['units("m")'];data={}
    for length,n in shapes:
        for i in range(n):
            key=f'Q{len(records)+1:02}'
            num=len(records)+1
            code.append(key+' = '+sample(num,length))
            records[key]=dict(n=num,nominal=length)
    src=folder/'Rack.sculta'
    src.write_text('\n'.join(code)+'\n','utf8')
    path=folder/'Rough.glb'
    rs=subprocess.run([cli,'eval','--strict','--scene','--out',path,src],capture_output=True,encoding='utf8')
    if rs.returncode:raise ValueError(rs.stderr[:780])
    for node,a,f in glb(path):
        key=node['name']
        e=node['extras']['sculta'];assert e['watertight'] and not e['non_manifold_edges']
        a,f=weld(a,f)
        a,f=chipped(a,f,records[key]['n'])
        closed(a,f)
        data[key+'v']=a;data[key+'f']=f
        # The four long faces carry genuinely different geometric relief.
        hashes=[]
        for rotid in range(4):
            v=a@rot(rotid*90,0,0).T
            plane=v[v[:,1]<-.187]
            hashes.append(hashlib.sha256(np.round(plane,5).astype('f').tobytes()).hexdigest()[:10])
        assert len(set(hashes))==4
        records[key].update(dim=np.ptp(a,axis=0).round(5).tolist(),faces=hashes,triangles=len(f),sha256=hashlib.sha256(a.tobytes()+f.tobytes()).hexdigest())
    assert len(records)==len(data)//2==24
    np.savez(folder/'Blocks.npz',**data)
    (folder/'Blocks.json').write_text(json.dumps(records,indent=2))
    print(len(records),'closed stones',sum(r['triangles'] for r in records.values()),'triangles')
class Rack:
    def __init__(self):
        self.items=[]
        self.ref=None
        self.last={}
        self.g=random.Random(712995)
    def prepare(self):
        if self.ref==None:
            self.ref=json.loads((folder/'Blocks.json').read_text())
            self.data=dict(np.load(folder/'Blocks.npz'))
    def use(self,x,y,z,w,d,h,a,k,lean):
        group=site.group
        if k not in ('ash','band') or group[:2] not in ('02','03','05','06','07','08') or w<.378 or w>1.43 or h<.386 or d<.539:return False
        self.prepare()
        g=self.g
        # Two skins on a broad wall. The rubble core is recessed on all sides.
        length=min((q[0] for q in shapes),key=lambda l:abs(l-.012-w))
        options=[q for q in self.ref if self.ref[q]['nominal']==length]
        count=2 if d>.685 else 1
        depth=min((d-.009*(count-1))/count,h*1.22) if count==2 else d
        if count==2 and d-depth*2>.022:
            site.box('ash',x,y,z,w-.016,d-depth*2-.005,h-.018,.015,(0,0,degrees(a)),.63)
        mat=rot(*lean,degrees(a))
        for side in range(count):
            pos=np.array((x,y,z))+mat[:,1]*((side-.5)*(d-depth) if count>1 else 0)
            recent=self.last.setdefault((group,side),[])
            key=g.choice([i for i in options if i not in recent])
            turn=g.randrange(4)
            recent.append(key)
            if len(recent)>2:recent.pop(0)
            dims=np.array([length-.012,.448,.448])
            # Rotation is in the stone's local frame, before dressing to the bed.
            scale=[w/dims[0],depth/.448,h/.448]
            linear=mat@np.diag(scale)@rot(turn*90,0,0)
            p=self.data[key+'v']@linear.T+pos
            site.add(k,p,self.data[key+'f'],.82+.31*((self.ref[key]['n']*.618)%1),group+' / Kit')
            self.items.append(dict(group=group,key=key,quarter=turn,stone=k,xyz=pos.tolist(),linear=linear.tolist()))
        return True
    def report(self):
        seen={(r['key'],r['quarter']) for r in self.items}
        print('Rack placements',len(self.items),'different faces',len(seen))
        (folder/'Placement.json').write_text(json.dumps(self.items,separators=(',',':')))
rack=Rack()
if __name__=='__main__':generate()
