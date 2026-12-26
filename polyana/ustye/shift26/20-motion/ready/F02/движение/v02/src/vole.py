"""F02 articulated vole. Linear skinning over a spine and four paired IK solutions."""
from surface import *
from crab import smooth,wave,xf,around,point,hinge,M

def mixbones(a,b,k):
    k=smooth(k)
    return {a:1-k,b:k}
def skin(y,keys):
    if y<=keys[0][0]:return keys[0][1]
    for (a,wa),(b,wb) in zip(keys,keys[1:]):
        if y<=b:return mixbones(wa,wb,(y-a)/(b-a))
    return keys[-1][1]
class Vole:
    def __init__(self,id):
        self.id=id
        self.clips={id+'_Run':18,id+'_Brake':8,id+'_Duck':48,id+'_Crawl':24}
        self.bones={
            'root':(V((0,0,0)),V((0,.078,0)),None),
            'hips':(V((0,.175,.164)),V((0,.034,.176)),'root'),
            'spine':(V((0,.034,.176)),V((0,-.116,.174)),'hips'),
            'head':(V((0,-.116,.174)),V((0,-.286,.151)),'spine')}
        self.limbs={}
        for s,side in [(-1,'R'),(1,'L')]:
            ear=V((s*.083,-.12,.235))
            self.bones['ear.'+side]=(ear,ear+V((s*.025,.026,.057)),'head')
            for front in (True,False):
                k=side+('1' if front else '2')
                a=V((s*.066,-.13,.164)) if front else V((s*.101,.169,.191))
                d=V((s*.082,-.15,0)) if front else V((s*.108,.176,0))
                c=d+V((0,.032,.03)) if front else d+V((0,.037,.083))
                l1,l2=(.104,.11) if front else (.119,.121)
                pole=V((s*.18,1,.07)) if front else V((s*.055,-1,.13))
                b=hinge(a,c,l1,l2,pole)
                parent='spine' if front else 'hips'
                self.limbs[k]=(a,b,c,d,pole,0 if (s>0)==front else .5,parent)
                self.bones['upper.'+k]=(a,b,parent)
                self.bones['lower.'+k]=(b,c,'upper.'+k)
                self.bones['paw.'+k]=(c,d,'lower.'+k)
        self.tail=[V(p) for p in [(0,.269,.132),(.005,.318,.118),(.019,.37,.09),(.042,.416,.059),
                                   (.074,.46,.039),(.107,.503,.028),(.131,.549,.023),(.135,.60,.024)]]
        for i,(a,b) in enumerate(zip(self.tail,self.tail[1:])):
            self.bones['tail'+str(i)]=(a,b,'tail'+str(i-1) if i else 'hips')
    def markers(self,local):
        return {'paw.'+k:dict(local=local('paw.'+k,d),bind_blender=list(d),phase_offset=phase,
             run_ground=[0,8/18],brake_ground=[0,1] if phase==0 else [1,1],crawl_air=[[a/6,(a+1)/6] for a in range(int(2*phase),6,2)],duck_air=[[.25+a/12,.25+(a+1)/12] for a in range(int(2*phase),6,2)]) for k,(a,b,c,d,pole,phase,parent) in self.limbs.items()}
    def translation(self,clip,t):
        if clip.endswith('Crawl'):return V((0,-.21*smooth(t),0))
        if clip.endswith('Brake'):return V((0,-.42*(4/18)*(2*t-t*t),0))
        return V((0,-.42*t if clip.endswith('Run') else -.18*smooth((t-.25)/.5),0))
    def pose(self,clip,t):
        crawl=clip.endswith('Crawl')
        u=t
        if crawl:t=.75+u
        brake=clip.endswith('Brake')
        run=clip.endswith('Run') or brake
        power=1-smooth(t) if brake else 1
        low=1 if crawl else 0 if run else wave(t,[(0,0),(.25,1),(.75,1),(1,0)])
        oscillation=tau*((8/18*t if brake else t)-.20)
        shake=power*sin(oscillation) if run else sin(t*tau)*low
        bob=-.009*power*cos(2*oscillation) if run else -.049*low
        roll=.021*shake
        hip=xf((.005*shake,0,bob)) @ around(self.bones['hips'][0],Q(Y,roll)@Q(Z,.033*shake))
        spine=hip @ around(self.bones['spine'][0],Q(X,.024*low+(.038*power*sin(2*oscillation) if run else 0))@Q(Z,-.064*shake))
        head=spine @ around(self.bones['head'][0],Q(X,-.119*low+(.031*power*cos(2*oscillation) if run else 0))@Q(Z,.08*shake))
        poses={'root':M.Identity(4),'hips':hip,'spine':spine,'head':head}
        for s,side in [(-1,'R'),(1,'L')]:
            e='ear.'+side
            poses[e]=head@around(self.bones[e][0],Q(X,-.96*low+(.13*power*sin(2*oscillation+s*.23) if run else 0)))
        planted=[]
        for k,(a,b,c,d,pole,phase,parent) in self.limbs.items():
            if brake:
                shift=-self.translation(clip,t).y
                if phase==0:
                    offset=-.42*(4/18)+shift
                    lift=0
                else:
                    start=.42*(.5-4/18-smooth(.1))
                    change=(smooth(.1+.9*t)-smooth(.1))/(1-smooth(.1))
                    offset=start+shift-(start+.42*(4/18))*change
                    lift=.048*sin(pi*(.1+.9*t))**2
            elif run:
                r=(t+phase)%1
                f=smooth((r-8/18)/(10/18))
                offset=.42*(r-4/18-f)
                lift=.048*sin(pi*max(0,(r-8/18)/(10/18)))**2
            else:
                q=u if crawl else (t-.25)*2
                progress=lift=0
                for a0 in range(int(2*phase),6,2):
                    goal=1 if a0>=4 else smooth((a0+1.5)/6)
                    progress+=(goal-progress)*smooth(q*6-a0)
                    lift+=.013*sin(pi*max(0,min(1,q*6-a0)))**2
                offset=(.21 if crawl else .18)*(smooth(q)-progress)
            if lift<1e-6:planted.append(k)
            da=poses[parent]@a
            dc=c+V((0,offset,lift))
            db=hinge(da,dc,(a-b).length,(c-b).length,pole)
            poses['upper.'+k]=point(a,b,da,db)
            poses['lower.'+k]=point(b,c,db,dc)
            poses['paw.'+k]=xf((0,offset,lift))
        pos=hip@self.tail[0]
        for i,(a,b) in enumerate(zip(self.tail,self.tail[1:])):
            wag=.19*power*sin(t*tau-.47*i) if run else .28*sin(t*tau-.39*i)*low
            desired=b+V((0,0,(.009*power*cos(t*tau-.32*i) if run else - .049*low)*(1-i/6)))
            vec=Q(Z,wag)@(desired-a if run else desired-(a-V((0,0,.05*low*(1-(i-1)/6)))))
            vec.z=desired.z-pos.z
            nxt=pos+vec.normalized()*(b-a).length
            poses['tail'+str(i)]=point(a,b,pos,nxt)
            pos=nxt
        return poses,planted


