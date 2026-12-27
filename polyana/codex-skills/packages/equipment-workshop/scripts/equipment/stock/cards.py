"""Stable DT numbers. A use site, paint or different display tier is not a new part."""
from .registry import *
from collections import defaultdict
IDFILE=HOME/'numbers.txt'
FIRST=['tool-grip@1','pass-buckle@1','pass-mark@1','pin@1','strap@1','clasp@1',
       'sword-cross@1','hammer-handle@1','axe-poll@1','edge-grip@1','arm-band@1','greave-band@1']
CATEGORY_WORDS={'weapon':'оружие','shield':'щит','armor':'доспехи','kit':'снаряжение','fixture':'фурнитура'}
NOUN={'E31':'молот','E05':'топор','E02':'меч','E28':'меч','E27':'меч','E03':'меч','E04':'меч','EQ14':'поножи','E18':'наруч','E39':'нагрудник',
      'E16':'шлем','E21':'ранец','Harness':'подвес ранца','E37':'стёганка','EQ16':'штаны','EQ17':'пояс',
      'EQ34':'сумка','EQ13':'перчатки','EQ18':'плащ','E19':'сапоги'}
KEYS=[
 ('blade and fuller','Клинок с долом'),('straight quillons','Прямая гарда'),('wheel','Дисковое навершие'),
 ('eye|socket','Проушина'),('tenon','Шип древка'),('strike|edge.left|edge.right|steel.face','Боёк молота'),
 ('seal|stampa|stampb','Плашка клейма'),('cheekfront|cheekback','Щека молота'),
 ('footleft|footright','Опора арки'),('ear|dog|root|fillet','Накладка'),('neck','Шейка'),
 ('grip ferrule|ferrule','Обжимное кольцо'),('grip.*binding|oxblood.*binding|wrap.seam','Обмотка рукояти'),
 ('pommel|butt|heel','Пята рукояти'),('spline','Шпонка доски'),('board [0-9]|stave','Доска щита'),
 ('weft','Поперечная полоса ивы'),('warp','Продольная полоса ивы'),('chevron','Угольник'),
 ('hook','Скоба'),('seat','Пятка крепления'),('binding|welt','Окантовка'),('strap|belt[01]|sling','Ремень'),
 ('crown rib','Гребень шлема'),('crown highlight','Кромка шлема'),('peak','Козырёк'),('nape','Назатыльник'),
 ('tab rivet|pin|bolt|stud|rivet|tack','Заклёпка'),('buckle.*tongue|iron.bar','Язычок пряжки'),
 ('buckle.*frame|bronze.ring','Рамка пряжки'),('buckle','Часть пряжки'),('girth','Полотно пояса'),
 ('blanket|harness','Ремень поклажи'),('roll','Скатка'),('pocket lid','Клапан кармана'),
 ('pocket','Карман'),('lid|cover','Крышка'),('clasp|toggle|latch','Застёжка'),
 ('placket','Планка застёжки'),('corner','Уголок'),('side|lap|facing|under','Подкладка'),
 ('hole','Отверстие ремня'),('strut','Перемычка'),('sunray|wave|bud|vine|vein|heart','Накладка'),
 ('pass badge|brow mark','Элемент знака перевала'),('armhole','Окантовка проймы'),('shoe','Башмак'),
 ('rain cloak','Полотно плаща'),('band','Полоса'),('front|back|centre','Пластина')]
