"""Only the lighting scale party comes from Gear26. Helmets and torch fittings are local."""
from stone import *
from look import party,h
def shape(k,sections,n=16,t=1,bend=False):
    a=[];f=[]
    for j,(x,y,z,rx,ry) in enumerate(sections):
        for i in range(n):
            angle=tau*i/n
            r=1+(.08*sin(4*angle+2*j)+.075*sin(7*angle+j) if bend else 0)
            a.append([x+r*rx*cos(angle),y+r*ry*sin(angle),z])
            if j:
                p=(j-1)*n+i;q=(j-1)*n+(i+1)%n
                f.extend([(p,q,q+n),(p,q+n,p+n)])
    for i in range(1,n-1):
        m=n*(len(sections)-1)
        f.extend([(0,i+1,i),(m,m+i,m+i+1)])
    add(k,a,f,t)
def party_props():
    rand.seed(13867)
    for i,(x,y,a) in enumerate(party):
        layer('93 Gear')
        base=h(y)
        def local(dx,dy,z):return (*place(x,y,a,dx,dy),base+z)
        def cen(dz):return local(.383+.35*dz,.294+.24*dz,1.077+dz)
        def shaft(k,steps,n=12,t=1):
            shape(k,[(*cen(dz),r,r) for dz,r in steps],n,t)
        shaft('wood',[(-.284,.016),(-.23,.019),(.09,.021),(.53,.023),(.69,.027)],12)
        for t in [-.239,-.143,.127,.53]:shaft('metal',[(t,.023),(t+.026,.024)])
        shaft('dark',[(.508,.031),(.572,.045),(.686,.062),(.791,.059)],13)
        for j in range(6):
            tt=.559+j*.039;r=.051+min(.014,j*.004)
            shaft('gold' if j in [0,5] else 'wood',[(tt-.009,r),(tt,r+.003), (tt+.012,r)],13)
        for z0,r in [(1.611,.111),(1.627,.108),(1.724,.073)]:
            shape('dark',[(*local(.0,-.004,z0),r,r+.018),(*local(.0,-.004,z0+.014),r+.004,r+.021)],24)
        shape('metal',[(*local(0,0,z),rx,ry) for z,rx,ry in [(1.602,.106,.12),(1.677,.104,.115),(1.719,.088,.101),(1.763,.052,.065),(1.776 if i==0 else 1.816,.011,.014)]],20,.64+.24*i)
        shape('gold',[(*local(0,0,z),rx,ry) for z,rx,ry in [(1.636,.112,.129),(1.651,.11,.129)]],24,.77)
        shape('dark',[(*local(0,-.082,z),rx,ry) for z,rx,ry in [(1.446,.126,.069),(1.53,.1,.049),(1.637,.098,.064)]],17,.7,True)
        body=[];faces=[]
        for j in range(12):
            dr=j/11
            for b in range(24):
                t=b/23;phi=pi*(1.09*t-.044)
                r=.196+dr*.123+.018*sin(phi*11+dr*1.41)+.009*sin(phi*23+dr*1.3)
                dx=r*cos(phi)+dr**2*(.073 if i==1 else -.012)
                dy=-r*sin(phi)*.81-.032-.142*dr**2
                z=1.48-.098*abs(2*t-1)-dr*(.78+.12*i+.052*cos(t*16+1.26*i))
                body.append(local(dx,dy,z))
                if b*j:
                    c=j*24+b
                    faces.extend([(c-25,c-24,c),(c-25,c,c-1)])
        add('cloak' if i==1 else 'wool',body,faces,1)
        layer('94 Torchlight')
        ox,oy,oz=cen(.77)
        for j in range(9):
            ang=tau*j/9
            ll=.44 if j==0 else u(.116,.348)
            radius=.063 if j==0 else u(.019,.044)
            k='core' if j==0 or j%3==1 else 'fire'
            dx=0 if j==0 else .046*cos(ang);dy=0 if j==0 else .046*sin(ang)
            rings=[]
            for q in range(7):
                t=q/6;rr=radius*(.036+sin(.48+t*2.65)**1.39)
                rings.append((ox+dx+.044*t*sin(t*4.4+i*2+j)+.076*t*t,oy+dy+.042*t*sin(t*3.1+j+i),oz+ll*t-.043,rr,.83*rr))
            shape(k,rings,8,1,True)
        for j in range(6):
            dz=u(.28,.65)
            xx=ox+u(-.115,.141)+dz*.12;yy=oy+u(-.1,.1)
            shape('core',[(xx,yy,oz+dz,.004,.004),(xx+.004,yy,oz+dz+.017,.0018,.0018)],4)
