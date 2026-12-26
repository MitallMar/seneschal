"""Old Yard. Metric coordinates, +Z up, front faces -Y. Build Sculta parts in batches."""
from pathlib import Path
import math, json, random, sys, struct, subprocess
from math import sin,cos,pi,hypot,atan2,degrees
root=Path(sys.argv[1] if len(sys.argv)>1 else 'C:/Polyana/Dolya/art/OldYard01')
base=root/'source'
base.mkdir(parents=True,exist_ok=True)
cli='C:/Polyana/Tools/Sculta/0.5.1/sculta.exe'
r=random.uniform
pick=random.choice
def layer(name):
    global part
    part=name
def vec(*a):
    return '('+','.join(f'{v:.6f}' for v in a)+')'
def add(k,s,x=0,y=0,z=0,rot=(0,0,0),grain=None,t=1):
    if any(rot):s+=' | rot'+vec(*rot)
    if x or y or z:s+=' | move'+vec(x,y,z)
    idx=len(rows)
    rows.append(f'p{idx} = {s} | flat()')
    meta.append([part,k,grain,t])
def box(k,x,y,z,w,d,h,bev=0,rot=(0,0,0),t=1):
    assert min(w,d,h)>0
    s='box'+vec(w,d,h)
    if bev:s+=f' | bevel(all,{min(bev,.32*min(w,d,h)):.6f},1)'
    axis=max(range(3),key=[w,d,h].__getitem__)
    add(k,s,x,y,z,rot,[axis,*rot],t)
def cyl(k,x,y,z,rad,h,n=12,rot=(0,0,0),t=1):
    add(k,f'cyl({rad:.6f},{h:.6f},segs={n},z0={-h/2:.6f})',x,y,z,rot,[2,*rot],t)
def beam(k,a,b,w,d=None,bev=.009,t=1):
    dx,dy,dz=[v-u for u,v in zip(a,b)]
    box(k,*[(u+v)/2 for u,v in zip(a,b)],w,d or w,hypot(dx,dy,dz),bev,(0,degrees(atan2(hypot(dx,dy),dz)),degrees(atan2(dy,dx))),t)
def loop(w,d):
    return '['+','.join(vec(a*w/2,b*d/2) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)])+']'
def taper(k,x,y,z,w,d,w1,d1,h,t=1):
    add(k,f'loft([(0,{loop(w,d)}),({h},{loop(w1,d1)})])',x,y,z,t=t)
def arch(k,x,y,z,w,d,h,openings):
    s=f'box({w},{d},{h}) | move(0,0,{h/2})'
    for m,R,j in openings:
        s+=f' | cut(box({2*R},{d+1},{j+.2}) | move({m},0,{j/2-.1})) | cut(cyl({R},{d+1},segs=24,z0={-(d+1)/2}) | rot(90,0,0) | move({m},0,{j}))'
    add(k,s,x,y,z)
