"""Directional pigment and relief, baked in the continuous chart of field.py."""
from pathlib import Path
import numpy as np,sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import field as field
from paint import patch,cv,clip,smooth
from field import T,old
cv.setNumThreads(3)
def rgb(code):return np.array(list(bytes.fromhex(code)),dtype='f')
def mix(a,b,x):
    if isinstance(a,str):a=rgb(a)
    if isinstance(b,str):b=rgb(b)
    return a+(b-a)*clip(x)[...,None]
def vign(a,b,c,x):
    return mix(mix(a,b,x*2),c,2*x-1)
def spots(w,h,rate,seed):
    # A variable-radius colony of embedded plates, in a periodic atlas.
    rng=np.random.default_rng(seed)
    nx=int(w/rate);ny=int(h/rate)
    x,y=np.meshgrid(np.arange(nx),np.arange(ny))
    ax=np.mod(x+rng.random(x.shape)*.93,nx)*w/nx
    ay=(y+rng.random(x.shape)*.93)*h/ny
    im=np.ones((h,w),np.uint8)
    im[ay.astype(int),ax.astype(int)]=0
    im=cv.copyMakeBorder(im,0,0,64,64,cv.BORDER_WRAP)
    d,l=cv.distanceTransformWithLabels(im,cv.DIST_L2,5,labelType=cv.DIST_LABEL_PIXEL)
    border=np.zeros_like(im)
    for k in (0,1):border|=(np.roll(l,1,k)!=l)
    erode=cv.distanceTransform(1-border,cv.DIST_L2,5)
    idval=rng.random(l.max()+1,dtype='f')[l]
    scales=(.24+idval*.41)*rate
    bumps=smooth(1-d/scales)*smooth(erode/(.15*rate))
    return bumps[:,64:-64],idval[:,64:-64],erode[:,64:-64]
