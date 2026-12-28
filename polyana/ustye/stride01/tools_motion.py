"""Branchable gestures for four working ends. Existing uninterrupted takes remain available."""
from family import *

def copy_pose(start,t):
    return np.repeat(start[None],len(t),axis=0)

def fkmix(r,a,b,t):
    """Spherical joint interpolation for free limbs, without changing either lever length."""
    n=len(t)
    m=np.tile(I,(n,34,1,1))
    w=R.from_matrix(a[:,:3,:3]).inv()*R.from_matrix(b[:,:3,:3])
    q=a[None,:,:3,:3]@R.from_rotvec((w.as_rotvec()[None]*t[:,None,None]).reshape(-1,3)).as_matrix().reshape(n,34,3,3)
    for j in range(1,34):
        if j==1:
            v=transform(a[1],r.head[1])
            pt=v+scale_vec(t,transform(b[1],r.head[1])-v)
        else:pt=transform(m[:,r.parent[j]],r.head[j])
        m[:,j]=m4(q[:,j],pt-mv(q[:,j],r.head[j]))
    return m

def translate_hand(r,m,side,d):
    """Slide a hand as a rigid unit while preserving its exact closing angle."""
    i,j,k,f=r.arms[side]
    a,b,c=r.head[[i,j,k]]
    aa,bb,cc=[transform(m[:,p],r.head[p]) for p in (i,j,k)]
    q=bend(a,b,c,aa,cc+d,pole=bb-aa)
    for link,p,y in [(i,aa,q),(j,q,cc+d)]:
        oldp=aa if link==i else bb
        oldq=bb if link==i else cc
        dx=align(oldq-oldp,y-p)
        m[:,link]=m4(dx,p-mv(dx,oldp))@m[:,link]
    m[:,k:f+1,:3,3]+=d[:,None]

def little(book):
    # The small left claw tests the ground independently; right working tool guards the body.
    r=book.r
    t=times(35)
    lean=curve(t,(0,0),(.23,-.33),(.54,1),(.67,.89),(1.,0.))
    spread=curve(t,(0,0),(.29,1.),(.43,1.),(.535,-.46),(.68,-.46),(1.,0.))
    brace=curve(t,(0,0),(.27,.75),(.52,1.),(.81,.38),(1.,0.))
    m=bodypose(r,orient(2.2*lean,-2.9*lean,-3.3*lean),scale_vec(lean,[.011,-.043,-.014]))
    swivel(r,m,2,orient(0.,0.,-13.*np.maximum(0.,lean)))
    swivel(r,m,3,orient(5.2*lean,0.,26.*lean))
    swivel(r,m,4,orient(-2.*lean,0.,-8.*lean))
    # Close in the actual opposed plane rather than round world X.
    tip=r.verts[5][np.argmin(r.verts[5][:,0])]
    axis=unit(np.cross(tip-r.head[5],-Z))
    swivel(r,m,5,turn(axis,-15.*spread-6.*np.minimum(0.,spread)))
    swivel(r,m,6,orient(0.,0.,3.35*brace))
    swivel(r,m,7,orient(-4.*brace,0.,-7.*brace))
    book.record('Nip','rest','rest',plant(r,m),events=[(15,'open'),(19,'pinch'),(27,'let_go')])