def surround(x,y,z,rad,b,mat='cut'):
    n=13
    for j in range(n):
        a=(j+.5)*pi/n; R=rad+b*.48
        box(mat,x+R*cos(a),y,z+R*sin(a),b*(1.16 if j==n//2 else 1),.23,R*pi/n*.97,.018,(0,-degrees(a),0),r(.69,1.08))
def post(x,y,z,h,w=.24,k='oak'):
    box(k,x,y,z+h*.5,w,w,h,.014,t=r(.76,1.15))
    box('iron',x,y,z+.23,w+.018,w+.018,.078,.004)
    box('iron',x,y,z+h-.29,w+.018,w+.018,.07,.004)
def lean(x,y,z,w,d,slope,k='boards'):
    # z is the height at the middle of the roof
    a=atan2(slope,1)
    box('oak',x,y,z-.09,w,d/cos(a),.12,.01,(degrees(a),0,0))
    n=round(w/.275)
    for i in range(n):
        box(k,x+w*((i+.5)/n-.5),y,z+r(-.012,.012),w/n-.006,d/cos(a)+r(-.07,.06),.076,.007,(degrees(a),0,r(-.25,.25)),r(.7,1.07))
    for Y in [y-d*.48,y+d*.46]:box('oak',x,Y,z+(Y-y)*slope-.16,w+.08,.14,.18,.012)
def roof(x,y,z,w,d,h,mat='shingle',gable='planks',orient=0,detail=True):
    # Local X along ridge. Shingles overlap courses and vary at their tails.
    def pt(X,Y,Z):return (x+X*cos(orient)-Y*sin(orient),y+X*sin(orient)+Y*cos(orient),Z)
    def plank(k,X,Y,Z,W,D,H,angle=0,t=1,b=.008):
        box(k,*pt(X,Y,Z),W,D,H,b,(angle,0,degrees(orient)),t)
    a=atan2(h,d/2)
    L=hypot(h,d/2)
    for end in [-1,1]:
        X=end*(w/2-.54)
        for i in range(2 if detail else 1):
            if i==0:
                # triangle with very narrow ridge
                k=1 if orient==0 else 0
                taper(gable,*pt(X,0,z-.27),*( (.15,d-.68,.15,.035) if k else (d-.68,.15,.035,.15)),h+.22)
            else:
                for j in range(1,int(d/.61)):
                    v=.31*j
                    if v>d/2-.47:break
                    H=h*(1-2*v/d)
                    for side in [-1,1]:
                        plank('boards',X+end*.092,side*v,z+H/2-.15,.088,.302,H+.1,t=r(.7,1.2))
                plank('oak',X+end*.13,0,z+h*.45,.19,.22,h+.26)
                plank('oak',X+end*.145,0,z-.12,.235,d-.36,.23)
                for side in [-1,1]:
                    beam('oak',pt(X+end*.17,side*.08,z+.02),pt(X+end*.17,side*d*.215,z+h*.54),.149)
        for side in [-1,1]:
            j=end*(w/2-.02)
            beam('brown',pt(j,0,z+h+.045),pt(j,side*(d/2+.11),z-.045),.146,.23,.012)
    for s in [-1,1]:
        angle=-s*degrees(a)
        if part=='Roof' and s<0:
            plank('oak',0,-d*.13,z+h*.735-.118,w-.1,L*.54,.135,angle)
            layer('Patch')
            plank('oak',0,-d*.38,z+h*.24-.114,w-.1,L*.49,.135,angle)
            layer('Roof')
        else:plank('oak',0,s*d/4,z+h/2-.114,w-.1,L+.08,.135,angle)
        plank('oak',0,s*(d/2-.12),z-.17,w,.16,.22)
        for i in range(int(w/.84)+1):
            X=(i/int(w/.84)-.5)*(w-.51)
            beam('oak',pt(X,0,z+h-.28),pt(X,s*(d/2-.02),z-.25),.119,.174)
        count=round(L/(.39 if mat=='tile' else .43))
        for i in range(count):
            if s==-1 and i<count*.5 and part=='Roof': layer('Patch')
            n=round(w/(.28 if mat=='tile' else .255))+(i%2)
            for j in range(n):
                u=(j+.5+(.365 if i%2 else 0)+r(-.033,.033))/n-.5
                q=(i+.5)*L/count+r(-.029,.025)
                X=u*(w-.12)
                Y=s*(d/2-q*cos(a))
                Z=z+q*sin(a)+r(-.009,.008)+.045
                tone=(.65+.35*i/count)*r(.61,1.26)
                plank(mat,X,Y,Z,(w-.12)/n-.005,L/count+.148,.061,angle+s*5.9,tone,0)
                if part=='Patch' and ((abs(X-1.6)+abs(i-1.7)*.56>2.65 and r(0,1)<.82) or (X>3.32 and r(0,1)<.62)):
                    layer('Ruin')
                    plank(mat,X,Y,Z+r(-.06,.02),(w-.12)/n-.008,L/count+.112,.071,angle+s*r(1,11),tone*.6,0)
                    layer('Patch')
            if part=='Patch':layer('Roof')
    plank('brown',0,0,z+h+.09,w+.17,.26,.23)
    for j in [-1,1]:plank('iron',j*(w/2-.43),0,z+h+.09,.127,.281,.245)
def door(x,y,z,w=1.32,h=2.28,side=-1):
    box('shadow',x,y,z+h/2,w+.14,.12,h+.04)
    for j in range(7):
        box('brown',x+(j-3)*w/7,y+side*.083,z+h*.5,w/7-.009,.09,h-.035,.008,t=r(.7,1.11))
    for s in [-1,1]:
        box('oak',x+s*(w/2+.072),y+side*.096,z+h/2,.154,.2,h+.14,.014)
        for f in (.24,.77):
            box('iron',x+s*w*.31,y+side*.144,z+h*f,w*.37,.05,.082,.008)
    box('oak',x,y+side*.1,z+h+.089,w+.64,.28,.213,.019)
    box('cut',x,y+side*.28,z+.04,w+.3,.71,.12,.021)
    for i in range(2):cyl('iron',x+.19,y+side*.201,z+1.09,.076-i*.046,.091,10,(90,0,0))
def window(x,y,z,w=1.05,h=1.3,side=-1,turn=False,lit=True,shutters=True):
    def b(k,X,Y,Z,W,D,H,t=1):
        if turn:box(k,x+side*Y,y+X,z+Z,D,W,H,.009,t=t)
        else:box(k,x+X,y+side*Y,z+Z,W,D,H,.009,t=t)
    b('shadow',0,.05,0,w+.14,.105,h+.13)
    for i in [-1,1]:
        b('oak',i*(w/2+.02),.109,0,.098,.16,h+.24)
        b('oak',0,.127,i*h/2,w+.31,.235,.115)
        for j in [-1,1]:b('glass' if lit else 'shadow',w*.22*i,.11,h*.227*j,w*.402,.026,h*.417,r(.5,1.06))
        if h>1.1:
            b('iron',i*w*.22,.147,0,.022,.028,h*.966)
            b('iron',0,.149,i*h*.232,w,.026,.026)
        if shutters:
            for j in range(3):b('faded',i*(w/2+.18+w*j*.15),.104,0,w*.15-.011,.105,h-.04,r(.75,1.14))
            for j in [-1,1]:b('iron',i*(w*.65+.15),.171,j*h*.281,w*.45,.042,.063)
    b('brown',0,.142,0,.055,.084,h)
    b('brown',0,.143,0,w,.085,.061)
    b('cut',0,.188,-h*.5-.092,w+.49,.36,.115)
def barrel(x,y,z,R=.39,H=1):
    def ring(r):return '['+','.join(vec(r*cos(i*pi/7),r*sin(i*pi/7)) for i in range(14))+']'
    add('brown',f'loft([(0,{ring(.84*R)}),({H*.48},{ring(R)}),({H},{ring(.84*R)})])',x,y,z)
    for u in [.1,.35,.77,.94]:cyl('iron',x,y,z+u*H,R*(1.026-abs(u-.48)*.3),.062,14)
    cyl('oak',x,y,z+H,.81*R,.027,14)
def crate(x,y,z,w=1,d=.75,h=.7):
    box('boards',x,y,z+h/2,w,d,h,.018)
    for s in [-1,1]:
        for q in [-1,1]:
            box('oak',x+s*(w/2-.054),y+q*d/2,z+h/2,.104,.09,h,.007)
            box('brown',x,y+s*d/2,z+h/2+q*(h/2-.038),w+.025,.111,.075,.006)
        beam('brown',(x-w*.44,y+s*(d/2+.027),z+.04),(x+w*.44,y+s*(d/2+.027),z+h-.04),.086,.072)
def lamp(x,y,z):
    box('iron',x,y+.16,z+.33,.046,.53,.056)
    box('ember',x,y,z,.22,.21,.33,.02)
    for i in [-1,1]:
        box('iron',x,y,z+i*.189,.304,.3,.089,.009)
        for j in [-1,1]:box('iron',x+i*.11,y+j*.105,z,.029,.03,.35)
    taper('iron',x,y,z+.23,.32,.32,.1,.1,.114)
def chimney(x,y,z,w,d,h,k='brick'):
    taper(k,x,y,z,w,d,w*.74,d*.77,h)
    for g,s in [(.22,.85),(.64,.8),(.925,.81),(.99,.88)]:
        box('smoke' if g>.7 else 'cut',x,y,z+h*g,w*s+.14,d*s+.14,.163,.025)
    box('shadow',x,y,z+h+.055,w*.58,d*.55,.08)
def foundation(w,d,h):
    layer('Foot')
    box('rough',0,0,h/2,w,d,h,.035)
    box('cut',0,0,h-.09,w+.14,d+.14,.177,.024)
    for i in [-1,1]:
        for j in [-1,1]:
            box('cut',i*(w/2-.21),j*(d/2-.21),h/2,.54,.52,h,.034,t=r(.65,.94))
def bundle(x,y,z,w=.85):
    box('bale',x,y,z+.28,w,.72,.56,.14,rot=(0,0,2.1))
    for a in [-1,1]:box('cord',x+a*w*.27,y,z+.285,.039,.738,.582,.012,rot=(0,0,2))
def forge():
    foundation(9.4,6.1,.24)
    layer('Frame')
    for s in [-1,1]:
        for x in [-4.47,-.02,4.47]:
            post(x,s*2.85,.24,3.32,.292)
            for i in [-1,1]:
                if abs(x+i*1.03)<4.58:
                    beam('oak',(x,s*2.85,2.38),(x+i*.99,s*2.85,3.39),.171)
        box('oak',0,s*2.86,3.47,9.43,.31,.265,.01)
    for x in [-4.47,-.02,4.47]:box('oak',x,0,3.43,.23,6,.24,.011)
    layer('Truss')
    for x in [-4.48,-2.16,.06,2.29,4.47]:
        for s in [-1,1]:beam('oak',(x,0,5.43),(x,3*s,3.43),.166)
    box('oak',0,0,5.34,9.29,.19,.208)
    box('rough',0,2.879,1.87,9.27,.295,3.32)
    for s in [-1,1]:
        box('rough',s*4.48,.06,1.69,.294,5.63,2.98)
        window(s*4.65,.43,2.14,.91,.94,s,True,False,False)
        window(2.07*s,3.027,1.99,1.18,.81,1,lit=False)
    layer('Hearth')
    box('brick',-2.27,.27,.68,2.77,2.12,.91,.05)
    arch('smoke',-2.27,-.286,1.1,2.67,1.27,1.81,[(0,.87,.61)])
    box('smoke',-2.27,.795,2,2.64,.94,1.8,.028)
    surround(-2.27,-.962,1.71,.868,.256,'brick')
    box('iron',-2.27,-.51,1.117,2.61,1.41,.138,.04)
    box('cut',-2.27,.151,2.88,2.89,2.57,.23,.041,t=.55)
    layer('Stack')
    taper('smoke',-2.27,.12,2.94,2.77,2.48,1.39,1.31,1.69)
    chimney(-2.27,.12,4.55,1.38,1.27,3.69,'rough')
    layer('Roof')
    roof(0,0,3.32,10.48,7.36,2.49)
    layer('Slats')
    for i in range(10):
        box('oak',0,-3.5+i*.38,3.372+i*.256,9.94,.09,.09)
    for j in [-3.35,.95]:
        post(j,-3.87,0,3.24,.127)
        beam('boards',(j,-3.86,2.64),(j,-2.87,2.65),.11)
    for i in range(4):box('boards',-1.2,-3.7+.23*i,2.74,4.57,.222,.08)
    for x in [-.27,.27]:
        beam('boards',(x,-4.97,0),(x,-3.23,3.54),.083)
    for j in range(11):box('boards',0,-4.85+.14*j,.23+.291*j,.69,.08,.095)
    layer('Closed')
    for j in range(14):box('boards',2.296+j*.147,-2.817,1.8,.14,.12,3.14,.008,t=r(.55,1.15))
    for j in [.48,1.41,2.94]:box('oak',3.24,-2.899,j,2.36,.1,.132)
    window(3.43,-2.93,2.045,.92,.674,-1,lit=False,shutters=False)
    layer('Fire')
    for i in range(3):
        beam('iron',(-1.68+.21*i,-1.778,1.153+i*.038),(-2.18+.14*i,-.41,1.338),.043)
        beam('ember',(-2.18+.14*i,-.41,1.338),(-2.25+.14*i,-.239,1.391),.045)
    for i in range(190):
        x=r(-3.073,-1.501);y=r(-1.06,.18)
        t=max(0,1-hypot(x+2.271,y+.376)/.83)
        heat=r(0,.82)+t
        cyl('coal' if heat<.72 else ('fire' if heat>1.246 else 'ember'),x,y,1.182+t*.242+r(-.023,.047),r(.044,.109),r(.042,.132),7,(r(-26,26),r(-28,29),r(0,90)))
    layer('Tools')
    # Anvil, quench vat, smith's rack
    cyl('oak',-1.68,-2.84,.564,.394,.66,11)
    for z in [.37,.77]:cyl('iron',-1.68,-2.84,z,.413,.076,12)
    box('iron',-1.68,-2.84,.921,.72,.44,.114,.019)
    taper('iron',-1.68,-2.84,.958,.54,.36,.33,.16,.22)
    box('iron',-1.68,-2.84,1.2,.82,.313,.145,.028)
    add('iron','cone(0.167,0.024,0.48,segs=10,z0=0)',-2.043,-2.84,1.196,(0,-90,0))
    for i in range(5):box('brown',-3.85,-3.82,.095+i*.139,1.93,.84,.141,.02)
    box('iron',-3.85,-3.82,.694,1.88,.811,.031)
    for s in [-1,1]:
        box('oak',-3.85,-3.82+s*.4,.66,2,.095,.193,.013)
        box('iron',-3.85+s*.68,-3.82,.38,.081,.876,.74,.009)
        box('oak',-3.85+s*.95,-3.82,.664,.12,.87,.18,.012)
    for i in range(8):
        x=.55+i*.166
        beam('iron',(x,-2.95,.251),(x+r(-.18,.18),-2.71,r(1.77,2.47)),.046)
    for i in [.73,1.42]:box('oak',1.14,-2.93,i,1.69,.12,.098)
    for x in [.37,1.91]:box('brown',x,-2.923,1.02,.148,.156,1.57)
    lamp(-.09,-3.21,2.26)
    barrel(-4.81,-2.76,.01)
    layer('Repair')
    lean(6.34,0,2.82,3.94,5.49,.18)
    for y in [-2.42,2.42]:
        post(8.02,y,0,2.65+y*.18,.196)
        beam('oak',(8.02,y,1.87+y*.18),(7.22,y,2.68+y*.18),.107)
    box('brown',6.26,2.466,1.57,3.55,.18,3.1)
    for y in [-2.44,2.48]:
        box('brown',6.279,y,2.635+y*.18,3.791,.142,.206,.014)
    for i in range(6):
        X=5.1+i*.429
        box('brown',X,0,2.636,.094,5.51,.118,.007,(10.2,0,0))
    layer('Fuel')
    for i in range(25):
        cyl('oak',4.99+i%6*.453,1.67,.218+floor(i/6)*.407,.205,r(1.13,1.51),9,(90,0,r(-4,4)),r(.62,1.3))
    layer('Mill')
    for x in [5.51,6.49]:
        for y in [-.56,-1.35]:beam('brown',(x,y,0),(x,-.934,.89),.132)
    cyl('cut',6,-.94,.924,.652,.48,22,(0,90,0),.7)
    cyl('iron',6,-.94,.924,.08,1.58,10,(0,90,0))
    box('iron',6.795,-.94,.731,.08,.07,.45)
    cyl('brown',6.98,-.94,.546,.047,.398,9,(0,90,0))
    layer('Temper')
    # Short side furnace built outside the main hall, different section and firing height.
    box('brick',-5.64,.61,.618,2.06,2.27,1.236,.051)
    box('iron',-5.64,.61,1.24,2.13,2.33,.111,.025)
    taper('brick',-5.64,.61,1.275,2.06,2.26,1.46,1.59,.78)
    taper('iron',-5.64,.61,2.043,1.65,1.76,.52,.57,.72)
    cyl('rust',-5.64,.61,3.7,.255,1.97,12)
    for z in [2.83,3.67,4.64]:cyl('iron',-5.64,.61,z,.284,.121)
    box('iron',-5.64,-.56,.761,1.04,.156,.69,.027)
    layer('Stoke')
    for j in range(6):box('ember',-6.005+j*.15,-.652,.759,.044,.024,.293)
    crate(-5.84,2.57,0)
    layer('Ruin')
    for j in range(3):
        box('boards',1.112,-3.006-j*.027,.61+.681*j,2.369,.122,.289,.009,(0,r(-12,10),0),.52)
    for j in range(5):box('boards',r(.27,2.76),r(-4.55,-3.38),.064+.026*j,r(1.12,2.87),.176,.108,.011,(0,0,r(-47,47)),.47)
    for j in range(4):
        box('boards',-2.17,-3.071-j*.014,.72+.59*j,4.76,.134,.228,.012,(0,r(-7,7),0),.56)
    for j in range(6):
        beam('brown',(-4.51+1.67*j,-3.81,3.02),(-4.51+1.67*j,0,5.66),.14)
    for i in range(9):box('shingle',r(.45,3.52),r(-5.96,-3.35),.043+r(.013,.074),.23,.56,.052,0,(0,r(-15,12),r(-57,57)),.6)
    for j in range(14):box('coal',r(-3.91,-.56),r(-4.45,-3.34),.074,r(.16,.42),r(.12,.25),r(.11,.23),.038,(0,0,r(-35,35)))
def inn():
    foundation(11.13,7.23,.38)
    layer('Lower')
    box('mason',0,0,1.81,11,7.1,2.966,.028)
    for s in [-1,1]:
        for f in [-1,1]:
            for i in range(8):
                box('cut',s*5.31,f*3.351,.568+.35*i,.59+(.18 if i%2 else 0),.59+(0 if i%2 else .17),.339,.023,t=r(.64,1.15))
        for y in [-1.76,1.57]:window(s*5.52,y,1.82,1.11,1.32,s,True,y<0)
    for x in [-3.91,-.8,1.24]:window(x,-3.56,1.74,1.03,1.19,-1,lit=x<0,shutters=x<0)
    for x in [-3,2.94]:window(x,3.55,1.76,1.3,1.08,1,lit=False)
    door(3.62,-3.565,.38,1.61,2.38)
    door(-.31,3.56,.38,1.46,2.32,1)
    for s,X in [(-1,3.62),(1,-.31)]:
        for i in range(3):box('cut',X,s*(4.08+.371*i),.175-i*.061,2.64+.135*i,.42,.35-i*.122,.026)
    for i in range(15):
        x=-5.48+.783*i
        box('brown',x,0,3.19,.224,8.35,.245,.019)
    for s in [-1,1]:box('oak',0,s*3.66,3.01,11.38,.29,.238,.013)
    layer('Upper')
    box('lime',0,0,4.87,11.65,7.83,3.135,.015)
    for s in [-1,1]:
        for z in [3.427,4.182,6.21]:
            box('oak',0,s*3.942,z,11.91,.182,.197,.012)
            box('oak',s*5.846,0,z,.182,7.9,.197,.012)
        for i in range(7):
            x=-5.76+i*1.92
            box('oak',x,s*3.94,4.852,.191,.19,2.97,.012)
            if i in (0,5) or (s==1 and i==2):
                beam('brown',(x,s*3.943,4.25 if i==0 else 6.16),(x+1.91,s*3.943,6.16 if i==0 else 4.25),.138)
        for i in range(5):box('oak',s*5.846,-3.84+1.92*i,4.86,.19,.199,2.98,.013)
        for i in [-1,1]:
            beam('brown',(s*5.846,i*3.71,4.19),(s*5.846,i*2.03,6.17),.149)
            window(5.844*s,.95*i,5.08,.96,1.345,s,True,lit=i<0,shutters=False)
    for x in [-.96,2.88,-2.88,.96]:
        if x!=-2.88:window(x,-3.95,5.12,.978,1.31,shutters=False,lit=x<2.8)
        window(x,3.95,5.09,.92,1.29,1,lit=x>2,shutters=False)
    door(-2.87,-3.964,3.354,1.27,2.38)
    layer('Gallery')
    for j in range(7):box('boards',-1.11,-4.062-.228*j,3.279,5.99,.224,.141,.009,t=r(.7,1.11))
    for X in [-3.97,-1.15,1.77]:
        post(X,-5.35,.04,3.22,.215)
        box('oak',X,-4.66,3.107,.203,1.93,.222,.016)
        for s in [-1,1]:
            if abs(X+1.11+s*.69)<3:beam('oak',(X,-5.352,2.29),(X+s*.78,-5.352,3.11),.144)
        post(X,-5.35,3.34,2.41,.148)
    box('oak',-1.09,-5.36,3.032,6.123,.266,.245,.016)
    lamp(-3.92,-5.538,2.351)
    for x in [-3.9,-1.15,1.73]:
        for Z in [2.67,3.224]:box('iron',x,-5.366,Z,.272,.297,.096,.008)
    for z in [3.496,4.321]:
        box('brown',-1.1,-5.38,z,5.99,.12,.138,.011)
        box('brown',1.81,-4.71,z,.125,1.35,.129,.011)
    for i in range(18):box('boards',-3.84+i*.324,-5.38,3.89,.145,.076,.835,.011,t=r(.68,1.12))
    lean(-1.07,-4.867,5.947,6.52,2.28,.315)
    for i in range(17):
        X=-8.971+i*.29;z=(i+1)*3.35/17
        box('brown',X,-4.69,z-.07,.337,1.474,.136,.013)
        if i%4==0:
            box('oak',X,-5.376,z+.41,.119,.116,1.082,.011)
            if i:box('oak',X,-4.013,z+.41,.119,.116,1.082,.011)
    for y in [-5.339,-4.053]:
        beam('oak',(-9.129,y,.069),(-4.04,y,3.373),.201,.156)
        beam('brown',(-9.07,y,1.129),(-4.006,y,4.486),.142,.132)
    for y in [-5.335,-4.054]:post(-6.19,y,0,1.84,.165)
    for j in range(6):
        cyl('iron',-3.719+j*1.024,-5.514,3.063,.043,.076,8,(90,0,0))
    layer('Sign')
    for x in [2.4,4.88]:post(x,-4.94,.0,2.8,.173)
    lean(3.64,-4.329,3.07,3.083,1.931,.34,'brown')
    lamp(2.42,-5.16,2.21);lamp(4.883,-5.174,2.192)
    box('iron',5.31,-4.776,3.946,.105,2.248,.132,.007)
    beam('iron',(5.31,-3.936,3.252),(5.31,-5.04,3.904),.08)
    for j in [-1,1]:box('iron',5.32,-5.198+.422*j,3.674,.041,.045,.505)
    box('faded',5.312,-5.19,2.972,.122,1.22,1.149,.045)
    for i in [-1,1]:
        box('iron',5.312,-5.19,2.972+i*.513,.174,1.224,.073)
        for j in [-1,1]:beam('brass',(5.312+i*.081,-5.19,3.321),(5.312+i*.081,-5.19+.343*j,2.65),.056)
    layer('Top')
    roof(0,0,6.367,12.974,9.282,4.225,'tile','lime')
    for X in [-3.16,1.61]:
        box('lime',X,-3.392,7.204,1.89,2.636,1.587)
        window(X,-4.712,7.251,.97,1.11,lit=X<0,shutters=False)
        for j in [-1,1]:box('oak',X+.89*j,-4.731,7.149,.137,.142,1.509)
        roof(X,-3.349,7.942,3.788,2.613,1.236,'tile','boards',pi/2,False)
    chimney(4.377,1.457,8.12,1.192,1.344,3.423)
    chimney(-4.15,1.94,7.39,.853,.94,3.327)
    layer('Early')
    roof(0,0,3.38,12.32,8.43,3.18,'shingle')
    chimney(4.377,1.457,4.51,1.192,1.344,3.418)
    layer('Stock')
    for x,y in [(-2.38,-4.31),(-1.47,-4.26),(5.493,-3.959),(5.7,4.12),(6.38,3.98)]:barrel(x,y,.012)
    for j in [-1,1]:
        box('brown',j*6.37,-.039,.567,.65,3,.137,.022)
        for y in [1.19,-1.23]:box('oak',j*6.37,y,.246,.51,.166,.49,.016)
def scales():
    foundation(11,7,.87)
    layer('Store')
    box('mason',-3.891,0,2.799,3.17,6.91,3.88,.013)
    box('mason',1.519,1.376,2.803,7.715,4.14,3.89,.02)
    door(-.526,-.71,.89,1.52,2.41)
    window(3.48,-.741,2.605,1.234,1.411)
    for i in [-4.02,-.46,3.46]:
        window(i,3.438,2.749,.91,1.49,1,lit=False,shutters=False)
    for x,s in [(-5.482,-1),(5.364,1)]:
        for y in ([-1.85,.24,2.29] if s<0 else [.39,2.45]):
            window(x,y,2.91,.59,1.49,s,True,False,False)
    layer('Arcade')
    xs=[-1.064,1.477,4.018]
    arch('rough',1.476,-3.095,.862,7.941,.58,3.833,[(m-1.476,1.01,2.06) for m in xs])
    for m in xs:surround(m,-3.411,2.922,1.022,.244)
    for j in range(4):
        x=-2.338+2.541*j
        for z in [1.009,2.797]:box('cut',x,-3.112,z,.694,.812,.22,.022,t=.71)
        for i in range(5):box('cut',x,-3.403,1.268+i*.304,.501,.16,.29,.013,t=r(.59,.87))
    box('cut',1.455,-3.175,4.395,8.332,.941,.24,.024)
    for i in range(6):
        box('cut',1.46,-3.73-.353*i,.432-i*.071,3.62+.093*i,.404,.876-.142*i,.027,t=r(.69,.98))
    for s in [-1,1]:
        for i in range(3):
            box('rough',1.46+s*2.16,-3.908-i*.717,.662-i*.144,.56,.744,1.324-i*.288,.027)
            box('cut',1.46+s*2.16,-3.908-i*.717,1.322-i*.288,.61,.759,.114,.017)
    for i in [-2.338,5.285]:lamp(i,-3.731,2.57)
    layer('Hall')
    roof(0,0,4.71,12.159,7.953,3.324,'slate','mason')
    for s in [-1,1]:box('brown',0,s*3.4,4.62,11.61,.39,.273,.018)
    layer('Bell')
    box('mason',-4.132,-1.331,5.582,2.61,3.95,4.986)
    for j in [-1,1]:
        for z in [4.625,6.972,7.93]:box('cut',-4.132,-1.331,z,2.76,4.09,.213,.019)
        for i in [-1,1]:
            box('oak',-4.132+1.089*j,-1.331+1.748*i,9.01,.227,.228,2.325,.013)
            beam('brown',(-4.132+1.089*j,-1.331+1.748*i,9.35),(-4.132+.38*j,-1.331+1.748*i,10.05),.153)
        box('shadow',-4.132+j*.366,-3.324,5.878,.248,.085,1.274,.018)
    box('oak',-4.132,-1.331,10.105,3.174,4.531,.301,.02)
    taper('slate',-4.132,-1.331,10.144,3.483,4.816,.153,.8,2.851)
    for i in range(9):
        f=(i+.23)/10
        taper('iron',-4.132,-1.331,10.132+2.851*f,3.61-3.33*f,4.96-4.016*f,3.53-3.33*f,4.87-4.016*f,.089)
    add('brass','cone(.628,.297,1.04,segs=16,z0=0)',-4.132,-2.469,8.737)
    cyl('brass',-4.132,-2.469,8.76,.689,.143,18);cyl('iron',-4.132,-2.469,9.187,.096,1.615)
    cyl('iron',-4.132,-1.331,13.33,.067,1.454)
    layer('Weigh')
    # Counter and suspended pans on the sheltered, right-hand bay.
    box('brown',4.064,-2.639,1.232,2.014,.68,.718,.034)
    box('boards',4.064,-2.671,1.621,2.168,.8,.111,.023)
    beam('iron',(4.01,-3.439,3.828),(4.01,-3.439,2.949),.051)
    box('brass',4.01,-3.423,2.978,1.388,.076,.072,.012,(0,5,0))
    for s in [-1,1]:
        x=4.01+.599*s;z=2.239-.052*s
        add('brass','cone(.14,.364,.105,segs=14,z0=0)',x,-3.418,z)
        for i in range(3):beam('cord',(x,-3.418,z+.739),(x+.349*cos(i*2*pi/3),-3.418+.349*sin(i*2*pi/3),z+.083),.019,bev=0)
    for i in range(3):
        for j in range(3-i):bundle(-1.684+j*.916,-2.613,.886+.559*i)
    for i in range(2):crate(4.76+i*.21,-4.419,.745*i,1.284-i*.232,.841,.74)
    barrel(5.936,-4.371,0,.472,1.119)
    barrel(6.26,-3.459,0)
    for x in [-4.859,-3.41]:
        box('iron',x,-3.868,4.055,.084,.815,.098)
        beam('iron',(x,-3.507,3.742),(x,-4.114,4.035),.067)
    box('iron',-4.137,-4.163,4.011,1.962,.121,.121,.012)
    for x in [-4.559,-3.715]:
        box('brass',x,-4.182,3.914,.091,.145,.268,.012)
    box('banner',-4.137,-4.162,2.721,1.332,.072,2.351)
    for x in [-4.414,-3.878]:
        box('brass',x,-4.208,2.761,.12,.038,1.321,.012,(0,23,0))
    box('iron',-4.137,-4.167,1.564,1.371,.078,.073)
    for i in range(4):
        for j in range(2):
            cyl('iron',3.529+i*.167,-2.899+j*.183,1.717,.068,.19-.022*i,8)
    for i in range(3):cyl('brass',-4.137,-2.469,8.868+.188*i,.598-.054*i,.066,18)
def export(name):
    global rows,meta
    rows=[];meta=[]
    random.seed(7200+sum(map(ord,name)))
    globals()[name]()
    files=[];tris=0
    for start in range(0,len(rows),220):
        f=base/f'{name}_{start//220:02}'
        src=f.with_suffix('.sculta')
        dst=f.with_suffix('.glb')
        code='units("m")\n'+'\n'.join(rows[start:start+220])+'\n'
        if not (src.exists() and dst.exists() and src.read_text('utf8')==code):
            src.write_text(code,encoding='utf8')
            res=subprocess.run([cli,'eval','--strict','--scene','--out',dst,src],capture_output=True,encoding='utf8')
            if res.returncode:
                print(src,res.stdout[-480:],res.stderr[:600])
                raise SystemExit(1)
        raw=dst.read_bytes()
        doc=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
        assert len(doc['nodes'])==len(rows[start:start+220])
        for node in doc['nodes']:
            e=node['extras']['sculta']
            assert e['watertight'] and not e['non_manifold_edges'],(name,node)
            tris+=e['tris']
        files.append(dst.name)
    (base/(name+'.json')).write_text(json.dumps({'files':files,'meta':meta,'tris':tris}),encoding='utf8')
    print(name,len(rows),'closed parts',tris,'triangles',flush=True)
if __name__=='__main__':
    from math import floor
    for name in (sys.argv[2:] or ['forge','inn','scales']):export(name)
