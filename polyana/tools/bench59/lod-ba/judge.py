"""Audit pre-labelled cases independently and score both submitted command line programs."""
import hashlib
import json
from decimal import Decimal as D
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
LAB = ROOT / 'judge'
SEAL = '1b82197b82771121fb70437e7b5ca5106a6679aec417e740c574c1bf582ab078'
SIDES = ['South', 'North']
ROUTE = [106, 150, 200, 260, 350, 460, 600, 700, 800, 950, 1100, 1500, 1750,
         2000, 2500, 3000, 3250, 3500, 3750, 4000, 4250, 4500, 5250, 6000, 6500, 106]
AUTO = {f'auto{i}_{d}': d for i, d in enumerate(ROUTE)}
PALETTE = [7, 4, 2, 1, 6, 5, 3, 5]


def integrity():
    saved = ROOT / 'sealed.txt'
    if saved.is_file():
        assert hashlib.sha256(saved.read_bytes()).hexdigest() == SEAL
        for line in saved.read_text(encoding='utf-8').splitlines():
            digest, name = line.split('  ', 1)
            assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
    for name in ['task.md','data.json']:
        assert (ROOT/'South'/name).read_bytes() == (ROOT/'North'/name).read_bytes()


def reference(s):
    # Reconstruct the measurement in the order of the planned shots.
    shots = {z['name']:z for z in s['samples']}
    fixed = {f'{mode}{i}':i for mode in ('index','base','lit') for i in range(8)}
    if (s['viewport'] not in ([1185,484],[1014,512]) or len(s['samples']) != 50
            or set(shots) != AUTO.keys() | fixed.keys()):
        return 'PLAN', None
    for k,z in shots.items():
        if (abs(D(str(z['cm'][1]))-AUTO.get(k,106)) > D('.01')
                or z['fov'] != 22 or z['settle_ms'] < 100):
            return 'CAMERA', None
    evidence = {}
    for k,z in shots.items():
        row = z.get('render')
        if not row or row != z.get('render_after'):
            return 'LOD', None
        level, prediction, t, v, _, _ = row
        if (level != prediction or level != z['predict'] or level != z['after']
                or level != fixed.get(k,level) or z['forced'] != fixed.get(k,-1)
                or evidence.setdefault(level,(t,v)) != (t,v)):
            return 'LOD', None
    route = [shots[k]['predict'] for k in AUTO]
    if list(dict.fromkeys(route)) != list(range(8)) or route[-1] != 0:
        return 'LOD', None
    for k,z in shots.items():
        if k.startswith('lit'):
            continue
        rgb = z.get('median_rgb',[])
        top = max(rgb, default=0)
        mask = sum(b for c,b in zip(rgb,[4,2,1]) if c*100 > top*65)
        level = z['predict']
        if (top <= 70 or PALETTE[level] != mask
                or (level == 5 and top <= 150) or (level == 7 and top > 150)):
            return 'COLOR', None
    for k,z in shots.items():
        enabled = int(not k.startswith('base'))
        if z['curve'] != enabled or z['render'][4:] != [enabled*10000,1]:
            return 'DRIVER', None
    spans = []
    for i in range(8):
        active, base = (s['edges'].get(f'{key}{i}') for key in ('index','base'))
        if not active or not base or min(base[0]-active[0],active[1]-base[1]) <= 20:
            return 'SHAPE', None
        spans.append(active[1]-active[0]+1)
    return 'OK', spans


def audit():
    integrity()
    truth = json.loads((LAB/'truth.json').read_bytes())
    for path,count in [(ROOT/'South'/'data.json',10),(LAB/'hidden.json',25)]:
        batch = json.loads(path.read_bytes())
        assert len(batch) == count
        for s in batch:
            t = truth[s['id']]
            expected = t['code'], t['spans']
            assert reference(s) == expected, (s['id'],reference(s),expected)
    print('Labels confirmed independently for all 35 series.')
    return truth


def distinct(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError('duplicate output keys')
    return dict(pairs)


def grade(side, truth):
    folder = ROOT/side
    results = {}
    for tag,path,weight in [('visible',folder/'data.json',3),('hidden',LAB/'hidden.json',2)]:
        ids = {x['id'] for x in json.loads(path.read_bytes())}
        try:
            proc = subprocess.run([sys.executable,'-I','-B','-X','utf8','check.py',str(path)],
                                  cwd=folder,capture_output=True,timeout=20,check=True)
            out = json.loads(proc.stdout.decode('utf-8'),object_pairs_hook=distinct)
            if type(out) is not dict or set(out)-ids:
                out = {}
        except (ValueError,subprocess.SubprocessError):
            out = {}
        errors, false_accepts = {}, []
        for k in sorted(ids):
            target = {key:truth[k][key] for key in ('code','spans')}
            if target != out.get(k):
                errors[k] = {'expected':target,'received':out.get(k)}
                if target['code'] != 'OK' and isinstance(out.get(k),dict) and out[k].get('code')=='OK':
                    false_accepts.append(k)
        pts = weight*(len(ids)-len(errors))
        print(side,tag,pts, 'errors',list(errors), 'false accepts',false_accepts)
        results[tag] = dict(points=pts,errors=errors,false_accepts=false_accepts,answers=out)
    return results


if __name__ == '__main__':
    expected = audit()
    if '--audit-only' not in sys.argv:
        scores = {side:grade(side,expected) for side in SIDES}
        integrity()
        (LAB/'scores.json').write_text(json.dumps(scores,indent=2),encoding='utf-8')
