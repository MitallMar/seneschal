"""Queue new source imports one by one. Never overwrite an existing asset or retry a partial job."""
from pathlib import Path
import sys,json,time,subprocess,re
here=Path(__file__).parent
lab=Path(sys.argv[1]).resolve();run=sys.argv[2]
assert lab==Path('C:/Polyana/00/03_Codex/Humanoit02') and re.fullmatch('ue[A-Z][0-9]*',run)
ids=[o['id'] for o in json.loads((here/'residents.json').read_text(encoding='utf8'))]
for case in sys.argv[3:] or ids:
    assert case in ids
    job='import_'+case
    marker=lab/'logs'/f'{run}_{job}.json'
    error=marker.with_suffix('.error')
    assert not error.exists()
    if not marker.exists():
        assert not (lab/'UE59/Content/Townsfolk'/case).exists()
        assert not (lab/'logs'/(case+'-objects.json')).exists()
        print('Start',case,flush=True)
        subprocess.run([sys.executable,'-I','-B','-X','utf8',str(here/'ue_probe.py'),str(lab),run,job],check=True)
        for i in range(360):
            if error.exists():raise RuntimeError(error.read_text(encoding='utf8'))
            if marker.exists() and marker.stat().st_size>100:break
            time.sleep(.5)
        else: raise TimeoutError(job)
    audit=json.loads(marker.read_text(encoding='utf8'))
    obj,=audit['meshes'].values()
    assert len(obj['morphs'])==51 and audit['classes']['SkeletalMesh']==1
    assert obj['tris']==json.loads((lab/'finished'/(case+'-lod.json')).read_text())['newFaces']
    print('OK',case,obj['tris'],len(obj['materials']),flush=True)
