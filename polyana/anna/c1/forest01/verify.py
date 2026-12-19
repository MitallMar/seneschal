"""Audit additions and the route played in a dedicated local UE session."""
from install import lab,stage,project,sha
import json,sys
from PIL import Image
import numpy as np
mode=sys.argv[1]
assert mode in ('Stage','Live')
dest=stage if mode=='Stage' else project
work=lab/mode
if 'hash' in sys.argv:
    expected=json.loads((lab/'forest.json').read_text())['sha256']
    added=json.loads((work/'files.json').read_text())
    assert not expected.keys() & added.keys()
    target=expected|added
    paths=[k for k in ('Content','Config','Plugins')]
    actual={p.relative_to(dest).as_posix() for k in paths for p in (dest/k).rglob('*') if p.is_file()}|{'Polyana.uproject'}
    diff=[k for k in target if k not in actual or sha(dest/k)!=target[k]]
    print(len(expected),len(added),'changed or missing',diff[:10],'extra',sorted(actual-target.keys())[:10])
    assert not diff
    sys.exit(0)
route=work/'route'
rows=json.loads((route/'run.json').read_text())
assert len(rows)==126
def arr(k):return np.array([row[k] for row in rows])
loc=arr('loc')
report=dict(distance=float(np.linalg.norm(loc[:,:2]-loc[0,:2],axis=1).max()),
    speed=float(arr('speed').max()),jump=float(np.ptp(loc[:,2])),air=int(arr('air').sum()),
    yaw=float(np.ptp(np.unwrap(arr('yaw'),period=360))),
    stride=float(np.ptp(arr('feet')[:,0,1])),hem=arr('drape').max(0).tolist(),
    wrist=float(arr('match').max()),W=float(arr('w').min()),hair=int(arr('hair').min()),
    head=float(np.linalg.norm(arr('head')-arr('face'),axis=1).max()))
print(report)
assert report['distance']>120 and report['yaw']>40 and report['speed']>100
assert report['stride']>20 and report['wrist']<.01 and report['W']==1 and report['air']>0
assert report['hair']>0 and max(report['hem'])>.25
for p in [*route.glob('*.png'),*(work/'views').glob('*.png')]:
    with Image.open(p) as im:
        assert im.width>=640 and np.array(im)[:,:,:3].std()>5
assert len(list(route.glob('*.png')))==(127 if mode=='Live' else 13)
if mode=='Live':
    assert set(arr("limit"))=={210.,420.}
    assert np.count_nonzero((~arr('air')) & (arr('speed')>400))>=5
(work/'verified.json').write_text(json.dumps(report,indent=2))
