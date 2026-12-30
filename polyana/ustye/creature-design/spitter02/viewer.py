"""Stand based on the first Spitter. Run with a separate local engine."""
from pathlib import Path
import sys,shutil,re,os,time
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'spitter01'
sys.path.insert(0,str(OLD))
from port import engine
def make(base,exe):
    folder=base/'Stand';stage=folder/'stage'
    if not stage.exists():
        stage.mkdir(parents=True)
        (folder/'tmp').mkdir()
        for label in ('Original','A','B'):
            (stage/label).mkdir()
            shutil.copyfile(base/label/'Spitter.glb',stage/label/'Spitter.glb')
    for f in ('show.gd','spores.gd','ground.gdshader','mist.gdshader'):
        shutil.copyfile(OLD/f,stage/f)
    shutil.copyfile(HERE/'variants.gd',stage/'variants.gd')
    (stage/'stage.tscn').write_text((OLD/'stage.tscn').read_text(encoding='utf8').replace('res://show.gd','res://variants.gd'),encoding='utf8')
    (stage/'project.godot').write_text((OLD/'project.godot').read_text(encoding='utf8').replace('Плевун · Венечники','Плевун · Три облика'),encoding='utf8')
    print(engine(exe,folder,'initial',['--headless','--import']))
    for label in ('Original','A','B'):
        cfg=stage/label/'Spitter.glb.import'
        common=(base/label/'lab/stage/Spitter.glb.import').read_text('utf8').split('[params]')[1]
        cfg.write_text(cfg.read_text('utf8').split('[params]')[0]+'[params]'+common,encoding='utf8')
        stamp=int(time.time())-55
        os.utime(stage/label/'Spitter.glb',(stamp,stamp))
        os.utime(cfg,(stamp,stamp))
    print(engine(exe,folder,'accurate',['--headless','--import']))
    test=(OLD/'test_ui.gd').read_text(encoding='utf8').replace('    var prev=scene.f','''    scene.jump(103)
    var pose_id=scene.f
    await press_key(KEY_T)
    if not need(scene.el>89.,"top view"):return
    for i in 3:
        await click_control(scene.buttons[i])
        if not need(scene.chosen==i and scene.f==pose_id and not scene.playing,"same position"):return
    await press_key(KEY_W)
    if not need(scene.chosen==1 and scene.sp.visible,"limestone"):return
    await press_key(KEY_R)
    var prev=scene.f''')
    (stage/'test_ui.gd').write_text(test,encoding='utf8')
    print(engine(exe,folder,'test',['--windowed','--single-window','--position','-3800,-2400','--resolution','1280x800',
             '--script','res://test_ui.gd'],'CONTROLS OK'))
    gui=exe.with_name(exe.name.replace('_console.exe','.exe'))
    assert gui.is_file()
    (folder/'Start.cmd').write_text('@echo off\nstart "" "'+str(gui)+'" --audio-driver Dummy --path "%~dp0stage"\n',encoding='ascii')
if __name__=='__main__':make(Path(sys.argv[1]),Path(sys.argv[2]))
