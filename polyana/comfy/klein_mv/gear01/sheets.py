"""Verify the frozen briefs and assemble neutral packets, with no control grades."""
from pathlib import Path
import hashlib,json,sys
from PIL import Image,ImageChops
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from pack import review,validate
from batch import items,out

def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()

def tasks():
    base=Path('outputs/ustye-gear01')
    instruction=Path('C:/Deepseek/projection-audit-01/reviewer_instruction_v05.md').read_bytes()
    assert hashlib.sha256(instruction).hexdigest()=='818768109876f0500a63800dbbe50557312d298864fee5b98ebf9f5deadcbae3'
    assert sha(base/'items.json')==sha(here/'items.json')
    rows=[o for o,_ in items(here)]
    assert len(rows)==7
    validate(rows)
    for row in rows:
        task=base/row['id']/'review-v05.txt'
        assert task.read_bytes()==instruction+b'\n\n'+review(row).encode()+b'\n'
    return rows

def assemble(run):
    records=tasks()
    assert sha(run/'items.json')==sha(here/'items.json')
    packet=run.with_name(run.name+'-review')
    packet.mkdir(exist_ok=True)
    evidence={}
    for i,(row,work) in enumerate(items(run),1):
        assert row==records[i-1]
        folder=out/work.name
        image=Image.open(folder/'turn/Sheet_00001_.png').convert('RGB')
        assert image.size==(2048,2048)
        with Image.open(folder/'text/text_00001_.png') as concept:
            assert concept.size==(1024,1024)
        for j in range(4):
            x,y=j%2*1024,j//2*1024
            with Image.open(folder/'turn'/f'View_{j+1:05}_.png') as view:
                assert view.size==(1024,1024)
                assert ImageChops.difference(view.convert('RGB'),image.crop((x,y,x+1024,y+1024))).getbbox() is None
        case=packet/f'case{i}'
        case.mkdir(exist_ok=True)
        dest=case/'views.png'
        if not dest.exists():
            image.info.clear()
            image.save(dest)
        with Image.open(dest) as check:
            assert not check.info and check.tobytes()==image.tobytes() and dest.stat().st_size<=10485760
        task=Path('outputs/ustye-gear01')/row['id']/'review-v05.txt'
        if not (case/'task.txt').exists():
            (case/'task.txt').write_bytes(task.read_bytes())
        assert sha(case/'task.txt')==sha(task)
        evidence[row['id']]=dict(image=sha(dest),task=sha(task),concept=sha(folder/'text/text_00001_.png'))
    path=packet/'inputs.json'
    if path.exists():assert json.loads(path.read_text())==evidence
    else:path.write_text(json.dumps(evidence,indent=2),encoding='utf-8')

if __name__=='__main__':
    if sys.argv[1]=='check':tasks()
    else:assemble(Path(sys.argv[1]))
