"""Plot measured Blender armature, stone mesh and two sectional views. No source artwork."""
import sys,json,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
root=Path(sys.argv[1])
src=json.loads((root/'Measured.json').read_text('utf8'))
p,q=[s['bones'] for s in src['pose'][:2]]
S=2
W,H=2160,1400
bg='#101f25'; paper='#f5ecd8';muted='#a3bfbd';rules='#3c565b'
amber='#ffbd60'; sea='#66dbcc';coral='#ff7960';lilac='#d9b6fc'
colors=dict(axis=amber,pad=sea,edge=coral,mouth=lilac,base=paper)
plate=Image.new('RGB',(W*S,H*S),bg)
d=ImageDraw.Draw(plate)
dx=0
def pt(P):return round((P[0]+dx)*S),round(P[1]*S)
def poly(P,col):d.polygon([pt(v) for v in P],fill=col)
def line(P,col=rules,w=1):d.line([pt(v) for v in P],fill=col,width=round(w*S),joint='curve')
def dot(v,r,c,outline=None,w=1):
    x,y=v;d.ellipse([pt((x-r,y-r)),pt((x+r,y+r))],fill=c,outline=outline,width=round(S*w))
def blend(a,b,t):
    rgb=lambda s: [int(s[i:i+2],16) for i in [1,3,5]]
    return '#'+''.join('%02x'%round(x*(1-t)+y*t) for x,y in zip(rgb(a),rgb(b)))
def label(x,y,t,size=22,col=paper,font='segoeui',anchor='lm'):
    f=ImageFont.truetype('C:/Windows/Fonts/'+font+'.ttf',int(size*S))
    P=pt((x,y)); box=d.textbbox(P,t,font=f,anchor=anchor)
    assert box[0]>=0 and box[2]<S*W and box[1]>=0 and box[3]<S*H
    d.text(P,t,fill=col,font=f,anchor=anchor)
def dash(a,b,c=rules):
    a,b=map(np.array,(a,b));dv=b-a;L=np.linalg.norm(dv)
    for x in np.arange(0,L,11):line([a+x/L*dv,a+min(x+6,L)/L*dv],c,1.3)
def head(x,y,k,title):
    label(x,y,k,25,amber,'consolab');label(x+63,y-2,title,33,paper,'georgia')
def bone(a,b,c,gain=1):
    a,b=map(np.array,(a,b));v=b-a;L=np.linalg.norm(v)
    if L<1:return
    per=np.array([-v[1],v[0]])/L*min(6.6*gain,.12*L)
    C=a+v*.28
    line([a,b],bg,5*gain)
    poly([a,C+per,b,C-per],blend(c,bg,.32))
    poly([a,C-per,b],c)
    line([a,C+per,b,C-per,a],c,1.1*gain)
def stone(proj):
    verts=np.array(src['stone'][1:]).reshape(-1,100,3)
    v=verts.reshape(-1,3)
    co=np.array([proj(r) for r in v]).reshape(-1,100,2)
    a=np.roll(verts,-1,axis=1)-verts;b=np.diff(verts,axis=0)
    N=np.cross(b,a[:-1]); N/=np.linalg.norm(N,axis=2)[:,:,None]
    light=np.clip(N@np.array([.50,-.45,.56]),-.7,.8)
    rows=[]
    dot(proj((0,0,-12.5)),7,'#23393f')
    for i in range(len(co)-1):
        for j in range(100):
            k=(j+1)%100
            face=[co[i,j],co[i,k],co[i+1,k],co[i+1,j]]
            vtx=verts[i,j]
            shade=.22+.32*light[i,j]+.20*(1+vtx[2]/12.5)
            if i>=51:shade*=((66-i)/15)**1.35
            color=blend(bg,'#466067',max(0,shade))
            rows.append((proj([vtx[0],vtx[1],0])[1],face,color))
    for _,face,c in sorted(rows,key=lambda a:a[0]):
        poly(face,c)
    for height in [-.5,-2,-3.5,-5,-6.5,-8.5,-10.5]:
        pts=[]
        for path in verts.transpose(1,0,2):
            x,y=[np.interp(height,path[:,2],path[:,i]) for i in [0,1]]
            pts.append(proj([x,y,height]))
        line(pts+[pts[0]],'#527074' if height==-.5 else '#415960',1.25)
