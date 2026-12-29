"""Create original PBR maps procedurally. All randomness is in fixed local UV space."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import cv2 as cv
import numpy as np
from scipy.ndimage import map_coordinates
from pattern import BOX,W,H,L,around,hump,soft,edger,blend
cv.setNumThreads(2)
TAU=np.float32(2*np.pi)

def rgb(h):return np.array(list(bytes.fromhex(h)),dtype='f')
def mix(a,b,x):return blend(a,b,edger(x)[...,None])
def tint(col,x):return col*x[...,None]
def gray(a):return np.float32(a)

def stain_band(s):return np.cos(650*s)

class Surface:
    def __init__(self,width,height,seed):
        self.rng=np.random.default_rng(seed)
        self.u=(np.arange(width,dtype='f')[None,:]+.5)/width
        self.v=(np.arange(height,dtype='f')[:,None]+.5)/height
        self.size=height,width
    def field(self,across,up):
        table=self.rng.standard_normal((up,across),dtype='f')
        return map_coordinates(table,np.broadcast_arrays(self.v*up,self.u*across),mode='grid-wrap',order=2,prefilter=True)
    def brush(self,across,up,angle=0):
        """Broken planes of dry paint. Each dab has two bevels and a pointed heel."""
        U=self.u*across
        V=self.v*up
        table=self.rng.uniform(-1,1,(4,up+2,across)).astype('f')
        ix=np.floor(U).astype('i');iy=np.floor(V).astype('i')
        result=np.zeros(self.size,'f')
        for q in (-1,0,1):
            for t in (-1,0,1):
                k=(ix+t)%across;j=(iy+q)%up
                x=U-(ix+t)-.5+.23*table[0,j,k]
                y=V-(iy+q)-.5+.25*table[1,j,k]
                edge=table[2,j,k]
                x=x+y*(angle+edge*.24)
                a=np.maximum(abs(y)*1.46+abs(x)*.68,abs(x)*1.79+.31*y)
                facet=soft(.98,.85,a)
                result=blend(result,table[3,j,k]+.32*(x-y),facet)
        return gray(result)
    def cell(self,n,m,offset):
        """Irregular opposed scale margins, closed around the angular seam."""
        x=self.u*n+offset
        y=self.v*m+.16*self.field(7,81)
        i=np.floor(x).astype('i');j=np.floor(y).astype('i')
        d=np.full(self.size,16.,'f');d2=d.copy();c=np.zeros_like(d)
        random=self.rng.uniform(-1,1,(3,m,n)).astype('f')
        for a,b in [(0,0),(-1,0),(1,0),(0,1),(0,-1),(-1,1),(-1,-1),(1,1),(1,-1)]:
            k=(i+a)%n;l=(j+b)%m
            dx=x-(i+a)-.5+.28*random[0,l,k]
            dy=y-(j+b)-.5+.30*random[1,l,k]
            ds=gray((dx+.17*dy)**2+dy**2)
            inside=ds<d
            d2=np.minimum(np.maximum(d,ds),d2)
            d=np.minimum(ds,d)
            c=np.where(inside,random[2,l,k],c)
        return soft(.014,.22,np.sqrt(d2)-np.sqrt(d)),c,1.-d
    def animal(self):
        a=self.u*TAU
        s=self.v*L
        z=np.sin(a);x=np.cos(a)
        _,g,idx,seed,h,width=around(s,a)
        g=gray(g);seed=gray(seed)
        coarse=self.field(6,23); broad=self.field(11,75);fine=self.field(54,338)
        dry=self.field(146,822);sand=self.rng.standard_normal(self.size,dtype='f')
        dabs=self.brush(32,147,.23)
        nicks=self.brush(72,438,-.29)
        streaks=self.field(156,51)
        tracks=self.field(27,188)
        cell,stone,roundness=self.cell(28,253,coarse*.34+fine*.045)
        mottling=.84*coarse+.73*broad+.30*dabs+.16*fine
        # The back is greener and oxidised, sides are dark, belly is leathery ochre.
        flank=soft(.80,-.15,z+.13*broad+.065*tracks)
        col=mix(rgb('365750'),rgb('102b31'),flank)
        col=mix(col,rgb('467a77'),.29*soft(-.2,.88,mottling)+.37*soft(.2,.8,mottling+.18*stone))
        col=mix(col,rgb('8b9b76'),.43*soft(1.05,2.1,mottling+.32*stone+.12*nicks)*cell)
        col=mix(col,rgb('183738'),.84*soft(-.28,-1.7,mottling))
        dorsal=z+.07*tracks+.03*dry
        col=mix(col,rgb('192f31'),.60*soft(.86,1.09,dorsal))
        # Two broken, irregular ochre traces sit just above the pale belly.
        trail=hump((z+.30+.13*coarse+.09*broad)/.084)*soft(-.32,.68,stone+fine*.2)
        col=mix(col,rgb('c69752'),trail*.81)
        spots=soft(1.22,1.77,dry+.27*fine+.27*dabs)*soft(.30,1.65,broad-.44*coarse)
        col=mix(col,rgb('d8bc79'),spots*.62)
        # Muscle folds run together in soft zones and do not read as a row of joints.
        w=s*TAU/.052+.54*coarse+.72*broad+.48*np.sin(3*a+11*s)+.14*fine
        depth=(.5+.5*np.cos(w))**5
        under=soft(-.27,-.55,z+.095*coarse+.062*broad+.025*fine)
        pad=(.5+.5*np.cos(s*TAU/.022+.30*broad+.10*fine+1.6*x*x))**2.5
        belly=mix(rgb('97764e'),rgb('e5cb98'),.23-.67*z+.105*broad)
        belly=tint(belly,1.-.33*pad+.034*tracks+.018*dry)
        col=mix(col,belly,under)
        wrinkle=depth*soft(.021,.051,abs(g))*(1-under)
        col=tint(col,1.+.14*(cell-.71)+.10*stone+.095*dabs+.059*nicks+.047*fine-.24*wrinkle)
        col=mix(col,rgb('111e20'),.55*soft(.34,.0,cell)*(1-under))
        # Large keratin saddles, not metal bands. Torn trailing edge and radial grain.
        chips=soft(.52,1.50,.72*streaks+.39*fine+.59*dabs+.18*nicks)
        d=g+.00095*broad+.00056*fine+.00026*dry+.00036*nicks
        span=.022+.0014*np.cos(a*4+seed)-.0039*chips
        within=span-abs(d)
        horn=soft(-.0014,.0005,within)*soft(-.72,-.44,z+.045*fine)
        saddle=soft(.76,.98,z+.06*broad)
        wear=soft(.014,.003,within)
        fracture=hump((streaks+.15*fine-.98)/.092)*wear
        core=mix(rgb('774320'),rgb('da9c46'),.69+.22*np.cos(seed)+.14*broad+.16*dabs+.19*saddle)
        core=mix(core,rgb('f6e5bb'),.37*soft(-.008,.014,d)+.19*wear+.15*dabs+.05*stain_band(g))
        core=mix(core,rgb('80512c'),.84*chips*wear+.44*fracture+.40*soft(.009,-.001,within))
        # Slightly flaked amber edge. Only one ridge catches the pale colour of a new chip.
        core=mix(core,rgb('ffe3a2'),.88*hump((within-.004)/.0025)*soft(-.009,.007,d))
        core=mix(core,rgb('512f20'),.55*soft(.010,-.001,within)*soft(.003,-.012,d))
        core=tint(core,1.+.058*nicks+.049*streaks+.035*dry+.038*fine)
        groove=hump((within+.002)/.0037)*h
        fold=hump((within+.0085)/.0027)*h
        col=mix(tint(col,1.-.41*groove+.15*fold),core,horn)
        col=col+(sand*2.15+1.75*dry)[...,None]
        # Height is in mm in these unwrapped coordinates.
        relief=(.33*cell+.33*roundness+.08*stone+.065*fine+.038*nicks+.026*dry-.49*wrinkle)*(1-under)
        relief+=under*(.034*tracks-.41*pad+.08*fine+.09*nicks)
        relief=blend(relief,.13*streaks+.069*nicks+.046*dry+.11*broad-.17*fracture,horn)
        relief+=.66*horn-.49*groove+.34*fold
        rough=blend(.716+.045*broad-.042*cell+.056*stone,.625+.079*wear-.052*streaks,horn)+.023*dry+.023*dabs
        ao=1.-.26*groove-.115*wrinkle-.085*(1.-cell)*(1.-horn)-.10*pad*under
        return col,relief,rough,ao,339.,3200.

    def organ(self,name):
        a=self.u*TAU;v=self.v
        d=self.field(9,8);fine=self.field(70,80);stain=self.field(19,22)
        dry=self.brush(37,44,.12)
        grain=self.rng.standard_normal(self.size,dtype='f')
        if name.startswith(('jaw','hook')):
            jaw=name.startswith('jaw')
            fibres=self.field(126,14)
            hair=self.field(52,5)
            strata=(.5+.5*np.cos((v+.012*d+.003*stain)*TAU*(11 if jaw else 5)))**4
            crooked=.050*d+.019*stain+.012*fine+.016*dry
            t=v+crooked
            col=mix(rgb('77401d'),rgb('d39a43'),soft(.03,.46,t))
            col=mix(col,rgb('f6e3af'),.73*soft(.42,.93,t)+.25*soft(.29,.42,t)+.18*hair)
            # Pale old abrasion along the outside, patches of delamination below the tip.
            chip=soft(.72,1.38,.41*hair+.59*stain+.43*dry+.12*fine)
            col=mix(col,rgb('fff1cc'),chip*.71*soft(.08,.38,v))
            col=mix(col,rgb('4f2c1b'),soft(1.43,1.9,hair-.28*stain+.18*fibres)*.79*(1-v))
            col=tint(col,1.-.104*strata+.058*dry+.047*hair+.025*fibres+.043*fine)
            rough=.54+.075*stain+.09*(1-v)+.08*chip+.024*dry
            ao=.96-.29*soft(.20,.05,t)-.10*strata
            scale=(1.-v*.82)
            height=(.05*hair+.022*fibres+.033*fine+.042*dry-.12*strata+.19*chip)*scale
            size=(224.,350.) if jaw else (102.,99.)
        elif name.startswith('socket'):
            crease=(.5+.5*np.cos(a*11+1.2*d+.35*stain))**3
            ridge=(.5+.5*np.cos((v+.018*d)*TAU*4.5))**4
            col=mix(rgb('2d4d47'),rgb('6d3024'),soft(.06,.48,v+.09*d))
            col=mix(col,rgb('c8876a'),.58*soft(.22,.97,v+.096*d+.06*stain))
            col=tint(col,1.-.35*crease-.24*ridge+.043*fine+.049*dry+.064*stain)
            rough=.51+.052*d+.03*dry
            ao=.94-.16*crease-.15*ridge-.09*soft(.85,.96,v)
            height=.09*stain-.31*ridge-.27*crease+.028*fine
            size=(244.,132.)
        else:
            cell,tone,rounded=self.cell(31,20,.13*d)
            k=name.startswith('grip')
            crease=(.5+.5*np.cos((v+.019*d+.005*dry)*TAU*(4.1 if k else 6)))**4
            col=mix(rgb('14292a'),rgb('496960'),.42+.12*stain+.065*d+.20*tone)
            col=mix(col,rgb('ac8b5a'),.55*soft(.76,.97,v+.06*d) if k else .19*soft(.75,1.2,stain))
            col=tint(col,.85+.15*cell-.26*crease+.05*dry+.035*fine+.073*tone)
            rough=.716+.03*dry+.035*stain
            ao=.89+.09*cell-.18*crease
            height=.30*cell+.28*rounded-.28*crease+.065*fine+.03*dry
            size=(153.,86.) if k else (334.,184.)
        return col+grain[...,None]*2.1,height,rough,ao,*size

def bake(folder):
    folder.mkdir(exist_ok=True,parents=True)
    dst=[np.empty((H,W,3),np.uint8) for i in range(3)]
    for image,base in zip(dst,((38,63,59),(128,128,255),(255,179,0))):image[:]=base
    for i,(name,(x,y,w,h)) in enumerate(BOX.items()):
        s=Surface(w,h,14008+13*i)
        col,height,rough,ao,mm_u,mm_v=s.animal() if i==0 else s.organ(name)
        dx=(np.roll(height,1,1)-np.roll(height,-1,1))*.5*w/mm_u
        dy=-np.gradient(height,axis=0)*h/mm_v
        nz=np.stack((dx,dy,np.ones_like(dy)),axis=2)
        nz=nz/np.linalg.norm(nz,axis=2,keepdims=True)
        orm=np.stack((edger(ao),np.clip(rough,.32,.94),np.zeros_like(ao)),axis=2)*255
        for canvas,data in zip(dst,(col,127.5+127.5*nz,orm)):
            assert np.isfinite(data).all()
            pad=np.pad(data.clip(0,255).astype('u1'),((0,0),(8,8),(0,0)),mode='wrap')
            canvas[y-8:y+h+8,x-8:x+w+8]=np.pad(pad,((8,8),(0,0),(0,0)),mode='edge')
        if name=='trunk':print('Trunk sRGB',col.mean((0,1)),'roughness',np.percentile(rough,[10,50,90]),flush=True)
    for arr,name in zip(dst,('Albedo','Normal','ORM')):
        assert cv.imwrite(str(folder/('Petlya_'+name+'.png')),np.ascontiguousarray(arr[::-1,:,::-1]))
if __name__=='__main__':bake(Path(sys.argv[1]))
