"""Офлайн-каталог для художника. Только стандартная библиотека Python 3.11+."""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import unicodedata
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
REV = 'ArmsAtlas01'
TOPICS = ['weapons', 'protection', 'kit']


def read(path):
    return json.loads((ROOT / path).read_text('utf-8'))


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def stream():
    for path in sorted((ROOT / 'cards').glob('*.jsonl')):
        with path.open(encoding='utf-8') as f:
            for n, line in enumerate(f, 1):
                try:
                    yield json.loads(line)
                except ValueError as exc:
                    raise ValueError(f'{path.name}:{n} {exc}') from exc


def sheets():
    return [s for group in TOPICS for s in read('sheets/' + group + '.json')]


def norm(t):
    t = unicodedata.normalize('NFD', str(t).lower())
    return re.sub(r'\s+', ' ', re.sub(r'[\u0300-\u036f]', '', t)).strip()


def ledger():
    """В публичной копии проверять саму ведомость. Вне неё доступен снимок."""
    src = ROOT.parent / 'gear26' / 'LIST.md'
    if not src.is_file():
        return read('list.json')
    rows = []
    for line in src.read_text('utf-8-sig').splitlines():
        if line.startswith('| ') and chr(96) in line:
            group, content = [part.strip() for part in line.split('|')[1:3]]
            for code, label in re.findall(chr(96)+r'((?:EQ|E|AN|P|L|Q)\d\d)'+chr(96)+r' ([^·]+)', content):
                rows.append([group, code, label.split(' (')[0].strip()])
    return rows


def coverage(cards, mapping):
    linked = collections.defaultdict(list)
    for c in cards:
        for code in c['codes']:
            linked[code].append(c['id'])
    spec = {code:(state, why) for state, codes, why in mapping['gaps'] for code in codes.split()}
    for group, code, name in ledger():
        state, why = spec.get(code, ('Есть примеры', 'Связь по конструкции или задаче. Не тождество и не утверждение дизайна.'))
        yield dict(group=group, code=code, name=name, state=state,
                   note=mapping['notes'].get(code, why), ids=linked[code])


def at_slot(c, slot, mapping):
    if slot in ('Кольцо I', 'Кольцо II'):
        return bool(set(c['codes']) & {'EQ20', 'EQ21', 'EQ22'})
    if slot == 'Амулет':
        return 'EQ24' in c['codes']
    if slot == 'Пояс' and ('EQ17' in c['codes'] or c['id'] == 'GS23'):
        return True
    if slot == 'Бёдра' and c['id'] == 'M127219':
        return True
    if c['id'] == 'M127219':
        return False
    return c['type'] in mapping['slots'][slot].split('|')


def matches(c, args, sec, mp):
    if args.type and norm(args.type) != norm(c['type']):
        return False
    if args.era and args.era not in c['era']:
        return False
    if args.code and args.code.upper() not in c['codes']:
        return False
    if args.region and not any(norm(args.region) in [norm(k), norm(sec['areas'][k])] for k in c['region']):
        return False
    if args.use and not any(norm(args.use) == norm(k.rstrip('?')) for k in c['use']):
        return False
    if args.slot and not at_slot(c, args.slot, mp):
        return False
    if args.level and args.level != c['level']:
        return False
    if args.photos and 'photos' not in c['source']:
        return False
    source = c['source']
    body = norm(' '.join([c[k] for k in ('id', 'type', 'title', 'aliases', 'place_date', 'evidence',
                                         'form', 'context', 'fit', 'adapt')] +
                         c['codes'] + c['use'] + [sec['areas'][i] for i in c['region']] +
                         [source['name'], source['inventory'] or '', sec['museums'][source['museum']]]))
    return all((word.upper() in c['codes'] if re.fullmatch(r'(?:eq|an|e|p|q|l)\d\d', word)
                else word in body) for word in norm(' '.join(args.words)).split())


