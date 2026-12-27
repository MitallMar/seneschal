"""Shadowed eye cups, paired mouth parts, tucked abdominal shield."""
from stone import *

def face(s):
    def oval(name,mat,c,r,*a,**kw):
        s.oval(name,'body',mat,c,r,*a,**kw)
    def tube(name,mat,a,b,profile,*args,**kw):
        s.shaft(name,'body',mat,V(*a),V(*b),profile,*args,**kw)
    oval('Thorax','dark',V(0,-2,198),V(337,268,85),22,10,p=.73,grain=.021,weight=.69)
    for i in range(6):
        w=171-10*(i-2)**2
        y=-178+71*i
        oval('Sternite.'+str(i),'belly',V(0,y,126+3*(i-2)**2),V(w,50,27),12,5,p=.59,
             grain=.029,smooth=.52,weight=.65)
    # Abdominal flap and overlapping hind scutes
    tube('Telson','plate',(0,213,122),(0,295,263),[(.11,44,21),(.39,88,31),(.74,110,30),(.92,98,19)],
         12,p=.63,up=Y,rough=.045,smooth=.32)
    for i,side in [(-1,'R'),(1,'L')]:
        u=V(.968,.25*i,0)
        f=V(.25*i,-.968,0)
        for j in range(3):
            oval('Gill.'+side+str(j),'scute',V(i*(112+63*j),232-28*j,199+9*j),V(58,56,60),
                 10,6,p=.64,grain=.05,smooth=.36,weight=.79)
        for j in range(4):
            oval('Socket.'+side+str(j),'hide',s.head['merus.'+side+str(j+1)],V(64,54,55),
                 10,6,p=.92,grain=.04,weight=.62)
        # Cheek plates extend around the eye, not through the cornea.
        axes=[u,-f,Z]
        oval('Temple.'+side,'plate',V(i*163,-256,228),V(47,57,51),11,7,p=.66,axes=axes,grain=.05,smooth=.37)
        oval('Cheek.'+side,'scute',V(i*99,-290,190),V(49,44,32),12,6,p=.65,axes=axes,grain=.058,smooth=.43)
        center=V(i*101,-288,231)
        # Look slightly outwards and up at the viewer.
        look=unit(f+.23*Z)
        up=unit(np.cross(look,u))
        axes=[u,-look,up]
        oval('Orbit.'+side,'dark',center,V(44,34,41),16,9,axes=axes,p=.81,smooth=.86)
        eye=center+look*19
        oval('Eye.'+side,'eye',eye,V(25,21,23),20,12,axes=axes,smooth=1.,weight=1.48)
        pupil=eye+look*18
        oval('Iris.'+side,'iris',pupil,V(14.5,5.4,13.4),20,9,axes=axes,smooth=1.,weight=1.6)
        oval('Pupil.'+side,'pupil',pupil+look*3.4+up*2,V(11.3,3.8,11.1),16,10,axes=axes,weight=1.58,smooth=1.)
        oval('Reflex.'+side,'glint',pupil+look*5.1+up*7-4*u,V(3.35,1.9,2.94),
             10,6,axes=axes,smooth=1.,weight=1.7)
        for j in (0,1):
            # Two crescent lids follow the eye instead of a mechanical annulus.
            rings=[]
            for theta in np.linspace(-1.43,1.43,12):
                d=(1 if j else -1)*math.cos(theta)*up+math.sin(theta)*u
                base=eye+d*28+look*(7+5*math.cos(theta))
                if j:base+=up*math.cos(theta)*(-10+8*i*math.sin(theta))+look*6
                r=4.6+(6.4 if j else 3.8)*math.cos(theta)
                rings.append(base+polar(8,.91)@np.array([d*r,look*r*1.35]))
            s.loft('Lid.'+side+str(j),'body','lid',eye-31*u+3*look,rings,eye+31*u+3*look,
                   weight=1.19,smooth=.75)
        # Segmented mouth. Dark breathing slit and ridged maxillae.
        oval('Root.'+side,'lip',V(51*i,-280,186),V(39,44,53),12,7,p=.71,grain=.04,smooth=.48)
        tube('Jaw.'+side,'plate',(103*i,-264,198),(13*i,-341,149),
             [(.16,24,28),(.42,26,28,2*i,-7),(.7,21,20,1*i,-6),(.88,14,13)],
             n=10,p=.68,rough=.075,smooth=.48)
        tube('Maxilla.'+side,'horn',(67*i,-297,204),(9*i,-354,174),
             [(.16,16,19),(.5,15,16,-7*i,-5),(.72,11,12,-5*i,-4),(.93,5,7)],
             n=9,p=.68,rough=.04,smooth=.52)
        tube('Palp.'+side,'scute',(53*i,-292,181),(77*i,-347,163),
             [(.18,13,13),(.44,13,11,2*i,4),(.8,8,10,3*i,4)],n=8,p=.7,rough=.045)
        tube('Barb.'+side,'claw',(73*i,-337,168),(54*i,-368,145),
             [(.19,9,10),(.45,8,7,-7*i,1),(.78,4,5,-4*i,-2)],n=8)
    oval('Mouth','dark',V(0,-298,172),V(62,41,37),14,7,p=.67)
    tube('Bridge','scute',(0,-270,233),(0,-357,194),
         [(.21,51,43),(.49,55,42),(.76,48,31,0,4),(.95,40,18,0,7)],
         n=13,p=.48,rough=.052,smooth=.32)
    tube('Brow','plate',(0,-260,259),(0,-344,236),
         [(.1,75,31),(.44,80,30,0,4),(.84,55,23,0,-1),(.944,31,13)],
         n=12,p=.6,rough=.05,smooth=.43)
