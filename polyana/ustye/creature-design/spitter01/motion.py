"""Parametric posing and neutral-to-neutral actions. Time in 60Hz ticks."""
import numpy as np
from math import pi,radians,cos,sin
from shape import X,Y,Z,tube,TIP,paired,sac_frame,smooth,MORPHS
RATE=60
LENGTHS={'Idle':270,'Watch':300,'Spit':216,'SpitLeft':216,'SpitRight':216,
         'Cancel':168,'Flinch':66,'Wilt':168}
FIRE=(90,105)
def joints():
    j={'Root':(None,Z*0.,Z*.29),'Mantle':('Root',Z*.29,tube(.90)[0])}
    parent='Mantle'
    for k,s,e in [('Flex',.90,1.035),('Bend',1.035,1.23),('Arch',1.23,1.44),('Crown',1.44,TIP)]:
        j[k]=(parent,tube(s)[0],tube(e)[0])
        parent=k
    p,q,t=tube(TIP)
    j['Muzzle']=('Crown',p,p+t*.095)
    j['Valve']=('Crown',p-.052*t,p)
    for sign in (-1,1):
        p,d,u,v=sac_frame(sign)
        j['Socket.'+paired(sign)]=('Mantle',p,p+d*.15)
    return j
def envelope(f,a,b):return smooth((f-a)/(b-a))
def window(f,a,b,c,d):return envelope(f,a,b)*(1-envelope(f,c,d))
def curve(f,seq):
    for (a,y),(b,z) in zip(seq,seq[1:]):
        if f<=b:return y+(z-y)*envelope(f,a,b)
    return seq[-1][1]
def blend_values(f):
    # Shifted samples from the previously measured Bellows01 cycle.
    load=envelope(f,13,75)
    jet=envelope(f,90,105); recovery=envelope(f,123,189)
    if f<90:return (load,0,0,0)
    if f<123:
        q=smooth(8/15)
        fill=max(0.,1-jet/q)
        tight=max(0.,(jet-q)/(1-q))
        return (fill,1.-fill-tight,tight,0)
    q=smooth(27/66)
    return (0.,0.,max(0.,1-recovery/q),min(recovery/q,(1-recovery)/(1-q)))
def pose(name,f):
    duration=LENGTHS[name]
    u=f/duration
    pulse=sin(pi*u)**2
    yaw=lift=lean=kick=bank=roll=0.
    valve=1.
    z1=z2=(0.,0.,0.,0.)
    if name in ('Idle','Watch'):
        scan=name=='Watch'
        a=sin(2*pi*u)**2
        b=sin(2*pi*u+.19*sin(pi*u))**2
        z1=(.166*a,0.,0.,0.)
        z2=(.153*b,0.,0.,0.)
        lift=a*3.4+(.95*cos(4*pi*u)+.7)*pulse
        yaw=5.1*sin(2*pi*u)*pulse+.9*sin(4*pi*u)*pulse
        bank=1.5*sin(2*pi*u)*pulse
        lean=-.98*a
        valve=1.+.026*a-.015*pulse
        roll=.9*pulse*sin(u*4*pi)
        if scan:
            yaw=curve(f,[(0,0),(62,-26),(91,-23),(173,32),(210,28),(300,0)])
            lift+=curve(f,[(0,0),(47,11),(86,7),(157,15),(220,9),(300,0)])
            bank+=-.093*yaw;roll+=4*sin(2*pi*u)*pulse
    elif name.startswith('Spit'):
        side={'SpitLeft':1,'SpitRight':-1,'Spit':0}[name]
        yaw=side*curve(f,[(0,0),(46,33),(72,32),(108,32),(131,30),(216,0)])
        lift=curve(f,[(0,0),(13,-3.5),(61,21),(81,19),(105,19),(134,14),(180,-3),(216,0)])
        kick=curve(f,[(0,0),(101,0),(114,7.8),(129,-1.7),(142,0),(216,0)])
        lean=curve(f,[(0,0),(50,1.8),(85,0),(101,0),(115,-2.5),(134,.9),(170,0),(216,0)])
        valve=curve(f,[(0,1),(57,1.055),(86,.93),(92,1.07),(104,1.035),(118,.905),(145,1.01),(216,1)])
        bank=-side*window(f,4,43,123,211)*3
        roll=-side*window(f,20,78,109,204)*3.2
        z1=z2=blend_values(f)
    elif name=='Cancel':
        yaw=window(f,0,46,74,164)*-19
        lift=curve(f,[(0,0),(13,-3.5),(60,18),(80,16),(139,-3),(168,0)])
        valve=1.-.055*window(f,34,72,86,126)
        z1=z2=(window(f,13,75,79,158)*.95,0.,0.,0.)
        bank=window(f,2,47,83,159)*2.
    elif name=='Flinch':
        kick=curve(f,[(0,0),(8,12),(21,-6),(37,2.1),(53,-.55),(66,0)])
        yaw=curve(f,[(0,0),(11,12),(29,-4),(50,1),(66,0)])
        bank=-.26*kick;lean=-.32*kick
        valve=1.-.115*window(f,1,8,13,39)
        z1=(0.,0.,0.,.61*window(f,0,11,15,53))
        z2=(0.,0.,0.,.41*window(f,2,17,19,62))
    elif name=='Wilt':
        yaw=curve(f,[(0,0),(25,-11),(87,-8),(147,-10)])
        lift=curve(f,[(0,0),(21,9),(78,-20),(138,-27),(168,-26)])
        valve=1.-.16*envelope(f,26,124)
        lean=curve(f,[(0,0),(25,-1),(96,9),(132,7),(168,8)])
        roll=curve(f,[(0,0),(90,13),(168,16)])
        z1=(0,0,envelope(f,29,100),0)
        z2=(0,0,envelope(f,33,124),0)
    return dict(yaw=yaw,lift=lift,lean=lean,kick=kick,bank=bank,roll=roll,L=z1,R=z2,valve=valve)
def rotations(p):
    from mathutils import Quaternion
    def q(axis,deg):return Quaternion(axis.tolist(),radians(deg))
    y=p['yaw'];k=p['kick'];a=p['lift'];b=p['bank'];lean=p['lean']
    return {'Mantle':q(X,lean)@q(Y,b*.20),
            'Flex':q(Z,y*.78)@q(X,-a*.14-k*.35)@q(Y,b*.6),
            'Bend':q(Z,y*.22)@q(X,-a*.26-k*.35)@q(Y,b*.20),
            'Arch':q(X,-a*.38-k*.19),
            'Crown':q(X,-a*.22-k*.11)@q(tube(TIP)[2],p['roll'])}
