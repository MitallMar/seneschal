"""One periodic beat, a slow body cycle and a short attack path for the approved skin.
Positions in mm, +Y up, +Z forward. No physics or per-frame IK at playback."""
import numpy as np
from pathlib import Path
import sys
from scipy.interpolate import CubicHermiteSpline
from scipy.spatial.transform import Rotation
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'trident07'))
import audit as A
from rig import axis,inverse,homogeneous,fade,ROOT,JOINTS,LEGS,reflect
from export import GLB,quats,sha,dump

PIN='27866f3b35d78713e86795a767eab6943af79bada2d6881503ee0691031fecb2'
LENGTHS={'Takeoff':84,'Hover':144,'Dive':128}
FPS=60
LIFT=20
HIT=56
BEAT=8
GROUND=168.66
AIR=1680.
WINGS={'Wing','Veins','Folds'}

def path(f,keys):
    t,p,s=np.asarray(keys,float).T
    return CubicHermiteSpline(t,p,s)(np.clip(f,t[0],t[-1]))

def pulse(f,start,peak,finish):
    return fade(f,start,peak)*(1.-fade(f,peak,finish))

def matrix(rot,offset):
    return homogeneous(rot,offset)

def motion(g,b,name,period=BEAT):
    f=np.arange(LENGTHS[name]+1,dtype=float)
    up=name=='Takeoff';attack=name=='Dive'
    t=f-(LENGTHS[name] if up else 0)
    zero=f*0.
    on=fade(f,LIFT,LIFT+18) if up else zero+1.
    phi=2*np.pi*t/144.
    if period==BEAT:
        cycles=t/BEAT
    elif period==6:
        # Fit 11 strokes into the 64 frames after release. Approach the exact
        # hover rate at the join. Hide the attack phase reset under tucked wings.
        clock=(f-LIFT+2*fade(f,LIFT,78)) if up else f
        if attack:clock=f-2*fade(f,37,43)
        cycles=clock/period
    else:raise ValueError('unsupported period')
    beat=2*np.pi*cycles
    flap=.5-.5*np.cos(beat)
    phase=np.arccos(np.clip(np.cos(beat),-1.,1.))/np.pi
    prep=pulse(f,0,16,30) if attack else zero
    rush=pulse(f,20,39,58) if attack else zero
    strike=pulse(f,38,56,69) if attack else zero
    brake=pulse(f,54,70,102) if attack else zero
    bank=pulse(f,56,81,116) if attack else zero
    fold=fade(f,23,37)-fade(f,43,54) if attack else zero
    loose=1.-fade(fold,.05,.79)
    if up:
        src=path(f,[(0,0,0),(3,7,3.8),(10,41,4.4),(17,70,3.5),(20,80,2.)])
        cover=src.copy()
        flying=(f>=LIFT)
    else:
        flying=np.ones(len(t),bool);src=zero.copy();cover=zero.copy()
    src[flying]=80+18*(phase*loose)[flying]+69*fold[flying]
    cover[flying]=80+69*fade(fold,.12,1.)[flying]
    # The shoulder carries the large stroke. Already-authored vein poses add the soft tips.
    fall=-16.*flap*loose*flying
    drive=1.-fade(f,0,16)+fade(f,101,128) if attack else on
    # Hover: two gentle sways. No individual tissue simulation.
    bob=35*np.sin(2*phi)+7*np.sin(4*phi+.38)
    side=24*np.sin(phi)
    fore=24*np.sin(2*phi-.55)
    position=np.column_stack([side*drive,AIR+zero,fore*drive])
    pitch=(2.+2.6*np.sin(2*phi-.4))*drive
    yaw=3.3*np.sin(phi+.23)*drive
    roll=3.1*np.sin(phi-.53)*drive
    if up:
        position[:,1]=path(f,[(0,GROUND,0),(20,GROUND,0),(24,244,35),(36,870,61),(51,1570,23),(61,1770,0),(73,1680,-5),(84,AIR,0)])
        position[:,2]+=path(f,[(0,0,0),(20,0,0),(42,-73,0),(84,0,0)])
        pitch+=path(f,[(0,0,0),(20,0,0),(33,-13,0),(46,-8,.5),(60,4,0),(81,0,0)])
        roll+=pulse(f,21,34,59)*3.
    if attack:
        # Draw back, pitch first, gather the wings, dive, brake, peel off to the side.
        position[:,0]+=path(f,[(0,0,0),(18,-34,0),(40,25,0),(56,0,0),(65,80,16),(79,350,0),(113,0,-1.5),(128,0,0)])
        position[:,1]=path(f,[(0,AIR,0),(17,1835,0),(31,1590,-31),(45,1120,-28),(53,938,-15),
                            (56,918,0),(61,1068,38),(77,1720,21),(87,1840,0),(115,1670,0),(128,AIR,0)])
        position[:,2]+=path(f,[(0,0,0),(16,-171,0),(25,23,53),(41,1320,97),(51,2207,65),
                            (56,2380,0),(63,2240,-38),(83,960,-69),(111,0,0),(128,0,0)])
        pitch+=path(f,[(0,0,0),(14,-11,0),(27,24,2.1),(35,38,0),(47,30,0),(56,33,0),(68,-18,0),(85,-6,.4),(108,2,0),(124,0,0)])
        yaw+=-6*prep+2*rush-13*bank
        roll+=-6*prep+6*rush-15*bank
    # The anchors of the three clips are the same hovering pose.
    # End the attack on a zero crossing of the envelope, with matching beat phase.
    recover=fade(f,96,124) if attack else zero
    if attack:
        phi=2*np.pi*(f-128)/144.
        def close(a,z):return a+(z-a)*recover
        position[:,0]=close(position[:,0],24*np.sin(phi))
        position[:,2]=close(position[:,2],24*np.sin(2*phi-.55))
        pitch=close(pitch,2.+2.6*np.sin(2*phi-.4))
        yaw=close(yaw,3.3*np.sin(phi+.23))
        roll=close(roll,3.1*np.sin(phi-.53))
        bob=close(bob,35*np.sin(2*phi)+7*np.sin(4*phi+.38))
    flutter=on*(1.-fold)*(1.-strike)*1.6*np.sin(beat-1.1)
    position[:,1]+=drive*bob+flutter
    # Drive the articulated body with a few envelopes.
    breath=np.sin(2*phi+.18)
    look=np.sin(phi-.63)
    if attack:
        breath=breath*(1.-drive)+drive*(np.sin(2*np.pi*f/72+.18)*(1.-recover)+np.sin(2*phi+.18)*recover)
        look=look*(1.-drive)+drive*(np.sin(2*np.pi*f/144-.63)*(1.-recover)+np.sin(phi-.63)*recover)
    # Represent the body independently from the trajectory. Root carries travel.
    n=len(f);idx={label:k for k,label in enumerate(g.names)}
    p=np.asarray(b['heads']);parents=np.array(g.parent)
    m=np.broadcast_to(np.eye(4),(n,len(idx),4,4)).copy()
    def joint(label,Q):
        j=idx[label]
        m[:,j]=m[:,parents[j]]@matrix(Q,p[j]-Q@p[j])
    m[:,0,:3,3]=position
    m[:,1]=m[:,0]@matrix(axis(pitch,yaw,roll),np.zeros((n,3)))
    alert=pulse(f,6,16,26) if up else zero
    splay=pulse(f,16,44,55) if attack else zero
    bite=.09*on*(1.+breath)+.22*alert+.84*splay+.16*brake
    joint('Neck',axis(-.45*breath*on-1.1*rush))
    joint('Head',axis(-1.3*alert+.9*breath*on-3.1*rush+2.3*strike,2.9*look*drive,1.3*look*drive))
    joint('Abdomen',axis(on*(.62*breath+.45)+.7*strike))
    joint('Belly',axis(on*(.66-.65*breath)+1.2*strike))
    joint('Sheath',axis(on*(1.4+1.25*breath)+3.6*strike))
    joint('Sting',axis(on*(2.1+2.*breath)+11.*strike,1.7*look*drive))
    for k,sideName in enumerate(('.L','.R')):
        S=reflect(sideName)
        def pair(label,Q):joint(label+sideName,S@Q@S)
        pair('Jaw',axis(1.7*bite,11*bite,-2*bite))
        for j,pos in enumerate(LEGS):
            reach=pulse(f,34+j,53+j,70+j) if attack else zero
            leg=on*(.83+.10*breath+.055*(1-2*k)*look)
            if up:leg*=fade(f,20+2*j,29+2*j)
            pair(pos+'.Coxa',axis([6.,1.,-5.][j]*leg+6*fold-[14,6,-5][j]*reach,2*leg,6*leg+3*reach))
            pair(pos+'.Shin',axis([-13.,-8.,6.][j]*leg+9.*fold,1.5*leg,8.5*leg))
            pair(pos+'.Tarsus',axis([9.,10.,10.][j]*leg-6*reach,0,-13*leg))
            pair(pos+'.Hook',axis(-17*leg+3*reach,6*leg,8*leg))
        # Phase-match the opposite wing to the left on the fast periodic beat.
        delay=k*1.944*fade(src,4.,67.)
        poses=A.frames(g,'Unfurl',(src+delay)/FPS)
        lids=A.frames(g,'Unfurl',(cover+delay)/FPS)
        poses=inverse(poses[:,1])[:,None]@poses
        lididx=idx['Cover'+sideName]
        m[:,lididx]=m[:,1]@inverse(lids[:,1])@lids[:,lididx]
        rot=S@axis(z=fall)@S;origin=S@ROOT
        extra=matrix(rot,origin-rot@origin)
        for label,j in idx.items():
            if label.endswith(sideName) and b['groups'][j] in WINGS:
                m[:,j]=m[:,1]@extra@poses[:,j]
    return m

def main(folder):
    g,b,data=A.parts(folder)
    reference=motion(g,b,'Hover')
    for name in LENGTHS:
        m=motion(g,b,name)
        print(name,len(m),[float(np.max(abs(m[i]-reference[0]))) for i in [0,-1]])
        for i in ([0,20,21,36,60,84] if name=='Takeoff' else [0,16,35,51,54,55,56,57,58,65,84,128] if name=='Dive' else [0,72,144]):
            body=A.locate(data['Body'],m[i])
            print(i,'body',m[i,0,:3,3].round(1),'low',body[body[:,1].argmin()].round(1))
if __name__=='__main__':main(Path(sys.argv[1]))
