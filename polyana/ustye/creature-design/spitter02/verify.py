"""Cross-check the locked reference, both variants and the motion proof."""
import sys,json,hashlib
from pathlib import Path
import cv2 as cv
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/'tools/capture01'))
import camera
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))
def main(w):
    result={}
    for tag in ('Original','A','B'):
        folder=w/tag
        lab=folder/'lab'
        ref=w.parent/'Spitter01/Lite02/lab'
        assert digest(folder/'Spitter.glb')==digest(w/'Stand/stage'/tag/'Spitter.glb')
        dims=load(folder/'movie/sizes.json')
        result[tag]={'heights':[dims[str(i)][1] for i in [150,200,300]],'glb':digest(folder/'Spitter.glb')}
        if tag=='Original':
            assert result[tag]['glb'].startswith('201a56aefece')
            continue
        assert digest(folder/'Spitter.glb')==digest(w/('Edit'+tag)/'Spitter.glb')
        refclips=load(ref/'imported.json')['clips']
        data=load(lab/'accepted.json')
        assert len(refclips)==8 and set(refclips)==set(data['clips'])
        for src in [*refclips,'Bellows_L','Bellows_R']:
            assert digest(ref/(src+'.bin'))==digest(lab/(src+'.bin')),src
        contacts=load(folder/'verify/contacts.json')
        assert all(not c['errors'] and c['slip']<1.e-6 for c in contacts)
        result[tag].update(positions=sum(len(c['poses'])for c in contacts),
            points=sum(c['points']for c in data['clips'].values()),
            error_m=max(c['peak'] for c in data['clips'].values()),
            height=float(contacts[0]['poses'][0][2]),width=float(contacts[0]['poses'][0][3]))
    assert 'CONTROLS OK' in (w/'Stand/test.out').read_text(encoding='utf-8')
    film=load(w/'Movement.json')
    assert film['frames']==324 and film['camera_checks']==63 and film['sha256']==digest(w/'Movement.mp4')
    assert max(film['worst'])<1.6
    result['movie']=film
    (w/'Findings.json').write_text(json.dumps(result,indent=2))
    print(result['A'])
if __name__=='__main__':main(Path(sys.argv[1]))
