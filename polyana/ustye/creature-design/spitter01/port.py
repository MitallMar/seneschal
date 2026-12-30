"""Private Godot 4.8 stage, no writes to the game or asset sources."""
import sys,json,re,shutil,time,os
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'workshop'))
from engine import engine

def init(exe,folder):
    out=folder/'lab'
    stage=out/'stage';stage.mkdir(parents=True,exist_ok=False)
    (out/'tmp').mkdir()
    shutil.copyfile(folder/'Spitter.glb',stage/'Spitter.glb')
    shutil.copyfile(HERE.parents[1]/'workshop/project.godot',stage/'project.godot')
    ver=engine(exe,out,'import',['--headless','--import'])
    cfg=stage/'Spitter.glb.import'
    rules=cfg.read_text('utf8')
    assert rules.count('_subresources={}')==1
    rules=rules.replace('_subresources={}','_subresources={\n"nodes": {\n"PATH:AnimationPlayer": {\n"optimizer/enabled": false\n}\n}\n}')
    for k,v in (('animation/fps','60'),('meshes/force_disable_compression','true'),('meshes/generate_lods','false'),('animation/remove_immutable_tracks','false')):
        rules,ct=re.subn('^'+k+'=.*$',k+'='+v,rules,flags=re.MULTILINE)
        assert ct==1,(k,ct)
    cfg.write_text(rules,encoding='utf8')
    old=int(time.time())-60
    os.utime(cfg,(old,old));os.utime(stage/'Spitter.glb',(old,old))
    engine(exe,out,'precise',['--headless','--import'])
    return ver
def test(exe,folder,mode):
    if mode=='import':print(init(exe,folder))
    out=folder/'lab'
    shutil.copyfile(HERE/'sample.gd',out/'stage/sample.gd')
    engine(exe,out,'sample',['--headless','--script','res://sample.gd','--',out.as_posix()],'READBACK OK')
    j=json.loads((out/'imported.json').read_text('utf-8'))
    print(j['bones'])
    for k,a in j['clips'].items():print(k,a['length'],a['weights'],a['tracks'])
if __name__=='__main__':
    root,exe,trial,mode=sys.argv[1:5]
    test(Path(exe),Path(root)/trial,mode)