def sculpt(mesh,animal):
    oval,tube=mesh.oval,mesh.tube
    wool='817264';crown='63574e';pale='e1c395';belly='b99a79'
    rose='a8705b';brown='6a4636';dark='251916'
    def fur(p,j,i):
        x,y,z=p
        grain=.075*sin(431*x+117*y+574*z)+.045*sin(671*x+803*y+524*z)+.065*cos(233*x+186*y-337*z)
        base=blend(wool,crown,smooth((z-.14)/.155))
        base=blend(base,belly,smooth((.113-z)/.043))
        # Pale crescent follows the cheek from the whisker pad to the ear.
        if y<-.10:
            fillet=.116+.069*smooth((y+.272)/.126)
            cheek=(1-smooth((abs(z-fillet)-.008)/.034))*smooth((-.108-y)/.059)*smooth((abs(x)-.006)/.028)
            base=blend(base,pale,.98*cheek)
        return tint(base,1+grain)
    # Precise control rings around the muzzle, shoulders, belly, hips and tail socket.
    profile=[(-.328,.017,.106,.133),(-.32,.031,.097,.149),(-.311,.045,.089,.16),
             (-.303,.052,.086,.173),(-.289,.062,.083,.194),(-.272,.071,.082,.216),
             (-.252,.081,.084,.244),(-.232,.091,.088,.264),(-.213,.099,.094,.279),
             (-.189,.109,.098,.288),(-.163,.111,.098,.293),(-.14,.11,.09,.292),
             (-.116,.107,.081,.288),(-.09,.106,.073,.284),(-.06,.107,.069,.285),
             (-.027,.111,.063,.291),(.01,.115,.061,.295),(.048,.119,.06,.3),
             (.083,.119,.058,.304),(.119,.121,.059,.307),(.152,.122,.061,.305),
             (.182,.12,.064,.301),(.209,.112,.067,.292),(.235,.101,.074,.277),
             (.257,.087,.082,.258),(.274,.068,.094,.232),(.286,.048,.105,.202),
             (.295,.029,.116,.174)]
    def skinbody(p):
        return skin(p.y,[(-.173,'head'),(-.076,'spine'),(-.027,'spine'),(.103,'hips')])
    rings=[]
    for j,(y,rx,bottom,top) in enumerate(profile):
        ring=[]
        n=40
        for i in range(n):
            angle=tau*i/n
            k=1+.009*sin(13*angle+2*j)+.005*cos(7*angle-.7*j)
            x=rx*expo(cos(angle),.982)*k
            z=(top+bottom)/2-(top-bottom)/2*expo(sin(angle),.97)*k
            ring.append(V((x,y,z)))
        rings.append(ring)
    mesh.loft('coat',skinbody,fur,(0,-.331,.121),rings,(0,.301,.138),smooth=True)
    # Removable detail pieces are intentionally sunk into the intact head.
    oval('nose','head','674137',(0,-.327,.124),(.018,.009,.012),12,7,p=.77)
    for s,side in [(-1,'R'),(1,'L')]:
        oval('nostril.'+side,'head','311d18',(s*.009,-.335,.125),(.0038,.0018,.002),7,4)
        oval('lip.'+side,'head','734c3b',(s*.009,-.306,.092),(.013,.011,.014),10,5)
        tube('incisor.'+side,'head',lambda p,j,i:blend('c78b45','f6d987',smooth((.092-p.z)/.049)),
             (s*.009,-.307,.104),(s*.009,-.321,.048),
             [(.12,.008,.007,0,0),(.32,.008,.008,0,.001),(.73,.0075,.007,0,.002),(.96,.007,.006,0,.001)],10,up=Y,p=.46,smooth=False)
        # Eye ring and dark glassy eye. Highlights are actual geometry.
        eye=V((s*.062,-.241,.22))
        oval('eyelet.'+side,'head','3e2e25',eye,(.013,.011,.013),14,7)
        oval('eye.'+side,'head','171417',eye+V((s*.0025,-.002,.001)),(.009,.011,.0095),14,8)
        oval('catchlight.'+side,'head','eedcbb',eye+V((s*.005,-.011,.005)),(.0022,.002,.002),8,4)
        for i in range(3):
            start=V((s*(.035+i*.006),-.306+i*.007,.124+i*.002))
            tip=V((s*(.092+.015*i),-.353+.009*i,.115+.009*i))
            tube('whisker.'+side+str(i),'head','8d7863',start,tip,
                 [(.1,.00096,.00096),(.42,.00073,.00073,0,.009),(.72,.00045,.00045,0,.006)],5,smooth=True)
        # Recessed pinna has a rounded rim and a concave center.
        center=V((s*.083,-.142,.268))
        rot=Q(Z,s*.41)@Q(X,-.28)
        def ep(x,y,z):return center+rot@V((x,y,z))
        ear_rows=[]
        for rad,depth in [(.21,.006),(.48,.002),(.71,-.007),(.8,-.012),(.9,-.014),(1,-.01),(1,.001),(.80,.011),(.5,.015)]:
            ear_rows.append([ep(rad*.032*cos(tau*i/18),depth,-rad*.036*sin(tau*i/18)) for i in range(18)])
        def earcolor(p,j,i):return tint(['5d392c','734637','925d46','a6795a','b9906a','c39b77','9c8165',wool,wool,crown][j],1+.12*sin(11*i+j))
        mesh.loft('ear.'+side,'ear.'+side,earcolor,ep(0,.008,0),ear_rows,ep(0,.017,0),True)
    # The seven successive tail bones carry one continuous mesh. Rings follow the tangent.
    path=animal.tail
    rows=[]
    for i,(a,b) in enumerate(zip(path,path[1:])):
        for j in range(4):
            t=j/4;f=(i+t)/7
            center=a.lerp(b,t)
            axis=(path[min(i+2,7)]-path[max(0,i-1)]).normalized()
            u=axis.cross(Z).normalized();v=axis.cross(u).normalized()
            radius=.024*(1-f)**1.4+.004
            rows.append([center+radius*(u*cos(tau*n/12)+v*sin(tau*n/12)) for n in range(12)])
    def tailw(p):
        return skin(p.y,[(.265,'hips')]+[((a.y+b.y)*.5,'tail'+str(i)) for i,(a,b) in enumerate(zip(path,path[1:]))])
    def tailc(p,j,i):
        return tint(blend(crown,'b07a65',smooth((p.y-.459)/.041)),1+.16*sin(j*2.7)+.09*cos(i*.6))
    mesh.loft('tail',tailw,tailc,path[0]-V((0,.012,0)),rows,path[-1],True)
    # Soft overlapping muscle groups. Shoulders and thighs blend into the torso bones.
    for k,(a,b,c,d,pole,phase,parent) in animal.limbs.items():
        front=k[-1]=='1';side=k[0];s=-1 if side=='R' else 1
        upper='upper.'+k;lower='lower.'+k;paw='paw.'+k
        def sleeve(p):
            x=(p-a).dot(b-a)/(b-a).length_squared
            if x<.45:return mixbones(parent,upper,.68+.32*smooth((x+.33)/.78))
            return mixbones(upper,lower,.38*smooth((x-.72)/.6))
        def calf(p):
            q=(p-b).dot(c-b)/(c-b).length_squared
            if q<.4:return mixbones(upper,lower,.63+.37*smooth((q+.32)/.64))
            return mixbones(lower,paw,.55*smooth((q-.69)/.58))
        def legs(p,j,i):
            return tint(blend(crown,wool,smooth((p.z-.028)/.09)),1+.12*cos(347*p.x-261*p.y+103*p.z))
        if front:
            oval('shoulder.'+k,{parent:.77,upper:.23},legs,a+V((s*.008,.009,-.018)),(.037,.061,.061),16,10,Q(X,.37))
            tube(upper,sleeve,legs,a-(b-a)*.31,b+(b-a)*.21,[
                (.08,.021,.024),(.22,.033,.039),(.38,.036,.042),(.51,.033,.038),
                (.65,.031,.034),(.78,.028,.028),(.89,.021,.021),(.97,.011,.01)],14,smooth=True)
        else:
            oval('haunch.'+k,{parent:.78,upper:.22},legs,a+V((s*.001,.012,-.026)),(.043,.098,.096),20,14,Q(X,-.11),p=.98)
            tube(upper,sleeve,legs,a-(b-a)*.27,b+(b-a)*.14,[
                (.09,.027,.035),(.24,.041,.046),(.41,.042,.053),(.53,.037,.046),
                (.65,.033,.04),(.78,.029,.031),(.90,.024,.021),(.97,.011,.01)],14,smooth=True)
        tube(lower,calf,legs,b-.14*(c-b),c+.12*(c-b),[
            (.09,.023,.024),(.22,.027,.026),(.36,.026,.025),(.53,.023,.021),(.69,.021,.019),
            (.82,.017,.017),(.94,.014,.014)],12,smooth=True)
        heel=d+V((0,.026 if front else .044,.015))
        tube('heel.'+k,paw,legs,c+V((0,.004,.014)),heel-V((0,.007,.005)),[
            (.1,.016,.018),(.3,.021,.022,0,.002),(.52,.019,.019,0,.003),(.73,.015,.018,0,.003),(.91,.013,.012)],10,smooth=True)
        oval('pad.'+k,paw,rose,d+V((0,.012 if front else .019,.011)),(.0115,.029 if front else .041,.011),12,6,p=.8)
        for i in range(3):
            tip=d+V(((i-1)*.0079,-.026+.004*abs(i-1),.005))
            root=d+V(((i-1)*.007,.009,.011))
            tube('toe.'+k+str(i),paw,rose,root,tip,
                 [(.15,.0048,.007),(.41,.0048,.0068),(.65,.0045,.0053),(.91,.0036,.003)],8,p=.87,smooth=True)
            tube('claw.'+k+str(i),paw,'65493c',tip+V((0,.006,.002)),tip-V((0,.005,.003)),[
                (.15,.003,.003),(.5,.0029,.002),(.8,.0015,.001)],6)
