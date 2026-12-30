"""Fast checks on a sparse sample before writing a candidate."""
from pathlib import Path
import numpy as np
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import motion as M
from motion import A
from motioncheck import JOINS

def probe(root,folder):
    g,b,data=A.parts(folder)
    test=A.Check(root,data)
    for name in M.LENGTHS:
        poses=M.motion(g,b,name)
        sample={'Takeoff':list(range(0,23))+[26,29,33,37,44,55,67],
                'Hover':[*range(8),21,34,45,63,76,92,106,119,131],
                'Dive':[4,13,16,19,*range(21,62),65,68,72,81,92,100,115,128]}[name]
        faults={};joins={}
        for i in sample:
            pts={key:A.locate(val,poses[i]) for key,val in data.items()}
            contacts=test.contacts(pts)
            for tag,v in contacts.items():
                if tag in JOINS:joins[tag]=joins.get(tag,0)+1
                else:faults.setdefault(tag,[]).append([i,*v])
        print(name,'gaps',[(k,v) for k,v in joins.items() if v!=len(sample)],
            'faults',[(k,len(v),v[0],max(v,key=lambda e:e[1]),v[-1]) for k,v in faults.items()],flush=True)
    test.tree.close()
if __name__=='__main__':probe(*map(Path,sys.argv[1:3]))
