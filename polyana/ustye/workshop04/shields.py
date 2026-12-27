"""Библиотека щитов. Изолированные заготовки, сборка по карточке и местная витрина."""
import argparse,base64,zipfile
from details import *
def archive(d,product):
    with zipfile.ZipFile(d,'x',zipfile.ZIP_DEFLATED) as z:
        for path in product.hashes:z.write(product.at(path),path)

def publish(store,dest):
    products,slots,stats=matrix(store)
    require(not dest.exists(),'destination already exists')
    fresh(dest)
    packed={}
    # Stable short ids for local HTML. The full request hashes stay in the receipt.
    detail_map={}
    for key,p in products.items():
        slug=key[:16]
        require(slug not in packed,'short key collision')
        packed[slug]=base64.b64encode(p.at('part.glb').read_bytes()).decode('ascii')
        folder=dest/'stock'/slug
        shutil.copytree(p.path,folder)
        archive(folder/'kit.zip',p)
        detail_map[slug]={}
        for leaf,(title,allowed,pattern) in LEAVES.items():
            if p.result['id'] in allowed:
                cut=detail(store,p,leaf)
                archive(folder/(leaf+'.zip'),cut)
                detail_map[slug][leaf]=title
    for c,groups in slots.items():
        for variants in groups.values():
            for refs in variants.values():
                for level,v in refs.items():refs[level]=v[:16]
    for name,c in PRESETS.items():assemble_one(store,c,dest/'samples'/name)
    stats['details']=len(LEAVES)
    catalog=dict(lib=LIB,table=slots,stats=stats,details=detail_map)
    save(dest/'catalog.json',catalog)
    data=json.dumps(dict(catalog,assets=packed),ensure_ascii=False,separators=(',',':'),allow_nan=False)
    (dest/'data.js').write_text('window.stock='+data+';\n','utf8')
    for f in ('index.html','README.md'):shutil.copyfile(HERE/f,dest/f)
    subprocess.run(['node',HERE/'bundle.cjs',dest],check=True,timeout=80,creationflags=HIDDEN)
    with zipfile.ZipFile(dest/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for path in sorted(HERE.iterdir()):
            if path.suffix in ('.md','.py','.cjs','.js','.json','.html'):z.write(path,path.name)
    return stats

def cli():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    sub=p.add_subparsers(dest='operation',required=True)
    view=sub.add_parser('list')
    view.add_argument('part',nargs='?')
    b=sub.add_parser('build',help='собрать образец или файл рецепта')
    b.add_argument('recipe')
    b.add_argument('dest',type=Path)
    b.add_argument('--set',nargs=2,metavar=('SLOT','ID'),action='append',default=[])
    t=sub.add_parser('take',help='взять узел под мерку образца')
    t.add_argument('part')
    t.add_argument('recipe')
    t.add_argument('dest',type=Path)
    sub.add_parser('publish').add_argument('dest',type=Path)
    sub.add_parser('check').add_argument('dest',type=Path)
    a=p.parse_args()
    if a.operation=='list':
        if a.part:
            if a.part in LEAVES:return dict(id=a.part,title=LEAVES[a.part][0],parents=LEAVES[a.part][1])
            require(a.part in PARTS,'unknown part')
            return dict(id=a.part,spec=PARTS[a.part],compatible=[k for k,c in PRESETS.items()
                    if a.part in choices(c)[PARTS[a.part][0]]])
        return dict(parts={s:[k for k,p in PARTS.items() if p[0]==s] for s in SLOTS},details=list(LEAVES),presets=list(PRESETS))
    dest=a.dest.absolute()
    if a.operation=='check':return verify(dest)
    require(not dest.exists(),'use a new folder')
    store=Store(WORK/'store')
    stats={}
    if a.operation=='publish':stats=publish(store,dest)
    else:
        card=select(a.recipe)
        if a.operation=='take':
            if a.part in LEAVES:take_detail(store,card,a.part,dest)
            else:extract(store,card,a.part,dest)
        else:
            for slot,part in a.set:
                require(slot in SLOTS,'unknown slot')
                card[slot]=part
            describe(card)
            assemble_one(store,card,dest)
            stats=dict(groups=len(SLOTS),levels=2,joints=10)
    summary=store.close(stats)
    return dict(summary,**{k:v for k,v in seal(dest,summary).items() if k!='job'})

if __name__=='__main__':
    try:print(json.dumps(cli(),ensure_ascii=False,allow_nan=False))
    except (ValueError,TypeError,KeyError,OSError,IndexError,AssertionError,subprocess.SubprocessError) as e:
        print('SHIELD_ERROR',str(e)[:530],file=sys.stderr)
        sys.exit(2)
