"""Bake an unmodified expedition snapshot of Layer02 plus a curated population.
Input: release/Layer02/pack/1901-4.lyr. All geometry is in metres east, south.
No paths from the generator are exported to the player. Keep only the first date.
"""
from pathlib import Path
import argparse
from collections import Counter, deque
import hashlib
import json
from math import hypot
import struct

SHA = '550bd1670ddf4a438232986665cdd060eec9853bfa208e4462c0822b8ccc9d50'
parser = argparse.ArgumentParser()
parser.add_argument('packet',type=Path)
parser.add_argument('output',type=Path)
args = parser.parse_args()
raw = args.packet.read_bytes()
if hashlib.sha256(raw).hexdigest() != SHA:
    raise ValueError('Expected generated layer 1901-4.lyr from Layer02')
assert raw[:4]==b'LYR2'
first = 8+int.from_bytes(raw[4:8],'little')
book = json.loads(raw[8:first])
w,h,S = book['w'],book['h'],book['step']
assert (book['schema'],book['seed'],book['depth'],w,h,S)==('dolya.layers/2',1901,4,852,568,2.5)
snap=book['frames'][0]
assert snap['epoch']==0
n=w*h
assert len(raw)==first+n*(1+len(book['frames'])*3)
tile,heights,masks=[raw[first+i*n:first+(i+1)*n] for i in [1,2,3]]
marks={a['id']:a['cell'] for a in snap['marks']}
def xy(i):
    return i%w,i//w
def pos(i):
    x,y=xy(i)
    return [(x+.5)*S,(y+.5)*S]
