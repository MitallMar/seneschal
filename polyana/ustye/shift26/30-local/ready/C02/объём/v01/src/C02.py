from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from kit import *
def cloth(part,key,lo,hi,z,h,nx,ny,lift,edge_drop=0):
    # Closed, hand-shaped textile with top and bottom, a rolled edge and stitched cord.
    width=nx+1;rows=ny+1;stride=width*rows
    vs=[];fs=[];uvs=[]
    def point(i,j,top):
        u=i/nx;v=j/ny
        x=lo[0]+u*(hi[0]-lo[0]);y=lo[1]+v*(hi[1]-lo[1])
        bend=(sin(pi*u)*sin(pi*v))**.45
        hem=sin(pi*u*4+.3)*.003+cos(tau*v*3)*.003
        x+=.003*sin(4*pi*v)+(.5-u)*.014*(abs(2*v-1)**6)
        y+=.005*sin(4*pi*u)+(.5-v)*.025*(abs(2*u-1)**8)
        fold=.004*sin(17*x+2*sin(9*y))+.003*sin(31*y+6*x)+.002*cos(53*x-20*y)
        zz=z+hem*.37
        if top:zz+=h+lift*bend+fold
        else:zz+=fold*.26-.004*bend
        if edge_drop and v<.16:
            amount=(1-v/.16)**1.4
            zz-=edge_drop*amount
            if v<.105:y=-.428+.031*(v/.105)**3+.002*sin(6*pi*u)-(.002 if top else 0)
        return V((x,y,zz))
    for k in range(2):
        for j in range(rows):
            for i in range(width):vs.append(point(i,j,k))
    def face(ids,side=False):
        fs.append(ids)
        uvs.append([(vs[k].x/.265,(vs[k].y+vs[k].z*.18)/.265) for k in ids] if not side else [(vs[k].x/.265+vs[k].y/.265,vs[k].z/.265) for k in ids])
    for j in range(ny):
        for i in range(nx):
            a=j*width+i
            ids=[a,a+1,a+width+1,a+width]
            face(ids[::-1]);face([k+stride for k in ids])
    border=[i for i in range(nx)]+[j*width+nx for j in range(ny)]+[ny*width+i for i in range(nx,0,-1)]+[j*width for j in range(ny,0,-1)]
    for i,a in enumerate(border):
        b=border[(i+1)%len(border)]
        face([a,b,b+stride,a+stride],True)
    part.add(vs,fs,key,uvs)
    return lambda i,j:vs[stride+j*width+i]
def cot():
    frame=Part('C02_Frame')
    deck=Part('C02_Deck')
    repair=Part('C02_Repair')
    bedding=Part('C02_Mat')
    pillow=Part('C02_Pillow')
    cover=Part('C02_Cover')
    roll=Part('C02_Roll')
    for s in (-1,1):
        for t in (-1,1):
            frame.box('Oak',(.862*s,.318*t,.078),(.126,.116,.156),.007,grain=2)
            frame.box('Iron',(.862*s,.318*t,.014),(.130,.120,.028),.004)
            frame.box('Iron',(.862*s,.375*t,.172),(.083,.012,.099),.003)
            frame.rivet((.862*s,.382*t,.161),Y*t,.012)
        frame.box('Oak',(0,.318*s,.179),(2.078,.102,.122),.007)
        frame.box('Oak',(.862*s,0,.131),(.119,.531,.076),.005)
        frame.box('Oak',(.998*s,0,.254),(.082,.831,.083),.005)
        for t in (-1,1):
            frame.rivet((.998*s,.317*t,.296),Z,.012)
            for i in range(3):
                x=.954*s+(i-1)*.012
                frame.path('Twine',[(x,-.379*t,.14),(x,-.387*t,.197),(x,-.38*t,.279),(x,-.341*t,.287),(x,-.253*t,.25),(x,-.252*t,.137)],.0053,6,True)
    for i in range(14):
        xx=(i-6.5)*.136
        part=repair if i in (4,5,10) else deck
        part.box('Oak',(xx,0,.258),(.131,.821,.036),.0035)
        for s in (-1,1):part.rivet((xx,.317*s,.276),Z,.008,'Char')
    # Mattress with a subtly displaced edge. Separate parts allow dry storage to become disused.
    mat=cloth(bedding,'Canvas',(-.945,-.354),(.934,.354),.277,.032,25,11,.018)
    for j in (0,11):
        bedding.path('Flax',[mat(i,j) for i in range(26)],.003,5)
    for x in (-.528,.075):
        for s in (-1,1):
            bedding.path('Hide',[(x,s*.292,.277),(x,s*.338,.270),(x,s*.356,.294),(x,s*.343,.314),(x,s*.294,.319)],.007,6)
    head=cloth(pillow,'Canvas',(-.905,-.306),(-.534,.308),.309,.045,10,14,.082)
    for i in (0,10):pillow.path('Flax',[head(i,j) for j in range(15)],.0036,6)
    # A folded, worn teal throw. The front fold is intentionally lower than the back.
    throw=cloth(cover,'Blanket',(-.416,-.466),(.674,.314),.332,.016,34,22,.020,.116)
    for i in (0,34):cover.path('Indigo',[throw(i,j) for j in range(23)],.0046,6)
    for i in (2,4,30):cover.path('Flax',[throw(i,j)+V((0,0,.002)) for j in range(23)],.0043 if i!=2 else .0065,6)
    for i in range(1,34,2):
        a=throw(i,0)
        cover.path('Twine',[a,a+V((.004,0,-.013)),a+V((.005*sin(i),-.003,-.026-.004*cos(i)))],.0024,5)
    for i in (7,24):
        cover.path('Blanket',[throw(i,j)+V((0,0,.001)) for j in range(4,21)],.0024,6)
    # Rolled spare cloth, retaining straps and visible spiral end.
    cx=.814;cz=.388
    roll.rod('Canvas',(cx,-.335,cz),(cx,.335,cz),.067,16)
    for s in (-1,1):
        for t in range(2):roll.ring('Hide',(cx,s*.168+t*.009,cz),Y,.068,.068,.0064,18,6)
        roll.box('Brass',(cx,s*.168,.457),(.039,.032,.006),.002)
        roll.path('Twine',[(cx+(.012+.048*i/40)*cos(tau*2.35*i/40),s*.337,cz+(.012+.048*i/40)*sin(tau*2.35*i/40)) for i in range(41)],.0021,5)
    return [frame,deck,repair,bedding,pillow,cover,roll]
if __name__=='__main__':
    tiles,d=sys.argv[-2:]
    init(tiles)
    write('C02',cot(),d)