def spade(book):
    r=book.r
    swing,ambush=r.clip('Sweep'),r.clip('Ambush')
    assert np.max(abs(ambush[21]-swing[18]))<1e-5
    book.record('Wind','rest','raised',swing[:19],events=[(18,'ready')])
    book.record('SweepOut','raised','rest',swing[18:],events=[(14,'strike')])
    book.record('Surface','hidden','raised',ambush[:22],
           contacts=mark({tag:(times(84)*.7<=f['ambush_air_seconds'][0]+1e-7)|(times(84)*.7>=f['ambush_air_seconds'][1]-1e-7)
                          for tag,f in r.feet.items()},.7),events=[(9,'reveal'),(21,'ready')])
    book.record('Lurk','hidden','hidden',ambush[:10])
    # Legs tuck in staggered groups as before, but a guard arm folds from rest without a wind-up.
    m=ambush[21::-1].copy()
    folded=fkmix(r,r.neutral,ambush[0],ease(np.minimum(1.,times(21)*21/12.)))
    for i in [*r.arms['R'],*r.arms['L']]:
        m[:,i]=folded[:,i]
    for side in 'RL':
        j=r.arms[side][0]
        d=transform(m[:,1],r.head[j])-transform(m[:,j],r.head[j])
        m[:,j:j+4,:3,3]+=d[:,None]
    # The reversal starts at the original 13 mm warning lift. Offset to neutral at the first key.
    b=m[:,1].copy()
    b[:,2,3]-=b[0,2,3]*(1.-ramp(np.arange(22),0.,7.))
    m[:,2:10]=((b@np.linalg.inv(m[:,1]))[:,None])@m[:,2:10]
    # Rebuild the knee at each new height with the original pole and fixed endpoints.
    m[:,1]=b
    for leg,(th,sh,tip) in r.legs.items():
        a,el,c=r.head[[th,sh,tip]]
        A=transform(b,a)
        Cc=transform(m[:,tip],c)
        pole=np.array([.28 if leg[0]=='L' else -.28,[.166,.084,.05,.13][int(leg[1])-1],1.])
        B=bend(a,el,c,A,Cc,pole)
        m[:,th]=segment(a,el,A,B)
        m[:,sh]=segment(el,c,B,Cc)
    m[0]=r.neutral
    m[-1]=ambush[0]
    # Preserve the hidden author keys after the body settles.
    m[12:]=ambush[9::-1]
    mask={}
    for tag,f in r.feet.items():
        a,b=f['ambush_air_seconds']
        x=.7-times(84)*.7
        mask[tag]=(x<=a+1.e-7)|(x>=b-1.e-7)
    book.record('Hide','rest','hidden',m,contacts=mark(mask,.7),events=[(12,'hidden')])
    t=times(36)
    m=copy_pose(swing[18],t)
    swivel(r,m,7,orient(-2.2*np.sin(tau*t),0.,2.8*np.sin(tau*t)))
    swivel(r,m,9,orient(-3.9*np.sin(pi*t)**2))
    swivel(r,m,5,orient(-5.*np.sin(pi*t)**2))
    book.record('Poise','raised','raised',m)
    t=times(22)
    m=fkmix(r,swing[18],r.neutral,ease(t))
    swivel(r,m,7,orient(-8.*np.sin(pi*t)**2,0.,-4.*np.sin(pi*t)**2))
    swivel(r,m,4,orient(0,0,9.*np.sin(pi*t)**2))
    book.record('Lower','raised','rest',plant(r,m),events=[(6,'abort')])
    little(book)

def carrier(book):
    r=book.r
    action=r.clip('Snatch')
    # Positions match the authored strip exactly in contiguous playback.
    for role,begin,end,lo,hi,events in [
        ('Reach','rest','reaching',0,16,[(16,'offer')]),
        ('Latch','reaching','gripped',16,24,[(5,'grip')]),
        ('Draw','gripped','pulled',24,35,[(0,'drag'),(11,'drawn')]),
        ('Release','pulled','rest',35,48,[(0,'release')])]:
        book.record(role,begin,end,action[lo:hi+1],events=events)
        book.data[book.names[role]]['strip_offset']=lo
    book.data[book.names['Snatch']]['strip_offset']=0
    t=times(39)
    m=copy_pose(action[24],t)
    sway=np.sin(pi*t)**2
    translate_hand(r,m,'R',scale_vec(sway,[-.021,.031,.013])+scale_vec(np.sin(tau*t),[.004,0,.005]))
    swivel(r,m,5,orient(-6.*sway))
    book.record('Tension','gripped','gripped',m,events=[(18,'tension')])
    # Empty grab from fully extended. The closed hook recoils and rises again.
    t=times(28)
    m=fkmix(r,action[16],r.neutral,ramp(t,.18,1.))
    swivel(r,m,9,turn(unit(np.array([-.15,-.16,0.])),18.*curve(t,(0,0),(.20,1),(.58,.82),(1,0))))
    swivel(r,m,7,orient(8.*np.sin(pi*t)**2,-14.*np.sin(pi*t)**2))
    swivel(r,m,8,orient(-14.*np.sin(pi*t)**2,0.,19.*np.sin(pi*t)**2))
    book.record('Slip','reaching','rest',plant(r,m),events=[(6,'empty'),(15,'recoil')])
    t=times(26)
    # Early release lifts the upper hook before returning to guard.
    m=fkmix(r,action[24],r.neutral,ramp(t,0.,1.))
    v=np.sin(pi*t)**2
    swivel(r,m,7,orient(-12.*v,-3.*v))
    swivel(r,m,8,orient(6.*v,0.,-11.*v))
    # Angle of the latch goes directly to neutral in the hand frame.
    pivot=r.head[9]
    rel=np.linalg.inv(action[24,8])@action[24,9]
    w=R.from_matrix(rel[:3,:3]).as_rotvec()
    m[:,9]=m[:,8]@rotate(pivot,R.from_rotvec(scale_vec(1-ramp(t,0.,.39),w)).as_matrix())
    book.record('LetGo','gripped','rest',plant(r,m),events=[(0,'release'),(10,'free')])
    little(book)

