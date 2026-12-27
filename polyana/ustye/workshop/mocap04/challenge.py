"""Positive and negative controls. Export two held poses through the complete engine path."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import *
from assembly import plant

def challenge(base):
    out=base/"probe/bad"
    r=Rig(base,"F01")
    D=np.tile(np.eye(3),(5,N,1,1))
    P=np.tile(r.P,(5,1,1))
    cases={"Still":(D,P)}
    # Move a single planted end by 20 mm, down and forward. No other foot is altered.
    target=r.markers(D,P)[:,33:41]
    target[1:4,0]+=[0,-.012,-.016]
    cases["Sunk"]=plant(r,D,P,target)
    # Rotate about a terminal axis without changing the centre. Detect only via skin/rotation.
    twist=D.copy()
    j=r.feet[2]
    twist[2,j]=Rotation.from_rotvec(.72*r.G[j,:,1]).as_matrix()
    cases["Roll"]=(twist,P.copy())
    f=out/"test.glb"
    if not f.exists():
        export(base,"F01",cases,f)
    if not (out/"stage").exists():
        stage(base,out,{"Challenge":("F01",f)})
    measure(base,out)
    r,skin,curves=decode_engine(base,out,"Challenge")
    result={}
    for name,c in curves.items():
        ref=curves["Still"]
        s,_,feet=supports(base,r,name,c)
        err,_,_=surface(r,skin,c,ref)
        q=angle(c["D"],ref["D"])
        pos=norm(c["P"]-ref["P"])*1000
        result[name]=dict(slip=s["slip"],sink=s["sink"],height=s["height"],low=err["floor"],
                          vertex=err["mesh_max"],rotation=q.max(),centre=pos.max())
        assert norm(c["P"][::4]-cases[name][1]).max()<.00005 and angle(c["D"][::4],cases[name][0]).max()<.01
        if name=="Still":
            assert s["slip"]<.01 and s["height"]<.01 and err["floor"]>-.01
        if name=="Sunk":
            assert s["slip_foot"]=="tip.R1" and abs(s["slip"]-12)<.02 and abs(s["sink"]-16)<.02
            assert err["floor"]< -15.95
        if name=="Roll":
            assert pos.max()<.01 and s["sink"]<.01 and err["mesh_max"]>10 and q.max()>40
    print("NEGATIVE_OK",result)
    write(out/"result.json",result)

if __name__=="__main__":
    challenge(Path(sys.argv[1]))
