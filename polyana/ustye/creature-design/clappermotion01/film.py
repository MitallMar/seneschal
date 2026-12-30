"""Motion study. All projections use the evaluated coordinates from Hunt.blend."""
import sys,math,subprocess
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import cv2 as cv
import motion as m,prey
from motion import V,unit,mix,step,pi,cos,sin,radians
cv.setNumThreads(2)
src,out=map(Path,sys.argv[-2:])
m.load(src)
data=np.load(out/'Readback.npz')
rig=data['rig'];rat=data['rat']
names=data['names'].tolist();limbs=data['limbs'].tolist()
W,H=1920,1080
bg=(12,28,34);ivory=(255,238,188);paper=(247,240,222);grey=(163,193,194)
edge=(255,106,82);axis=(255,184,78);pad=(91,224,202);mouth=(212,156,255)
pal={'mouth':mouth,'edge':edge,'axis':axis,'pad':pad,'base':grey}
def shade(c,k):return tuple(max(0,min(255,round(a*k+b*(1-k)))) for a,b in zip(c,bg))
def pt(p):return (int(p[0]+.5),int(p[1]+.5))
def line(im,p,c,w=1,cl=False):
    cv.polylines(im,[np.rint(p).astype('i')],cl,c,w,cv.LINE_AA)
def dot(im,p,r,c):cv.circle(im,pt(p),r,c,-1,cv.LINE_AA)
def poly(im,p,c):cv.fillConvexPoly(im,np.rint(p).astype('i'),c,cv.LINE_AA)
@lru_cache(None)
def labelmask(text,size,font):
    f=ImageFont.truetype('C:/Windows/Fonts/'+font+'.ttf',size)
    box=f.getbbox(text,anchor='lm')
    mask=Image.new('L',(box[2]+10,size*2))
    ImageDraw.Draw(mask).text((3,size),text,font=f,anchor='lm',fill=255)
    return np.array(mask)[:,:,None].astype('f')/255
def text(im,x,y,s,size=25,c=paper,font='segoeui',anchor='l'):
    alpha=labelmask(s,size,font)
    h,w=alpha.shape[:2];x=round(x-({'l':0,'r':1,'m':.5}[anchor])*w);y=round(y-h/2)
    a=im[y:y+h,x:x+w]
    a[:]=(a*(1-alpha)+V(c,'f')*alpha).astype('uint8')
def bone(im,a,b,c,k=1,thin=False):
    diff=b-a;L=math.hypot(*diff)
    if L<1:return
    per=V([-diff[1],diff[0]])/L*min(k*7.5,max(1.7,L*.113))
    mid=a+diff*.285
    line(im,[a,b],(9,24,29),max(3,int(7*k)))
    poly(im,[a,mid+per,b,mid-per],shade(c,.62))
    poly(im,[a,mid-per,b],c)
    line(im,[a,mid+per,b,mid-per],c,1,True)
    rad=max(3,round(5*k))
    dot(im,a,rad+1,bg);dot(im,a,rad,c);dot(im,a,max(1,rad-2),bg)
    dot(im,b,rad,bg);dot(im,b,rad-1,c)
def camera(az,tilt):
    a,e=radians(az),radians(tilt)
    return V([[cos(a),sin(a),0],[sin(a)*sin(e),-cos(a)*sin(e),-cos(e)],[sin(a)*cos(e),-cos(a)*cos(e),sin(e)]])
@lru_cache(None)
def ground(az,tilt,scale):
    M=camera(az,tilt);ox,oy=880,650
    im=np.empty((1310,2680,3),'uint8');im[:]=bg
    def P(p):return V(p)@M[:2].T*scale+[ox,oy]
    grid=(22,43,49)
    for t in range(-100,131,5):
        line(im,P([[t,-119,0],[t,119,0]]),grid)
        line(im,P([[-130,t,0],[140,t,0]]),grid)
    verts=V(m.ref['stone'][1:]).reshape(-1,100,3)
    v=verts.reshape(-1,3)
    co=P(v).reshape(-1,100,2)
    a=np.roll(verts,-1,axis=1)-verts;b=np.diff(verts,axis=0)
    N=np.cross(b,a[:-1]); N/=np.linalg.norm(N,axis=2)[:,:,None]
    light=np.clip(N@np.array([.50,-.45,.56]),-.7,.8)
    rows=[]
    dot(im,P([0,0,-12.5]),14,(30,52,59))
    for i in range(len(co)-1):
        for j in range(100):
            k=(j+1)%100
            face=[co[i,j],co[i,k],co[i+1,k],co[i+1,j]]
            vtx=verts[i,j]
            diff=.22+.30*light[i,j]+.26*(1+vtx[2]/12.5)
            if i>=54:diff*=((66-i)/12)**1.05
            rows.append((vtx[:2]@M[2,:2],face,shade((58,91,100),max(0,diff))))
    for _,face,c in sorted(rows,key=lambda a:a[0]):poly(im,face,c)
    for z in [-.5,-2,-3.5,-5,-6.5,-8.5,-10.5]:
        pts=[]
        for path in verts.transpose(1,0,2):
            x,y=[np.interp(z,path[:,2],path[:,i]) for i in [0,1]]
            pts.append(P([x,y,z]))
        line(im,pts,(76,112,118) if z==-.5 else (57,85,91),1,True)
    return im