def hammer(book):
    r=book.r
    hit,miss=r.clip('Cleave'),r.clip('Bury')
    assert np.max(abs(hit[:27]-miss[:27]))<1.e-6
    book.record('Raise','rest','high',hit[:27],events=[(15,'brace'),(22,'raised')])
    book.record('Rock','high','rest',hit[26:],events=[(7,'hit'),(12,'bounce')])
    book.record('Sink','high','stuck',miss[26:36],events=[(7,'hit'),(9,'buried')])
    book.record('Free','stuck','rest',miss[35:],events=[(12,'pull'),(21,'fail'),(36,'free'),(41,'release')])
    # Keep both the brace and the embedded hammer in place. Solve the elbow
    # independently while the shoulders rock against the planted tools.
    base=miss[35]
    t=times(39)
    q=curve(t,(0,0),(.16,-.15),(.47,.86),(.59,.82),(.78,-.16),(1.,0.))
    delta=rotate(transform(base[1],r.head[1]),orient(-3.4*q,1.9*q,1.36*q),scale_vec(q,[.014,.042,.032]))
    m=copy_pose(base,t)
    m[:,1]=delta@base[1]
    for side in 'RL':
        i,j,h,_=r.arms[side]
        a,b,c=r.head[[i,j,h]]
        aa=transform(m[:,1],a)
        cc=transform(m[:,h],c)
        A,B,D=[transform(base[p],r.head[p]) for p in (i,j,h)]
        pole=B-A+scale_vec(q,Z*(.24 if side=='R' else .035))
        bb=bend(a,b,c,aa,cc,pole)
        m[:,i]=segment(A,B,aa,bb)@base[i]
        m[:,j]=segment(B,D,bb,cc)@base[j]
    book.record('Strain','stuck','stuck',plant(r,m),events=[(18,'strain'),(30,'slip')])
    t=times(32)
    m=fkmix(r,hit[26],r.neutral,ease(t))
    swivel(r,m,7,orient(0.,-7.*np.sin(pi*t)**2))
    book.record('Relax','high','rest',plant(r,m),events=[(0,'abort')])

def gate(book):
    r=book.r
    # Keep the open plates clear of the 4.20 m test corridor through the turn.
    for side in 'RL':
        moving=book.tracks['Pivot'+side]
        t=times(len(moving)-1)
        guard=ramp(t,0,.2)*ramp(t,1.,.89)
        for hand,sign in [('R',1.),('L',-1.)]:
            translate_hand(r,moving,hand,scale_vec(guard,[sign*.021,.081,.013]))
    start=r.clip('Close')[-1]
    # Both forelimbs keep the seam under pressure. No translation of the feet.
    t=times(45)
    p=curve(t,(0,0),(.29,-.32),(.47,1),(.56,.94),(.8,.19),(1.,0.))
    m=copy_pose(start,t)
    for side in 'RL':translate_hand(r,m,side,scale_vec(p,[0.,-.113,.022]))
    book.record('Press','locked','locked',m,events=[(13,'brace'),(21,'shove')])
    # Test the gap before actually committing to closure.
    t=times(41)
    probe=curve(t,(0,0),(.32,.44),(.56,.42),(.76,.58),(1.,0.))
    m=fkmix(r,r.neutral,start,probe)
    for side in 'RL':translate_hand(r,m,side,scale_vec(probe,[0.,-.048,.033]))
    book.record('Measure','rest','rest',plant(r,m),events=[(13,'probe'),(31,'check')])

def generate(work,key):
    book=Book(Rig(work,key)).common()
    dict(K01=spade,K02=carrier,K03=hammer,K04=gate)[key](book)
    return book

if __name__=='__main__':
    work,dst=map(Path,sys.argv[1:3])
    print('K04 reference, mm',reference_turn(work)*1000)
    for key in sys.argv[3:] or KEYS:generate(work,key).save(dst)
