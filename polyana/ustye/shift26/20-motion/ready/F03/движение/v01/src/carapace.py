"""F01 carapace, rigid leg sections, paired chelae. All details are part of the authored mesh."""
from surface import *
from math import atan2

def sculpt(mesh,animal):
    tube=mesh.tube
    oval=mesh.oval
    stone='766353' if not animal.hook else '647370'
    rim='b19a77' if not animal.hook else 'a2aa94'
    joint='463732' if not animal.hook else '293e3b'
    dark='302522'
    cream='ddcba2'
    horn='513529' if not animal.hook else '37423b'
    clay='906e51' if not animal.hook else '687064'
    leg='886a55' if not animal.hook else '687567'
    flint='a68765' if not animal.hook else '829179'
    def ridged(color,k=.16):
        def pigment(p,j,i):
            s=sin(21*p.x+10*p.y-7*p.z)+.6*cos(57*p.y+29*p.x)+.35*sin(80*p.x-97*p.z)
            return tint(color,1+s*k)
        return pigment
    def shell(p,j,i):
        base=(joint,leg,stone,rim,clay,stone,stone,stone,stone,stone,stone)[j]
        return ridged(base,.31)(p,j,i)
    # Low, scabrous shield with a recessed undercut and a worn raised lip.
    contour=[(.21,.156,.118),(.317,.218,.153),(.387,.272,.257),(.43,.313,.272),
             (.435,.316,.291),(.419,.3,.302),(.37,.269,.355),(.272,.216,.392),
             (.16,.148,.422),(.091,.077,.439)]
    rings=[]
    for j,(rx,ry,z) in enumerate(contour):
        row=[]
        for i in range(36):
            a=i*tau/36
            k=1+.016*sin(7*a+.3)+.011*cos(14*a)-.018*sin(3*a)
            x=rx*expo(cos(a),.84)*k
            y=ry*expo(sin(a),.91)*k
            zz=z+(.004*sin(6*a-.15)+.002*cos(11*a+.5))*(1 if j<8 else .45)
            if 2<=j<=5 and abs(x)>.31: zz+=.005*abs(x)/.43
            row.append(V((x,y,zz)))
        rings.append(row)
    mesh.loft('shield','body',shell,(0,0,.112),rings,(0,0,.46))
    mesh.cap_uv(36,4)
    # Two independent pale inclusions, asymmetric by design.
    for index,(pos,rad,angle) in enumerate([((-.121,-.15,.403),(.055,.042,.011),.18),((.109,-.148,.408),(.028,.024,.01),-.11)]):
        oval('inclusion'+str(index),'body',ridged(cream),pos,rad,9,4,Q(X,.33)@Q(Y,.15*(index*2-1))@Q(Z,angle),.77,False)
    for i in range(5):
        y=.176-i*.073
        oval('ventral'+str(i),'body',ridged(clay),(0,y,.125+.007*(i-2)**2),(.151-.013*abs(i-2),.043,.026),10,4,p=.82,smooth=False)
    # Rear abdominal scute, visually distinct from the underside.
    tube('posterior','body',ridged(rim),(0,.286,.207),(0,.242,.133),
         [(.125,.107,.033),(.25,.126,.035),(.5,.086,.032),(.86,.028,.02)],10,up=Y,p=.59)
    for s,side in [(-1,'R'),(1,'L')]:
        for k in range(3):
            oval('cheek.'+side+str(k),'body',ridged(leg),(s*(.061+.086*k),-.276+.019*k,.206),(.053,.046,.066),10,6,p=.8,smooth=False)
            oval('back.'+side+str(k),'body',ridged(leg),(s*(.041+.078*k),.234-.012*k,.204),(.046,.036,.059),10,6,p=.8,smooth=False)
        # Mouthparts and eye cups.
        tube('antenna.'+side,'body',horn,(s*.047,-.278,.242),(s*.084,-.342,.188),
            [(.12,.014,.015),(.49,.009,.009,0,.012),(.77,.006,.006,0,.013)],6)
        oval('socket.'+side,'body',joint,(s*.195,-.279,.331),(.028,.036,.027),10,5,p=.79)
        oval('eye.'+side,'body','170f0b',(s*.2,-.311,.34),(.023,.026,.024),12,7)
        oval('iris.'+side,'body','502e1b',(s*.205,-.331,.34),(.013,.006,.014),10,5,Q(Z,s*.26))
        oval('pupil.'+side,'body','171616',(s*.205,-.335,.34),(.0095,.005,.012),8,4,Q(Z,s*.26))
        oval('glint.'+side,'body','fff4d9',(s*.21,-.338,.348),(.004,.003,.004),7,4)
        tube('brow.'+side,'body',ridged(leg),(s*.15,-.242,.326),(s*.243,-.218,.33),
             [(.15,.024,.021,0,.007),(.52,.043,.028,0,.024),(.79,.037,.021,0,.017)],8,p=.77)
        tube('mandible.'+side,'body',ridged(flint),(s*.086,-.231,.228),(s*.019,-.324,.17),
             [(.12,.021,.027),(.48,.024,.025,0,.006),(.76,.021,.024),(.93,.012,.017)],8,p=.78)
        for i in range(3):
            y=.019+.08*i
            tube('ridge.'+side+str(i),'body',ridged(stone),(s*(.331-i*.022),y-.083,.316),(s*(.429-i*.023),y,.32),
                [(.19,.035,.027),(.6,.039,.027,0,.002),(.88,.02,.015)],7,p=.77)
    for k,(a,b,c,d,pole,phase) in animal.legs.items():
        thigh='merus.'+k
        shin='propus.'+k
        tip='tip.'+k
        def segment(p,j,i):
            color=(joint,leg,leg,clay,leg,leg,clay)[j]
            return ridged(color,.19)(p,j,i)
        tube(thigh,thigh,segment,a,b,[(.083,.035,.039),(.22,.047,.049),(.4,.046,.054,0,.006),
            (.68,.041,.049,0,.005),(.84,.043,.051,0,.008),(.94,.039,.042)],12,p=.76)
        oval('knee.'+k,shin,joint,b,(.043,.042,.044),10,6)
        tube(shin,shin,segment,b,c,[(.08,.035,.034),(.19,.041,.038),(.32,.048,.045,0,.003),
            (.63,.034,.036,0,.009),(.82,.029,.032,0,.007),(.93,.025,.026)],12,p=.8)
        oval('ankle.'+k,tip,joint,c,(.027,.028,.029),9,5)
        tube(tip,tip,lambda p,j,i:ridged([joint,leg,clay,horn,dark][j])(p,j,i),c,d,
            [(.09,.023,.023),(.27,.025,.029,0,.007),(.62,.018,.019,0,.009),(.88,.008,.009,0,.004)],10,p=.82)
    for side,(a,b,c,d,e,f) in animal.arms.items():
        s=-1 if side=='R' else 1
        arm='arm.'+side; wrist='wrist.'+side; palm='palm.'+side; finger='finger.'+side
        wide=s<0 and not animal.hook
        pincer='bd8242' if wide else leg
        edge='dda666' if wide else rim
        tube(arm,arm,ridged(leg),a,b,[(.08,.04,.043),(.24,.062,.057),(.53,.063,.059,0,-.013),(.78,.055,.057),(.91,.047,.049)],9,p=.76)
        oval('elbow.'+side,wrist,joint,b,(.054,.051,.056),9,5)
        if animal.hook and side=='R':
            tube(wrist,wrist,ridged(leg,.23),b,c,[(.05,.044,.043),(.12,.054,.052),(.23,.051,.046),(.46,.045,.044),(.65,.044,.043),(.88,.038,.045),(.96,.034,.038)],12,p=.76)
            oval('carpus.'+side,palm,joint,c,(.042,.039,.037),10,6)
            oval('pivot.'+side,finger,joint,e,(.029,.026,.027),12,7)
            # Silhouette is lofted in the plane of the two jaws.
            D,N,H=animal.reach,animal.axis,animal.up
            def arc(label,bone,paint,curve,n=14):
                pts=[c+D*r+H*z for r,z,radius,thick in curve]
                rings=[]
                for i,(r,z,radius,thick) in enumerate(curve[1:-1],1):
                    along=(pts[i+1]-pts[i-1]).normalized()
                    transverse=along.cross(N).normalized()
                    rings.append([pts[i]+N*(thick*expo(cos(tau*j/n),.83))+transverse*(radius*expo(sin(tau*j/n),.83)) for j in range(n)])
                mesh.loft(label,bone,paint,pts[0],rings,pts[-1],False)
            arc(palm,palm,lambda p,j,i:ridged(cream if j>=12 else stone,.29)(p,j,i),[
                (.012,-.018,0,0),(.002,.003,.026,.029),(-.012,.025,.041,.039),
                (-.022,.056,.043,.039),(-.022,.092,.04,.038),(-.009,.122,.038,.037),
                (.014,.148,.035,.034),(.045,.164,.028,.031),(.084,.169,.022,.027),
                (.123,.164,.018,.024),(.156,.151,.016,.02),(.186,.129,.013,.017),
                (.204,.109,.009,.012),(.214,.092,.005,.008),((d-c).dot(D),.08,0,0)])
            length=(f-c).dot(D)
            arc(finger,finger,lambda p,j,i:ridged('d3b779' if j<6 else 'e6d5aa',.19)(p,j,i),[
                (.006,.001,0,0),(.027,-.004,.016,.027),(.046,-.007,.023,.029),
                (.081,-.008,.022,.026),(.123,-.004,.016,.022),(.162,.002,.013,.02),
                (.191,-.002,.01,.015),(.214,-.002,.005,.012),(length-.008,-.001,.003,.007),(length,0,0,0)])
            continue
        tube(wrist,wrist,ridged(clay),b,c,[(.1,.048,.044),(.29,.067,.067),(.58,.073,.071),(.84,.066,.059),(.94,.042,.046)],10,p=.75)
        oval('carpus.'+side,palm,joint,c,(.069,.063,.059),10,5)
        scale=1 if wide else .62
        def pcolor(p,j,i):
            return ridged(edge if j>=8 or (j>3 and i in (8,9,10)) else pincer,.125)(p,j,i)
        def pinch(seq):
            return [(t,x*scale,y*scale,0,z*scale) for t,x,y,z in seq]
        tube(palm,palm,pcolor,c-(d-c)*.09,d,pinch([(.11,.074,.071,.008),(.25,.089,.073,.002),
             (.37,.089,.072,-.012),(.46,.085,.057,-.027),(.62,.089,.047,-.036),
             (.78,.072,.03,-.034),(.90,.061,.027,-.022),(.977,.043,.018,-.012)]),12,p=.68)
        tube(finger,finger,lambda p,j,i:ridged(edge if j>=5 else pincer)(p,j,i),e,f,pinch([
            (.16,.07,.045,.011),(.34,.068,.04,.019),(.54,.063,.036,.024),(.74,.046,.026,.021),(.92,.031,.018,.013)]),12,p=.71)
        if wide:
            for i in range(6):
                mid=c.lerp(d,.49+.083*i)
                mid.z-=.005
                tube('tooth.'+str(i),palm,ridged(cream),mid-V((0,0,.031)),mid+V((0,0,.036-.004*(i%2))),
                     [(.2,.014,.013),(.57,.013,.012),(.81,.009,.007)],6,p=.64)
