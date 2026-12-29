"""Use the project's isolated Workshop01 studio at its native game pixel scale."""
from pathlib import Path
import json,sys,hashlib,shutil
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
LAB=HERE.parents[1]/'workshop'
CAP=HERE.parents[2]/'tools/capture01'
sys.path.insert(0,str(LAB))
from engine import engine

def shoot(exe,out,art):
    stage=out/'stage'
    ref=json.loads((LAB/'shift26.json').read_text('utf8'))['reference']
    src=art/ref['file']
    assert hashlib.sha256(src.read_bytes()).hexdigest()==ref['sha256']
    shutil.copyfile(src,stage/'REF.glb')
    shutil.copyfile(CAP/'godot_capture.gd',stage/'godot_capture.gd')
    shutil.copyfile(LAB/'probe.gd',stage/'probe.gd')
    studio=(LAB/'studio.gd').read_text('utf8')
    marker='    if image.get_size() != Vector2i(640, 360) or image.save_png(path) != OK:'
    assert studio.count(marker)==1
    studio=studio.replace(marker,'''    var meta=preload("res://godot_capture.gd").snapshot(camera,"Loop01",job.filename,roundi(anim.length*job.phase*60),anim.length*job.phase,
        {"light":job.light,"exposure":1,"post":"off","warmup":3,"lod":0,"phase":job.phase,"clip":seg.clip},["Petlya","REF"])
    if image.get_size()!=Vector2i(640,360) or not preload("res://godot_capture.gd").save(path,image,meta):''')
    (stage/'viewer.gd').write_text(studio,'utf8')
    engine(exe,out,'refimport',['--headless','--import'])
    cfg=[{'id':'Petlya','segments':{'idle':{'clip':'M5_Wait'}}}]
    shots=[{'label':'idle','phase':0,'light':l,'angle':a,'span':s,'size':1.32,
             'filename':f'{s}-{a}-{l}.png'} for a in [0,90,180,270] for s in [16,32] for l in ['day','camp','ink']]
    shots.append(dict(shots[0],filename='detail.png',span=1,angle=80))
    (stage/'models.json').write_text(json.dumps(cfg),'utf8')
    (out/'shots.json').write_text(json.dumps({'Petlya':shots}),'utf8')
    (out/'frames').mkdir()
    engine(exe,out,'shoot',['--windowed','--single-window','--position','-3800,-2400',
        '--resolution','640x360','--disable-vsync','--script','res://viewer.gd','--',out.as_posix()],
        'STUDIO OK '+str(len(shots)))
    sys.path.insert(0,str(CAP))
    import frame
    for shot in shots:
        d=frame.read(out/'frames'/shot['filename'])
        assert d['size']==[640,360]
    print('FRAMES',len(shots))
if __name__=='__main__':shoot(*[Path(k).resolve() for k in sys.argv[1:]])