def layer(name,w,h,variant):
    rng=np.random.default_rng(81462)
    u,v=np.meshgrid(np.arange(w,dtype='f')/w,np.linspace(0,1,h,dtype='f'))
    a=u*T
    def noise(nx,ny,du=0.,dv=0.):
        return cv.remap(rng.normal(size=(ny,nx)).astype('f'),(np.mod(u+du,1)*nx).astype('f'),
            ((v+dv)*ny).astype('f'),cv.INTER_CUBIC,borderMode=cv.BORDER_WRAP)
    def fract(k):
        return sum(amp*noise(int(nx*k),max(3,int(nx*k*h/w))) for amp,nx in [(1.,9),(.58,21),(.39,46),(.27,102),(.14,211)])
    macro=fract(.65)
    fine=fract(1.7)
    scabs=fract(3.)
    grain=noise(int(w*.52),int(h*.51))
    wobble=.029*macro+.012*fine
    if name=='body':
        t=clip((v-field.V1)/(field.V2-field.V1))
        s=.333+(old.TIP-.333)*t
        spiral=field.ridge_wave(a,s)
        # The arm paint follows the medial curve of each finger, not the picture border.
        aa=field.angle_grid(u[0])
        e=field.edge(aa)
        t0=clip((v[:int(.40*h)]-field.V0)/(field.V1-field.V0))
        rr=e[None,:]-(e[None,:]-.184)*smooth(t0)
        along,across=field.armcoords(aa[None,:],rr)
        arm=np.zeros_like(v)
        arm[:len(t0)]=across*2.83
        tip=np.zeros_like(v);tip[:len(t0)]=along
        zone=smooth((v-.245)/.145)
        ridge=(np.cos(spiral)*(zone)+np.cos(arm)*(1-zone))
        angle_dev=np.arctan2(np.sin(spiral),np.cos(spiral))
        local=np.abs(angle_dev)*zone+np.abs(arm)*(1-zone)
        path=local+.108*macro+.051*fine
        high=smooth((s-.78)/.18)*smooth((1.70-s)/.24)
        inner=smooth((-np.sin(a)+.21)/.91)*high
        surface=smooth((v-.019)/.073)*(1-.89*inner)
        along_map=u-.074*np.sin(t*T*.7)-t*.034
        sinew=noise(65,23,along_map-u+.002*macro)
        hair=noise(228,53,along_map-u+.001*fine)
        wrinkles=np.sin(s*50+np.sin(2*a+4*s)+.6*np.sin(a*5))
        edge_glaze=smooth((t-.895)/.095)
        tipcolour=smooth(tip*.97)
        silt=smooth((v-.004)/.095)
    else:
        surface=smooth((v-.10)/.24)*smooth((.845-v)/.24)
        ridge=np.cos(a*6+.68*np.sin(2*a)-v*1.25)
        path=np.arccos(clip((ridge+1)*.5)*2-1)+.09*fine+.133*macro
        inner=0.;wrinkles=0.
        sinew=noise(62,9,.005*macro)
        hair=noise(184,20,.003*fine)
        edge_glaze=.72*np.exp(-((v-.534)/.17)**2)
        silt=.74+.25*surface
        tipcolour=.12
        zone=1.
    band=np.exp(-((path-.12)/.97)**2)
    flanks=np.exp(-((path-1.42)/.51)**2)
    side2=np.exp(-((path-2.13)/.23)**2)
    trench=np.exp(-((path-2.62)/.28)**2)
    field_tex=surface*(.76*band+.31*flanks+.18*tipcolour+.12*macro+.044*fine+.22*edge_glaze)
    # Large, irregular calcified ridges fade into the surface, and fracture at flexible folds.
    coat=smooth((field_tex-.145)*1.44)
    honey,local_tone,edge=spots(w,h,20 if name=='body' else 24,23)
    tiny,_,_=spots(w,h,8.5,340)
    micro=tiny*(.1+.65*flanks+.24*band)
    accent=clip(.13+1.23*flanks+.45*side2+.63*band)
    spot=honey*surface*accent
    pore=np.exp(-(edge*.93)**2)*surface*clip(.5+.32*macro+.16*scabs)
    wisps=.043*sinew+.044*hair
    # Variable fluted shape and branching grooves are coherent across several scales.
    if variant in ('dusk','reef','shore'):
        # A subdued, porous calcareous surface. Exposed bumps warm, deep channels cool.
        coat=smooth(.19+.60*surface+.27*macro+.12*fine+.15*band-.30*inner-.22*trench)
        flesh=vign('28232a','64433a','b88864',.49+.083*macro+.065*fine+wisps+.065*ridge+.14*inner*wrinkles)
        plate=vign('534134','a66e45','ddbb82',.48+.096*macro+.10*fine+.044*scabs+.035*grain+.029*sinew+.082*ridge)
        pale=clip(.53+.24*macro+.19*scabs-.24*edge_glaze)
        mineral=surface*smooth(.28+.52*band+.30*tipcolour+.12*macro+.1*fine)
        plate=mix(plate,vign('73614c','b9a17c','efdbbb',pale),mineral)
        plate=mix(plate,'594536',smooth(.7-.26*macro-.4*scabs)*.32)
        bright='f5d399'
        accent=clip(.18+.21*band+.89*flanks+.32*side2+.18*macro)
        spot=honey*surface*accent
        micro*=.46
        trench*=.59
        if variant in ('reef','shore'):
            # Bend the lines of calcification around the tube. Keep the exposed face of
            # each buttress porous. Taper broad plates into a field of separate scales.
            cover=clip(.95-.17*fine+.23*macro)
            ridge_lip=np.exp(-((path-1.10)/.52)**2)
            track=v*152.+np.sin(3*a+9*v)*.27+.042*macro
            if name=='body':
                track=t*56+np.sin(6*a+7*t)*.28+.063*fine
                track[:len(rr)]=track[:len(rr)]*zone[:len(rr)]+(1-zone[:len(rr)])*(rr*37+.21*np.sin(a[:len(rr)]*7)+.035*fine[:len(rr)])
            else:track=v*12+np.sin(4*a+5*v)*.45+.03*fine
            dome=clip(.5+.5*np.cos(T*track))**1.8
            keel=ridge_lip*surface*dome*cover
            bodygrey=vign('3e3531','7b6256','b29372',.43+.068*macro+.056*fine+wisps+.06*ridge+.09*inner*wrinkles)
            flame=vign('654832','b38358','dcc694',.44+.077*macro+.068*fine+.067*sinew+.026*grain+.125*ridge)
            plate=mix(flame,'d9c9ad',.38*band+.08*tipcolour+.12*grain)
            coat=surface*clip(.40+.32*band+.14*ridge+.12*macro+.18*tipcolour)
            flesh=bodygrey
            spot=clip(.75*spot+.71*keel)
            micro=tiny*(.16+.35*flanks+.18*band)*surface
            bright='f7dfb4'
            if variant=='shore':
                flesh=vign('291e22','613726','ad693e',.51+.068*macro+.049*fine+wisps+.09*ridge+.10*inner*wrinkles)
                plate=vign('4d3933','ad6934','efbd75',.54+.082*macro+.064*fine+.085*sinew+.09*ridge)
                plate=mix(plate,'e9c08f',.32*flanks+.12*grain)
                coat=surface*clip(.59+.22*band+.07*ridge+.17*macro+.22*tipcolour)
                spot=clip(1.0*spot+.12*honey+.12*micro)
                bright='ffe3ae'
    else:
        flesh=vign('2f2125','775347','b99971',.50+.097*macro+.045*fine+wisps+.14*ridge+.117*inner*wrinkles)
        plate=vign('654530','ac8557','efcd94',.545+.094*macro+.071*fine+.022*grain+.045*sinew)
        bright='fff0c8'
    albedo=mix(flesh,plate,.88*coat+.15*tipcolour)
    albedo=mix(albedo,bright,clip(1.04*spot+.74*micro)*(.77 if variant=='dusk' else .86))
    albedo*=((1.-.25*trench-.10*pore+.017*grain+.032*scabs)*(.69+.31*silt))[...,None]
    rough=clip(.655-.08*surface*flanks+.034*fine+.034*hair-.025*micro)
    ao=clip((.93+.055*ridge-.08*pore-.074*trench)*silt)
    relief=.23*coat+.16*surface*band+.065*macro+.033*fine+.024*grain+.030*hair+.061*sinew
    relief+=1.36*spot+.39*micro-.078*pore+.18*inner*wrinkles-.22*trench
    ht=cv.GaussianBlur(relief.astype('f'),(5,5),.87)
    if name=='body' and variant in ('reef','shore'):
        # Isotropic pores in the plane of the sole avoid polarlike stretching
        # of the texture on the steep sides of the five rays.
        n=len(rr)
        # Continue past the edge down the side with a separate arc-length term.
        extension=np.interp(v[:n],[0.,.025,.038,.052,.064,.075,.09],[.165,.105,.069,.042,.022,0.,0.])
        xx=((rr+extension)*np.cos(aa)[None,:]*640+514).astype('f')
        yy=((rr+extension)*np.sin(aa)[None,:]*640+514).astype('f')
        def direct(img):return cv.remap(img,xx,yy,cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT_101)
        tub,_,_=spots(1024,1024,14,73)
        grains=direct(rng.normal(size=(1024,1024)).astype('f'))
        pigment=direct(cv.resize(rng.standard_normal((54,54)).astype('f'),(1024,1024),interpolation=cv.INTER_CUBIC))
        dots=direct(tub)
        junction=(1.-smooth((v[:n]-.117)/.105))
        fan=vign('46342f','735343','c99261',.435+.077*pigment+.03*grains+.086*ridge[:n]+.12*surface[:n])
        if variant=='shore':
            fan=vign('43282a','6d3823','bc6e3b',.425+.094*pigment+.03*grains+.086*ridge[:n]+.12*surface[:n])
        fan=mix(fan,'e6c894',dots*(.56+.53*flanks[:n])+.11*surface[:n])
        albedo[:n]=mix(albedo[:n],fan,junction)
        relief[:n]=relief[:n]*(1-junction)+junction*(.75*dots+.08*pigment+.032*grains)
        spread=smooth((v[:n]-.095)/.11)*smooth((.343-v[:n])/.1)
        albedo[:n]=mix(albedo[:n],bright,spread*dots*.42)
    if name=='sheath' and variant in ('reef','shore'):
        ribs=smooth(.6+.42*np.cos(a*7+.87*v)-.29*macro)
        scales=clip(.74*honey+.41*tiny)*ribs*surface
        albedo=mix(albedo,bright,scales*.72)
        relief+=scales*.83
    stride=1.87 if variant in ('dusk','reef','shore') else 1.62
    normal=np.stack([(np.roll(ht,1,1)-np.roll(ht,-1,1))*stride,(np.roll(ht,1,0)-np.roll(ht,-1,0))*stride,np.ones_like(u)],-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    orm=np.stack([ao,rough,np.zeros_like(u)],-1)
    return [np.rint(x).clip(0,255).astype('uint8')for x in [albedo,(normal+1)*127.5,orm*255]]
def run(folder,variant,low):
    folder.mkdir(exist_ok=False)
    images=[np.zeros((2048,2048,3),dtype='uint8') for _ in range(3)]
    for idx,(name,(x,y,a,b)) in enumerate(old.ATLAS.items()):
        if name in ('body','sheath'):patches=layer(name,a-x-18,b-y-18,variant)
        else:patches=patch(name,a-x-18,b-y-18,idx)
        for img,tile in zip(images,patches):
            img[y:b,x:a]=np.pad(np.pad(tile,((0,0),(9,9),(0,0)),mode='wrap'),((9,9),(0,0),(0,0)),mode='edge')
    for img,name in zip(images,['Hide','Relief','ORM']):
        if low:
            img=cv.resize(img,(1024,1024),interpolation=cv.INTER_AREA)
            if name=='Relief':
                n=img.astype('f')-127.5
                img=np.clip(127.5+127.5*n/np.maximum(np.linalg.norm(n,axis=2,keepdims=True),.001),0,255).astype('uint8')
        ok,raw=cv.imencode('.png',img[::-1,:,::-1],[cv.IMWRITE_PNG_COMPRESSION,6])
        assert ok
        raw.tofile(folder/(name+'.png'))
if __name__=='__main__':run(Path(sys.argv[1])/sys.argv[2],sys.argv[3],'full' not in sys.argv)
