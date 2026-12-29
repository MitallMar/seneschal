"""One resolver for existing versioned parts and their native export adapters."""
from .collect import *
from ..recipes import assemble
from ..pipeline import sculta
from ..common import FROZEN_SCULTA
from ..parts import compose
from .naming import PALETTE

def fitted(lib):
    # Produce exactly the recorded six pairs rather than finding unversioned working files.
    for path in sorted((ART/'Bracer03').glob('*/recipe.json')):
        body=path.parent.name
        rec=read(lib.check(path))
        key='E18@auto03/'+body
        item=lib.item(key,'E18','Гончая · '+body,'Bracer03',path,anchors=rec['anchors_mm'])
        d=fresh(lib.work/body)
        for low,l in enumerate(LEVELS):
            group,src=assemble('auto',rec,bool(low))
            obj='raw_lod' if low else 'raw'
            proof=sculta(src,group.parts,d,obj,FROZEN_SCULTA)
            require(all(proof[k]==rec['checks'][obj][k] for k in ('source','glb')),'Bracer03 mismatch '+body)
            for k,v,f in raw_parts(d/(obj+'.glb')):lib.add(item,l,k,k.split('_')[0],v,f,group.parts[k])
    require(len([k for k in lib.items if k.startswith('E18@auto03/')])==6,'missing bracer variant')

def standard(lib):
    sys.path.insert(0,str(USTYE/'workshop02'))
    from library02 import GROUPS,PARTS
    lib.book['native']={'kit':STOCK,'series':PARTS,
        'tools':{family+'/'+r['slug']:dict(ref=ref,params=r,limits=limits) for ref,family,r,limits in tools()}}
    for key,spec in STOCK.items():lib.by_id[key]=dict(type='kit',label=key.split('@')[0])
    names=['Древко молота с обмоткой','Лезвие топора','Топорище с обмоткой','Подкладка наруча',
           'Щиток поножи','Крепление щита','Умбон с оправой','Ребро большого щита']
    for (key,(ref,nodes)),title in zip(GROUPS.items(),names,strict=True):
        lib.group(key,ref,lambda r:r['name'] in nodes.split(),title)
        require(all(len(t)==len(nodes.split()) for t in lib.groups[key]['levels'].values()),'legacy group '+key)
    for k,spec in PARTS.items():
        if k not in lib.by_id:lib.by_id[k]=dict(type='series',label=spec[2])
    for key,ref,pattern,label in [
       ('pass-mark@1','pass-hardware@1','plate|inset|pass|sun|pin|rivet','Знак перевала'),
       ('pass-buckle@1','pass-hardware@1','strut|tongue|frame|bar','Пряжка перевала'),
       ('pass-pin@1','pass-hardware@1','Gold_sun','Латунная заклёпка'),
       ('sword-blade@1','DI-0083@E02_model01','blade and fuller','Клинок с долом'),
       ('sword-cross@1','DI-0083@E02_model01','straight quillons','Гарда «Кромки»'),
       ('sword-pommel@1','DI-0083@E02_model01','wheel|pin','Навершие с осью'),
       ('sword-hilt@1','DI-0083@E02_model01','Oxblood|binding|wheel|pin|quillons|shoulder','Эфес «Кромки»'),
       ('axe-poll@1','DI-0106@v01','Iron_poll|Steel_counter','Обух «Расклина»'),
       ('shield-boards@1','DI-0084@E11_model01','board |spline ','Дубовые доски «Спуска»'),
       ('boot-cuff@1','DI-0108@watch01','Cloth_cuff','Манжета поножи'),
       ('vambrace-band@1','DI-0107@fit02','belt0|keeper0|ring0|axis0|bar0|tail0|lock0','Ремень наруча у запястья'),
       ('greave-band@1','DI-0108@watch01','strap0|loop0|ring0|axis0|bar0|tail0|tab0','Ремень поножи'),
       ('shell-left@1','DI-0110@pass01','^E39.L ','Левый наплечник'),
       ('helm-brow@1','DI-0109@pass01','Brow','Налобная планка'),
       ('pack-roll@1','DI-0053@E21_model01','roll|blanket','Скатка с перевязью'),
       ('pouch-keeper@1','DI-0085@EQ34_model01','keeper','Шлёвки сумки')]:
        lib.group(key,ref,lambda r:re.search(pattern,r['name'],re.I),label)
    for name,obj in lib.book['native']['tools'].items():
        ref=obj['ref'];slug=name.split('/')[1]
        typ='hammer' if name.startswith('E31') else 'axe'
        # Use the known shared handle components, not a cut by height.
        lib.group(typ+'-'+slug+'-head@1',ref,
            lambda r:not re.search('^(Wood_haft|Wood_tenon|Wood_heel|Hide_grip|Wrap_seam|Iron_butt|Bronze_end|Bronze_ferrule|Iron_gripstop|Iron_key|Bronze_keycap|Hide_stop|Iron_stop|Wrap_rim|Bronze_rim)',r['name']),
            ('Голова молота · ' if typ=='hammer' else 'Голова топора · ')+lib.items[ref]['title'].split('«')[-1].strip('»'))

