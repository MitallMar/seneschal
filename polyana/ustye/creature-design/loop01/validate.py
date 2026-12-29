"""Final gate uses the *reopened* delivered stand. Distances are in metres."""
import sys,json,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/'tools/capture01'))
import frame

def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()

def validate(work,delivery):
    get=lambda p:json.loads(p.read_text(encoding='utf8'))
    qa=work/'pack-check'
    scene=get(qa/'surface.json')
    assert not scene['fast'] and scene['blend_sha256']==digest(delivery/'Stand.blend')
    checked=get(work/'engine2/checked.json')
    assert checked['file']==digest(delivery/'Petlya.glb')==digest(work/'engine2/stage/Petlya.glb')
    assert get(work/'movie.json')['sha256']==digest(delivery/'Cinch.mp4')
    assert scene['actions']==get(work/'surface.json')['actions']
    for clip,count in [('M5_Cinch',301),('M5_Wait',169)]:
        row=scene['actions'][clip];levels=row['extrema'];assert row['frames']==count
        assert not any(key.startswith(('gauge:','stone:','lower-shale','fold:','cross:','jaw-socket','horns')) for key in levels)
        assert levels['floor'][0]>=0.
        assert all(levels['stone-gap:hook'+str(j)][0]<.0011 for j in range(4))
        for k in ['link_error','anchor_motion','hook_motion']:
            assert abs(levels['negative_max_'+k][0])<.00001
        assert abs(levels['negative_loop_seam'][0])<.00001
        if clip=='M5_Cinch':
            assert all(0<=levels['sample-gap:'+s][0]<.0011 for s in ('1','-1'))
            assert get(work/(clip+'-proxy.json'))['control-shin+12mm'][0]<-.010
        chk=checked['actions'][clip]
        assert chk['ticks']==2*count-1 and chk['peak_diff_m']<.0005
        assert chk['max_anchor_shift_m']<.00001 and chk['lowest_m']>=0.
        samples=sorted((qa/'surfaces').glob(clip+'_*.npy'))
        assert len(samples)==chk['comparisons']==1+(count-1)//6
        for f in samples:assert digest(f)==digest(work/'surfaces'/f.name)
    for name in ['Stand','Petlya']:
        row=(qa/(name+'.log')).read_text('utf8')
        meta=json.loads(next(a[16:] for a in row.splitlines() if a.startswith('SENESCHAL_PATHS ')))
        assert not meta['missing'] and not meta['manual']
    lines=(qa/'model-check.log').read_text('utf8').splitlines()
    model=json.loads(next(a.split(' ',1)[1] for a in lines if a.startswith('MODEL_CHECK ')))
    assert model['status']=='UNCHANGED' and model['sha256'][1]==digest(delivery/'Petlya.blend')
    for folder,count in [(work/'stills',8),(work/'engine2/frames',25)]:
        photos=list(folder.glob('*.png'));assert len(photos)==count
        for f in photos:frame.read(f)
    print('PASS: 470 Blender poses, 938 Godot samples, 80 matched surfaces, 33 paired frames')
if __name__=='__main__':validate(Path(sys.argv[1]),Path(sys.argv[2]))