def name_for(item,row):
    n=row['name'].lower().split(' · ')[-1]
    if item['code']=='E28':
        for term,tag in [('blade','Двуручный клинок'),('ricasso','Рикассо'),('guard','Гарда'),('quillon','Плечо гарды'),('hook','Крюк у клинка'),('cord','Шнур'),('beak','Клюв'),('sleeve','Обойма'),('waist','Перехват')]:
            if term in n:return tag
    if n.startswith('hound02'):return 'Наруч «Гончая» в комплекте'
    if n.startswith('svod2'):return 'Молот «Свод» в комплекте'
    if re.match('iron_(in|out)$',n):return 'Боковая пластина'
    if re.match('bronze_(in|out)|brass_(toe|foot)',n):return 'Крепёж пластины'
    if 'cross' in n:return 'Поперечина'
    if 'iron_mid' in n:return 'Центральная планка'
    if 'iron_stock' in n:return 'Опора щитка'
    if n in ('sinew','cordovan','buff leather','saddle','field.e37'):return 'Отделка стёганки'
    if 'leather tip' in n:return 'Наконечник ремня'
    if 'e39.' in row['name'].lower() and 'scale' in n:return 'Пластина наплечника'
    if item['code']=='E02' and n=='core':return 'Сердечник рукояти'
    if item['code']=='E18' and 'leaf' in n and n.startswith('horn'):return 'Роговой щиток наруча'
    if item['code'] in ('E31','E05') and n=='wood_haft':return 'Топорище' if item['code']=='E05' else 'Древко молота'
    if item['code']=='E31' and n=='steel_body':return 'Тело головы молота'
    if item['code']=='E05' and n in ('steel_bit','steel_leaf','edge_hone'):return 'Лезвие топора'
    if n=='bronze_stock':return 'Заклёпка'
    if n.startswith('thread') or 'piping' in n:return 'Стежок' if n.startswith('thread') else 'Шнур по краю'
    if n.startswith('iron_poll') or n.startswith('steel_counter'):return 'Обух топора'
    if n.startswith('edge_poll'):return 'Затыльник молота'
    if 'palm' in n:return 'Рукоять щита'
    if 'ear' in n and 'rear' not in n:return 'Ушко'
    if 'cheek pin' in n:return 'Штифт нащёчника'
    if 'rivet' in n or 'tack' in n or 'peg' in n or 'pin' in n:return 'Заклёпка'
    for pattern,title in KEYS:
        if re.search(pattern,n):return title
    if row['role']=='detail':return 'Элемент отделки'
    return ROLES[row['role']][0].split(' · ')[0]

def shield_sources(db):
    # Include every selectable workshop04 module, even when absent from the five sample scenes.
    seen=set()
    for profile,slots in db['shieldProfiles'].items():
        for slot,variants in slots.items():
            for pid,pair in variants.items():
                key=pair['detail']
                if key in seen:continue
                seen.add(key)
                ref='kit04/'+profile+'/'+pid
                family=db['native']['shields']['recipes'][profile]
                db['items'][ref]=dict(kind='shield',code='E35' if profile=='omut' else ('EQ49' if profile=='nevod' else 'EQ48'),
                    title=db['ids'][pid]['label']+' · '+family['name'],origin='Workshop04',main=False,profile=profile,
                    levels={level:db['shieldParts'][address] for level,address in pair.items()})