def dist(i,j):
    return hypot(i%w-j%w,i//w-j//w)*S
steps=[1,w,-1,-w]
# The same walkability for all four profiles is an observed property of this snapshot.
# Fail on a different contract instead of treating a one-way edge as open.
flags=bytearray(n)
for i,m in enumerate(masks):
    if not m: continue
    for d,delta in enumerate(steps):
        j=i+delta
        assert 0<=j<n and dist(i,j)==S
        if m & (m>>4) & (1<<d) and masks[j] & (masks[j]>>4) & (1<<(d^2)):
            flags[i]|=1<<d
            assert abs(heights[i]-heights[j])<=3
for i,f in enumerate(flags):
    assert bool(f)==(tile[i]==1)
    if f:
        assert all(bool(f&(1<<d))==bool(flags[i+step]) for d,step in enumerate(steps))
def bfs(start):
    q=deque([start])
    cost={start:0}
    while q:
        i=q.popleft()
        for d,delta in enumerate(steps):
            j=i+delta
            if (flags[i] & (1<<d)) and j not in cost:
                cost[j]=cost[i]+1
                q.append(j)
    return cost
source=marks['up2']
reach=bfs(source)
assert len(reach)==165619 and set(marks.values())<=reach.keys()
assert all(flags[source+dx+dy*w]==15 for dx in range(-3,4) for dy in range(-3,4))
# Distance to an edge in cells helps choose open fighting and regrouping sites.
edge=bytearray(n)
for i in reach: edge[i]=int(flags[i]!=15)
front=deque(i for i in reach if edge[i]==1)
while front:
    i=front.popleft()
    for delta in steps:
        j=i+delta
        if flags[j] and not edge[j]:
            edge[j]=edge[i]+1
            front.append(j)

def near(coord,clearance=1,wall=False,avoid=(),apart=0):
    ix,iy=coord
    best=None
    for radius in range(32):
        for y in range(iy-radius,iy+radius+1):
            for x in range(ix-radius,ix+radius+1):
                if max(abs(x-ix),abs(y-iy))!=radius: continue
                i=y*w+x
                if i not in reach or edge[i]<clearance:continue
                if wall and not any(tile[i+v]==0 for v in steps):continue
                if any(dist(i,j)<apart for j in avoid):continue
                score=(x-ix)**2+(y-iy)**2
                if not best or score<best[0]:best=(score,i)
        if best and radius*radius>=best[0]:return best[1]
    raise ValueError(('No eligible cell',coord))

# Anchors are approximate art-direction coordinates. Only dry, connected cells are used.
places={name:pos(i) for name,i in marks.items()}
via={}
for name,coord in {
    'bend':(175,267), 'ridge':(177,223),'fork':(217,185),
    'ford':(268,202),'bank':(305,210),'seam':(340,216),
    'slit':(351,236),'post':(370,247),'narrows':(311,248),
    'lower':(267,268),'tail':(223,285),'south':(187,292),
    'lookout':(164,274),'cross':(165,254),'cove':(250,193),
}.items():
    via[name]=near(coord,2)
    places[name]=pos(via[name])
locations={**marks,**via}
# No luminous pedestal for premium deposits. The face is just inside a rock boundary.
# The separate approach point is guaranteed to be walkable.
finds=[]
anchors=[]
def vein(key,kind,coord,group,clue):
    i=near(coord,1,True,anchors,24.)
    x,y=pos(i)
    sides=[(d,k) for d,k in enumerate(steps) if tile[i+k]==0]
    d,rock=max(sides,key=lambda e:edge[i-e[1]])
    dx,dy=[(1,0),(0,1),(-1,0),(0,-1)][d]
    centre=[x+dx*1.04,y+dy*1.04]
    bearing=[-dx,-dy]
    sample=dict(id=key,kind=kind,cell=i,p=centre,normal=bearing,approach=[x,y],district=group,sign=clue)
    anchors.append(i)
    finds.append(sample)
for k,kind,x,y,group,clue in [
    ('fleck','chip',155,272,'У подъёма','Светлая крошка на кромке'),
    ('mirror','mica',178,265,'У расщелины','На камне блестят пластинки'),
    ('iron_a','iron',181,234,'Северная стенка','В трещине тонкие рыжие полосы'),
    ('dust','mica',197,198,'Под выступом','Чёрный песок в осыпи'),
    ('iron_b','iron',233,193,'У старых меток','Прожилки вдоль скола'),
    ('glass','chip',264,173,'У спуска','Светлая крошка под стеной'),
    ('dark','rare',275,211,'У малой заводи','Тёплый шов без мха'),
    ('iron_c','iron',302,205,'Над озером','Полоса ржавой крошки'),
    ('mirror_b','mica',325,202,'Длинный карниз','Мокрая слюда у камня'),
    ('iron_d','iron',354,225,'К востоку от озера','Ржавчина под сухой коркой'),
    ('iron_e','iron',373,244,'У стоянки','Слоистый скол у стены'),
    ('rare_e','rare',340,248,'Над проливом','Ободок высохшей породы'),
    ('iron_f','iron',298,255,'Перешеек','Красная пыль в каменном шве'),
    ('iron_g','iron',246,258,'У большой воды','Сухая рыжая борозда'),
    ('dark_w','rare',209,281,'К югу от перевала','Край известняка тёплый'),
    ('vein_w','iron',182,268,'Развилка у входа','Проступили тёмные пластинки'),
    ('west','chip',120,269,'Короткий ход','Осколки в осыпи'),
    ('iron_s','iron',291,365,'Южный обход','Кромка скола рыжая'),
    ('iron_n','iron',352,146,'Дальний север','Пыль под сухим сколом'),
]:
    vein(k,kind,(x,y),group,clue)

patrols=[]
reserved=[source,*anchors]
for key,kind,size,x,y,tx,ty in [
    ('tracks','hound',3,163,271,176,261),
    ('teeth','hound',4,177,223,164,203),
    ('watch','listener',2,216,187,209,187),
    ('pack','hound',4,260,184,239,178),
    ('lowbank','hound',3,293,206,313,214),
    ('patrol','hound',5,344,215,313,210),
    ('den','listener',2,357,234,347,221),
    ('camp','brute',1,358,248,363,248),
    ('south','hound',4,271,268,248,283),
    ('runners','hound',3,221,291,190,293),
    ('cave','hound',3,117,278,108,282),
    ('pass','hound',3,335,168,318,172),
    ('far','listener',2,298,351,295,361),
]:
    a=near((x,y),3,False,reserved,9)
    b=near((tx,ty),2)
    assert dist(a,source)>32
    members=[]
    for j in range(size):
        v=near(xy(a),2,False,reserved,3.8)
        reserved.append(v)
        members.append(pos(v))
    patrols.append(dict(id=key,kind=kind,home=pos(a),to=pos(b),spawn=members))

meta=dict(schema='action.layer.1',name='У Старого озера',w=w,h=h,step=S,seed=book['seed'],depth=4,
          epoch=snap['epoch'],source_sha256=SHA,ground_count=len(reach),places=places,finds=finds,patrols=patrols)
# Keep as a single embedded binary. The generated inputs stay out of version control.
header=json.dumps(meta,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8')
output=b'ACT1'+struct.pack('<I',len(header))+header+tile+heights+flags
args.output.parent.mkdir(exist_ok=True,parents=True)
args.output.write_bytes(output)
print('LEVEL',w,h,S,'alive floor',len(reach),'bytes',len(output),'sha',hashlib.sha256(output).hexdigest())
print('FINDS',dict(Counter(a['kind'] for a in finds)),'entities',len(reserved)-len(anchors)-1)
print('APPROACH',[(f['id'],xy(f['cell']),reach[f['cell']]) for f in finds])