def w04(lib):
    base=ART/'Workshop04/v01'
    release=read(base/'release.json')
    require(digest(release['files'])==release['digest']=='7ae0cd6a4957c000fdd7414ee077e370c53f1542a586ececf0135aeb8eb70505','changed shield shelf')
    def file(key):return lib.check(base/key,release['files'][key])
    c=read(file('catalog.json'))
    definitions=c['lib']
    records={}
    lib.book['native']['shields']=definitions
    for slug,card in definitions['recipes'].items():
        code={'disc@1':'E35','broad@1':'EQ48','taper@1':'EQ49'}[card['board']]
        ref=code+'@kit04/'+slug
        lib.item(ref,code,card['name'],'Workshop04',file('samples/'+slug+'/card.json'),False,recipe=card)
        for slot,choices in c['table'][slug].items():
            for pid,levels in choices.items():
                label=definitions['parts'][pid][1]
                lib.by_id[pid]=dict(type='shield',label=label)
                lib.groups.setdefault(pid,dict(label=label,variants={}))['variants'][slug]=levels
                for level,h in levels.items():
                    key='stock/'+h+'/'
                    if h not in records:
                        record=read(file(key+'part.json'))
                        require(record['id']==pid and record['level']==level,'wrong sample '+h)
                        g=Glb(file(key+'part.glb'))
                        file(key+'kit.zip')
                        tmp={'levels':{level:[]},'code':code}
                        for p in g.j['meshes'][0]['primitives']:
                            mat=g.j['materials'][p['material']]['name']
                            v=g.arr(p['attributes']['POSITION'])@YUP.T*1000
                            faces=g.arr(p['indices']).reshape(-1,3)
                            start=0
                            for name,part in record['nodes'].items():
                                if part['material']!=mat:continue
                                end=start+part['faces']
                                f=faces[start:end]
                                vv=v[f.ravel()]
                                require(np.allclose([vv.min(0),vv.max(0)],part['bounds_mm'],atol=.003),'wrong submesh '+name)
                                lib.add(tmp,level,name,mat,v,f,tag=slot)
                                start=end
                            require(start==len(faces),'unmapped shield geometry')
                        rows=records[h]=tmp['levels'][level]
                        for leaf,title in c['details'][h].items():
                            with zipfile.ZipFile(file(key+leaf+'.zip')) as z:
                                data=json.loads(z.read('part.json'))
                            lib.by_id[leaf]=dict(type='shield_detail',label=title)
                            groups=lib.groups.setdefault(leaf,dict(label=title,parents={}))
                            groups['parents'].setdefault(pid,{})[h]=list(data['nodes'])
                    if card[slot]==pid:lib.items[ref]['levels'][level].extend(records[h])
    require(len(records)==c['stats']['groups'],'missing shield sizes')
    lib.book['shieldParts']=records
    lib.book['shieldProfiles']=c['table']
    lib.book['shieldDetail']=c['details']
    for row in lib.items.values():
        for nodes in row['levels'].values():require(len({p['name'] for p in nodes})==len(nodes) and nodes,'ambiguous or empty item '+row['title'])

def kit(lib):
    # One physical sample for every procedural kit ID. Limits remain on the original constructors.
    params={'surface':{'stations':[0,65,130,195,260],'radii':[[53]*16,[58]*16,[61]*16,[64]*16,[62]*16],'ease':1}}
    from ..mount import Mount
    from ..parts import support,attach
    fixtures={
        'cuff@1':('Hide',dict(lo=6,hi=230,a=-95,b=95,d=0,th=4,steps_z=8)),
        'rim@1':('Iron',dict(lo=6,hi=16,a=-90,b=90,d=2,th=4)),
        'strap@1':('Wrap',dict(lo=64,hi=81,a=-104,b=104,d=4,th=3.4)),
        'keeper@1':('Iron',dict(lo=62,hi=83,a=-9,b=9,d=7,th=4)),
        'stitch@1':('Edge',dict(lo=12,hi=14,a=-81,b=81,d=5,th=1.6)),
        'pin@1':('Bronze',dict(z=72,a=0,d=7.1,radius=3.7,height=2.2)),
        'clasp@1':('Bronze',dict(z=72,a=0,d=7.3,width=17)),
        'scute@1':('Horn1',dict(lo=55,hi=163,a=0,spread=44,d=5,crest=9))}
    require(set(fixtures)==set(STOCK),'missing kit type')
    for key,(paint,data) in fixtures.items():
        shortname=key.split('@')[0]
        lib.by_id[key]['label']={'cuff':'Манжета','rim':'Кант','strap':'Ремень','keeper':'Шлёвка','stitch':'Стежок',
                        'pin':'Заклёпка','clasp':'Пряжка','scute':'Роговой щиток'}[shortname]
        row=lib.item(key,'HARDWARE',lib.by_id[key]['label'],'kit',recipe=dict(schema='equipment.kit/1',**params,
            groups=[dict(name='stock',id=key,material=paint,params=data)]))
        out=fresh(lib.work/shortname)
        for level in LEVELS:
            obj=compose(row['recipe'],level=='lod')
            src='units("m")\n'+'\n'.join(k+' = '+f for k,f in obj.parts.items())+'\n'
            sculta(src,obj.parts,out,level,FROZEN_SCULTA)
            for k,v,f in raw_parts(out/(level+'.glb')):lib.add(row,level,k,k.split('_')[0],v,f,obj.parts[k])