def select(ids):
    names = [name.upper() for name in ids]
    missing = set(names)
    result = {}
    for card in stream():
        if card['id'] in missing:
            result[card['id']] = card
            missing.remove(card['id'])
            if not missing:
                break
    if missing:
        raise ValueError('Не найдены ' + ', '.join(sorted(missing)))
    return [result[k] for k in names]


def short(c, sec):
    src = c['source']
    return dict(id=c['id'], title=c['title'], type=c['type'], place_date=c['place_date'],
                form=c['form'], context=c['context'], fit=c['fit'], adapt=c['adapt'],
                level=c['level'], size=c['size'], museum=sec['museums'][src['museum']],
                url=src['url'], photo=(src['photos'][0]['url'] if 'photos' in src else src['view']),
                related=c.get('related', []), references=c.get('references', []))


def sketch(c, view=0, note=None):
    """Маленькая карточка для наброска. Изображение открывать только у выбранных."""
    src = c['source']
    pic = None
    if src.get('photos'):
        photo = src['photos'][view]
        local = Path('C:/Polyana/Dolya/research/ArmsAtlas01/media') / photo['file']
        pic = local.as_posix() if local.is_file() else photo['url']
    return dict(id=c['id'], name=c['title'], form=note or c['form'], use=c['context'],
                idea=c['adapt'], view=pic or src.get('view') or src['url'])


def output(c, style, sec, item=None):
    if style == 'sketch':
        print(dump(sketch(c, item['view'], item['text']) if item else sketch(c)))
        return
    if style == 'list':
        print(c['id'], c['title'], c['place_date'], c['level'], sep=' · ')
    else:
        print(dump(c if style == 'full' else short(c, sec)))


def need(test, message):
    if not test:
        raise ValueError(message)


