"""Inventory one equipment library. Read immutable DI, native construction layers and previous receipts."""
from . import *
from .naming import MATS,ROLES,material,role
from ..records import BOOK
from ..parts import STOCK
from ..recipes import tools
import collections,zipfile
CATEGORIES={'weapon':'Оружие','shield':'Щиты','armor':'Доспехи','kit':'Одежда и поклажа','fixture':'Фурнитура'}
def category(code):
    if code in ['E31','E05','E02','E28','E27','E03','E04']:return 'weapon'
    if code in ['E11','E12','E35','E36','EQ48','EQ49']:return 'shield'
    if code in ['E18','EQ14','E16','E39','EQ13','E37']:return 'armor'
    if code=='HARDWARE':return 'fixture'
    return 'kit'
def short(path):
    return Path(path).relative_to(ART).as_posix()
def stable(text):
    return re.sub(r'[^a-zA-Z0-9._-]+','-',text).strip('-')
def principal():
    source={}
    for path in sorted((USTYE/'library/catalog').glob('DI-*.json')):
        c=read(path)
        if c['kind']!='gear':continue
        id=c['id']
        require(id in BOOK['records'],'unclassified '+id)
        code=BOOK['records'][id]['code']
        source[id]=dict(code=code,title=c['title'],aliases=c['aliases'],current=c['current'],
                        family=c['family'],kind=category(code),versions={})
        for v in c['versions']:
            files={f['slot']:{'path':f['path'],'sha':f['sha256']} for f in v['files']}
            require(len(files)==len(v['files']),'duplicate DI slot')
            source[id]['versions'][v['rev']]=dict(state=v['state'],primary=v.get('primary'),files=files)
    require(source.keys()==BOOK['records'].keys(),'unmatched DI set')
    return source

