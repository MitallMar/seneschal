"""Worker output is untrusted. Only numeric design functions and one bounded card may enter a QA run."""
import ast
import builtins
import math
from pathlib import Path
import numpy as np

ATTR="""array asarray arange linspace logspace zeros ones empty full eye identity diag float32 float64
int32 int64 bool_ pi newaxis zeros_like ones_like full_like empty_like ascontiguousarray
sin cos tan arcsin arccos arctan arctan2 deg2rad rad2deg radians degrees sinc
abs fabs square sqrt exp log log2 log10 power sign copysign round floor ceil rint fmod mod
mean prod sum cumsum ptp min max amin amax argmax argmin std median percentile clip
minimum maximum logical_or logical_and logical_not isfinite linalg inv norm det cross dot
matmul einsum outer inner trace diff gradient interp stack vstack hstack dstack column_stack
concatenate broadcast_to repeat tile pad roll where select searchsorted shape ndim size
transpose swapaxes moveaxis reshape squeeze T dtype copy astype flatten ravel tolist item
meshgrid split flip fliplr flipud tile isclose allclose any all count_nonzero flatnonzero
append extend insert pop index get keys items values update setdefault reverse sort
startswith endswith split join lower upper spec home points bones limbs scale charts
names add loft oval sweep""".split()
SAFE="abs min max sum all any len range zip enumerate reversed sorted round pow float int bool str list tuple set dict map slice ValueError".split()
NODES="""Module FunctionDef arguments arg Return Expr Assign AnnAssign AugAssign For If IfExp Break Continue
Pass Assert Name Constant JoinedStr FormattedValue Tuple List Dict Set Subscript Slice BinOp UnaryOp BoolOp
Compare Load Store Attribute Add Sub Mult Div MatMult FloorDiv Mod Pow BitAnd BitOr BitXor UAdd USub
Not Invert And Or Eq NotEq Lt LtE Gt GtE Is IsNot In NotIn Call keyword Lambda ListComp DictComp
GeneratorExp SetComp comprehension Starred Raise""".split()
HOOKS={"sculpt":2,"motion":3,"finish":8}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def parsed(src):
    tree=ast.parse(src)
    require(0<len(tree.body)<100,"definition count")
    for f in tree.body:
        require(isinstance(f,ast.FunctionDef) and f.name not in SAFE and not f.decorator_list,
                "top level must be functions only")
    for n in ast.walk(tree):
        require(type(n).__name__ in NODES, "unsupported syntax "+type(n).__name__)
        if isinstance(n,ast.Attribute):
            require(n.attr in ATTR and isinstance(n.ctx,ast.Load),"unsupported attribute "+n.attr)
        if isinstance(n,(ast.Name,ast.FunctionDef,ast.arg)):
            x=n.id if isinstance(n,ast.Name) else n.arg if isinstance(n,ast.arg) else n.name
            require("__" not in x and x.isascii(),"reserved name")
        if isinstance(n,ast.FunctionDef):
            require(not n.decorator_list and not n.type_params and not n.returns,"decorator or annotation")
            for val in n.args.defaults+n.args.kw_defaults:
                if val is not None:
                    ast.literal_eval(val)
        if isinstance(n,ast.arg):
            require(not n.annotation,"argument annotation")
        if isinstance(n,ast.Call):
            require(isinstance(n.func,(ast.Name,ast.Attribute)),"indirect call")
        if isinstance(n,ast.Constant) and isinstance(n.value,str):
            require("__" not in n.value and len(n.value)<2200,"string literal")
    for k,size in HOOKS.items():
        matches=[n for n in tree.body if n.name==k]
        require(len(matches)==1 and len(matches[0].args.args)==size,"signature "+k)
    return tree


def compile_design(src, api):
    tree=parsed(src)
    space={**api,"np":np,"math":math,"__builtins__":{x:getattr(builtins,x) for x in SAFE}}
    exec(compile(tree,"<design>","exec"),space)
    return {k:space[k] for k in HOOKS}
