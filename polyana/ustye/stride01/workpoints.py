"""Independent checks for the four different pairs of working tools."""
from receive import *
from check_grip import intervals
from scipy.spatial import cKDTree
from scipy.spatial.transform import Slerp
from test_motion import limits

def surface(m,j,v):
    return v@tr(m[:,j,:3,:3])+m[:,j,None,:3,3]

def strip_ref(work):
    data=read(source(work,'K02','grip'))
    def T(e):
        return m4(np.array([e[k] for k in ('across','normal','along')]).T,e['origin'])
    bind=T(data['bone_local'])
    orig=np.asarray([C.T@T(r['strip']) for r in data['poses']])
    window=np.arange(193)
    axes=Slerp(window[::2],R.from_matrix(orig[:,:3,:3]))(window).as_matrix()
    origin=np.stack([np.interp(window,window[::2],v) for v in orig[:,:3,3].T],1)
    return bind,m4(axes,origin)

def strip(m,joint,role,row,bind,trace):
    p=joint[:,8]@bind
    t=np.arange(len(m))
    if 'strip_offset' in row:
        tick=t+row['strip_offset']*4
        reach=trace[tick].copy()
        hold=(tick>=84)&(tick<=140)
        reach[hold]=p[hold]
        ref_error=norm((trace[tick]-p)[:,:3,3])[hold&(tick%2==0)]
        if len(ref_error):assert ref_error.max()<.000002
    elif role=='Tension':
        reach=p.copy()
        hold=t>=0
    elif role=='LetGo':
        # The loose end slips out along the opening as the finger drops.
        hold=t==0
        reach=p.copy()
        u=np.minimum(t/27.,1.)
        delta=np.column_stack([.083*u*u,-.011*u,np.zeros(len(m))])
        reach[:,:3,3]+=mv(p[:,:3,:3],delta)
        reach=reach[:28]
    else:return
    return reach,hold[:len(reach)]

def check_strip(r,m,joint,role,row,bind,trace):
    arg=strip(m,joint,role,row,bind,trace)
    if arg is None:return
    refs,active=arg
    gap=[]
    ids=[]
    # Intersect the actual triangles with the width and length of the control strip.
    for j in (7,8,9):
        idx=r.owner[r.faces[:,0]]==j
        vertices,links=np.unique(r.v[r.faces[idx]].reshape(-1,3),axis=0,return_inverse=True)
        ids.append((j,vertices,links.reshape(-1,3)))
    peak=-1e6
    above=1e6
    below=-1e6
    for i,world in enumerate(refs):
        u,d=1e6,-1e6
        for j,v,f in ids:
            local=np.linalg.inv(world)@m[i,j]
            tris=transform(local,v)[f]*1000.
            bounds=intervals(tris,18.,100.)
            if not len(bounds):continue
            val=float(np.minimum(4-bounds[:,0],4+bounds[:,1]).max())
            if val>peak:peak,when,link=val,i,j
            if j==8:u=bounds.min()
            if j==9:d=bounds.max()
        if active[i]:
            gap.append(u-d)
            above=min(above,u)
            below=max(below,d)
    if not gap:
        assert role=='Reach' and not active.any()
        return dict(ok=bool(peak<=.05),n=0,depth_mm=peak,tick=when,link=link)
    ok=peak<=.05 and max(abs(np.array(gap)-8))<.002
    return dict(ok=bool(ok),n=len(gap),mm=limits(np.array(gap)),depth_mm=peak,tick=when,link=link,
                carry_m=float(norm(refs[active][-1,:3,3]-refs[active][0,:3,3])))