class Library:
    def __init__(self,work):
        self.work=work
        self.di=principal()
        self.pool={}
        self.programs={}
        self.items={}
        self.hashes={}
        self.groups={}
        self.by_id={}
        self.book=dict(schema='equipment.stock/1',categories=CATEGORIES,roles={k:v[0] for k,v in ROLES.items()},
                       axes=AXES,items=self.items,materials=MATS,di=self.di,inputs=self.hashes,
                       groups=self.groups,ids=self.by_id)
    def check(self,path,expected=None):
        path=Path(path)
        key=short(path)
        if key not in self.hashes:
            require(path.resolve().is_relative_to(ART.resolve()) and path.is_file(),'outside art')
            self.hashes[key]=sha(path)
        require(not expected or expected==self.hashes[key],'input changed '+key)
        return path
    def file(self,ref,slot):
        id,rev=ref.split('@')
        rec=self.di[id]['versions'][rev]['files'][slot]
        return self.check(ART/rec['path'],rec['sha'])
    def item(self,ref,code,title,origin,source=None,main=False,**options):
        require(ref not in self.items,'duplicate ref '+ref)
        record=dict(code=code,title=title,kind=category(code),origin=origin,main=main,levels={l:[] for l in LEVELS},
                    **options)
        if source:record['path']=short(self.check(source))
        self.items[ref]=record
        return record
    def add(self,item,level,key,paint,v,f,expr=None,tag=None):
        rows=item['levels'][level]
        require(key and not any(r['name']==key for r in rows),'ambiguous part '+key)
        binary,center,dims=pack(v,f)
        h=hashlib.sha256(binary).hexdigest()
        if h not in self.pool:self.pool[h]=enc(binary)
        usage=role(item['code'],key)
        row=dict(name=key,role=usage,mat=material(paint,item['code'],key),native=paint,geo=h,at=center,size=dims,faces=len(f))
        if expr:
            eid=hashlib.sha256(expr.encode('utf8')).hexdigest()
            if eid not in self.programs:self.programs[eid]=expr
            row['expr']=eid
        if tag:row['slot']=tag
        rows.append(row)
        return row
    def group(self,id,ref,match,label,**attrs):
        require(id not in self.groups and id not in self.by_id,'duplicate id '+id)
        levels={}
        for level,rows in self.items[ref]['levels'].items():
            chosen=[r['name'] for r in rows if match(r)]
            if chosen:levels[level]=chosen
        require(levels,'empty group '+id)
        self.groups[id]=dict(ref=ref,levels=levels,label=label,**attrs)
        self.by_id[id]=dict(type='group',label=label)
    def raw(self,ref,code,title,folder,main=False):
        rec=read(self.check(folder/'recipe.json'))
        item=self.item(ref,code,title,'Sculta',folder/'recipe.json',main,anchors=rec.get('anchors_mm',{}))
        for level,suf in zip(LEVELS,['','_lod']):
            name='raw'+suf
            checks=rec['checks'][name]
            mesh=self.check(folder/(name+'.glb'),checks['glb'])
            path=self.check(folder/(name+'.sculta'),checks['source'])
            rows=path.read_text('utf-8-sig').splitlines()
            defs=dict(line.split(' = ',1) for line in rows if ' = ' in line)
            for k,v,f in raw_parts(mesh):self.add(item,level,k,k.split('_')[0],v,f,defs[k])
            require(len(defs)==len(item['levels'][level]),'raw node count')
    def founders(self):
        for id,info in self.di.items():
            current=info['current']
            for rev,v in info['versions'].items():
                ref=id+'@'+rev
                for slot in ('glb','lod','icon','icon128'):
                    if slot in v['files']:self.file(ref,slot)
                for slot in v['files']:
                    if not slot.endswith('sculta'):continue
                    path=self.file(ref,slot)
                    prefix=slot.removesuffix('sculta')
                    for key in ['sculta_lod','recipe']:self.file(ref,prefix+key)
                    title=info['title']
                    if prefix:title+=' · '+prefix.rstrip('_')
                    self.raw(ref+('/'+prefix.rstrip('_') if prefix else ''),info['code'],title,path.parent,rev==current and not prefix)
        # Shield production families without a DI stay separate from the chosen DI models.
        old=ART/'Workshop02/v01'
        lock=read(old/'release.json')
        require(digest(lock['files'])==lock['digest'],'changed 02 manifest')
        for slug,code,title,size in [('omut','E35','Омут','C'),('pleten','EQ48','Плетень','B'),('nevod','EQ49','Невод','C')]:
            for grade in 'ABC':
                folder=old/slug/grade
                self.check(folder/'recipe.json',lock['files'][f'{slug}/{grade}/recipe.json'])
                self.raw(f'{code}@workshop02/{grade}',code,title+' · '+grade,folder,code!='E35' and grade==size)
        for k,v in lock['files'].items():
            if k.endswith(('/steel.glb','/special.glb')) and k.split('/')[0] in ('omut','pleten','nevod','nevod.ford'):
                self.check(old/k,v)
        path=ART/'Outfit01/v01/hardware'
        receipt=read(self.check(path/'receipt.json'))
        item=self.item('pass-hardware@1','HARDWARE','Знак перевала и пряжка','Sculta',path/'receipt.json',True)
        for l,name in zip(LEVELS,('hardware','hardware_lod')):
            p=self.check(path/(name+'.sculta'),receipt[name]['source'])
            defs=dict(line.split(' = ',1) for line in p.read_text('utf8').splitlines() if ' = ' in line)
            for k,v,f in raw_parts(self.check(path/(name+'.glb'),receipt[name]['glb'])):
                self.add(item,l,k,k.split('_')[0],v,f,defs[k])
    def blender(self):
        models={'E02':'DI-0083','E11':'DI-0084','E21':'DI-0053','EQ34':'DI-0085'}
        refs={key:id+'@'+self.di[id]['current'] for key,id in models.items()}
        for ref in refs.values():self.file(ref,'master')
        out=self.work/'parts.json'
        blender('extract_blend.py',[ART,out],self.work/'blender.log')
        data=read(out)
        for k,id in models.items():
            ref=refs[k]
            item=self.item(ref,k,self.di[id]['title'],'Blender',self.file(ref,'master'),True)
            for level,suf,field in zip(LEVELS,['','_lod'],['glb','lod']):
                for paint,name,v,f in data[k+suf]:self.add(item,level,paint+' · '+name,paint,v,f)
                glb=Glb(self.file(ref,field))
                faces=sum(len(glb.arr(p['indices']))//3 for m in glb.j['meshes'] for p in m['primitives'])
                require(faces==sum(r['faces'] for r in item['levels'][level]),'lost geometry '+k)
    def outfit(self):
        # The named sewing patterns are static. Their face spans are checked against the real mesh.
        for folder,codes in [('pattern',{'E16':'DI-0109','E37':'DI-0052','E39':'DI-0110','EQ16':'DI-0112','EQ17':'DI-0113','EQ18':'DI-0114','Harness':None}),
                             ('room/orc_m',{'EQ13':'DI-0111','E19':None,'E31':'DI-0097','E18':'DI-0107'})]:
            base=ART/'Outfit01/v01'/folder
            for level in LEVELS:
                path=self.check(base/(level+'.glb'))
                proof=self.check(base/(level+'_parts.json'))
                g=Glb(path)
                ids=read(proof)
                for code,id in codes.items():
                    ref=(id or code)+'@pass01'
                    label=self.di[id]['title'] if id else {'E19':'Сапоги дозорного','Harness':'Подвес ранца'}[code]
                    if level=='detail':
                        self.item(ref,code,label,'Outfit01',path,not id or self.di[id]['current']=='pass01')
                    item=self.items[ref]
                    for node in g.nodes:
                        k=node['name']
                        if not (k==code or k.startswith(code+'.') or k.startswith(code+'_') or
                                code=='Harness' and k=='HarnessKeeper'):continue
                        model=g.j['meshes'][node['mesh']]
                        count=sum(len(g.arr(p['indices']))//3 for p in model['primitives'])
                        require(count==ids[k]['triangles'],'bad span count '+k)
                        masks=[np.zeros(len(g.arr(p['indices']))//3,bool) for p in model['primitives']]
                        for spec in ids[k]['parts']:
                            i=spec['primitive']
                            p=model['primitives'][i]
                            require(spec['material']==p['material'],'material mismatch')
                            paint=g.j['materials'][p['material']]['name']
                            if code in ('E19','E18'):paint='Hide'
                            if code=='E31':paint='Steel'
                            x,y=spec['face'],spec['face']+spec['count']
                            require(0<=x<y<=len(masks[i]) and not masks[i][x:y].any(),'misaligned fabric')
                            masks[i][x:y]=True
                            f=g.arr(p['indices']).reshape(-1,3)[x:y]
                            v=g.arr(p['attributes']['POSITION'])@YUP.T*1000
                            self.add(item,level,k+' · '+spec['id'],paint,v,f,tag=k)
                        require(all(m.all() for m in masks),'missing triangles '+k)
        ref='DI-0052@E37_model01'
        item=self.item(ref,'E37',self.di['DI-0052']['title'],'Gear26',self.file(ref,'glb'),True)
        for l,slot in zip(LEVELS,['glb','lod']):
            g=Glb(self.file(ref,slot))
            for p in g.j['meshes'][0]['primitives']:
                v=g.arr(p['attributes']['POSITION'])@YUP.T*1000
                f=g.arr(p['indices']).reshape(-1,3)
                paint=g.j['materials'][p['material']]['name']
                self.add(item,l,'E37 · '+paint,paint,v,f)
