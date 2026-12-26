"""Author the fitted crystal sockets, three removable crops & the old shore pit props."""
import json, math, random, struct, subprocess, sys
from pathlib import Path
art = Path(sys.argv[1] if len(sys.argv)>1 else 'C:/Polyana/Dolya/art/Strata01')
cli = sys.argv[2] if len(sys.argv)>2 else 'C:/Polyana/Tools/Sculta/0.5.1/sculta.exe'
rng = random.Random(3262)
r = rng.uniform

def mesh(title, parts):
    src = art/'source'/(title+'.sculta')
    dst = art/'Etude'/'kits'/(title+'.glb')
    src.write_text('units("m")\n'+'\n'.join(parts)+'\n', encoding='utf8')
    result = subprocess.run([cli,'eval','--strict','--scene','--out',dst,src],capture_output=True,encoding='utf8')
    if result.returncode:
        print(result.stderr[:900],result.stdout[-300:])
        raise RuntimeError(title)
    b = dst.read_bytes()
    nodes = json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]])['nodes']
    assert all(n['extras']['sculta']['watertight'] and not n['extras']['sculta']['non_manifold_edges'] for n in nodes)
    print(title,len(nodes),'closed parts',sum(n['extras']['sculta']['tris'] for n in nodes),'triangles')
    return nodes

def loop(rx,ry,x=0,y=0,n=8,phase=0):
    return '['+','.join(f'({x+rx*math.cos(phase+i*math.tau/n):.5f},{y+ry*math.sin(phase+i*math.tau/n):.5f})' for i in range(n))+']'

# Local +Y goes into the wall. The petal bases and the sockets share angles.
centers=[(-.85,.04,.13,.61,9,-30,1),(-.49,.18,.165,.94,2,-15,2),(-.06,.14,.208,1.31,-8,9,3),(.41,.14,.146,.91,4,26,2),(.76,.02,.113,.62,16,36,1),(-.28,-.225,.112,.51,33,-12,1),(.14,-.201,.124,.64,28,21,1)]
body = 'loft([(-0.15,'+loop(1.43,.79,n=11)+'),(0.27,'+loop(1.36,.71,-.07,.02,n=11)+'),(0.51,'+loop(1.17,.54,0,.03,n=11)+')])'
gems=[[],[],[]]
for i,(x,y,a,h,p,t,batch) in enumerate(centers):
    rot=f' | rot({p},{t},{i*39+6}) | move({x},{y},0.51)'
    body+=f' | cut(cyl({a*1.03:.5f},0.92,segs=6,z0=-0.26){rot})'
    base=loop(a,a,n=6)
    cap=loop(a*.84,a*.84,a*.09,0,n=6)
    end=loop(a*.045,a*.045,a*.39,a*.22,n=6)
    for style in range(3):
        H=h*[1,.70,1.08][style]
        if style==1:
            cap=loop(a*1.11,a*.81,a*.04,0,n=6)
            end=loop(a*.77,a*.59,a*.08,0,n=6)
        if style==2:
            cap=loop(a*.62,a*.6,a*.18,0,n=6)
            end=loop(.003,.003,a*.41,a*.2,n=6)
        gems[style].append(f'crystal{batch}_{i} = loft([(-0.224,{base}),(0.061,{base}),({H*[.78,.74,.46][style]:.4f},{cap}),({H},{end})])'+rot+' | flat()')
all_parts=['matrix = '+body+' | flat()']
for i in range(32):
    phi=i*math.tau/32
    x,y=math.cos(phi)*1.12,math.sin(phi)*.57
    z=r(.14,.28)
    all_parts.append(f'bed{i} = icosphere(1,subdiv=0) | scale({r(.15,.43):.4f},{r(.18,.34):.4f},{r(.19,.32):.4f}) | rot({r(-12,10):.3f},-12,{r(-30,20):.2f}) | move({x:.4f},{y:.4f},{z:.4f}) | flat()')
for i in range(21):
    x=r(-1.04,1.04)
    y=-.46*(1-abs(x)*.27)+r(-.06,.03)
    a=r(.034,.074)
    all_parts.append(f'splint{1+i%3}_{i} = cone({a:.4f},{a*.15:.4f},{r(.14,.39):.4f},segs={4+i%3},z0=-0.06) | rot({r(22,53):.3f},{x*37:.2f},{r(2,177):.2f}) | move({x:.4f},{y:.4f},.454) | flat()')
for variant,stems in zip(['vein','amber','needle'],gems):
    mesh(variant,all_parts+stems)
parts=[]
def timber(kind,pos,dims,angle=0,bevel=.014,roll=0):
    x,y,z=pos
    sx,sy,sz=dims
    parts.append(f'{kind}{len(parts)} = box({sx},{sy},{sz}) | bevel(all,{bevel},1) | rot({roll},{angle},0) | move({x},{y},{z}) | flat()')
for side in [-1,1]:
    x=side*1.47
    timber('pillar',(x,0,1.31),(.28,.29,2.88),-side*4,.021)
    for z in [.26,2.42]:
        timber('iron',(x-side*.0699*(z-1.31),0,z),(.306,.312,.107),-side*4,.006)
    timber('stay',(side*1.02,-.018,2.26),(.18,.225,1.13),-side*44,.012)
    for z in [.26,2.42,2.79]:
        parts.append(f'pin{len(parts)} = cyl(.039,.08,segs=7) | rot(90,0,0) | move({x-side*.0699*(z-1.31)},-.149,{z})')
timber('lintel',(-.08,0,2.818),(3.86,.34,.31),1.2,.026)
for i in range(11):
    timber('board',(-1.56+i*.296,.37,2.982+r(0,.024)),(.269,r(1.21,1.71),.093),r(-7,7),.009,r(-8,6))
for z in [1.01,1.27,1.55,1.84,2.1]:
    timber('lintel',(.19,.39,z),(3.12,.115,.226),r(-6,6),.012)
for x,z,ang in [(-.68,.47,-63),(.65,.53,57),(.54,.91,48)]:
    timber('broken',(x,.18,z),(1.72,.123,.16),ang,.013)
for z in [1.64,2.16]:
    timber('iron',(-1.09,-.347,z),(.288,.259,.055),0,.005)
for i in [-1,1]:
    timber('iron',(-1.09+i*.121,-.45,1.91),(.025,.025,.52),0,.003)
timber('amber',(-1.09,-.345,1.9),(.195,.183,.447),0,.014)
parts.append('chain = cyl(.015,.81,segs=7,z0=2.17) | move(-1.09,-.345,0)')
for z in [1.73,2.081]:
    timber('iron',(-1.09,-.347,z),(.259,.249,.022),0,.003)
for i in [-1,1]:
    for k in range(3):
        timber('iron',(i*1.47,-.006,1.32+.054*k),(.305,.315,.029),-i*4,.005)
    for k in range(2):
        timber('iron',(i*(1.60+.054*k),.0,2.82-i*.033),(.038,.366,.336),0,.004)
mesh('shoring',parts)
