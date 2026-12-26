from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from kit import *
def bell(part,x,y,z,r,h):
    # Deep hollow bell with an undercut lip, a suspended clapper and metal loop.
    profiles=[(.13,.96),(.43,.925),(.62,.83),(.71,.44),(.91,.126),(1,.08),(1,.015),(.91,0),(.81,.125),(.61,.44),(.51,.81),(.31,.877),(.13,.885)]
    n=14;vs=[];fs=[];uv=[]
    for i,(w,k) in enumerate(profiles):
        for j in range(n):
            angle=tau*j/n
            vs.append((x+r*w*cos(angle),y+r*w*sin(angle),z+h*(k-1)))
        if i:
            for j in range(n):
                a=(i-1)*n+j;b=(i-1)*n+(j+1)%n;c=i*n+(j+1)%n;d=i*n+j
                fs.append([a,b,c,d])
                uv.append([(j/n,(i-1)/15),((j+1)/n,(i-1)/15),((j+1)/n,i/15),(j/n,i/15)])
    for k in (0,len(profiles)-1):
        ids=[k*n+j for j in range(n)]
        if k==0:ids=ids[::-1]
        fs.append(ids);uv.append([(.5+.1*cos(tau*j/n),.5+.1*sin(tau*j/n)) for j in ids])
    part.add(vs,fs,'Copper',uv)
    part.ring('Brass',(x,y,z-h*.93),Z,.994*r,.994*r,.0042,14,5)
    part.ring('Iron',(x,y,z),Y,.026,.015,.0048,10,5)
    part.rod('Iron',(x,y,z-h*.116),(x,y,z-h*1.04),.0042,7)
    part.path('Rivet',[(x,y,z-h*1.11),(x,y,z-h*1.058),(x,y,z-h*.99)], [.008,.015,.008],8)
def alarm():
    base=Part('C04_Base')
    cord=Part('C04_Cord')
    line=Part('C04_Line')
    signal=Part('C04_Signal')
    for s in (-1,1):
        x=s*1.11
        base.box('Oak',(x,0,.053),(.178,.437,.106),.007)
        base.box('Iron',(x,0,.029),(.18,.176,.058),.005)
        base.box('Oak',(x,0,.843),(.123,.118,1.53),.007)
        for t in (-1,1):
            base.box('Iron',(x,t*.167,.055),(.174,.054,.107),.003)
            base.rivet((x,t*.167,.11),Z,.011)
            base.beam('Oak',(x,t*.173,.106),(x,t*.036,.336),.071,.041,.004)
        for z in (.329,1.452,1.595):
            base.box('Iron',(x,0,z),(.136,.129,.054),.004)
            base.rivet((x,-.065,z),-Y,.012)
        base.box('Oak',(x,0,1.626),(.107,.103,.048),.005,grain=2)
        cord.rod('Iron',(x,-.055,1.385),(x,-.109,1.385),.014,8)
        cord.ring('Iron',(x,-.116,1.385),X,.039,.037,.0056,12,6)
        for i in range(5):
            z=1.317+i*.014
            cord.path('Twine',[(x-.068,-.068,z),(x+.062,-.069,z+.001),(x+.071,-.042,z),(x+.071,.059,z),(x+.049,.066,z),(x-.065,.066,z+.002),(x-.071,.045,z)],.0078,6,True)
        cord.path('Flax',[(x,-.072,1.323),(x-.018*s,-.087,1.359),(x,-.120,1.389),(x+s*.021,-.089,1.348),(x+s*.040,-.092,1.216)],.009,7)
        cord.box('Indigo',(x,-.062,1.085),(.094,.012,.261),.003)
        for k in (-1,1):
            cord.box('Bone',(x,-.071,1.091+k*.033),(.094,.009,.022),.002,rot(-17,'Y'))
        cord.rivet((x,-.074,1.180),-Y,.009,'Brass')
    def at(x):
        return 1.386-.191*(1-(x/1.11)**2)
    line.path('Flax',[(x,-.116,at(x)) for x in [-1.125+2.25*i/60 for i in range(61)]],.009,8)
    for i,(x,length) in enumerate([(-.178,.091),(0,.169),(.178,.091)]):
        a=at(x)
        signal.ring('Hide',(x,-.116,a-.011),X,.022,.018,.006,12,5)
        signal.rod('Twine',(x,-.116,a-.019),(x,-.116,a-length+.012),.008,7)
        for j in range(3):signal.ring('Twine',(x,-.116,a-.025-.007*j),Z,.009,.009,.0031,10,5)
        bell(signal,x,-.116,a-length,.069 if i==1 else .051,.138 if i==1 else .113)
    return [base,cord,line,signal]
if __name__=='__main__':
    tiles,d=sys.argv[-2:]
    init(tiles)
    write('C04',alarm(),d)
