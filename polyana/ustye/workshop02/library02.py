"""Lookup, export and validate named stock in both detail levels. Never evaluate an archived program."""
import re
from base02 import *
from stock import PARTS
from ledger import digest
from equipment.parts import STOCK
from equipment.pipeline import sculta
from equipment.recipes import tools

GROUPS={
 'hammer-handle@1':('DI-0097@v02','Wood_haft Hide_grip Bronze_ferruleup Bronze_ferruledown Iron_butt Bronze_end'),
 'axe-edge@1':('DI-0105@v01','Edge_hone Steel_leaf Iron_vein Steel_brow'),
 'axe-grip@1':('DI-0105@v01','Wood_haft Hide_grip Iron_stopup Iron_stopdown'),
 'bracer-lining@1':('DI-0107@fit02','Hide_body Edge_fold0 Edge_fold1'),
 'greave-face@1':('DI-0108@watch01','Steel_shield Iron_crest Edge_base'),
 'shield-mount@1':('DI-0115@v01','Wrap_palm Iron_hook_cap Iron_hook_base Iron_seat_cap Iron_seat_base'),
 'shield-boss@1':('DI-0115@v01','Steel_boss Brass_bezel Iron_flange'),
 'shield-spine@1':('DI-0117@v01','Steel_spine Brass_ridge Iron_brow Iron_shoe')
}
def inspect():
    return dict(parameterized=list(STOCK),assemblies=PARTS,donor_groups=list(GROUPS),
                adjustable_weapons=[family+'/'+r['slug'] for _,family,r,_ in tools()])

def stock_selection(cat,name):
    ref,sequence=GROUPS[name]
    shape=read(cat.file(ref,'recipe'))
    results={}
    for s in ('','_lod'):
        f=cat.file(ref,'sculta'+s)
        tags={l.split(' = ',1)[0]:l for l in f.read_text('utf-8-sig').splitlines() if ' = ' in l}
        lines=[tags[k] for k in sequence.split()]
        require(all(re.match(r'^[A-Za-z0-9_]+ = ',l) for l in lines),'bad branch')
        results['raw'+s]='units("m")\n'+'\n'.join(lines)+'\n'
    return dict(ref=ref,parts=sequence.split(),anchors=shape['anchors_mm'],programs=results)

def extract(name,folder):
    cat=Catalog()
    x=stock_selection(cat,name)
    dest=fresh(folder)
    data={s:sculta(text,x['parts'],dest,s,SCULTA) for s,text in x.pop('programs').items()}
    report=dict(x,models=data,sources=cat.inputs,units='source mm, GLB m',scope='donor coordinates only, check joints after fitting')
    save(dest/'source.json',report)
    return dict(stock=name,parts=len(x['parts']),source=x['ref'],outputs=2)
