"""Reusable Godot 4.8 receiver using the workshop's original rig probe."""
import shutil, os, re, time, sys
from core import *
sys.path.insert(0,str(HERE.parent/'workshop'))
from engine import engine

def exe(work):
    return work/'godot/Godot_v4.8-stable_win64_console.exe'

def bench(work,dst,inputs):
    stage=dst/'stage'
    stage.mkdir(parents=True,exist_ok=False)
    (dst/'tmp').mkdir()
    plan={}
    for tag,(key,f) in inputs.items():
        names,parent=bones(decode(f)[0])
        if not plan: plan=dict(names=names,parent=parent,models={})
        assert names==plan['names'] and parent==plan['parent']
        plan['models'][tag]=schedule(f,key)
        shutil.copyfile(f,stage/(tag+'.glb'))
    write(stage/'plan.json',plan)
    shutil.copyfile(HERE.parent/'workshop/project.godot',stage/'project.godot')
    shutil.copyfile(HERE.parent/'workshop/mocap04/probe.gd',stage/'probe.gd')
    import_models(exe(work),dst)
    engine(exe(work),dst,'probe',['--headless','--script','res://probe.gd','--',dst.as_posix()],
           'MOCAP04 OK '+str(len(inputs)))
    for tag in inputs:
        names,v,ids,clips=arrays(dst,tag)
        print(tag,len(v),[(k,len(v['P'])) for k,v in clips.items()])

def import_models(g,dst):
    print(engine(g,dst,'import',['--headless','--import']),flush=True)
    opt={'meshes/generate_lods':'false','meshes/force_disable_compression':'true',
         'animation/remove_immutable_tracks':'false','animation/fps':'30',
         'animation/import_rest_as_RESET':'false'}
    files=list((dst/'stage').rglob('*.glb.import'))
    assert files
    time.sleep(1.05)
    chip=dst/'stage/chip.png.import'
    if chip.is_file():
        cfg=chip.read_text(encoding="utf-8-sig")
        cfg=cfg.replace('mipmaps/generate=false','mipmaps/generate=true')
        chip.write_text(cfg,encoding='utf8',newline='\n')
    for f in files:
        text=f.read_text(encoding='utf-8-sig')
        assert text.count('_subresources={}')==1
        for key,val in opt.items():
            text,n=re.subn('^'+re.escape(key)+'=.*$',key+'='+val,text,flags=re.M)
            assert n==1
        text=text.replace('_subresources={}','''_subresources={
"nodes": {
"PATH:AnimationPlayer": {
"optimizer/enabled": false
}
}
}''')
        f.write_text(text,encoding='utf8',newline='\n')
    engine(g,dst,'preserve',['--headless','--import'])
    for f in files:
        text=f.read_text(encoding='utf-8-sig')
        assert all(k+'='+v in text for k,v in opt.items()) and '"optimizer/enabled": false' in text

if __name__=='__main__':
    work=Path(sys.argv[1])
    if len(sys.argv)==2:
        bench(work,work/'reference',{k:(k,source(work,k)) for k in ('K01','F03','F01')})
    else:
        bench(work,Path(sys.argv[2]),{p.stem:(p.stem[:3],p) for p in map(Path,sys.argv[3:])})