def snapshot(i):
    i=min(i,len(rig)-1);j=int(i);k=min(len(rig)-1,j+1)
    return dict(zip(names,mix(rig[j],rig[k],i-j))),dict(zip(limbs,mix(rat[j],rat[k],i-j)))
def scene(b,r,view,t):
    if view==0:
        u=step(.4,4.76,t)
        high=step(3,4.24,t);settle=step(4.29,5.35,t)
        az,tilt,k,off=17,41,19.5,V([683+u*255,550+106*high-70*settle]);zoom=1-.08*high+.25*settle
    elif view==1:
        az,tilt,k,off=5,13,30.7,V([-218,732]);zoom=1.
    else:
        az,tilt,k,off=0,87,15.6,V([835+117*step(2.9,4.5,t),544]);zoom=1.
    M=camera(az,tilt)
    def P(p):return V(p)@M[:2].T*(k*zoom)+off
    film=cv.warpAffine(ground(az,tilt,k),np.array([[zoom,0,off[0]-880*zoom],[0,zoom,off[1]-650*zoom]]),(W,H),borderValue=bg)
    # Muted projections on the floor help read elevation of feet and the grasp.
    for n in ('ForeLPaw','ForeRPaw','HindLPaw','HindRPaw'):
        a=r[n].copy(); height=a[0,2];a[:,2]=0
        if a[0,0]>21:
            line(film,P(a),(11,24,26),10)
            if height<.23:line(film,P(a),(235,194,123),3)
    # The armature stays visible through the stone. Far half muted as a depth cue.
    ordered='BACDE' if view==0 else 'CDBEA'
    if view==1:ordered=['A','E']
    for c in ordered:
        j='ABCDE'.index(c)
        strongest=c in 'AE'
        lum=(1. if strongest else .56+.24*step(3.55,4.45,t))
        if view==1 and c=='E': lum=.43
        if view==0 and c=='A': lum=.81
        for path in m.wires[4*j:4*j+4]:
            seq=P([b[n][u] for n,u in path])
            line(film,seq,shade((116,178,175),lum*.87),2 if len(seq)>6 else 1)
        for n in [n for n in names if n[0]==c and not n.endswith('Mouth') and n!='Base']:
            kind=m.rest[n][-1]
            if view==1 and n.startswith('E.R'):continue
            u,v=P(b[n]);z=(.68 if kind=='pad' else .99 if kind=='edge' else 1.17)
            if view==1:z*=1.24
            if kind=='edge' and n in ['A.R7.Edge','E.L7.Edge']:z*=1.28
            bone(film,u,v,shade(pal[kind],lum),z)
    if view!=1:
        for path in m.wires[20:]:
            line(film,P([b[n][u] for n,u in path]),shade(mouth,.57),2)
        for c in 'ABCDE':bone(film,*P(b[c+'.Mouth']),mouth,.76)
        q=P([b[c+'.Mouth'][1] for c in 'ABCDE'])
        line(film,q,mouth,3,True)
    submerged=step(4.22,4.87,t)*.78
    if submerged>0:base=film.copy()
    curves=prey.rings(r)
    for i,ring in enumerate(curves):
        line(film,P(ring),shade(ivory,.75 if i in (0,4,7) else .57),2 if i in (0,4,7) else 1)
    for n in limbs:
        if n=='Sternum' or n.startswith('Ear'):continue
        a,e=P(r[n])
        if n.startswith('Tail'):
            radius=round(4.5-2.6*int(n[-2:])/9)
            line(film,[a,e],bg,2*radius+3);line(film,[a,e],ivory,2*radius-1)
            dot(film,a,radius,shade(ivory,.65))
        else:
            c=shade(ivory,.76) if ('L' in n and view!=2) else ivory
            bone(film,a,e,c,1.12 if n in ['Thorax','Head','Chest','Rump'] else .91)
        if n.endswith('Paw') and r[n][0,2]<.23:dot(film,e,4,paper)
    dot(film,P(r['Head'][1]),6,ivory)
    for n in ['EarL','EarR']:
        if n=='EarL' and view!=2:continue
        u=r[n].mean(0);v=r['Head'][1]
        dot(film,P(mix(u,v,.44)),4,paper)
    if submerged>0:cv.addWeighted(film,1-submerged,base,submerged,0,film)
    return film