def inspect(work,base,key):
    r=Rig(work,key)
    meta=read(base/key/'route.json')
    info,xyz,owner,poses=result(base/'qa',key)
    state={meta['clips'][name]['role']:p for name,p in poses.items()}
    checks={}
    if key=='K02':bind,trace=strip_ref(work)
    if key in ['K01','K02']:
        m=state['Nip'][0]
        u=r.verts[5]
        pts=surface(np.linalg.inv(m[:,4])[:,None]@m[:,5:6],0,u[u[:,0]<.385])
        gap=cKDTree(r.verts[4]).query(pts)[0].min(1)*1000*r.scale
        checks['nip']=dict(tips_mm=limits(gap),open=float(gap[60]),close=float(gap[76]))
        assert gap[60]>gap[76]+15.
    if key=='K01':
        # Historical sweep geometry and timing remain exact through the cut.
        same=[]
        for short,old,i in [('Surface','Ambush',0),('Wind','Sweep',0),('SweepOut','Sweep',18),('Lurk','Ambush',0)]:
            x=state[short][0]
            d=state[old][0][i*4:i*4+len(x)]
            delta=norm(transform(x,r.head)-transform(d,r.head))*1500
            same.append(delta.max())
        assert max(same)<.02
        hand=state['Poise'][0]
        checks.update(segments_error_mm=float(max(same)),poise_min_y_mm=float(surface(hand,8,r.verts[8])[:,:,2].min()*1500))
    if key=='K02':
        for name,(m,joint,_) in poses.items():
            row=meta['clips'][name]
            role=row['role']
            check=check_strip(r,m,joint,role,row,bind,trace)
            if check:checks[role]=check
    if key=='K03':
        for role in ['Raise','Cleave','Bury','Rock','Sink','Free','Strain','Relax']:
            m=state[role][0]
            end=transform(m[:,8],np.array([-.922,-1.236,1.537]))
            tip=transform(m[:,4],np.array([.246,-1.232,.106]))
            low=surface(m,8,r.verts[8])[:,:,2].min(1)
            rec=dict(floor_mm=limits(low*1000))
            if role in ['Cleave','Bury','Rock','Sink']:
                strike=(33 if role in ('Cleave','Bury') else 7)*4
                err=norm(end[strike]-[-.60,-1.47,0])*1000
                assert err<.1 and abs(low[strike])<.00005,(role,err,low[strike])
                rec['impact_mm']=float(err)
            if role in ['Strain','Free','Bury','Sink']:
                active={'Strain':slice(None),'Free':slice(0,145),'Bury':slice(140,285),'Sink':slice(-1,None)}[role]
                err=norm(end[active]-[-.60,-1.47,-.068])*1000
                support=norm(tip[active]-[.225,-1.160,0.])*1000
                assert err.max()<2. and support.max()<4.,(role,err.max(),support.max())
                rec.update(brace_mm=float(support.max()),tool_mm=float(err.max()))
            if role=='Strain':
                elbow=transform(m[:,7],r.head[7])
                rec['lever_mm']=float(np.ptp(elbow[:,2])*1000)
                assert rec['lever_mm']>35
            checks[role]=rec
    if key=='K04':
        for role,(m,_,p) in state.items():
            left=surface(m,4,r.verts[4])[:,:,0].min(1)
            right=surface(m,8,r.verts[8])[:,:,0].max(1)
            gap=(left-right)*1000.
            rec=dict(gap_mm=limits(gap))
            assert gap.min()>8.
            if role in ['Press','Hold','TurnL','TurnR']:
                assert np.max(abs(gap-34.))<1.
            if role in ['TurnR','TurnL','PivotR','PivotL','Press','Measure','Close','Open','Hold','Idle']:
                width=0.
                for j,v in r.verts.items():
                    x=(p@m[:,j])[:,0,:]
                    width=max(width,np.abs(x[:,:3]@v.T+x[:,3,None]).max())
                rec['margin_mm']=float((2.1-width)*1000.)
                assert width<2.1,(role,width)
            if role=='Press':
                q=transform(m[:,4],r.head[4])
                rec['push_mm']=float((q[0,1]-q[:,1].min())*1000)
            checks[role]=rec
    write(base/key/'gesture.json',checks)
    failures=[(k,v) for k,v in checks.items() if isinstance(v,dict) and not v.get('ok',True)]
    print(key,'failed',failures,'example',list(checks.items())[-1],flush=True)
    return not failures

if __name__=='__main__':
    work,base=map(Path,sys.argv[1:3])
    assert all([inspect(work,base,key) for key in sys.argv[3:] or KEYS])