def number(db,extend=False):
    shield_sources(db)
    numbering=IDFILE.read_text('ascii').splitlines() if IDFILE.exists() else []
    require(len(numbering)==len(set(numbering)) and all(re.fullmatch('[a-f0-9]{64}',s) for s in numbering),'corrupt DT ledger')
    pos={h:i+1 for i,h in enumerate(numbering)}
    start=len(pos)
    def allocate(h):
        if h not in pos:
            require(extend,'unallocated part. Review and extend the source ledger first')
            pos[h]=len(pos)+1
        return 'DT-%04d'%pos[h]
    refs={}
    # Stable structural modules get aliases too. A single fixed part points at its own mesh.
    aliases=defaultdict(list)
    for k in FIRST+sorted(set(db['ids'])-set(FIRST)):
        kind=db['ids'][k]['type']
        if kind=='material':continue
        parent,levels=resolve(db,k)
        d=levels['detail']
        single=len(d)==1 and kind not in ('shield','shield_detail')
        h=d[0]['geo'] if single else sha_text('module/'+k)
        id=allocate(h)
        aliases[id].append(k)
        db['ids'][k]['dt']=id
        meta=db['ids'][k]
        refs.setdefault(id,dict(label=meta['label'],ref=k,kind=kind,tags=[],uses=[],mat=d[0]['mat'],samples=[]))
    rows=defaultdict(list)
    # First bind a detailed shape, then associate a low drawing only by an exact donor node key.
    for ref,item in sorted(db['items'].items(),key=lambda z:(not z[1]['main'],z[0])):
        detailed={row['name']:row['geo'] for row in item['levels']['detail']}
        for level,pieces in item['levels'].items():
            for row in pieces:
                h=detailed.get(row['name'],row['geo'])
                id=allocate(h)
                row['dt']=id
                refs.setdefault(id,dict(label=name_for(item,row),ref=ref+'#'+row['name'],kind='part',tags=[],
                                        uses=[],mat=row['mat'],samples=[]))
                rows[id].append((ref,level,row))
    for id,card in refs.items():
        card['aliases']=aliases[id]
        tags={card['label'].lower()}
        uses=set()
        roles=set()
        if aliases[id]:
            for alias in aliases[id]:
                origin,levels=resolve(db,alias)
                if origin in db['items']:uses.add(origin)
                if db['ids'][alias]['type'].startswith('shield'):
                    tags.add('щит')
                    uses.update(ref for ref,item in db['items'].items() if item.get('profile') and (
                         ref.endswith('/'+alias) or ref.rsplit('/',1)[1] in db['groups'][alias].get('parents',{})))
                roles.update(r['role'] for r in levels['detail'])
                tags.add('узел' if len(levels['detail'])>1 else 'деталь')
                if alias=='pass-mark@1':uses.update(['DI-0109@pass01','DI-0110@pass01'])
                if alias=='pass-buckle@1':uses.update(['DI-0113@pass01','Harness@pass01'])
                if alias=='tool-grip@1':uses.update(obj['ref'] for obj in db['native']['tools'].values())
        for ref,level,row in rows[id]:
            uses.add(ref)
            roles.add(row['role'])
            tags.add(MATS[row['mat']][0].lower())
            if row['name'] not in card['samples'] and len(card['samples'])<4:card['samples'].append(row['name'])
        for ref in uses:
            it=db['items'][ref]
            tags.add(CATEGORY_WORDS[it['kind']])
            tags.add(NOUN.get(it['code'],CATEGORY_WORDS[it['kind']]))
        for role in roles:
            if role!='detail':tags.update(ROLES[role][0].lower().split(' · '))
        tags.add(MATS[card['mat']][0].lower())
        card['tags']=sorted(tags-{card['label'].lower()})
        card['uses']=sorted(uses,key=lambda ref:(not db['items'][ref]['main'],ref))
        card['roles']=sorted(roles)
        source,levels=resolve(db,card['ref'])
        card['available']=[l for l in LEVELS if levels[l]]
        display=levels['detail'] or levels['lod']
        desc=card['label']
        if not card['aliases'] and card['uses']:
            origin=db['items'][card['uses'][0]]
            desc+=' · '+origin['title']
        elif len(display)>1:
            desc+=' · узел'
        if len(display)==1:
            size=display[0]['size']
            rounded=[('%g'%round(x,1)).replace('.',',') for x in sorted(size,reverse=True)]
            desc+=' · '+' × '.join(rounded)+' мм'
        else:
            card['tags']=sorted(set(card['tags'])|{MATS[p['mat']][0].lower() for p in display})
        if id=='DT-0001':card['tags']=sorted(set(card['tags'])|{'рукоять'})
        if 'detail' not in card['available']:card['tags'].append('походная сетка')
        # A compact tag set for the public three-column index. Full provenance stays with the recipe.
        important=[]
        for ref in card['uses']:
            item=db['items'][ref]
            noun=NOUN.get(item['code'],CATEGORY_WORDS[item['kind']])
            if noun not in important:important.append(noun)
        preferred={
          'tool-grip@1':['рукоять','хват','кожа','молот','топор','меч'],
          'pass-mark@1':['эмблема','латунь','шлем','нагрудник','щит','молот','поножи'],
          'pass-buckle@1':['пряжка','бронза','пояс','ранец'],
          'pin@1':['крепёж','бронза','оружие','щит','доспехи','пояс'],
          'strap@1':['кожа','лямка','обхват','крепление'],
          'clasp@1':['пряжка','бронза','ремень','застёжка'],
          'arm-grip@1':['щит','ремень','предплечье','рукоять'],
          'arm-twin@1':['щит','ремни','запястье','предплечье']}
        if card['ref'] in preferred:card['tags']=preferred[card['ref']]
        else:
            ordered=important+[MATS[card['mat']][0].lower()]+[q for q in card['tags'] if q not in ('деталь','узел','фурнитура')]
            if 'detail' not in card['available']:ordered.insert(0,'походная сетка')
            card['tags']=list(dict.fromkeys(ordered))[:6]
        card['desc']=desc
    db['cards']=refs
    if extend and len(pos)!=start:
        import os
        with IDFILE.open('a',encoding='ascii',newline='\n') as f:
            for h in list(pos)[start:]:f.write(h+'\n')
    db['stats']['dt']=len(refs)
    db['stats']['issued']=len(pos)
    return refs

def search(db,terms,kind=None):
    query=' '.join(terms).lower().replace('ё','е').split()
    found=[]
    for id,c in db['cards'].items():
        if kind and not any(db['items'][ref]['kind']==kind for ref in c['uses']):continue
        text=' '.join([id,c['label'],c['desc'],c['ref'],*c['aliases'],*c['tags'],*c['samples'],*c['uses'],
           *[db['items'][r]['title'] for r in c['uses']]]).lower().replace('ё','е')
        if all(t in text for t in query):found.append(id)
    return sorted(found,key=lambda k:(not db['cards'][k]['aliases'],k))