def verify(cards, pages, sec, mp, assets=None):
    rows = ledger()
    ids = set()
    hashes = {}
    accessions = {}
    links = set()
    codes = {row[1] for row in rows}
    groups = {name for names in sec['groups'].values() for name in names}
    need(len(codes) == len(rows) and len(mp['slots']) == 12, 'Ведомость или ячейки')
    need(rows == read('list.json'), 'Снимок ведомости расходится с gear26/LIST.md')
    need(all(k in codes for _, keys, _ in mp['gaps'] for k in keys.split()), 'Код оговорки')
    for card in cards:
        key = card['id']
        need(re.fullmatch('[A-Z][A-Z0-9]{2,9}', key) and key not in ids, 'Повтор или формат ID ' + key)
        ids.add(key)
        for k in ('title','type','place_date','form','context','fit','adapt','evidence'):
            need(card[k].strip() and '<' not in card[k], key+' · пустое поле или разметка '+k)
        need(card['type'] in groups, key+' · неизвестный тип')
        need(card['level'] in sec['levels'], key+' · уверенность')
        for k, options in (('codes', codes), ('region', sec['areas']), ('era', sec['eras'])):
            v = card[k]
            need(set(v).issubset(options) and len(v) == len(set(v)) and (k=='codes' or v),
                 key+' · поле '+k)
        need('0' not in card['era'] or card['era']==['0'], key+' · неизвестная дата')
        need(card['use'] and all(re.fullmatch('[а-яё]+[?]?', a) for a in card['use']), key+' · задачи')
        size = card['size']
        if size is not None:
            need(re.search(r'\d', size) and re.search(r'\b(?:см|мм|м|фута|дюймов|кг|г)\b', size)
                 and not re.search(r'(?<=\d)\.(?=\d)(?!\d+\.)', re.sub(r'^14\.25\.439 · ', '', size)),
                 key+' · единицы или дробная часть')
        src = card['source']
        need(src['museum'] in sec['museums'] and src['name'], key+' · источник')
        if src['inventory']:
            ident = (src['museum'], src['inventory'])
            need(ident not in accessions, key+' · повтор предмета '+str(ident))
            accessions[ident] = key
        photo = src.get('photos', [])
        need(bool(photo) != bool(card.get('diagram')), key+' · изображение или схема')
        if photo:
            need(src['license']=='CC0' and src['museum'] in sec['license'] and src['api'], key+' · права')
            need(src['api'].endswith('/'+key[1:]),key+' · неверная запись API')
            if src['museum']=='met':
                need(src['url'].endswith('/'+key[1:]),key+' · ссылка Met')
            else:
                need(src['url'].endswith('/'+src['inventory']),key+' · ссылка Кливленда')
        for pic in photo:
            f = pic['file']
            sha = pic['sha256']
            need(re.fullmatch(key+r'(?:-\d+)?\.jpg', f) and re.fullmatch(r'[0-9a-f]{64}', sha),
                 key+' · файл снимка')
            need(sha not in hashes, key+' · дубль снимка '+hashes.get(sha,''))
            hashes[sha] = f
            if assets:
                raw = (assets / f).read_bytes()
                need(raw[:2]==b'\xff\xd8' and hashlib.sha256(raw).hexdigest()==sha, key+' · снимок изменён '+f)
        for url in [src['url'],src.get('view'),src.get('api')] + [p['url'] for p in photo] + [v['url'] for v in card.get('references',[])]:
            if url is not None:
                parsed = urlsplit(url)
                need(parsed.scheme=='https' and parsed.hostname and not parsed.username
                     and not re.search(r'[\s\\<>"]',url), key+' · неверная ссылка '+url)
                links.add(url)
    index = {x['id']:x for x in cards}
    for c in cards:
        need(all(i in ids and i!=c['id'] for i in c.get('related',[])), c['id']+' · перекрёстная ссылка')
    need(len(pages)==len(set(s['slug'] for s in pages)), 'Повтор листа')
    for page in pages:
        slug = page['slug']
        need(len(page['items'])==len(set(x['id'] for x in page['items'])), slug+' · повтор на листе')
        q=page['query']
        need(q in groups or q[1:] in sec['groups'] or q[1:] in {u for c in cards for u in c['use']},
             slug+' · переход в каталог')
        for x in page['items']:
            k=x['id']
            need(k in index, slug+' · ссылка '+k)
            count = max(1,len(index[k]['source'].get('photos',[])))
            need(all(v is None or 0<=v<count for v in [x['view'], x['other']]), slug+' · ракурс '+k)
    mapped = list(coverage(cards, mp))
    need(all(item['ids'] or item['state']!='Есть примеры' for item in mapped), 'Не объяснены пропуски')
    figures=read('figures.json')
    for group in figures:
        name=group['slug']
        need(name in {s['slug'] for s in pages}, name+' · нет листа')
        need(len(group['items'])==6 and len({x['kind'] for x in group['items']})==6,name+' · варианты')
        for entry in group['items']:
            k=entry['id']
            need(k in index and 0<=entry['view']<max(1,len(index[k]['source'].get('photos',[]))), k+' · фигура')
    return dict(figures=sum(len(g['items']) for g in figures),cards=len(cards), types=len({c['type'] for c in cards}), photos=len(hashes),
                objects_with_photos=sum('photos' in c['source'] for c in cards),
                sheets=len(pages), slots=len(mp['slots']), codes=len(codes),
                linked=sum(bool(x['ids']) for x in mapped), links=len(links),
                levels=dict(collections.Counter(c['level'] for c in cards)))


def inside_json(data):
    return dump(data).replace('<', '\\u003c').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')


