"""Source reader for the Dolya study. Uses the local Seneschal object database only."""
import argparse
from collections import Counter
import hashlib
from pathlib import Path
import re
import subprocess as sp
import sys

REV = "f17dcf7ff0b7dda8fea7ef571aec3dbaf693b67f"
URL = "https://github.com/MitallMar/seneschal/blob/" + REV + "/"
BASE = Path(__file__).resolve().parent
REPO = BASE.parent.parent


def git(*args, data=b''):
    return sp.run(['git', '-C', str(REPO), *args], input=data, stdout=sp.PIPE, check=True).stdout


def read_lore():
    entries = {}
    for item in git('ls-tree', '-rz', REV).split(b'\0'):
        if not item:
            continue
        meta, name = item.split(b'\t', 1)
        path = name.decode()
        if path.endswith('.md') and (path.startswith(('kanon/', 'temy/', 'kraya/', 'tablicy/', 'teksty/'))
                                     or '/' not in path):
            entries[path] = meta.split()[-1]
    result = {}
    b = git('cat-file', '--batch', data=b'\n'.join(entries.values())+b'\n')
    pos = 0
    for path, oid in entries.items():
        end = b.index(b'\n', pos)
        ident, kind, size = b[pos:end].split()
        assert ident == oid and kind == b'blob'
        pos = end+1+int(size)
        content = b[end+1:pos]
        assert hashlib.sha1(b'blob '+size+b'\0'+content).hexdigest() == oid.decode()
        result[path] = content.decode('utf-8-sig').splitlines()
        assert b[pos] == 10
        pos += 1
    assert len(b) == pos
    return result


def works(data):
    ids = {int(p[7:-3]): p for p in data if re.fullmatch(r'teksty/\d+\.md', p)}
    assert sorted(ids) == list(range(1,176)) and len(ids) == 175
    titles = {}
    for line in data['teksty/README.md']:
        m = re.match(r'^\|\s*(\d+)\s*\|\s*\[(.+)\]\((\d+\.md)\)', line)
        if m:
            i = int(m[1])
            assert ids[i] == 'teksty/'+m[3] and i not in titles
            titles[i] = m[2]
    assert set(ids) == set(titles), sorted(set(ids)-set(titles))
    for i, p in sorted(ids.items()):
        lines = data[p]
        yield i, p, titles[i], lines


def first_line(lines):
    """First nonempty line of the narrative (1-based), excluding its editorial passport."""
    assert lines[2] == '## Паспорт'
    end = lines.index('## Текст') if '## Текст' in lines else lines.index('---')
    return next(i+1 for i in range(end+1,len(lines)) if lines[i].strip())


def check(data, texts):
    """Check all numbered pointers, Git line ranges, files and explicit HTML anchors."""
    links = Counter()
    seen = []
    ledger = BASE/'ledger.html'
    assert ledger.is_file() and 'href="SHARE.md"' in ledger.read_text('utf-8')
    bodies = {i: (p,first_line(ls)) for i,p,_,ls in texts}
    for file in sorted(BASE.glob('*.md')):
        doc = file.read_text('utf-8')
        assert '](@' not in doc and '\ufffd' not in doc
        for line in doc.splitlines():
            if line.startswith('| [') and file.name=='ATLAS.md':
                ref = re.match(r'\| \[(\d+)\. .+?\]\((.+?)\)',line)
                assert ref, line
                i = int(ref[1])
                p, start = bodies[i]
                assert ref[2].startswith(URL+p+'#L')
                assert int(ref[2].split('#L')[1].split('-')[0]) >= start
                seen.append(i)
        for link in re.findall(r'\]\(([^)]+)\)',doc):
            target, _, anchor = link.partition('#')
            if target.startswith('https://'):
                revpath = target.removeprefix('https://github.com/MitallMar/seneschal/blob/')
                rev, path = revpath.split('/',1)
                if rev==REV:
                    lines=data[path]
                    links['lore']+=1
                else:
                    assert rev=='b808f244b223634bf19c04aa87caec7c39db50a9'
                    lines=git('show',rev+':'+path).decode('utf-8-sig').splitlines()
                    links['filial']+=1
                if anchor:
                    hit=re.fullmatch(r'L(\d+)(?:-L(\d+))?',anchor)
                    assert hit, link
                    a,b=int(hit[1]),int(hit[2] or hit[1])
                    assert 1<=a<=b<=len(lines) and any(lines[a-1:b]),link
            else:
                dest=(file.parent/target).resolve() if target else file
                assert dest.is_file() and dest.is_relative_to(REPO), (file.name,link)
                if anchor:
                    body=dest.read_text('utf-8')
                    assert f'id="{anchor}"' in body or (dest==ledger and anchor=='deep' and "'#deep'" in body),link
                links['local']+=1
    assert seen==list(range(1,176))
    print('Atlas body pointers:',len(seen),'Links:',sum(links.values()),dict(links))



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paths', nargs='*', help='Number, filename pattern, or K03, K04, K10')
    parser.add_argument('-s','--search', default='', help='Regular expression')
    parser.add_argument('-r','--range', default='1:', help='First:last, inclusive')
    parser.add_argument('-w','--width', default=0, type=int, help='Maximum line length')
    parser.add_argument('-n','--limit', type=int, default=0, help='Max hits per file')
    parser.add_argument('--body', action='store_true', help='Only numbered works, excluding passports')
    parser.add_argument('--titles',action='store_true')
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--stats',action='store_true')
    opt = parser.parse_args()
    data = read_lore()
    texts = list(works(data))
    if opt.check:
        check(data,texts)
        return
    if opt.stats:
        print(Counter(p.split('/')[0] for p in data))
        print(len(texts), 'works,',sum(len(''.join(t[3])) for t in texts),'characters')
        print(sum(len(''.join(ls[first_line(ls)-1:])) for _,_,_,ls in texts), 'characters in bodies only')
        return
    if opt.titles:
        for i,p,title,lines in texts:
            print(i, title)
        return
    start, stop = (int(t) if t else None for t in opt.range.split(':'))
    query = re.compile(opt.search,re.I)
    bodies = {p:first_line(ls) for _,p,_,ls in texts}
    for arg in opt.paths or ['.*']:
        if arg.isdigit():
            arg = f'^teksty/{int(arg):02d}\\.md$'
        if re.fullmatch('K[0-9]+',arg):
            arg = 'kanon/'+arg[1:]+'-'
        for p,lines in data.items():
            if not re.search(arg,p,re.I):
                continue
            if opt.body and p not in bodies:
                continue
            hits = 0
            for n,x in enumerate(lines,1):
                if n<(bodies[p] if opt.body else 1) or n<(start or 1) or n>(stop or len(lines)) or not x.strip():
                    continue
                m = query.search(x)
                if not m:
                    continue
                if not hits:
                    print('>>>',p)
                hits += 1
                if opt.width and len(x)>opt.width:
                    a = max(0,m.start()-opt.width//3)
                    x = ('…' if a else '') + x[a:a+opt.width] + ('…' if a+opt.width<len(x) else '')
                print(n,x)
                if hits == opt.limit:
                    break


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
