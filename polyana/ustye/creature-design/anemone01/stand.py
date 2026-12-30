"""Make a cache-free comparison project and verify controls on a fresh extraction."""
import sys,zipfile,shutil,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plates import engine,sha
def run(d,exe,tag):
    stage=d/'Play/stage'
    lab=d/tag
    dst=lab/'stage'
    dst.mkdir(parents=True,exist_ok=False)
    (lab/'tmp').mkdir()
    archive=d/(tag+'.zip')
    test=(stage/'test_ui.gd').read_text('utf8')
    test=test.replace('    var prev=scene.f','''    if not need(scene.ap.current_animation=="Anemone" and scene.clip==0,"default"):return
    scene.jump(388)
    var saved=scene.cam.global_transform
    await click_control(scene.before)
    if not need(scene.ap.current_animation=="Idle" and scene.f==388 and abs(scene.ap.current_animation_position-118./60.)<.0001,"old time"):return
    await press_key(KEY_E)
    if not need(scene.ap.current_animation=="Anemone" and scene.f==388 and not scene.playing and scene.cam.global_transform==saved,"switch time"):return
    for i in [0,1]:
        scene.select(i)
        var steps=roundi(scene.duration())
        for frame in range(0,steps+1,19):
            scene.jump(frame)
            if not need(scene.ap.assigned_animation==["Anemone","Attend"][i],"action %d frame %d got %s"%[i,frame,scene.ap.assigned_animation]):return
            if not need(abs(scene.ap.current_animation_position-frame/60.)<.0001,"position %s %d"%[i,frame]):return
            for m in scene.sp.bags:
                var weight=m.get_blend_shape_value(m.find_blend_shape_by_name("Inflate"))
                var state=m.material_override.get_shader_parameter("state")
                if not need(abs(state.x-weight)<.00001,"wrinkle signal"):return
    await press_key(KEY_Q)
    if not need(scene.ap.current_animation=="Watch","old scan"):return
    await press_key(KEY_E)
    await press_key(KEY_U)
    if not need(scene.span==1.27,"mouth"):return
    await press_key(KEY_R)
    scene.jump(64)
    var prev=scene.f''')
    test=test.replace('    print("CONTROLS OK")','''    scene.select(0)
    scene.jump(388)
    for i in 3:await RenderingServer.frame_post_draw
    for bar in [scene.ui.get_child(0),scene.ui.get_child(1)]:
        if not need(bar.size.x<=root.size.x,"bar wider than window"):return
    var path=ProjectSettings.globalize_path("res://").trim_suffix("/").get_base_dir().path_join("preview.png")
    if not need(root.get_texture().get_image().save_png(path)==OK,"control still"):return
    print("CONTROLS OK")''')
    tscn=(stage/'stage.tscn').read_text('utf8').replace('res://show.gd','res://swap.gd')
    proj=(stage/'project.godot').read_text('utf8').replace('Плевун · Б+ · 1К','Плевун · Актиния')
    files=['spores.gd','show.gd','ground.gdshader','mist.gdshader','godot_capture.gd','Markers.json']
    files+=['Spitter/'+k for k in ('Spitter.glb','Spitter.glb.import','Wrinkle.png','Wrinkle.png.import','SpitterPlus.gd','SpitterPlus.tscn','tension.gdshader')]
    assert sha(stage/'Spitter/Spitter.glb')==sha(d/'Spitter.glb')
    with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
        for f in files:z.write(stage/f,f)
        z.writestr('stage.tscn',tscn)
        z.writestr('project.godot',proj)
        z.writestr('test_ui.gd',test)
        z.write(HERE/'swap.gd','swap.gd')
        z.writestr('README.txt',('Плевун · Актиния · проба Б+ 1К. Отдельный проект Godot 4.8.\n'
          'Q — исходник, E — новая проба. Клавиши 1 и 2 — покой и осмотр. 3–8 — прежние движения.\n'
          'U — пасть, R — общий вид. Пробел — пауза. Стрелки — один кадр. Мышь — поворот и зум.\n'
          'На общей шкале времени 18 секунд первый вариант повторяет покой четыре раза. '
          'Вне стенда названия новых действий Anemone и Attend. Markers.json относится к старым восьми клипам.').encode('utf-8-sig'))
    with zipfile.ZipFile(archive) as z:
        assert not z.testzip()
        z.extractall(dst)
    print(engine(exe,lab,'import',['--headless','--import']),flush=True)
    print(engine(exe,lab,'test',['--windowed','--single-window','--position','-3800,-2400','--resolution','1280x800',
           '--quit-after','600','--script','res://test_ui.gd'],'CONTROLS OK'),flush=True)
    gui=exe.with_name(exe.name.replace('_console.exe','.exe'))
    assert gui.is_file()
    (lab/'Start.cmd').write_text('@echo off\nstart "" "'+str(gui)+'" --audio-driver Dummy --path "%~dp0stage"\n',encoding='ascii')
    print(sha(archive))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
