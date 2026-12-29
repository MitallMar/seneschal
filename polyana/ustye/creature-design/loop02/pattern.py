"""Parametric pigment coordinates for the skin, horn cuffs and 13 head/heel surfaces."""
import numpy as np
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
LAB=HERE.parent/'loop01'
sys.path.insert(0,str(LAB))
from spine import BANDS,L,STEP,N,pose,unit,smooth,dimensions

# Islands are listed left to right, then along the body. Space between islands is for mip bleed.
W,H=1024,4096
BOX={'trunk':(10,10,616,4076),'jaw_A':(648,12,362,673),'jaw_B':(648,709,362,673),
     'socket_A':(648,1406,362,260),'socket_B':(648,1690,362,260),'pad':(648,1974,362,430)}
for j in range(4):
    BOX['grip'+str(j)]=(648,2428+208*j,362,184)
    BOX['hook'+str(j)]=(648,3260+208*j,362,184)

def edger(q):return np.clip(q,0.,1.)
def blend(a,b,t):return a+(b-a)*t
def soft(a,b,t):return smooth((t-a)/(b-a))
def hump(x):return np.exp(-x*x)
def around(s,a):
    # The unwrapped slots are fixed. Vary material points on the animal instead of sliding a decal.
    index=np.clip(np.searchsorted((BANDS[1:]+BANDS[:-1])*.5,s),0,len(BANDS)-1)
    gap=s-BANDS[index]
    f=np.sin(a); flank=np.cos(a)
    k=index*1.438
    drift=np.array([.012,-.018,.012,.021,-.021,.001,-.012,.013,-.009,-.022,.013,.003,-.012,-.035,-.007])[index]
    widths=np.array([1.13,.77,.98,1.22,.84,1.08,.72,1.0,1.19,.79,.78,1.03,.82,1.31,1.16])[index]
    w=widths*(1+.14*np.sin(3*a+k)+.075*np.cos(5*a+2*k)+.18*soft(.77,.98,f))
    slant=.015*np.sin(1.7*k)*flank+.010*np.cos(k)*f+.005*np.sin(3*a+k)-.014*soft(.71,.99,f)
    # Broad bands at the nape, less coverage under the belly.
    h=soft(-.73,-.22,f)
    w=blend(.68,w,h)
    arm=1.-soft(.0,.089,np.abs(gap))
    d=s+arm*(drift+slant)+gap*(w-1)*(1.-soft(.021,.071,np.abs(gap)))
    return d,gap,index,k,h,w
