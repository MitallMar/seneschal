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
FUNCTIONS = ("range", "len", "max", "min", "abs", "enumerate")


def check(ok, text):
    if not ok:
        raise ValueError(text)


def load(src):
    tree = ast.parse(src)
    check(len(tree.body) == 2, "one import and one function required")
    imp, func = tree.body
    check(ast.dump(imp) == ast.dump(ast.parse("from math import sqrt").body[0]), "only sqrt import")
    check(isinstance(func, ast.FunctionDef) and func.name == "spans" and not func.decorator_list
          and not func.returns and not func.type_params and ast.dump(func.args) ==
          ast.dump(ast.parse("def spans(points,on):pass").body[0].args), "signature spans(points,on)")
    for n in ast.walk(func):
        cls = type(n).__name__
        check(cls in ALLOWED and (cls != "FunctionDef" or n is func), "unexpected syntax " + cls)
        if isinstance(n, ast.Name):
            check(n.id.isascii() and "__" not in n.id and n.id != "spans", "unexpected name")
        if isinstance(n, ast.Attribute):
            check(n.attr == "append" and isinstance(n.ctx, ast.Load), "only append")
        if isinstance(n, ast.Call) and not isinstance(n.func, ast.Attribute):
            check(isinstance(n.func, ast.Name) and n.func.id in FUNCTIONS + ("sqrt",), "unexpected call")
        if isinstance(n, ast.Constant):
            check(n.value is None or isinstance(n.value, str) or
                  (isinstance(n.value, (float, int)) and abs(n.value) <= 1e9), "invalid literal")
    scope = {k: getattr(builtins, k) for k in FUNCTIONS}
    scope.update(sqrt=math.sqrt, __builtins__={})
    # Compile only the preflighted function. Never import from worker or execute its top level.
    exec(compile(ast.Module(body=[func], type_ignores=[]), "<candidate>", "exec"), scope)
    return scope["spans"]


def oracle(p, on):
    out = []
    for yes, indices in itertools.groupby(range(len(on)), key=on.__getitem__):
        if not yes:
            continue
        r = list(indices)
        def distance(pair):
            a, b = map(p.__getitem__, pair)
            return (a[0]-b[0])**2 + (a[1]-b[1])**2
        ij = max(itertools.combinations_with_replacement(r, 2), key=distance)
        k = max(r, key=lambda a: abs(p[a][2]))
        out.append([r[0], r[-1], 1000*math.sqrt(distance(ij)), *ij, abs(p[k][2])*1000, k])
    return out


def same(got, expected):
    return type(got) is list and len(got) == len(expected) and all(
        type(row) is list and len(row) == 7 and all(
            (type(a) is int and a == b) if j not in (2, 5) else
            (type(a) in (float, int) and abs(a-b) <= 1e-6)
            for j, (a, b) in enumerate(zip(row, want))) for row, want in zip(got, expected))


def judge(folder, quick):
    spans = load((folder/"phase.py").read_text("utf-8-sig"))
    cases = json.loads((folder/"examples.json").read_text("utf-8-sig"))
    check(type(cases) is list and 6 <= len(cases) <= 12, "need 6..12 examples")
    coverage = set()
    for i, c in enumerate(cases):
        pts, on = c["points"], c["on"]
        check(type(pts) is list and type(on) is list and len(pts) == len(on) <= 16 and
              all(type(a) is bool for a in on) and all(type(p) is list and len(p) == 3 and
              all(type(x) in (float, int) and abs(x) <= 1e4 for x in p) for p in pts), "bad test data")
        want = oracle(pts, on)
        check(same(c["expected"], want), f"example {i} expected {want}")
        check(same(spans(copy.deepcopy(pts), on[:]), want), f"example {i} implementation")
        if not want and on:
            coverage.add("air")
        if len(want) > 1:
            coverage.add("separate")
        for a,b,d,x,y,h,k in want:
            if a == b:
                coverage.add("one")
            if a < x and all(pts[x][t] != pts[y][t] for t in (0,1)):
                coverage.add("xy")
            if pts[k][2] < 0:
                coverage.add("negative")
            if a < b and (sum(abs(pts[t][2]) == abs(pts[k][2]) for t in range(a,b+1)) >= 2 or
                          sum(abs(math.dist(pts[s][:2],pts[t][:2])*1000-d)<1e-9
                              for s,t in itertools.combinations(range(a,b+1),2)) >= 2):
                coverage.add("tie")
    missing = {"air","one","separate","xy","negative","tie"} - coverage
    check(not missing, f"examples missing {sorted(missing)}")
    rng = random.Random(77131)
    count = 80 if quick else 2600
    for i in range(count):
        n = i if i < 10 else (1200 if i == 2599 else rng.randrange(2, 54))
        on = [i % 5 == 0 or i == 2599 or rng.random() < 0.72 for _ in range(n)]
        p = [[rng.randrange(-9, 10)/1024 for _ in range(3)] for _ in range(n)]
        want = oracle(p, on)
        before = copy.deepcopy((p,on))
        got = spans(p,on)
        check(before == (p,on) and same(got,want), f"random {i}, first expected {want[:2]}")
    return {"passed": count, "examples": len(cases)}


if __name__ == "__main__":
    try:
        print(json.dumps(judge(Path(sys.argv[1]), "--quick" in sys.argv)))
    except Exception as exc:
        print(type(exc).__name__, str(exc)[:280])
        sys.exit(1)
