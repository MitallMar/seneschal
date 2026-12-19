"""Bake an expedition snapshot of Layer02 plus a curated population.
Input: release/Layer02/pack/1901-4.lyr or 3262-1.lyr. All geometry is in metres east, south.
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
IV_SHA = SHA
I_SHA = '542dc5f5425e6bb5b57344667722a9f27d93d3ec6959aa7a80d40a8a4f935881'
SHA = hashlib.sha256(raw).hexdigest()
if SHA not in (I_SHA, IV_SHA):
    raise ValueError('Expected generated layer 3262-1.lyr or 1901-4.lyr from Layer02')
one = SHA == I_SHA
assert raw[:4]==b'LYR2'
first = 8+int.from_bytes(raw[4:8],'little')
book = json.loads(raw[8:first])
w,h,S = book['w'],book['h'],book['step']
expected=('dolya.layers/2',3262,1,960,640,2.5) if one else ('dolya.layers/2',1901,4,852,568,2.5)
assert (book['schema'],book['seed'],book['depth'],w,h,S)==expected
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
source=marks['mouth' if one else 'up2']
reach=bfs(source)
assert len(reach)==(214511 if one else 165619) and set(marks.values())<=reach.keys()
# Ignore inaccessible islands for navigation. Keep the original surface classification.
for i in range(n):
    if i not in reach:
        flags[i]=0
for i in reach:
    assert tile[i]==1 and all(bool(flags[i]&(1<<d))==bool(flags[i+step]) for d,step in enumerate(steps))
assert all(flags[source+dx+dy*w]==15 for dx in range(-3,4) for dy in range(-3,4))
# A permanent timber crossing links the two banks of the narrow feeder.
# This is the only geometry overlay. The original LYR remains untouched.
if one:
    tile, heights=bytearray(tile),bytearray(heights)
    for x in (382,383):
        i=27*w+x
        assert tile[i]==2 and not flags[i] and flags[i-w] and flags[i+w]
        tile[i]=5
        heights[i]=(heights[i-w]+heights[i+w])//2
        for d,delta in enumerate(steps):
            j=i+delta
            if flags[j]:
                assert abs(heights[i]-heights[j])<=3
                flags[i]|=1<<d
                flags[j]|=1<<(d^2)
    reach=bfs(source)
    assert len(reach)==214513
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
if one: places['bridge']=[383*S,27.5*S]
via={}
anchors_i={
    'fork':(440,67), 'turn':(420,51), 'high':(406,31), 'niche':(383,29),
    'arch':(360,21), 'bank':(330,44), 'guard':(340,61), 'watch':(344,72),
    'shallows':(349,91), 'hall':(365,116), 'south':(395,126), 'cut':(417,111),
    'gate':(428,92), 'cliff':(483,77), 'pit':(496,118), 'west':(303,143), 'lip':(495,90),
    'shelf':(392,119), 'westbank':(329,128), 'ledge':(289,166), 'slope':(283,191),
}
for name,coord in (anchors_i if one else {
    'bend':(175,267), 'ridge':(177,223),'fork':(217,185),
    'ford':(268,202),'bank':(305,210),'seam':(340,216),
    'slit':(351,236),'post':(370,247),'narrows':(311,248),
    'lower':(267,268),'tail':(223,285),'south':(187,292),
    'lookout':(164,274),'cross':(165,254),'cove':(250,193),
}).items():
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
samples_i=[
    ('fleck','chip',444,72,'Перед развилкой','Мелкий блеск у подошвы стены'),
    ('mirror','mica',431,64,'Над тропой','Серые чешуйки на ребре'),
    ('iron_a','iron',419,50,'Колено','Ржавая пыль вдоль стены'),
    ('dust','mica',409,41,'У трёх зубцов','Блеск на срезе'),
    ('iron_b','iron',400,33,'Под сводом','Лиловый налёт у скола'),
    ('splinter','chip',381,28,'Сухая галерея','Осыпь у стены'),
    ('dark','rare',364,16,'Горб','Камень теплее воздуха'),
    ('iron_c','iron',347,26,'У спуска к воде','Тонкая ржавая корка'),
    ('mirror_b','mica',318,44,'За озером','Блестит под ногами'),
    ('seam','rare',344,67,'Глухой берег','По камню бежит тёмный шов'),
    ('iron_d','iron',350,83,'У южной кромки','Чёрный след на известняке'),
    ('iron_e','iron',362,101,'У выхода в зал','Слоистый скол у стены'),
    ('iron_f','iron',390,115,'Северная стена','Тяжёлая красная пыль'),
    ('dark_s','rare',402,117,'Пустой карман','В теснине тянет теплом'),
    ('rim','mica',423,101,'У развилки','Поверхность как зеркало'),
    ('cut','chip',421,89,'Короткая тропа','Крошка под выступом'),
    ('iron_g','iron',449,100,'У каменной иглы','Сухая рыжая борозда'),
    ('east','iron',475,65,'Над провалом','На песке чешуйки руды'),
    ('far_e','rare',491,88,'Восточный карниз','Пласты сходятся у трещины'),
    ('south','iron',480,102,'У красной осыпи','Тёмная пыль на кромке'),
    ('west','iron',303,120,'К западному спуску','От обуха остался след'),
    ('first','rare',263,222,'Ниже спуска','В глубине мерцает огонь'),
]
for k,kind,x,y,group,clue in (samples_i if one else [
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
]):
    vein(k,kind,(x,y),group,clue)

patrols=[]
reserved=[source,*anchors]
packs_i=[
    ('tracks','hound',3,436,66,427,64),
    ('teeth','hound',4,416,46,412,39),
    ('watch','listener',4,400,29,387,30),
    ('arch','listener',5,368,22,360,17),
    ('den','hound',5,336,38,343,31),
    ('shore','brute',5,345,84,345,77),
    ('road','hound',4,357,104,371,111),
    ('hall','listener',5,396,124,403,132),
    ('gate','hound',4,421,99,427,96),
    ('sentry','hound',3,476,77,484,79),
    ('abyss','brute',5,498,85,489,76),
    ('red','listener',4,478,116,458,110),
    ('west','brute',5,308,113,315,120),
    ('down','brute',6,279,206,293,199),
]
for key,kind,size,x,y,tx,ty in (packs_i if one else [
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
]):
    a=near((x,y),3,False,reserved,9)
    b=near((tx,ty),2)
    assert dist(a,source)>32
    members=[]
    for j in range(size):
        v=near(xy(a),2,False,reserved,3.8)
        reserved.append(v)
        members.append(pos(v))
    patrols.append(dict(id=key,kind=kind,home=pos(a),to=pos(b),spawn=members))

meta=dict(schema='action.layer.1',name='У Старого озера',w=w,h=h,step=S,seed=book['seed'],depth=book['depth'],
          epoch=snap['epoch'],source_sha256=SHA,ground_count=len(reach),places=places,finds=finds,patrols=patrols)
# Keep as a single embedded binary. The generated inputs stay out of version control.
header=json.dumps(meta,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8')
output=b'ACT1'+struct.pack('<I',len(header))+header+tile+heights+flags
args.output.parent.mkdir(exist_ok=True,parents=True)
args.output.write_bytes(output)
print('LEVEL',w,h,S,'alive floor',len(reach),'bytes',len(output),'sha',hashlib.sha256(output).hexdigest())
print('FINDS',dict(Counter(a['kind'] for a in finds)),'entities',len(reserved)-len(anchors)-1)
print('APPROACH',[(f['id'],xy(f['cell']),reach[f['cell']]) for f in finds])
