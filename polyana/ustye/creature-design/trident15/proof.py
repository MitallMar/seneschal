"""Cross-check exported tip, final motion, player, media and archive."""
from pathlib import Path
import sys,zipfile,hashlib
import cv2,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'trident10'))
from verify import surface,movie,sha,dump,load,A,GLB

def media(root,out,old):
    file=out/'Trident15.glb'
    b=load(root/'arch/model.json')
    report=load(root/'read/verified.json')
    assert b['sha']==report['sha']==sha(file) and sha(out/'Trident15.blend')==report['blender']['sha']
    assert sha(root/'arch/index.html')==sha(out/'index.html')
    d=root/'final'
    movements=load(d/'pair/points.json')
    assert movements['sha']==[sha(old/'Trident14.glb'),sha(file)]
    raw=movements['samples']
    assert len(raw)==633
    frames=np.array([row['f'] for row in raw])
    g=GLB(file)
    xyz,j,w,f=g.geometry()
    tip=b['rawTip']
    assert w[tip,0]==1 and g.names[j[tip,0]]=='Sting'
    m=A.frames(g,'Dive',frames/60.)[:,7]
    pos=m[:,:3,:3]@(xyz[tip]*1000)+m[:,:3,3]
    err=np.linalg.norm(pos-1000*np.array([r['tip'][1] for r in raw]),axis=1)
    assert err.max()<.001
    for r in raw:
        if r['f']==56 and r['shot']!=1:assert np.max(abs(np.subtract(*r['xy'])))<.01
        if r['shot']==1:
            for x,y in r['xy']:assert 0<x<960 and 0<y<880
    m=A.frames(g,'Dive',np.arange(513)/240.)
    contact=m[:,7,:3,:3]@(xyz[tip]*1000)+m[:,7,:3,3]
    delta=contact[224]-contact[220]
    assert np.linalg.norm(contact[224]-b['target'])<.001 and np.argmin(contact[:,1])==224
    # Estimate the terminal axis independently of the fitted guide using sections
    # perpendicular to the forward model axis, measured back from the tip.
    edge=np.unique(np.sort(f[:,[[0,1],[1,2],[2,0]]].reshape(-1,2),1),axis=0)
    edge=edge[np.all((j[edge,0]==7)&(w[edge,0]==1),axis=1)]
    a,c=(xyz[edge]*1000).transpose(1,0,2)
    angles=[]
    for depth in (3.,5.,8.):
        z=xyz[tip,2]*1000-depth
        keep=(a[:,2]-z)*(c[:,2]-z)<0
        t=(z-a[keep,2])/(c[keep,2]-a[keep,2])
        points=a[keep]+(c[keep]-a[keep])*t[:,None]
        centre=(points.min(0)+points.max(0))/2
        v=m[224,7,:3,:3]@(xyz[tip]*1000-centre)
        angles.append(float(np.degrees(np.arctan2(-v[1],v[2]))))
    direction=float(np.degrees(np.arctan2(-delta[1],delta[2])))
    print('terminal angles below horizontal',angles,'approach',direction,'tip error mm',err.max(),flush=True)
    assert all(0<a<35 for a in angles)
    report.update(browser=surface(d,out,'Trident15'),angle=angles,approach=direction,tipMM=float(err.max()))
    for key,tag,n in [('pair','Compare',681),('film','Trident15',1486),('tactic','Tactics',562)]:
        report[key]=movie(d/key,out/(tag+'.mp4'),n)
    dump(d/'ready.json',report)

def seal(root,out):
    d=root/'final'
    r=load(d/'ready.json')
    sweep=load(root/'arch/sweep.json')
    assert r['sha']==sweep['sha']==r['browser']['sha']==sha(out/'Trident15.glb')
    assert sum(c['count'] for c in sweep['clips'].values())==1427 and not any(c['faults'] for c in sweep['clips'].values())
    names=['Trident15.glb','Trident15.blend','index.html','Trident15.mp4','Tactics.mp4','Compare.mp4',
           'Readme.txt','Preview.png','Strike.png','macro0.png','macro56.png','contact56.png','body56.png']
    manifest={k:sha(out/k) for k in names}
    for i,k in enumerate(['film','tactic','pair']):assert r[k]['sha']==manifest[names[i+3]]
    assert r['blender']['sha']==manifest['Trident15.blend']
    assert all(s['worst'][0]<.95 for s in load(d/'sheet/cuts.json'))
    for i in [7,8]:assert sha(d/'sheet'/names[i])==manifest[names[i]]
    for k in names[9:]:assert sha(root/'display'/k)==manifest[k]
    zpath=out/'Trident15.zip'
    with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for name in names:z.write(out/name,name)
    with zipfile.ZipFile(zpath) as z:
        assert z.namelist()==names and z.testzip() is None
        for name in names:assert hashlib.sha256(z.read(name)).hexdigest()==manifest[name]
    manifest[zpath.name]=sha(zpath)
    dump(d/'verified.json',manifest)
    print(len(names),'files',zpath.stat().st_size,manifest[zpath.name])
if __name__=='__main__':
    cv2.setNumThreads(1)
    dict(media=media,seal=seal)[sys.argv[1]](*map(Path,sys.argv[2:]))