def model(bones,proj,angle=False):
    stone(proj)
    for j,k in enumerate('ABCDE'):
        pos=lambda pair:proj(bones[pair[0]][pair[1]])
        a,b=[list(map(pos,src['wires'][j*4+i])) for i in [0,2]]
        c='#24484d' if not angle or k in 'AE' else '#213940'
        poly(a+b[::-1],c)
        for i in [1,3]:line(list(map(pos,src['wires'][j*4+i])),'#508080',1.45)
        for loop in [a,b]:line(loop,'#92c4b8',1.8)
    for loop in src['wires'][20:]:line([proj(bones[n][t]) for n,t in loop],'#947fac',1.6)
    joints={}
    for n,(a,b,par,k) in bones.items():
        v,w=proj(a),proj(b);c=colors[k]
        if angle and n[0] in 'BCD' and k!='base':c=blend(c,bg,.46)
        gain={'axis':1.06,'pad':.76,'edge':.85,'mouth':.74,'base':1}[k]
        bone(v,w,c,gain)
        for u in (v,w):
            key=pt(u)
            if key not in joints or gain>joints[key][0]:joints[key]=(gain,u,c)
    for gain,u,c in joints.values():dot(u,4.3*gain,bg,c,1.9)
def arrow(a,b,c):
    a,b=map(np.array,(a,b));vec=(b-a)/np.linalg.norm(b-a);side=np.array([vec[1],-vec[0]])
    line([a,b],c,2);poly([b,b-vec*12+side*5,b-vec*12-side*5],c)
label(55,59,'Хлопун',59,paper,'georgia')
label(314,68,'Черновой скелет',34,muted,'georgia')
label(2104,62,'СТАРАЯ ЖИЛА    /    M6–1     •     01',23,amber,'consolab','rm')
line([(55,119),(2105,119)],rules,2)
head(56,167,'01','Покой  ·  вид сверху')
head(753,167,'02','Вынос двух лопастей')
head(1474,167,'03','Закрытый венец')



P=lambda v:np.array([365+v[1]*10.1,529+v[0]*10.1])
Q=lambda v:np.array([1079+10.1*v[1],529+10.1*v[0]])
model(p,P);model(q,Q,True)
for j in [0,4]:
    for row in [4*j,4*j+2]:
        pts=[Q(p[n][t]) for n,t in src['wires'][row]]
        for a,b in zip(pts[3:],pts[4:]):dash(a,b,'#abb8ae')
    s=1 if not j else -1
    arrow(Q((23,s*18,0)),Q((29.5,s*10,0)),amber)
for j,k in enumerate('ABCDE'):
    u=P(p[k+'.Axis8'][1])
    v=u+(u-[365,529])*.151
    label(*v,k,23,amber if k in 'AE' else muted,'consolab','mm')
for k in 'AE':
    v=Q(q[k+'.Axis8'][1]);label(v[0]+(28 if k=='A' else -28),v[1]-1,k,23,amber,'consolab','mm')
label(676,800,'Ø 51,4 см',23,paper,'segoeuib','rm')
dash((762,805),(814,805),'#abb8ae')
label(824,804,'В покое',21,muted)
line([(65,803),(166,803)],paper,3)
for i in [65,166]:line([(i,796),(i,810)],paper,2)
label(116,780,'10 см',19,paper,'segoeui','mm')
fold=src['pose'][2]['bones']
tilt3=.78
U=lambda v:np.array([1792+v[1]*10.1,537+10.1*(v[0]*math.sin(tilt3)-v[2]*math.cos(tilt3))])
stone(U)
for j in [2,1,3,4,0]:
    k='ABCDE'[j]
    pos=lambda pair:U(fold[pair[0]][pair[1]])
    a,b=[list(map(pos,src['wires'][j*4+i])) for i in [0,2]]
    poly(a+b[::-1],'#19343c' if j in [2,1,3] else '#23474d')
    for loop in [a,b]:line(loop,'#92c4b8',1.8)
    for n,(a,b,par,kind) in fold.items():
        if n[0]!=k or kind in ('base','mouth'):continue
        color=blend(colors[kind],bg,.62 if j==2 else .33 if j in [1,3] else .02)
        bone(U(a),U(b),color,.92 if kind=='axis' else .78)
        dot(U(b),3.7,bg,color,1.8)
