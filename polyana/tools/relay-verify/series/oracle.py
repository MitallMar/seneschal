"""Independent, declarative oracle for the 10-version teaching exercise. No entrant imports."""
from collections import deque, Counter, namedtuple
from dataclasses import dataclass
import hashlib, json
from pathlib import Path

State = namedtuple("State","v s a e f t p q d u c h b r z",defaults=(1,)+(0,)*14)
WIDTH=[8,9,10,11,12,12,12,13,14,14,15]
ADDED=["S1 CHANGE SEE W1 SUB1 REV1 S2 W2 SUB2 COPY FAKE REV2",
       "FETCH","DISPUTE RESOLVE","STOP","OFFER TAKE","ENABLE GO","WITHDRAW","LOW FREE","ASK ANSWER","ARCHIVE","ALERT CLEAR"]

def encode(x,i):
    return "".join(str(n) for n in x[:WIDTH[i]])

def options(x,i):
    # Ownership and common permissions. The A/B hand-off evolves in steps 4–6.
    customer = x.h == 0 or (i==4 and x.h==2) or (i>=5 and x.h==4) or (i>=6 and x.h==5)
    settled = x.u != 1
    trusted = x.z != 1
    review = x.p==2 and not x.q and customer and settled and trusted and x.r!=1
    pending = x.v==2 and not x.s and x.a!=2 and not x.p
    opened = x.v==2 and not x.q
    actions = {}
    def enable(label, **fields):
        actions[label]=x._replace(**fields)
    if x.v==1:
        enable("CHANGE",v=2)
        if not x.a and not x.t:enable("S1",a=1)
        if x.t==1:enable("REV1",t=2)
    if pending:
        if i and not x.d: enable("FETCH",d=1)
        if not i or x.d: enable("SEE",s=1,d=0)
    if x.a==1:
        if not x.e:enable("W1",e=1)
        else:enable("SUB1",a=0,t=1)
        if i>=3 and x.v==2 and x.s and not x.c:enable("STOP",a=0,c=1)
    if x.v==2 and x.s and not x.a and not x.p and settled and x.b!=1:
        enable("S2",a=2,s=0)
    if x.a==2:
        if not x.f:enable("W2",f=1)
        elif trusted:enable("SUB2",a=0,p=2)
    if review: enable("REV2",q=1)
    if i>=2:
        if opened and x.u==0:enable("DISPUTE",u=1)
        if x.u==1:enable("RESOLVE",u=2)
    if i>=4:
        if opened and not x.h:enable("OFFER",h=1)
        if x.h==1:enable("TAKE",h=2)
    if i>=5:
        if x.h==2:enable("ENABLE",h=3)
        if x.h==3:enable("GO",h=4)
    if i>=6 and x.h==1:enable("WITHDRAW",h=5)
    if i>=7:
        if x.v==2 and x.a!=2 and not x.p and not x.b:enable("LOW",b=1)
        if x.b==1:enable("FREE",b=2)
    if i>=8:
        if review and x.r==0:enable("ASK",r=1)
        if x.r==1:enable("ANSWER",r=2)
    if i>=9 and x.c and not x.e:enable("ARCHIVE",e=1)
    if i>=10:
        if x.f and not x.q and not x.z:enable("ALERT",z=1)
        if x.z==1 and settled:enable("CLEAR",z=2)
    return actions

def canonical(i):
    start=State()
    paths={start:()}
    todo=deque([start])
    graph=set()
    dead=[]
    labels=" ".join(ADDED[:i+1]).split()
    while todo:
        a=todo.popleft()
        opts=options(a,i)
        if not opts:dead.append(a)
        for act,b in opts.items():
            assert act in labels and b!=a and not b.p in (1,3)
            assert not b.q or (b.f==1 and b.p==2)
            graph.add((encode(a,i),act,encode(b,i)))
            if b not in paths:
                paths[b]=paths[a]+(act,)
                todo.append(b)
    assert len({encode(x,i) for x in paths})==len(paths)
    assert {a for _,a,_ in graph}==set(labels)-{"COPY","FAKE"}
    assert all(x.q==1 for x in dead),dead[:3]
    assert any(x.q==1 and x.t==1 for x in paths)
    sig="\n".join(" ".join(row) for row in sorted(graph))+"\n"
    stats=dict(stage=i,states=len(paths),edges=len(graph),max_distance=max(map(len,paths.values())),
               inputs=len(labels),absent=len(labels)*len(paths)-len(graph),ends=len(dead),
               digest=hashlib.sha256(sig.encode()).hexdigest())
    return paths,graph,labels,stats

def verify(i,output):
    paths,expected,labels,stats=canonical(i)
    header,counts,*rows=output.strip().splitlines()
    assert header.startswith("OPS ") and Counter(header.split()[1:])==Counter(labels),header
    assert counts==f"GRAPH {len(paths)} {len(expected)}",(counts,stats)
    got=[]
    for row in rows:
        tag,a,op,b=row.split()
        assert tag=="E" and a!=b,row
        got.append((a,op,b))
    miss=expected-set(got)
    extra=set(got)-expected
    if miss or extra or len(got)!=len(expected):
        raise AssertionError(dict(missing=sorted(miss)[:6],extra=sorted(extra)[:6],size=len(got)))
    return stats

if __name__=="__main__":
    for i in range(11):print(canonical(i)[3])
