"""Wire the Spitter01 player to three assets, plus a live instance of B."""
from pathlib import Path
import sys,shutil
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'spitter01'
sys.path.insert(0,str(OLD))
from port import engine
def build(base,exe,tag):
    folder=base/'Stand';stage=folder/'stage'
    for f in ('spores.gd','ground.gdshader','mist.gdshader'):shutil.copyfile(OLD/f,stage/f)
    for f in ('tension.gd','tension.gdshader','stand.gd'):shutil.copyfile(HERE/f,stage/f)
    source=(OLD/'show.gd').read_text('utf8')
    source=source.replace('clocking=args.is_empty()', 'clocking=args.size()<2')
    source=source.replace('3.62299323,2.70596433,2.16369271,1.80248916','3.86358643,2.89287448,2.31200194,1.92539656')
    source=source.replace('-.25*span/vp.y if large==2','.25*span/vp.y if large in [1,2]').replace('),1.35,12.)','),.65,12.)')
    (stage/'show.gd').write_text(source,encoding='utf8')
    (stage/'stage.tscn').write_text((OLD/'stage.tscn').read_text('utf8').replace('res://show.gd','res://stand.gd'),encoding='utf8')
    project=(stage/'project.godot').read_text('utf8')
    if 'run/main_scene' not in project:
        project=project.replace('[application]','[application]\nrun/main_scene="res://stage.tscn"')
    (stage/'project.godot').write_text(project,encoding='utf8')
    test=(OLD/'test_ui.gd').read_text('utf8').replace('    var prev=scene.f','''    if not need(scene.chosen==3 and not scene.effect,"default live skin"):return
    scene.jump(80)
    for i in [0,2,1,3]:
        var proj=scene.cam.global_transform
        await click_control(scene.buttons[i])
        if not need(scene.chosen==i and scene.sp.visible and scene.f==80 and not scene.playing and scene.cam.global_transform==proj,"switch material"):return
    if not need(scene.live.last[0][0]>.99,"filled"):return
    scene.jump(111)
    if not need(scene.live.last[1][1]>.99,"empty"):return
    await press_key(KEY_U)
    if not need(scene.span==1.11,"mouth"):return
    await press_key(KEY_I)
    if not need(scene.span==1.08,"pocket"):return
    await press_key(KEY_T)
    if not need(scene.el>89.,"overhead"):return
    await press_key(KEY_L)
    if not need(not scene.warm,"key light"):return
    await press_key(KEY_L)
    for k in [KEY_Q,KEY_W,KEY_E,KEY_Y]:
        await press_key(k)
        if not need(scene.chosen==[KEY_Q,KEY_W,KEY_E,KEY_Y].find(k),"key choice"):return
    await press_key(KEY_R)
    await press_key(KEY_F)
    var prev=scene.f''')
    test=test.replace('    print("CONTROLS OK")','''    scene.select(2)
    scene.jump(80)
    scene.effect=false
    scene.pose()
    scene.sync()
    for i in 4:await RenderingServer.frame_post_draw
    for bar in [scene.ui.get_child(0),scene.ui.get_child(1)]:
        if not need(bar.size.x<=root.size.x,"bar wider than window"):return
    root.get_texture().get_image().save_png(OS.get_cmdline_user_args()[0])
    print("CONTROLS OK")''')
    (stage/'test_ui.gd').write_text(test,encoding='utf8')
    print(engine(exe,folder,tag,['--windowed','--single-window','--position','-3800,-2400','--resolution','1280x800',
             '--quit-after','600','--script','res://test_ui.gd','--',(base/'review'/(tag+'.png')).as_posix()],'CONTROLS OK'))
    gui=exe.with_name(exe.name.replace('_console.exe','.exe'))
    assert gui.is_file()
    (folder/'Start.cmd').write_text('@echo off\nstart "" "'+str(gui)+'" --audio-driver Dummy --path "%~dp0stage"\n',encoding='ascii')
if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
