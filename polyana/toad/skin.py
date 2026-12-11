from form import *
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
import time
t=time.time()
rng=np.random.default_rng(413)
src=np.load(out/'base.npz')
V,F,N=src['V'],src['F'],src['N']
X,y,z=V.T;x=abs(X);nx,ny,nz=N.T
u,v,w=eye(x,y,z);dist=sqrt(u*u+v*v+w*w)
j=z-gape(x,y)
def noise(scale,coords=V,order=1):
    if np.isscalar(scale):scale=(scale,scale,scale)
    a=np.asarray(scale,'f')
    grid=rng.standard_normal(tuple(np.ceil([174,174,174]/a).astype(int)+3),dtype='f')
    return map_coordinates(grid,((coords+81)/a+1).T,order=order,mode='wrap',prefilter=False)*(1.73 if order==1 else 2.85)
def gauss(r):return exp(-r*r)
def mix(a,b,f):return a+(b-a)*f[:,None]
def rgb(*v):return (np.array(v,'f')/255)**2.2
def ellmask(c,r,X=x,Y=y,Z=z):
    return sqrt(((X-c[0])/r[0])**2+((Y-c[1])/r[1])**2+((Z-c[2])/r[2])**2)
# anatomical masks
leg=smooth((x-30)/9)*smooth((33-z)/8)
face=smooth((-y-29)/13)*smooth((z-23)/9)
chin=smooth((-y-23)/18)*smooth((34-x)/7)*smooth((-j+.44)/2.3)*(1-leg)
throat=smooth((-y-9)/20)*smooth((30-x)/6)*smooth((31-z)/7)
belly=mx(throat,mx(chin,smooth((17-z)/12)*smooth((41-x)/17)))
mouth=gauss(j/.61)*smooth((-y-29)/6)*smooth((x-y-50)/8)
nose=ellmask((10.6,-67,49.2),(1.62,1.87,1.42))
tymp=sqrt(((y+37.8)*.96)**2+((z-42.55)*1.13)**2)
ear=smooth((x-27)/4)*smooth((4.8-tymp)/1.45)
gland=ell(x,y,z,(31.3,-26.4,49.5),(18.1,8.35,8.1),(.24,1,-.29),2.38)
parot=smooth((1.1-gland)/1.4)*smooth((y+44)/4)
rim=smooth((10.3-dist)/2.15)
safe=smooth((dist-8.6)/2.2)*(1-mouth)*(1-.9*ear)*smooth((nose-.72)/.6)*smooth((z-.55)/3)
n1=noise(12,order=3);n2=noise(4.5,order=3);n3=noise(1.7);n4=noise(.72);n5=noise(.37)
# Dorsal and lateral islands, variable width bordering each pool.
warp=np.stack([noise(7,order=3),noise(7,order=3),noise(7,order=3)],1)
P=V+warp*1.52
broad=noise((8.9,10.5,7.8),P,3)
fine=noise(5.2,P,3)
field=broad+.42*fine+.23*n3+.09*n4+.035*n5+.63
def islands(lst):
    f=np.full(len(x),-3,'f')
    for c,r in lst:
        d=ellmask(c,r)
        f=mx(f,1-d)
    return f
nosepatch=islands([((5.65,-69,44.5),(4.65,5.3,6.35)),((16.4,-63.8,45.9),(5.4,5.4,7.7)),
    ((26.7,-53.5,42.4),(5.3,7.35,7)),((34,-40,42),(6,4.6,6.4)),
    ((7.5,-52,56),(11,10,7)),((1,-59,52),(5.3,6,6)),((23,-51,65),(11.9,14.4,5.67)),
    ((32.3,-29,52),(9.1,12.1,6.9)),((13,-38,55.8),(9.5,7.9,5.25))])
nosepatch=mx(nosepatch,.54-abs(dist-9.85)*.15-.23*smooth((v-2)/4))
bordernoise=.13*n2+.065*n3+.036*n4+.013*n5
headmix=smooth((-y-29)/11)*smooth((z-22)/12)*(1-leg)
field=field*(1-headmix)+(nosepatch+bordernoise)*headmix*3.35
limbs=islands([((49,-19,23.5),(14.9,8.7,11.3)),((46,-34,14.2),(12.1,6.6,10.1)),
((41,-48.9,6.9),(6.5,4.95,6.6)),((35,-23,34.8),(7.7,8.1,7.9)),((55,8,18),(14,10,14)),((55,29,17),(17,9.35,15)),((46,49,10),(13.6,9,13))])
a=leg*smooth((x-32)/9)
field=field*(1-a)+(limbs+bordernoise)*3.25*a
field-=smooth((8-z)/7)*.36
field=mx(field,(n2+.3*n3-1.42)*1.5)
field=mx(field,2*(.55-abs(x-10.6)/4.3-abs(y+66)/8-abs(z-50)/5+bordernoise))
field=mx(field,(.88-ellmask((32,-36,38),(4.1,5,6.3))+bordernoise)*3.2)
field+=.028*face
field-=.25*gauss((y+64)/7)*gauss((z-48)/9)
field-=.42*gauss((y+52)/7)*gauss((z-62)/2.45)
field-=.25*gauss((z-61)/2.1)*gauss((y+54)/7)
field-=.5*smooth((7-z)/6)

