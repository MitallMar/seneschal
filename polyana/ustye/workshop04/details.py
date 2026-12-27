"""Subassemblies can be reused without handing a modeller the whole shield."""
import re
from shelf import *
# Select by original stable part name, not by an index into a packed GLB.
LEAVES={
 'arm-band@1':('Лямка предплечья',('arm-grip@1','arm-twin@1'),r'\w+_Elbow\d+'),
 'wrist-band@1':('Лямка запястья',('arm-twin@1',),r'\w+_Wrist\d+'),
 'edge-grip@1':('Рукоять у края',('arm-grip@1',),r'\w+_Palm\d+'),
 'grip-bridge@1':('Скобы рукояти',('arm-grip@1',),r'\w+_Bridge\d+'),
 'back-rails@1':('Планки с подкладкой',('arm-grip@1','arm-twin@1'),r'\w+_Lining\d+'),
 'fist-grip@1':('Центральная рукоять',('watch-left@1',),r'Wrap_palm'),
 'fist-hook@1':('Верхняя скоба',('watch-left@1',),r'Iron_(?:hook|seat)_cap'),
 'dome@1':('Купол умбона',('eddy-boss@1',),r'Steel_boss'),
 'bezel@1':('Латунная оправа',('eddy-boss@1',),r'Brass_bezel'),
 'willow-loop@1':('Перевязь обода',('lash@1',),r'Wrap_loop0'),
 'centre-plank@1':('Средняя доска',('staves@1',),r'Oak_stave{middle}'),
 'steel-rib@1':('Гребень с жилой',('keel@1',),r'Steel_crest|Brass_spine'),
 'diamond@1':('Гранёный ромб',('lozenge@1',),r'Edge_lozenge')
}
def detail(store,parent,leaf):
    meta=read(parent.at('part.json'))
    title,allowed,mask=LEAVES[leaf]
    require(meta['id'] in allowed,'wrong donor group')
    if '{middle}' in mask:
        mask=mask.format(middle=len(meta['nodes'])//2)
    selected=[key for key in meta['nodes'] if re.fullmatch(mask,key)]
    require(selected,'missing component '+leaf)
    def create(d):
        parts={}
        # Program text is produced and hash-checked by this run, never supplied by a recipe.
        for line in parent.at('parts.sculta').read_text('utf8').splitlines()[1:]:
            name,expr=line.split(' = ',1)
            if name in selected:
                parts[name]=expr
                if expr.startswith('load('):
                    p='kit/'+name+'.obj'
                    (d/'kit').mkdir(exist_ok=True)
                    shutil.copyfile(parent.at(p),d/p)
        require(set(parts)==set(selected),'missing source')
        g=bake(d,{leaf:parts})
        data,info=compiled(g,meta['bow_per_mm'],meta['level']=='lod')
        for k,r in info.items():
            require(np.allclose(r['bounds_mm'],meta['nodes'][k]['bounds_mm'],atol=.02),'moved detail '+k)
        scene(d/'part.glb',{leaf:data})
        save(d/'part.json',dict(meta,id=leaf,parent=meta['id'],title=title,nodes=info))
        return dict(parts=len(selected))
    args=dict(id=leaf,title=title,selected=selected,parent=parent.hashes,level=meta['level'])
    return store.run('detail',leaf,args,[HERE/'details.py',*CODE],create,[SCULTA])
def take_detail(store,card,leaf,dest):
    title,allowed,mask=LEAVES[leaf]
    slot=PARTS[allowed[0]][0]
    if card[slot] not in allowed:card={**card,slot:allowed[0]}
    groups=prepare(store,card,(slot,))
    picked={l:detail(store,groups[l,slot],leaf) for l in LEVELS}
    fresh(dest)
    for k,item in picked.items():shutil.copytree(item.path,dest/k)
    save(dest/'card.json',card)
