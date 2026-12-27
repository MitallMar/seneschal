"""Geometry-only recipe. The DI ledger, notes, viewing order and pigment are deliberately absent."""
import math
from base02 import *
from stock import PARTS,Basket
from forms import Shield
from equipment.pipeline import sculta

def settings(r,size):
    spec={k:r[k] for k in ('stock','pitch','rib','lift','aspect','taper','brace','lip','drop','outline') if k in r}
    cant=r['cant']
    a=math.radians(cant)
    v=[round(-97*math.sin(a),5),0,round(97*math.cos(a),5)]
    return dict(**{**spec,**r['sizes'][size]},cant=cant,code=r['code'],mount=r['mount'],shape=r['shape'],
                slug=r['shape'],axes='mm X across, +Z up, -Y outside. GLB m +Y up, +Z outside. Seat Rz(-cant).',
                anchors_mm={'grip':[0,0,0],'upper_lug':v,'lower_lug':[-x for x in v]})

def assemble(r,low):
    if r['shape']=='eddy':
        m=Shield(r,low)
    else:
        require(all(p in PARTS for p in r['stock'].values()),'stock ID')
        m=Basket(r,low)
    return m,m.program()

def geometry(r,out):
    r=dict(r)
    r['checks']={}
    r['parts']={}
    for s in ('','_lod'):
        k='raw'+s
        obj,scene=assemble(r,bool(s))
        r['checks'][k]=sculta(scene,obj.parts,out,k,SCULTA)
        for k in obj.parts:
            mat,name=k.split('_',1)
            part=r['parts'].setdefault(k,dict(material=mat,part=name.rstrip('0123456789'),lod=False))
            part['lod']|=bool(s)
    save(out/'recipe.json',r)
    return r['checks']