# Secondary flecks
field=mx(field,(n3+.41*n4-1.82)*.85)
dark=smooth((field+.12)/.245)*(1-belly)
edge=gauss((field-.08)/.25)
tint=sat(.49+.105*n1+.125*n2+.083*n3+.1*n4+.095*n5+.11*nz)
light=mix(rgb(121,108,66),rgb(210,205,156),tint)
moss=mix(rgb(15,18,14),rgb(71,79,43),sat(tint-.12+.093*n2+.13*n5-.39*edge))
light=mix(light,rgb(218,210,187),sat(.07+.73*belly+.16*leg+.09*face+.12*n4))
light*=1-(.24*gauss((field+.12)/.21)*(1-belly))[:,None]
color=mix(light,moss,dark)
color*=1-(.41*smooth((5-z)/5)+.22*parot)[:,None]
color=mix(color,rgb(93,78,56),belly*smooth((n3+.4*n4-1.58)/.89)*.74)
color=mix(color,rgb(58,52,34),sat(rim*.76))
color=mix(color,rgb(19,13,9),sat(mouth*.95+smooth((1.03-nose)/.37)))
color=mix(color,rgb(117,100,58),ear*.35)
print('pigment',time.time()-t,flush=True)
# Clusters of skin tubercles. Blend broad pads and sharper, off-centre keratin tips.
height=np.zeros(len(V),'f')
dorsal=smooth((nz+.56)/1.05)*smooth((y+46)/23)*smooth((z-4)/13)
weight=sat(dorsal*(1-.83*parot)*(1-.74*face)+.46*leg*smooth((z-6)/12))
def bumps(count,r0,r1,amount,mask):
    global height,color
    cand=rng.choice(len(V),count,replace=False,p=mask/mask.sum())
    radii=rng.uniform(r0,r1,count).astype('f')
    variability=rng.uniform(.52,1.11,count).astype('f')
    tree=cKDTree(V[cand])
    d,idx=tree.query(V,k=2,distance_upper_bound=1.35*r1,workers=6)
    idx=mn(idx,count-1);d=d.astype('f')/radii[idx];d=mn(d,3)
    d*=1+.044*n4[:,None]+.025*n5[:,None]
    profile=( .86*exp(-2.45*d**2)+.14*exp(-13*d**2)-.08*gauss((d-.96)/.18))
    hump=(profile*radii[idx]*variability[idx]).max(axis=1)
    height+=amount*hump
    toast=rng.random(count).astype('f')
    top=(exp(-5*d*d)*toast[idx]).max(1)*safe
    color=mix(color,rgb(194,130,57),top**2*.64)
    color*=1+(.11*profile.max(1)-.2*gauss((d.min(1)-.93)/.22))[:,None]*safe[:,None]
bumps(405,1.55,3.54,.372,safe*weight*(.5+dark))
bumps(1700,.82,1.68,.334,safe*(.11+weight)*(1-.6*parot))
bumps(6800,.41,.88,.235,safe*(.2+weight+.26*belly))
height+=.275*n1+.122*n2+.083*n3+.041*n4+.018*n5
height*=1-.46*face-.28*parot-.22*throat
height-=parot*.19*smooth((n4-.3)/1.6)
# Throat pleats, wrist wrinkles, lateral furrow
g=z-.21*(y+57)+.0045*x*x+.2*n2+.09*n3
height+=throat*( .23*np.sin(g*1.67+.1*x)*gauss((g-24)/4)+.14*np.sin(g*3.2+.22*x)*gauss((g-29)/4))
height+=leg*(.225*np.sin(y*2.7+.51*z+.3*x+.29*n3)*gauss((y+43)/3.7)+.18*np.sin(y*3-.4*x)*gauss((y+19)/4))
height+=.49*gauss((z+.23*y-42+.41*n2)/1.45)*smooth((x-31)/6)*gauss((y-1)/27)
height-=.48*gauss((z+.23*y-39.5+.51*n2)/.85)*smooth((x-31)/6)*gauss((y-1)/26)
V=V+N*(height*safe)[:,None]
# Stagger the wrists and turn the snout slightly
V[:,1]+=2.55*np.sign(X)*smooth((x-23)/17)*smooth((-y-21)/26)*smooth((26-z)/19)
V[:,0]+=.058*(y+28)*smooth((-y-23)/26)*smooth((z-10)/20)
# Settle the toe pads with a continuous compression at contact
Z=V[:,2]
V[:,2]=Z*smooth((Z-.23)/.83)

np.savez(out/'skin.npz',V=V,F=F,C=color)
print('sculpt',time.time()-t,V.min(0),V.max(0),flush=True)

