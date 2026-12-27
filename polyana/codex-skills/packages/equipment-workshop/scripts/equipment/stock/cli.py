"""One command for the equipment shelf. The default listing has three public fields."""
from .registry import *
from .cards import search
from .compose import emit
import argparse,csv,contextlib

def render(root):
    db=payload(root/'stock.js','equipmentStock')
    data=[[id,c['desc'],', '.join(c['tags'])] for id,c in db['cards'].items()]
    with (root/'parts.csv').open('x',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(['ID','Краткое описание','Теги'])
        writer.writerows(data)
    html=(HOME/'index.html').read_text('utf-8-sig')
    require(html.count('/* PARTS */')==1,'missing template')
    with (root/'index.html').open('x',encoding='utf8',newline='\n') as f:
        f.write(html.replace('/* PARTS */',compact(data).replace('<','\\u003c')))
    return len(data)

def validate(root,inputs=False):
    lock=read(root/'manifest.json')
    require(set(lock['files'])=={'stock.js','shapes.js','sources.json','parts.csv','index.html'},'incomplete shelf')
    for f,h in lock['files'].items():require(sha(root/f)==h,'changed '+f)
    return dict(check_data(root,inputs),**lock['stats'])

def publish(root,extend):
    stats=compile_stock(root,extend)
    require(render(root)==stats['dt'],'wrong list')
    save(root/'manifest.json',dict(stats=stats,files={k.name:sha(k) for k in root.iterdir()}))
    return validate(root,True)

def record(db,id):
    c=db['cards'][id]
    return dict(id=id,description=c['desc'],tags=c['tags'])

def main():
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--library',type=Path,default=SITE)
    ops=parser.add_subparsers(dest='operation',required=True)
    view=ops.add_parser('find')
    view.add_argument('terms',nargs='*')
    view.add_argument('--limit',type=int,default=12)
    view.add_argument('--kind',choices=CATEGORIES)
    show=ops.add_parser('show')
    show.add_argument('id')
    show.add_argument('--source',action='store_true')
    take=ops.add_parser('take')
    take.add_argument('id')
    take.add_argument('dest',type=Path)
    take.add_argument('--level',choices=LEVELS)
    take.add_argument('--profile',help='shield preset')
    bake=ops.add_parser('apply')
    bake.add_argument('recipe',type=Path)
    bake.add_argument('dest',type=Path)
    build=ops.add_parser('index')
    build.add_argument('dest',type=Path)
    build.add_argument('--extend',action='store_true')
    check=ops.add_parser('check')
    check.add_argument('--inputs',action='store_true')
    args=parser.parse_args()
    root=args.library
    if args.operation=='index':return publish(args.dest.absolute(),args.extend)
    if args.operation=='check':return validate(root,args.inputs)
    db=payload(root/'stock.js','equipmentStock')
    require(sha(root/'stock.js')==read(root/'manifest.json')['files']['stock.js'],'changed registry')
    if args.operation=='find':
        ids=search(db,args.terms,args.kind)
        require(0<args.limit<=100,'limit 1–100')
        return dict(total=len(ids),items=[record(db,id) for id in ids[:args.limit]])
    if args.operation=='apply':
        data=read(args.recipe)
        return emit(root,args.dest,data,[data['level']] if 'level' in data else LEVELS)
    address=args.id
    if address.upper().startswith('DT-'):address=address.upper()
    if address in db['ids'] and 'dt' in db['ids'][address]:address=db['ids'][address]['dt']
    if args.operation=='show':
        require(address in db['cards'],'expected a part ID')
        if not args.source:return record(db,address)
        return dict(id=address,**db['cards'][address])
    ref,levels=resolve(db,address,args.profile)
    chosen=[args.level] if args.level else [l for l in LEVELS if levels[l]]
    data=dict(schema='equipment.mix/1',revision=db['revision'],base=address,add=[])
    if args.level:data.update(level=args.level)
    if args.profile:data.update(profile=args.profile)
    return dict(id=address,source=ref,outputs=emit(root,args.dest,data,chosen))
def run():
    try:print(json.dumps(main(),ensure_ascii=False,allow_nan=False))
    except (OSError,ValueError,TypeError,KeyError,IndexError,AssertionError,subprocess.SubprocessError) as e:
        print('STOCK_ERROR',str(e)[:370],file=sys.stderr)
        return 2
    return 0
if __name__=='__main__':sys.exit(run())
