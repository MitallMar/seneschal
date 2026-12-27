"""Numerical cross-check in an isolated process. Only a narrow arithmetic subset is accepted."""
import ast
import builtins
import copy
import itertools
import json
import math
from pathlib import Path
import random
import sys

ALLOWED = set("""Module ImportFrom alias FunctionDef arguments arg Expr Constant Assign AugAssign
Return Name Store Load Tuple List Subscript Slice BinOp UnaryOp BoolOp Compare IfExp If For While
Break Continue Call Attribute Add Sub Mult Div FloorDiv Mod USub UAdd Not And Or Eq NotEq Lt LtE
Gt GtE Is IsNot""".split())
FUNCTIONS = ("range", "len", "max", "min", "abs", "enumerate", "int")


def check(ok, text):
    if not ok:
        raise ValueError(text)


def load(src):
    tree = ast.parse(src)
    check(len(tree.body)==1, "one function required")
    func=tree.body[0]
    check(isinstance(func, ast.FunctionDef) and func.name == "strips" and not func.decorator_list
          and not func.returns and not func.type_params and ast.dump(func.args) ==
          ast.dump(ast.parse("def strips(poly, pitch, width, lift):pass").body[0].args), "signature strips(poly, pitch, width, lift)")
    for n in ast.walk(func):
        cls = type(n).__name__
        check(cls in ALLOWED and (cls != "FunctionDef" or n is func), "unexpected syntax " + cls)
        if isinstance(n, ast.Name):
            check(n.id.isascii() and "__" not in n.id and n.id != "strips", "unexpected name")
        if isinstance(n, ast.Attribute):
            check(n.attr == "append" and isinstance(n.ctx, ast.Load), "only append")
        if isinstance(n, ast.Call) and not isinstance(n.func, ast.Attribute):
            check(isinstance(n.func, ast.Name) and n.func.id in FUNCTIONS, "unexpected call")
        if isinstance(n, ast.Constant):
            check(n.value is None or isinstance(n.value, str) or
                  (isinstance(n.value, (float, int)) and abs(n.value) <= 1e9), "invalid literal")
    scope = {k: getattr(builtins, k) for k in FUNCTIONS}
    # list.append(xs, value) is explicitly allowed, just like xs.append(value).
    scope.update(__builtins__={},list=list)
    # Compile only the preflighted function. Never import from worker or execute its top level.
    exec(compile(ast.Module(body=[func], type_ignores=[]), "<candidate>", "exec"), scope)
    return scope["strips"]

def oracle(poly, pitch, width, lift):
    # Independently solve the inward half-spaces for a whole strip, not two polygon slices.
    result=[]
    p,w=pitch,width/2
    for axis in (0,1):
        for i in range(math.floor(min(v[1-axis] for v in poly)/p)-1,
                       math.ceil(max(v[1-axis] for v in poly)/p)+2):
            lo,hi=-math.inf,math.inf
            for (x,y),(X,Y) in zip(poly,poly[1:]+poly[:1]):
                nx,ny=y-Y,X-x
                a,b=(ny,nx) if axis else (nx,ny)
                c=nx*x+ny*y-b*i*p+abs(b)*w
                if abs(a)<1e-10:
                    if c>1e-6:lo=math.inf
                elif a>0:lo=max(lo,c/a)
                else:hi=min(hi,c/a)
            if hi-lo<p-1e-7:continue
            def offset(x):
                j=round(x/p)
                return (-1)**(axis+i+j)*lift*(1-2*max(abs(x-j*p)-w,0)/(p-2*w))
            knots=[z for j in range(math.floor(lo/p)-1,math.ceil(hi/p)+2)
                   for z in (j*p-w,j*p+w) if lo+1e-6<z<hi-1e-6]
            result.append([axis,i,[[x,offset(x)] for x in [lo,*knots,hi]]])
    return result

def one(fn,args,idx):
    wanted=oracle(*args)
    safe=copy.deepcopy(args)
    actual=fn(*args)
    check(safe==args,'mutated inputs')
    check(type(actual)==list and len(actual)==len(wanted),f'case {idx} needs {len(wanted)} strips')
    for got,exp in zip(actual,wanted):
        key=exp[:2]
        check(type(got)==list and len(got)==3 and got[:2]==key and all(type(x)==int for x in got[:2]),'strip order or type')
        check(type(got[2])==list and len(got[2])==len(exp[2]),f'case {idx} strip {key} needs {len(exp[2])} stations')
        for row,expected in zip(got[2],exp[2]):
            check(type(row)==list and len(row)==2 and all(type(x) in (float,int) and abs(x-y)<=1e-6 for x,y in zip(row,expected)),
                  f'case {idx} strip {key} expected station {expected}')
    return [sum(r[0]==k for r in wanted) for k in (0,1)]

def judge(folder,quick):
    fn=load((folder/'wicker.py').read_text('utf-8-sig'))
    examples=json.loads((folder/'examples.json').read_text('utf-8-sig'))
    check(type(examples)==list and 4<=len(examples)<=8,'4..8 examples')
    for j,c in enumerate(examples):
        p=c['poly']
        check(3<=len(p)<=16 and 1<=c['pitch']<=100 and 0<c['width']<.92*c['pitch'] and 0<c['lift']<100 and
              all(len(v)==2 and all(abs(x)<=100 for x in v) for v in p),'small cases only')
        check(all((b[0]-a[0])*(d[1]-b[1])>(b[1]-a[1])*(d[0]-b[0]) for a,b,d in zip(p,p[1:]+p[:1],p[2:]+p[:2])),'CCW convex polygon required')
        n=one(fn,(p,c['pitch'],c['width'],c['lift']),j)
        check(n==c['count'],f'Example {j} needs count {n}')
    rng=random.Random(9217)
    cases=[([[-25,-15],[25,-15],[25,15],[-25,15]],10,10*a,2) for a in (.5,.7,.9)]
    cases+=[([[-17,-3],[3,-3],[3,3],[-17,3]],10,6,2),([[-17,2],[13,-13],[28,2],[13,17]],10,5,3)]
    for j in range(10 if quick else 650):
        n=rng.randrange(3,19)
        r,u=rng.uniform(3,97),rng.uniform(3,81)
        h,k=rng.uniform(-28,28),rng.uniform(-28,28)
        a=rng.uniform(-2,2)
        poly=[[h+r*math.cos(a+i*math.tau/n),k+u*math.sin(a+i*math.tau/n)] for i in range(n)]
        pitch=rng.uniform(4,26)
        cases.append((poly,pitch,pitch*rng.uniform(.25,.91),rng.uniform(.5,8)))
    for i,c in enumerate(cases):one(fn,c,i+100)
    return dict(passed=len(cases),examples=len(examples))

if __name__=='__main__':
    try:print(json.dumps(judge(Path(sys.argv[1]),'--quick' in sys.argv)))
    except Exception as exc:
        print(type(exc).__name__,str(exc)[:280])
        sys.exit(1)
