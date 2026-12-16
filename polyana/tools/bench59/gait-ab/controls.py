from pathlib import Path
import copy, json
from hashlib import sha256
w=Path.cwd()
h=w/"judge"
h.mkdir(exist_ok=True)
def sample(x="one",floor=2,slow=800,walk=1050):
    frames=[]
    t=0
    px=0
    for stage in ("start","slow","ramp","walk","stop"):
        for j in range(4):
            t += (1,2,3,4)[j]
            dist=(slow if stage=="slow" else walk)/4
            if j: px+=dist*(1 if j!=2 else -2)
            frames.append([100+len(frames)*3,t,stage,px,71,floor+1,floor+2])
    return dict(id=x,variant="X",offset=777,floor=floor,frames=frames)
tests={}
def add(name,*args):
    tests[name]=list(args)
add("clean",sample())
a=sample(floor=-10)
a["frames"][8][5]=-10.5
a["frames"][9][6]=-10.50001
a["frames"][10][5]=-10.1
add("threshold",a)
a=sample()
a["frames"][6][-2:]=[0,0]
a["frames"][16][-1]=1
a["frames"][17][-2:]=[1,1]
add("ties",a)
a=sample()
a["frames"][0][-1]=1.75
a["frames"][12][-2]=1.45
a["frames"][19][-1]=-2
add("edges",a)
a=sample()
for z in a['frames']:
    z[3],z[4]=z[3]*.6,z[3]*.8
add("diagonal",a)
add("limits",sample("lo",slow=750,walk=1000),sample("hi",slow=875,walk=1125))
add("speed",sample("s1",slow=749),sample("s2",walk=1126),sample("s3",slow=876),sample("s4",walk=999))
a=sample("reordered",9999)
a['frames'][14][-2:]=[9998,9997]
add("multi",a,sample("another",-333))
invalid={}
for key in ("missing","speedtime","duplicate","nan","wrongtype"):
    a=sample()
    if key=="missing":del a['floor']
    if key=="speedtime":a['frames'][-1][1]=a['frames'][-2][1]
    if key=="duplicate":a['id']='valid'
    if key=="nan":a['frames'][14][6]=float('nan')
    if key=="wrongtype":a['frames'][2][3]="17"
    invalid[key]=[sample('valid'),a]
for group,items in [("case",tests),("bad",invalid)]:
    for name,val in items.items():
        (h/f"{group}_{name}.json").write_text(json.dumps(val))
print("controls",len(tests),len(invalid))
