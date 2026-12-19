"""Cross-check durations on the unmodified triangle grid of layers 3–10."""
from functools import lru_cache
import heapq
import math
from pathlib import Path
import struct
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import survey
import verify


def single(x):
    return struct.unpack('<f',struct.pack('<f',x))[0]


def mix(v):
    v &= 0xffffffff
    v = (v ^ (v>>16))*0x7feb352d & 0xffffffff
    v = (v ^ (v>>15))*0x846ca68b & 0xffffffff
    return v ^ (v>>16)


def noise(seed,x,y):
    def at(i,j):
        return mix(seed ^ (i*0x9e3779b9 + j*0x6a09e667))/2147483648-1
    u,v = .8*x+.6*y,.8*y-.6*x
    i,j = math.floor(u),math.floor(v)
    u,v = u-i,v-j
    u,v = u*u*(3-2*u),v*v*(3-2*v)
    a,b,c,d = at(i,j),at(i+1,j),at(i,j+1),at(i+1,j+1)
    return (a+(b-a)*u)*(1-v)+(c+(d-c)*u)*v


def check(file, day, goal):
    def on_frame(h,i,j,flags):
        if h['frames'][i]['epoch']==day and j==0:
            samples.append((i,flags))

    samples = []
    h=verify.load(file,on_frame)
    assert h['depth']>=3 and len(samples)==1 and 0<=goal<5
    i,flags=samples[0]
    w,step=h['w'],h['step']
    depth_seed=mix(h['seed']+7919*h['depth'])
    offsets=(1,w,-1,-w)

    # Reconstruct the triangle vertices before the decimetre rounding of the viewer.
    @lru_cache(maxsize=131072)
    def height(x,y):
        return single(3.2*noise(depth_seed,x/44,y/44)+.7*noise(depth_seed+41,x/13,y/13))

    @lru_cache(maxsize=131072)
    def center(u):
        z,x=divmod(u,w)
        return single((height(x,z)+height(x+1,z+1))*.5)

    def cost(u,v):
        z,x=divmod(max(u,v),w)
        dx,dz=(0,1) if abs(v-u)==1 else (1,0)
        lip=single((height(x,z)+height(x+dx,z+dz))*.5)
        a,b=lip-center(u),center(v)-lip
        return single((math.hypot(step/2,a)+math.hypot(step/2,b))/speed+.65*(max(a,0)+max(b,0)))

    def optimum(start,end,strip):
        queue = [(0,start)]
        best = {start:0}
        while queue:
            t,u=heapq.heappop(queue)
            if t!=best[u]:
                continue
            if u==end:
                return t
            for d,offset in enumerate(offsets):
                v=u+offset
                if not (flags[u] & (1<<(shift+d))) or not strip[v]:
                    continue
                new=t+cost(u,v)
                if new<best.get(v,math.inf):
                    best[v]=new
                    heapq.heappush(queue,(new,v))
        return math.inf

    n=0
    for j in (goal,goal+5):
        shift,speed=(4,single(1.05)) if j>=5 else (0,single(1.45))
        t=h['frames'][i]['trips'][j]
        old=h['frames'][0]['trips'][j]['paths'][0]['cells']
        local=h['history'][i]['local'][j]
        paths=t['paths']+([local] if local['cells'] else [])
        for p in paths:
            line=p['cells']
            value=sum(cost(u,v) for u,v in zip(line,line[1:]))
            assert abs(value-p['seconds'])<=.00501, (file,i,j,value,p['seconds'])
            n+=1
        if local['cells']:
            strip=survey.band(w,h['h'],old,int(t['band']/step))
            value=optimum(line[0],line[-1],strip)
            assert abs(value-local['seconds'])<=.00501, (file,i,j,value,local['seconds'])
        print(h['seed'],h['depth'],day,t['profile'],t['band'],t['paths'][0]['seconds'],local['seconds'])
    return n


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('No -O')
    folder=Path(sys.argv[1])
    # All three outcomes. No nearby walk, a 60 m detour, a 20 m detour.
    cases=[(1901,6,180,1),(1901,6,360,1),(7,9,30,0),(1901,7,30,2),(3262,3,180,0),
           (1901,8,360,0),(1901,9,360,3)]
    print('PASS paths',sum(check(folder/f'{seed}-{d}.lyr',day,j) for seed,d,day,j in cases))
