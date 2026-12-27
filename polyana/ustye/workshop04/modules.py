"""Named Sculta groups. No user expressions or execution of donor archives."""
from shared import *
from forms import Shield,recipe
from stock import Basket,outline
from straps import export
from math import pi
LIB=read(HERE/'library.json')
SLOTS=tuple(LIB['slots'])
PRESETS=LIB['recipes']
PARTS=LIB['parts']

def describe(card):
    keys(card,('name','size','lip','brace','boss',*SLOTS),('body','pitch','rib','planks'))
    require(isinstance(card['name'],str) and 1<=len(card['name'])<=60,'title')
    shape='round' if card['board']=='disc@1' else 'long'
    w,h=card['size']
    for slot in SLOTS:
        p=card[slot]
        require(p in PARTS and PARTS[p][0]==slot and PARTS[p][-1] in (shape,'any'),'incompatible '+slot+': '+str(p))
    numeric(w,'width',360,690)
    numeric(h,'height',360,1120)
    numeric(card['boss'],'boss',55,96)
    numeric(card['brace'],'brace',70,130)
    numeric(card['lip'],'lip',16,29)
    if shape=='round':
        require(w==h and w<=550 and 'body' not in card,'round board needs one diameter, no arm profile')
        require(not {'pitch','rib','planks'}&card.keys(),'unused dimensions')
        curve=0
    else:
        body=card.get('body')
        require(body in LIB['profiles'],'unknown arm')
        ref=LIB['profiles'][body]
        require(ref['width']<=w<=ref['width']+80 and ref['height']<=h<=ref['height']+170,'outside fitted envelope')
        require(1.38<=h/w<=1.84,'wrong silhouette')
        pitch=numeric(card['pitch'],'pitch',28,38)
        numeric(card['rib'],'rib',17,min(pitch-7,25))
        numeric(card['planks'],'planks',6,14,integer=True)
        curve=4*ref['curve']/ref['width']
    return dict(shape=shape,w=w,h=h,curve=curve,sag=round(curve*w*w/4,3))

def split_strip(points,x,side):
    res=[]
    a=points[-1]
    for b in points:
        l=(a[0]-x)*side>=0
        r=(b[0]-x)*side>=0
        if l!=r:
            t=(x-a[0])/(b[0]-a[0])
            res.append((x,a[1]+(b[1]-a[1])*t))
        if r:res.append(b)
        a=b
    return [p for i,p in enumerate(res) if abs(p[0]-res[i-1][0])+abs(p[1]-res[i-1][1])>.01]

def staves(r,low):
    n=r['planks']
    contour=outline(r,24 if low else 48,r['lip']-5)
    radius=r['width']/2-r['lip']+5
    parts={}
    for i in range(n):
        lo=radius*(2*i/n-1)
        hi=radius*(2*(i+1)/n-1)
        poly=split_strip(split_strip(contour,lo+.65,1),hi-.65,-1)
        require(len(poly)>=4,'empty plank')
        parts['Oak_stave'+str(i)]=prism(poly,-118.4,11.8,0 if low else .066)+' | flat()'
    return parts

def cut(parts,prefixes):
    return {k:v for k,v in parts.items() if k.startswith(prefixes)}

def eddy(r,low):
    rr=dict(code='E35',diameter=r['width'],boss=r['boss'],lip=r['lip'],cant=0)
    d=Shield(rr,low)
    d.setup()
    d.eddy()
    return d

def patterns(card,low):
    dims=describe(card)
    r=dict(card,width=dims['w'],height=dims['h'],code='EQ48',lift=3.65,
           outline='broad' if card['board']=='broad@1' else 'taper')
    disk=eddy(r,low)
    parts=disk.parts
    groups={}
    shifts={}
    if dims['shape']=='round':
        groups.update(board=cut(parts,'Oak_'),face=cut(parts,'Lacquer_'),
                      rim=cut(parts,('Bone_','Hide_welt')),
                      ties=cut(eddy(r,False).parts,('Hide_bind',) if low else ('Hide_bind','Brass_bind')))
        handle=eddy(r,low)
        handle.parts={}
        handle.handle()
        groups['hold']=handle.parts
    else:
        m=Basket(r,low)
        m.field()
        groups.update(board=cut(m.parts,'Oak_'),rim=cut(m.parts,('Hide_binding','Linen_','Wrap_under')))
        groups['face']=staves(r,low) if card['face']=='staves@1' else cut(m.parts,('Edge_warp','Char_'))
        m.parts={}
        m.bindings()
        groups['ties']=m.parts
    # Match the back of each boss to the face rather than globally scaling it.
    if card['heart']=='eddy-boss@1':
        groups['heart']=cut(parts,('Steel_boss','Iron_flange','Brass_bezel','Brass_flange'))
        if dims['shape']=='long':shifts['heart']=3
    elif card['heart']=='lozenge@1':
        m=Shield(recipe('E12'),low)
        m.setup()
        m.deep()
        groups['heart']=cut(m.parts,('Iron_pedestal','Brass_collar','Edge_lozenge','Brass_diamond'))
        shifts['heart']=2
    else:
        m=Basket(r,low)
        (m.rose if card['heart']=='rose@1' else m.keel)()
        groups['heart']=m.parts
        shifts['heart']=4
    return {slot:{key:text+shift(y=103+shifts.get(slot,0)) for key,text in chunk.items()}
            for slot,chunk in groups.items()}

def support_path(card,low):
    mount='grip' if card['hold']=='arm-grip@1' else 'twin'
    tag='lod' if low else 'detail'
    return BASE/'assets'/card['body']/tag/(mount+'.glb')
def supports(card,low,dest):
    path=support_path(card,low)
    key=path.relative_to(BASE).as_posix()
    require(sha(path)==read(HERE/'donors.json')[key],'changed fitting '+key)
    return export(path,dest)
def source(groups):
    flattened={k:v for nodes in groups.values() for k,v in nodes.items()}
    require(all(groups.values()) and len(flattened)==sum(map(len,groups.values())),'empty or ambiguous group')
    return 'units("m")\n'+'\n'.join(k+' = '+f for k,f in flattened.items())+'\n'

def bake(d,groups):
    (d/'parts.sculta').write_text(source(groups),'utf8',newline='\n')
    args=[SCULTA,'eval','--strict','--scene','--fs-root',str(d.resolve()),'--out','raw.glb','parts.sculta']
    p=subprocess.run(args,cwd=d,capture_output=True,timeout=140,creationflags=HIDDEN)
    require(not p.returncode,(p.stderr+p.stdout).decode('utf8',errors='replace')[:470])
    g=Glb(d/'raw.glb')
    wanted={k for group in groups.values() for k in group}
    require(len(g.nodes)==len(wanted) and set(g.names)==wanted,'lost nodes')
    for node in g.nodes:
        t=node['extras']['sculta']
        require(t['watertight'] and t['tris'] and t['components']==1 and not t['non_manifold_edges'],node['name'])
    return g
