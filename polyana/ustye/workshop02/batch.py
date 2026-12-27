"""A short, deterministic command for one item or a series. A normal run never calls an LLM."""
import argparse, json, os, sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from base02 import *

def execute(args):
    from ledger import Store
    from process02 import Batch,coat_files
    from room02 import from_batch
    from guards import checks
    from presentation import views
    book=read(args.card)
    batch=Batch(book,Store(args.cache))
    names=args.one or [*book['items'],*book.get('skins',{})]
    require(names and len(set(names))==len(names),'empty or duplicate request')
    for k in names:
        batch.make(k,motion=not args.products)
    built=from_batch(batch)
    guard={} if args.products else checks(batch,built)
    display={} if args.products else views(batch,built)
    summary={}
    for k in names:
        levels={size:batch.stages[k,size][3].result['lod']['triangles'] for size in 'ABC'}
        n=sum(p.result['samples'] for (item,_),p in batch.proofs.items() if item==k)
        if not args.products:require(n==6744 and guard[k].result['poses']==12,'incomplete sample set')
        summary[k]=dict(orc=batch.bindings[k]['orc_m'],lod=levels,watch_grasp=n,
                        guard=guard[k].result['poses'] if k in guard else 0,
                        views=display[k].result['images'] if k in display else 0,
                        shortfall=[b for b,v in batch.coverage[k].items() if v['shortfall']])
    if args.deliver:
        from publish02 import deliver
        require(not args.products,'use full checks before delivery')
        deliver(batch,built,guard,display,args.deliver,not args.no_film)
    return batch.store.close(dict(items=summary,complete=not args.products))

def main():
    a=argparse.ArgumentParser(description='Доля искателя · Мастерская снаряжения 02')
    a.add_argument('--card',type=Path,default=HERE/'family.json')
    a.add_argument('--one',action='append')
    a.add_argument('--cache',type=Path,default=WORK/'store')
    a.add_argument('--products',action='store_true',help='models only, not a fit certificate')
    a.add_argument('--check',type=Path)
    a.add_argument('--deliver',type=Path)
    a.add_argument('--no-film',action='store_true')
    a.add_argument('--parts',action='store_true')
    a.add_argument('--take',nargs=2,metavar=('GROUP','DEST'))
    a.add_argument('--self-test',action='store_true')
    args=a.parse_args()
    require(__debug__,'do not disable assertions')
    if args.check:
        from publish02 import verify_release
        result=verify_release(args.check)
    elif args.self_test:
        from test02 import check
        result=check()
    elif args.parts or args.take:
        from library02 import inspect,extract
        result=inspect() if args.parts else extract(args.take[0],Path(args.take[1]))
    else:result=execute(args)
    print(json.dumps(result,ensure_ascii=False,separators=(',',':'),allow_nan=False))

if __name__=='__main__':
    try:main()
    except Exception as e:
        print(type(e).__name__,str(e)[-760:],file=sys.stderr)
        raise SystemExit(1)
