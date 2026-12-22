"""Reproduce the original conditioning byte for byte. Run one diffusion worker at a time."""
from pathlib import Path
import sys,os,shutil,subprocess,json,time
from PIL import Image
here=Path(__file__).resolve().parent
km=here.parent
sys.path.insert(0,str(km/'gear01'))
from sheets import tasks,sha,out
rt=Path(os.environ['LOCALAPPDATA'])/'Seneschal/Views'
root=Path('outputs/gear07beta').resolve()
orig=Path('outputs/gear07a')
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
weights={
 'base4':('adapter/mvadapter_i2mv_sdxl.safetensors','260e486d507247db30601d22de317e3f9c07f75a29912d43ed5c3a4aab4db4c9'),
 'beta4':('adapter-beta/mvadapter_i2mv_sdxl_beta.safetensors','ee56b4ccb86b49370d3c9ea159bc402d88182919e169e40b2f4ed153955e7ceb')}
def originals():
    rows=tasks()
    assert rows==read(orig/'items.json')
    paths=list((out/'MV/raw').glob('20261221-*/subject.txt'))
    for i,row in enumerate(rows,1):
        source,=[p.parent for p in paths if p.read_text(encoding='utf8').strip()==row['mv']]
        meta=read(source/'run.json')
        assert meta['angles']==[0,45,90,180,270,315] and meta['ordered_angles']==[0,90,180,270]
        assert [meta[k] for k in ('seed','steps','size','strength')]==[42,30,768,1.0]
        with Image.open(out/('gear07a_'+row['id'])/'text/text_00001_.png') as a, Image.open(source/'ref.png') as b:
            assert a.convert('RGB').tobytes()==b.convert('RGB').tobytes()
        yield i,row,source

def generate(variant,first,last):
    rel,digest=weights[variant]
    assert sha(rt/rel)==digest
    inputs=list(originals())
    assert 1<=first<=last<=7
    for i,row,source in inputs[first-1:last]:
        d=root/variant/f'case{i}'
        d.mkdir(exist_ok=False,parents=True)
        for file in ('ref.png','subject.txt'):
            shutil.copyfile(source/file,d/file)
        start=time.monotonic()
        cmd=[rt/'venv/Scripts/python.exe','-I','-B','-X','utf8',km/'mv_worker.py',d,
             '--views','4','--size','768','--steps','30','--strength','1','--seed','42']
        if variant=='beta4':cmd.append('--beta')
        with (d/'worker.log').open('xb') as f:
            subprocess.run(cmd,cwd=rt,stdout=f,stderr=subprocess.STDOUT,check=True,timeout=1200)
        meta=read(d/'run.json')
        assert meta['angles']==[0,90,180,270] and meta['weights']==Path(rel).name
        assert [meta[k] for k in ('seed','steps','size','strength')]==[42,30,768,1.0]
        assert sha(source/'condition.png')==sha(d/'condition.png')
        assert len(list(d.glob('angle_*.png')))==4
        evidence={'sha256':digest,'item':row['id'],'seconds':round(time.monotonic()-start,3),
                  'input':sha(d/'condition.png'),'worker':sha(km/'mv_worker.py'),'angles':{}}
        for angle in meta['angles']:
            path=d/f'angle_{angle:03}.png'
            with Image.open(path) as im:assert im.size==(768,768)
            evidence['angles'][angle]=sha(path)
        assert len(set(evidence['angles'].values()))==4
        (d/'verified.json').write_text(json.dumps(evidence,indent=2),encoding='utf8')
        print(variant,i,row['id'],meta['seconds'],flush=True)

if __name__=='__main__':generate(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
