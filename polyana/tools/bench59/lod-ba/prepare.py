"""Build the two isolated task folders and private, pre-labelled challenge."""
import copy
import hashlib
import json
import random
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REV = 'd2dfefba616d3d49c8a082604064b114a3633f03'
RUNS = ['f6skin/check', 'f6/check2', 'trait/lod_final', 'trait/lod03']
RNG = random.Random(21716)


def archive(root):
    def git(*args):
        return subprocess.check_output(['git', '-C', root, *args])
    folders = ['polyana/anna/c1', 'polyana/codex-skills/experience']
    files = git('ls-tree', '-r', '-z', '--name-only', REV, '--', *folders).decode().split('\0')
    files = [f for f in files if f.rpartition('/')[0] in folders and f.endswith(('.md','.py','.json'))]
    # One Git process for the frozen reference material. No uncommitted content.
    blobs = subprocess.check_output(['git', '-C', root, 'cat-file', '--batch'],
                                    input=''.join(REV+':'+f+'\n' for f in files).encode())
    out = {}
    for name in files:
        header, blobs = blobs.split(b'\n', 1)
        n = int(header.split()[-1])
        out['archive/'+name] = blobs[:n]
        blobs = blobs[n+1:]
    return out


def series(cache):
    raw = []
    for path in RUNS:
        data = json.loads((cache/path/'lod_check.json').read_bytes())
        assert len(data['samples']) == 50
        for r in data['samples']:
            r.update(settle_ms=120, local=0)
        raw.append({k:data[k] for k in ('viewport', 'samples', 'edges')})
    public, hidden, oracle = [], [], {}

    def add(key, origin, code, note):
        p = copy.deepcopy(raw[origin])
        p['id'] = key
        (public if key.startswith('P') else hidden).append(p)
        spans = [s['span_px'] for s in json.loads((cache/RUNS[origin]/'lod_check.json').read_bytes())['sizes']]
        oracle[key] = dict(code=code, spans=spans if code == 'OK' else None, note=note, source=origin)
        return p

    def both(r, i, v):
        for k in ('render', 'render_after'):
            r[k][i] = v

    def level(p, i, j):
        r, other = p['samples'][i], p['samples'][j]
        for k in ('predict','after','render','render_after','median_rgb'):
            r[k] = copy.deepcopy(other[k])

    add('P42',0,'OK','F6Skin')
    add('P17',1,'OK','F6')
    add('P58',2,'OK','Trait')
    add('P33',3,'LOD','native channel absent')
    add('P21',0,'PLAN','missing lit4')['samples'].pop(35)
    add('P87',1,'CAMERA','auto15_3000 still at 2500')['samples'][15]['cm'][1] = 2500
    both(add('P75',0,'DRIVER','index3 weight zero')['samples'][32],4,0)
    add('P13',2,'COLOR','auto24_6500 LOD7 too bright')['samples'][24]['median_rgb'] = [159,0,159]
    p = add('P61',0,'SHAPE','right gain 15 px at 6')
    p['edges']['index6'][1] = p['edges']['base6'][1]+15
    add('P96',1,'CAMERA','lit1 settled for 60 ms')['samples'][29]['settle_ms'] = 60

    p = add('T54',0,'OK','exact camera limits')
    p['samples'][5].update(cm=[0,460.01,660],settle_ms=100)
    add('T83',1,'PLAN','unsupported viewport')['viewport'] = [1920,1080]
    p = add('T10',2,'PLAN','duplicate instead of base6')
    p['samples'][-2] = copy.deepcopy(p['samples'][-1])
    add('T65',0,'CAMERA','lit6 outside tolerance')['samples'][39]['cm'][1] = 106.011
    add('T90',1,'CAMERA','FOV')['samples'][22]['fov'] = 23
    add('T38',2,'CAMERA','99.99 ms')['samples'][43]['settle_ms'] = 99.99
    add('T61',0,'LOD','unstable render on lit')['samples'][31]['render_after'][0] = 3
    p = add('T30',1,'LOD','automatic sweep misses 5')
    for i in range(16,20):
        level(p,i,15)
    p = add('T79',2,'LOD','failed return')
    level(p,25,7)
    both(add('T87',1,'LOD','geometry mismatch')['samples'][41],2,350)
    add('T63',0,'LOD','forced in auto')['samples'][7]['forced'] = 1
    add('T12',2,'LOD','changed prediction')['samples'][24]['after'] = 6
    add('T43',2,'COLOR','LOD5 brightness at 150')['samples'][19]['median_rgb'] = [150,0,150]
    add('T41',0,'COLOR','70 too dim')['samples'][9]['median_rgb'] = [70,0,0]
    add('T18',1,'OK','65 percent is off, 150 allowed at 7')['samples'][24]['median_rgb'] = [150,97.5,150]
    add('T55',0,'COLOR','green just over threshold')['samples'][9]['median_rgb'] = [200,130.1,0]
    both(add('T46',1,'DRIVER','base has active weight')['samples'][-1],4,10000)
    both(add('T56',2,'DRIVER','missing registered shape')['samples'][6],5,0)
    add('T36',2,'DRIVER','lit curve inactive')['samples'][33]['curve'] = 0
    p = add('T99',0,'SHAPE','left gain exactly 20')
    p['edges']['index0'][0] = p['edges']['base0'][0]-20
    del add('T25',1,'SHAPE','missing base edges')['edges']['base1']
    p = add('T69',2,'OK','different automatic transition and local values')
    level(p,6,7)
    for r in p['samples']:
        r['local'] = .75
    p = add('T16',0,'PLAN','missing shot before camera and curve failures')
    p['samples'].pop()
    p['samples'][0].update(curve=0,settle_ms=40)
    p = add('T73',1,'OK','new widths, gains 21 and 22')
    b = p['edges']['base7']
    p['edges']['index7'] = [b[0]-21,b[1]+22]
    oracle['T73']['spans'][7] = b[1]-b[0]+44
    p = add('T28',2,'LOD','wrong native prediction despite matching image')
    both(p['samples'][20],1,7)
    for batch in (public, hidden):
        RNG.shuffle(batch)
        for p in batch:
            RNG.shuffle(p['samples'])
    assert len(oracle)==35 and len(public)==10 and len(hidden)==25
    return public, hidden, oracle


def blob(data):
    return json.dumps(data, separators=(',',':')).encode()


if __name__ == '__main__':
    files = archive(sys.argv[1])
    visible, hidden, truth = series(Path(sys.argv[2]))
    files['data.json'] = blob(visible)
    files['task.md'] = (HERE/'task.md').read_bytes()
    out = {'judge/hidden.json':blob(hidden), 'judge/truth.json':blob(truth)}
    for side in ['North','South']:
        out.update({side+'/'+k:v for k,v in files.items()})
    for name, value in out.items():
        path = HERE/name
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:
            f.write(value)
    print('Archive',len(files)-2,'files per agent. Visible',len(visible),'held out',len(hidden))
