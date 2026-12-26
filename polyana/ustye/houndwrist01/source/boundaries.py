"""Dry-run of the common states, never writing to an animation or using the animal mesh."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import *
legacy={'start','trotRun','run','trot','trotWalk','trotOut','runTrot','stop'}
jumps={k for k in protected['added'] if k.startswith('leap')}
def inspect(selection,guard):
    samples={}
    metrics={}
    for name in meta['clips']:
        samples[name]=[]
        for s in 'LR':
            p=position(name,s)[0]
            r=rotations(name,s)
            if name in selection:
                x,y=adapt(name,s,p,r,guard=guard)[0]['wrist']
                if guard:
                    assert np.array_equal(x[:5],p[:5]) and np.array_equal(x[-5:],p[-5:])
                    assert np.array_equal(y[:5],r[:5]) and np.array_equal(y[-5:],r[-5:])
                    if name in legacy:
                        m=impact(name,s,x,y,p)
                        m['original_step']=impact(name,s,p,r,p)['max_angle_step']
                        metrics[name+s]=m
            else:
                x,y=p,r
            delta=x-p
            rot=y-r
            samples[name].append((delta[[0,-1]],rot[[0,-1]]))
    joins=[]
    for a,b,*_ in meta['joins']:
        for i,s in enumerate('LR'):
            x,y=samples[a][i]
            u,v=samples[b][i]
            discrepancy=norm(x[1]-u[0]).max()*1e3
            if discrepancy>.001 or np.abs(y[1]-v[0]).max()>1e-5:
                joins.append([a,b,s,round(discrepancy,5)])
    return dict(total=len(meta['joins']),new_offsets=joins,metrics=metrics)
if __name__=='__main__':
    out={}
    for name,group,guard in [('leaps',jumps,True),('run_alone',{'run'},False),('eight_old',legacy,False),('guarded',jumps|legacy,True)]:
        item=inspect(group,guard)
        print(name,item['total'],len(item['new_offsets']),item['new_offsets'][:10])
        out[name]=item
    assert out['run_alone']['new_offsets'] and not out['leaps']['new_offsets'] and not out['guarded']['new_offsets']
    save('boundary.json',out)
    for k,m in out['guarded']['metrics'].items():
        print(k,m['double_samples'],round(m['worst_y_mm'],2),round(m['drift_mm'],2),np.round(m['original_step'],1),np.round(m['max_angle_step'],1))
