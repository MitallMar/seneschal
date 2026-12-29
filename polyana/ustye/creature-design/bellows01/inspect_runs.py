"""Audit low-resolution solver samples independently from vertex controls."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from review import *
def check(root,name):
    ar=np.load(root/name/'solution.npz') if name!='A' else dict(n=56,m=23,xyz=manual(56,23))
    n,m=int(ar['n']),int(ar['m'])
    fs=face_list(n,m)
    tr=tris(fs)
    trace=[]
    for f,x in enumerate(ar['xyz'].astype(float)):
        h=bvh_hits(x,fs)
        d=metrics(x,tr)
        d.update(t=f,overlaps=len(h),socket=float(np.linalg.norm(x[:n]-ar['xyz'][0,:n],axis=1).max()),
              back=float((x[:-2]@D).min()),maxstep=float(np.max(np.linalg.norm(x-ar['xyz'][f-1],axis=1))))
        trace.append(d)
    if name!='A':
        (root/name/'check.json').write_text(json.dumps(trace))
    def peak(key):return max((d[key],d['t']) for d in trace)
    print(name, 'crossings',sum(d['overlaps']>0 for d in trace),peak('overlaps'),
        'slip',round(peak('socket')[0],7),'back', round(min(d['back'] for d in trace),4),
        'L/W/V x1000',[(round(trace[i]['extent']*1000),round(trace[i]['width']*1000),round(trace[i]['volume']*1000,1))
           for i in [0,147,177,212,len(trace)-1]],'peak step',round(peak('maxstep')[0]*1000,2),
           'seam RMS',round(np.sqrt(np.mean((ar['xyz'][-1]-ar['xyz'][0])**2))*1000,3),flush=True)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    for name in args[1:]:check(Path(args[0]),name)
