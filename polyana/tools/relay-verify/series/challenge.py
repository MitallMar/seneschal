"""Two preregistered faults inserted at the public transition boundary, outside measured threads."""
from pathlib import Path
import dataclasses, re, sys, json, os, hashlib
from check import ROOT,call,inventory
from snap import setup
from oracle import options,canonical,encode,State
# Guards written once. The generators emit equivalent Python and Blood for each mutant.
review="p==2 and q==0 and u!=1 and (h==0 or h==4 or h==5)"
faults=[
 None,
 (("SEE","v==2 and s==0 and a!=2 and p==0 and d==0",{"s":1}),("FETCH","a==1",{})),
 (("REV2","p==2 and q==0 and u==1",{"q":1}),("SUB2","u==1",{})),
 (("STOP","v==2 and a==1 and s==0 and c==0",{"a":0,"c":1}),("STOP","e==1",{})),
 (("REV2","p==2 and q==0 and h==1 and u!=1",{"q":1}),("SUB2","h==1",{})),
 (("REV2","p==2 and q==0 and h==3 and u!=1",{"q":1}),("GO","p==2",{})),
 (("WITHDRAW","h==2",{"h":5}),("REV2","h==5",{})),
 (("S2","v==2 and a==0 and s==1 and u!=1 and p==0 and b==1",{"a":2,"s":0}),("SUB1","b==1",{})),
 (("REV2",review+" and r==1",{"q":1}),("ANSWER","u==1 or h==1",{})),
 (("ARCHIVE","c==0 and e==0 and v==2 and a!=2 and p==0",{"e":1}),("ARCHIVE","a==2 or p!=0",{})),
 (("ASK",review+" and z==1 and r==0",{"r":1}),("ANSWER","z==1",{}))]

def field(c):
    return "x.base."+c if c in "vsaeftpq" else "x."+c

def patch(lang,txt,case):
    op,condition,updates=case
    predicate=re.sub(r"\b[a-z]\b",lambda m:field(m[0]),condition)
    if lang=="python":
        target="    return change(x, op)"
        if updates:
            kwargs=[f"{k}={v}" for k,v in updates.items() if k not in "vsaeftpq"]
            core=[f"{k}={v}" for k,v in updates.items() if k in "vsaeftpq"]
            if core: kwargs.append("base=x.base._replace("+", ".join(core)+")")
            branch="        from dataclasses import replace\n        return replace(x, "+", ".join(kwargs)+")"
        else:
            branch="        return None"
        body=f'    if op == "{op}" and ({predicate}):\n{branch}\n'
    else:
        target="    change(x, op)"
        predicate=predicate.replace(" and "," && ").replace(" or "," || ")
        if updates:
            assignments=[f"        y{field(k)[1:]} = {v}" for k,v in updates.items()]
            branch="        let y = x\n"+"\n".join(assignments)+"\n        return .Some(y)"
        else:
            branch="        return .None"
        body=f'    if op == "{op}" && ({predicate}) {{\n{branch}\n    }}\n'
    assert txt.count(target)==1
    return txt.replace(target,body+target,1)

def changed(i,fault):
    # The predicate is a fixed expression from the list above, never external input.
    op,guard,values=fault
    paths,edges,labels,stats=canonical(i)
    active=compile(guard,"<fixed control>","eval")
    cases=[]
    for x,path in paths.items():
        if not eval(active,{"__builtins__":{}},x._asdict()):continue
        valid=options(x,i)
        if values:
            assert op not in valid
            cases.append((encode(x,i),op,encode(x._replace(**values),i),path))
        elif op in valid:
            cases.append((encode(x,i),op,encode(valid[op],i),path))
    assert cases
    return cases

def grade(i,lang):
    src=ROOT/"stages"/f"{i:02}"/lang
    dst=ROOT/"scratch/mutations"/lang
    cache=ROOT/"cache/mutations"/lang
    setup(src,dst,lang)
    driver=dst/("driver.py" if lang=="python" else "app/driver.blood")
    base=driver.read_bytes()
    data=[]
    for ix,m in enumerate(faults[i]):
        rows=changed(i,m)
        normal,o,e=call(lang,dst,"warm",cache)
        assert normal["ok"],("restore",normal,o[-650:],e[-300:])
        # Verify a warm hit before changing a guard.
        ready,o,e=call(lang,dst,"warm",cache)
        assert ready["ok"] and ready["reused"]>0
        try:
            driver.write_text(patch(lang,base.decode("utf-8"),m),encoding="utf-8",newline="\n")
            hit,o1,e1=call(lang,dst,"warm",cache)
            forced,o2,e2=call(lang,dst,"full",cache)
            gr,o3,e3=call(lang,dst,"graph",cache)
            assert gr["ok"],("fault must run",lang,i,ix,o3[-600:],e3[-400:])
            edges={tuple(line.split()[1:]) for line in o3.splitlines()[2:]}
            assert all(((a,b,c) in edges)==bool(m[2]) for a,b,c,_ in rows),("mutant ineffective",i,ix)
            assert forced.get("executed")==6+i*2,(forced,o2[-700:],e2[-300:])
            for r,out,err in [(hit,o1,e1),(forced,o2,e2)]:
                assert r["ok"] or (r["exit"]==1 and r.get("failed_names")),(lang,i,ix,r,out[-550:],err[-250:])
            failures=forced["failed_names"]
            detected=any(re.search(r"(?:\.|::test_)s\d\d[ _]",s) for s in failures)
            data.append(dict(fault=ix+1,op=m[0],guard=m[1],updates=m[2],affected=len(rows),
                       witness=[*rows[0][-1],m[0]],warm=hit,full=forced,
                       same_failures=set(hit["failed_names"])==set(failures),detected=detected,graph_diff=True))
            print(i,lang,ix+1,m[0],len(rows),detected,failures,"same",data[-1]["same_failures"],flush=True)
        finally:
            driver.write_bytes(base)
    final,_,_=call(lang,dst,"warm",cache)
    assert final["ok"] and inventory(lang,dst)==inventory(lang,src)
    (ROOT/"log"/f"{i:02}"/(lang+"-faults.json")).write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    for arg in sys.argv[1:]:
        i=int(arg)
        for lang in (["blood","python"] if i%2 else ["python","blood"]):
            if (ROOT/"log"/f"{i:02}"/(lang+"-faults.json")).exists():
                continue
            grade(i,lang)