def render(out, cards, pages, sec, mp, assets, figures):
    need(out.resolve() != ROOT.resolve(), 'Укажите отдельную папку выдачи')
    out.mkdir(parents=True,exist_ok=True)
    if assets:
        media=out/'media'
        media.mkdir(exist_ok=True)
        for card in cards:
            for pic in card['source'].get('photos',[]):
                src=assets/pic['file']
                dst=media/pic['file']
                if src.resolve()!=dst.resolve():
                    if dst.exists():
                        need(hashlib.sha256(dst.read_bytes()).hexdigest()==pic['sha256'], 'Есть иной файл '+dst.name)
                    else:
                        shutil.copyfile(src,dst)
    public = dict(rev=REV, chapters=sec, cards=cards, sheets=pages,
                  slots={s:[c['id'] for c in cards if at_slot(c,s,mp)] for s in mp['slots']},
                  slotInfo=mp['slots_info'], mapping=list(coverage(cards,mp)), local=bool(assets),
                  figures=figures)
    def part(name):
        return (ROOT/'web'/name).read_text('utf-8')
    content=part('page.html').replace('/*STYLE*/',part('palette.css')+part('site.css')).replace('/*LOGIC*/',
        '\n'.join(part(f+'.js') for f in ('draw','figures','app'))).replace('/*DATA*/',inside_json(public))
    page=out/'index.html'
    if page.exists():
        need('name="atlas" content="'+REV+'"' in page.read_text('utf-8'), 'Страница уже существует')
    page.write_text(content,encoding='utf-8',newline='\n')
    print(page,hashlib.sha256(page.read_bytes()).hexdigest())


def main():
    parser=argparse.ArgumentParser(description='Доля искателя · Атлас снаряжения')
    sub=parser.add_subparsers(dest='cmd',required=True)
    sec,mp=read('sections.json'),read('mapping.json')
    find=sub.add_parser('find')
    find.add_argument('words',nargs='*')
    for s in ('type','region','use','code'):
        find.add_argument('--'+s)
    find.add_argument('--slot',choices=mp['slots'])
    find.add_argument('--era',choices=sec['eras'])
    find.add_argument('--level',choices=sec['levels'])
    find.add_argument('--photos',action='store_true')
    find.add_argument('--limit',type=int,default=10,help='0 — все')
    show=sub.add_parser('show')
    show.add_argument('id',nargs='+')
    group=sub.add_parser('sheet')
    group.add_argument('slug',nargs='?')
    for cmd in (show,find,group):
        cmd.add_argument('--format',choices=('list','sketch','brief','full'),default='list' if cmd is find else 'brief')
    sub.add_parser('terms')
    sub.add_parser('coverage')
    build=sub.add_parser('build')
    build.add_argument('out',type=Path)
    for cmd in (build,sub.add_parser('check')):
        cmd.add_argument('--images',type=Path,help='Папка с проверенными JPG, необязательна')
    args=parser.parse_args()
    if args.cmd=='find':
        need(args.limit>=0,'Предел >= 0')
        results=0
        for c in stream():
            if matches(c,args,sec,mp):
                output(c,args.format,sec)
                results+=1
                if results==args.limit:
                    break
        return
    if args.cmd=='show':
        for c in select(args.id):
            output(c,args.format,sec)
        return
    if args.cmd=='sheet':
        if not args.slug:
            for s in sheets():
                print(s['slug'],s['title'],sep=' · ')
            return
        s=next((x for x in sheets() if x['slug']==args.slug),None)
        need(s,'Не найден лист')
        for c, item in zip(select([a['id'] for a in s['items']]), s['items'], strict=True):
            output(c,args.format,sec,item)
        return
    if args.cmd=='terms':
        print(json.dumps({**sec,'slots':list(mp['slots']),
              'uses':sorted({u.rstrip('?') for c in stream() for u in c['use']})},
              ensure_ascii=False,indent=2))
        return
    cards=list(stream())
    if args.cmd=='coverage':
        for v in coverage(cards,mp):
            print(dump(v))
        return
    pages=sheets()
    stats=verify(cards,pages,sec,mp,args.images)
    print(dump(stats))
    if args.cmd=='build':
        figures=read('figures.json')
        render(args.out,cards,pages,sec,mp,args.images,figures)


if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        main()
    except (ValueError, KeyError, OSError) as exc:
        sys.exit('Ошибка проверки · '+str(exc))
