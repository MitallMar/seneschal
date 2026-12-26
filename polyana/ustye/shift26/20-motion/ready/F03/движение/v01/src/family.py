"""F01 v02 -> F03 v01 transfer. Read source mesh, clip buffers and anchors from disk."""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from compare_glb import compare
a,b=map(Path,sys.argv[1:])
def confirm(folder):
    import csv
    rows=list(csv.DictReader((folder/'SHA256.csv').open(encoding='utf-8-sig')))
    for row in rows:
        path=folder/row['path']
        assert hashlib.sha256(path.read_bytes()).hexdigest().upper()==row['SHA256'],path
    return len(rows)
data=compare(a/'F01.glb',b/'F03.glb')
assert data['skin_joints']
assert all(len(p['different'])==9 and all(k.split('/')[0] in ('wrist.R','palm.R','finger.R') for k in p['different']) for p in data['common_clips'].values())
assert json.loads((a/'anchors.json').read_text())==json.loads((b/'anchors.json').read_text())
print('F01 local checksums',confirm(a))
def limbs(folder):
    atlas=json.loads((folder/'atlas.json').read_text())
    shape=json.loads((folder/'silhouette.json').read_text())
    result={}
    for part in atlas:
        name=part['label']
        if not name.startswith(('merus.','knee.','propus.','ankle.','tip.')):continue
        pts=shape['verts'][part['point']:part['point_end']]
        faces=[[p-part['point'] for p in f] for f in shape['faces'][part['face']:part['face_end']]]
        result[name]=hashlib.sha256(json.dumps([pts,faces]).encode()).hexdigest()
    return result
old_source=a.parent/'v01'
assert compare(old_source/'F01.glb',a/'F01.glb')['layers']
assert (a/'atlas.json').read_bytes()==(old_source/'atlas.json').read_bytes()
print('F01 reference checksums',confirm(old_source))
old=limbs(old_source);new=limbs(b)
assert old==new and len(new)==40
print('FAMILY_MATCH 40 parts, 8 markers, 93 of 102 GLB channels per shared clip')
data['identical_walking_parts']=new
data['same_anchors']=True
(b/'transfer.json').write_text(json.dumps(data,indent=2))