def front(im,b,r,t):
    im[104:974,1240:]=bg
    section=im.copy()
    cv.line(im,(1240,121),(1240,943),(68,95,98),1,cv.LINE_AA)
    cx=1578;G=723;k=16+11*step(1.63,1.96,t)
    def P(p):
        a=V(p)
        return a[...,[1,2]]*[k,-k]+[cx,G]
    for i in range(-2,3):
        x=cx+i*135;line(im,[(x,231),(x,G)],(23,44,51))
    for i in range(1,5):line(im,[(1268,G-135*i),(1890,G-135*i)],(23,44,51))
    c=r['Thorax'][0]
    x,y=P(c)
    text(im,cx,157,'Поперёк груди',32,paper,'georgia','m')
    xmid=b['A.Axis7'][1,0]
    yy=np.linspace(-308/k,308/k,151)
    groundpts=np.column_stack([yy*0+xmid,yy,yy*0])
    groundpts[:,2]=-m.gap(groundpts)
    line(im,P(groundpts),grey,2)
    for x0,y0 in P(groundpts)[::4]:line(im,[(x0,y0+12),(x0+9,y0+2)],(61,89,95))
    dot(im,(x,y),round(3.5*k),shade(ivory,.075))
    cv.circle(im,pt((x,y)),round(3.5*k),ivory,2,cv.LINE_AA)
    dot(im,(x,y),5,ivory)
    for a in ('A','E'):
        for side in ['L','R']:
            for kind in ['Pad','Edge']:
                n=a+'.'+side+'7.'+kind
                u,v=P(b[n]);bone(im,u,v,pad if kind=='Pad' else edge,1.35)
        n=a+('.R7.Edge' if a=='A' else '.L7.Edge')
        tip=P(b[n][1])
        if 2.084<t<3.96:
            cv.circle(im,pt(tip),14,edge,2,cv.LINE_AA);dot(im,tip,5,paper)
    im[:,:1241]=section[:,:1241]
    text(im,cx,872,'Сечение по кромкам лопастей',24,grey,'segoeui','m')
def layout(f):
    if f<330:return 0,f
    if f<600:return 1,86+(f-330)/3
    return 2,165+(f-600)/2
def frame(f):
    view,i=layout(f);t=i/60;b,r=snapshot(i)
    img=scene(b,r,view,t)
    if view==1:front(img,b,r,t)
    img[:104]=bg;img[974:]=bg
    line(img,[(52,101),(1867,101)],(49,83,89),2)
    label=['Захват','Подхват снизу','Тяга к зеву'][view]
    text(img,49,47,'Хлопун',47,paper,'georgia')
    line(img,[(257,30),(257,73)],(105,138,136))
    text(img,285,53,label,31,grey)
    text(img,1865,54,['ОБЩИЙ ВИД    /    1×','СБОКУ    /    ⅓×','СВЕРХУ    /    ½×'][view],26,axis,'segoeuib','r')
    labels=['Подход','Бросок','Подворот края','Подъём груди','Задние лапы отрываются','Тяга к зеву','Смыкание']
    phase=sum(t>=u for u in [1.4,1.90,2.10,2.65,2.94,4.07])
    line(img,[(55,976),(1864,976)],(46,75,79),3)
    x=55+1809*(f-[0,330,600][view])/[329,269,329][view]
    line(img,[(55,976),(x,976)],axis,3)
    text(img,53,1027,labels[phase],30,paper,'segoeuib')
    for x,c,s in [(1037,ivory,'Скребок'),(1301,edge,'Кромки'),(1551,mouth,'Зев')]:
        dot(img,(x,1028),7,c);text(img,x+17,1026,s,25,grey)
    text(img,1865,1027,'0%d / 03'%(view+1),25,grey,'consola','r')
    return img
def samples():
    I=[44,147,197,252,282,312,337,436,512,589,763,852]
    grid=[]
    for f in I:grid.append(cv.resize(frame(f),(640,360),interpolation=cv.INTER_AREA))
    poster=np.vstack([np.hstack(grid[j:j+3])for j in range(0,len(grid),3)])
    cv.imwrite(str(out/'Guide.jpg'),poster[:,:,::-1],[cv.IMWRITE_JPEG_QUALITY,94])
def render():
    refs=[]
    cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-s','1920x1080','-pix_fmt','rgb24','-r','60','-i','-',
        '-an','-vcodec','libx264','-preset','fast','-threads','5','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(out/'Clapper.mp4')]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        for i in range(930):
            img=frame(i);p.stdin.write(img)
            refs.append(cv.resize(img,(240,135),interpolation=cv.INTER_AREA))
        p.stdin.close();assert p.wait()==0
    cap=cv.VideoCapture(str(out/'Clapper.mp4'));err=[]
    for ref in refs:
        ok,img=cap.read();assert ok
        q=cv.resize(img,(240,135),interpolation=cv.INTER_AREA)[:,:,::-1]
        err.append(cv.absdiff(q,ref).mean())
    assert not cap.read()[0] and max(err)<6
    print(len(err),'frames / mean, peak',np.mean(err),max(err),'at',np.argmax(err))
if __name__=='__main__':
    if '--movie' in sys.argv:render()
    else:samples()