label(1500,791,'Выемка под лопастью',22,paper)
line([(1591,767),(1591,721),(1657,680)],muted,1.5)
dot((1657,680),3.5,paper)
for x in [720,1440]:line([(x,157),(x,834)],rules)
line([(55,857),(2105,857)],rules,2)
dx=90
head(56,905,'04','Посадка в камне')

label(56,954,'Разрез по оси одной лопасти в покое.',23,muted)
dx=270
head(937,905,'05','Подворот края')
label(937,954,'Крайние ветви перед подхватом. Вид вдоль тела.',23,muted)
dx=90
line([(990,893),(990,1302)],rules)

# Uniform scale for the longitudinal section.
def profile(x,z):return np.array([122+18.3*x,1082-18.3*z])
g=[profile(x,z) for x,z in src['floor']]
poly(g+[(g[-1][0],1331),(g[0][0],1331)],'#253f47')
line(g,'#88aaa7',2.2)
dash(profile(0,0),profile(27.5,0),'#668689')
label(779,1061,'камень',20,muted,'segoeui','rm')
R=lambda v:profile(math.hypot(*v[:2]),v[2])
def show(bones,names,f,gain):
    points={}
    for n in names:
        a,b,_,k=bones[n];u,v=f(a),f(b)
        bone(u,v,colors[k],gain)
        for o in (u,v):points[pt(o)]=(o,colors[k])
    for u,c in points.values():dot(u,4.7*gain,bg,c,2.1)
show(p,['Base','A.Mouth']+['A.Axis'+str(i) for i in range(1,9)],R,1.26)
line([profile(0,-8.8),profile(8.5,-8.8)],muted,1.8)
for z in [0,-12.5]:
    x,y=profile(0,z);line([(x-38,y),(x-3,y)],muted)
line([(97,1082),(97,1311)],muted,1.2)
label(131,1194,'12,5 см',21,muted)
label(240,1268,'опора',21,paper)
line([(226,1269),(175,1269),(126,1285)],muted,1.4)
label(589,1211,'профиль ложа',21,paper)
line([(580,1209),(546,1209),(515,1184)],muted,1.4)
label(580,1016,'8 звеньев',21,amber)
line([(568,1016),(486,1016),(460,1034)],amber,1.3)
# Frontal projection of the two transverse branches. Body is a gauge only.
dx=270
def front(v):return np.array([1340+38*v[1],1279-38*v[2]])
line([(971,1279),(1710,1279)],muted,2)
poly([(971,1281),(1710,1281),(1710,1302),(971,1302)],'#233b42')
for prefix in ['A','E']:
    show(q,[prefix+'.'+s+'7.'+k for s in ['L','R'] for k in ['Pad','Edge']],front,1.42)
chest=[(1340+135*math.cos(t),1096+107*math.sin(t)) for t in np.linspace(0,2*math.pi,110)]
poly(chest,'#2b363b')
for a,b in zip(chest[::2],chest[1::2]):line([a,b],'#baac92',2)
label(1340,1078,'Грудь',26,paper,'georgia','mm')
label(1340,1115,'≈ 7 см',22,'#d4c7b2','segoeui','mm')
label(966,1030,'Наружный',20,muted)
label(966,1056,'край',20,muted)
line([(1036,1068),(1036,1100),(1010,1129)],muted,1.4)
label(1707,1030,'Условный',20,muted,'segoeui','rm')
label(1707,1056,'контур',20,muted,'segoeui','rm')
line([(1590,1051),(1516,1051),(1477,1072)],muted,1.4)
for s in [-1,1]:arrow((1340+s*85,1242),(1340+s*66,1211),coral)
label(1340,1318,'Между концами кромок 3,9 см',21,paper,'segoeui','mm')
dx=0
line([(55,1348),(2105,1348)],rules,1.6)
for x,c,t in [(61,amber,'Продольная цепь'),(593,sea,'Боковые ветви'),(1103,coral,'Подвижная кромка'),(1756,lilac,'Сегменты зева')]:
    bone((x,1373),(x+50,1373),c,.98);label(x+68,1372,t,22,paper)
plate.resize((W,H),Image.Resampling.LANCZOS).save(root/'ClapperFrame.png')
