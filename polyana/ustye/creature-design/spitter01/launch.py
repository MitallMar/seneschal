"""Private persistent viewer. Prepare a clean cache and a portable source bundle."""
import sys,zipfile,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from stage import *
def run(exe,root,folder):
    out=root/folder
    assert not out.exists()
    print(setup(out,exe,root/'Lite02'))
    stage=out/'stage'
    run=out/'Start.cmd'
    gui=exe.with_name(exe.name.replace('_console.exe','.exe'))
    assert gui.is_file()
    run.write_text('@echo off\nsetlocal\nstart "" "'+str(gui)+'" --audio-driver Dummy --path "%~dp0stage"\nendlocal\n',encoding='ascii')
    shutil.copyfile(HERE/'test_ui.gd',stage/'test_ui.gd')
    print(engine(exe,out,'controls',['--windowed','--single-window','--position','-3800,-2400',
        '--resolution','1280x800','--script','res://test_ui.gd'],'CONTROLS OK'))
    # Ship no engine binaries, user data or generated Godot cache.
    files=['Spitter.glb','Spitter.glb.import','project.godot','stage.tscn','spores.gd','show.gd','ground.gdshader','mist.gdshader','godot_capture.gd','test_ui.gd']
    zp=root/'Final'/'Stage.zip'
    with zipfile.ZipFile(zp,'x',zipfile.ZIP_DEFLATED) as z:
        for f in files:z.write(stage/f,'Spitter/'+f)
        z.writestr('Spitter/README.txt','Плевун · открыть project.godot в Godot 4.8, дождаться импорта и нажать F5. Звук не нужен. Рядом с моделью сохранены настройки импорта для частоты 60 Гц. В окне вращать мышью, приближать колесом. Пробел — пауза, стрелки — шаг по кадрам, 1–8 — выбор действий, H — меню, R — камера, F — эффект, Esc — выход.\n'.encode('utf-8-sig'))
    with zipfile.ZipFile(zp) as z:
        assert not z.testzip()
        assert z.read('Spitter/Spitter.glb')==(root/'Lite02'/'Spitter.glb').read_bytes()
    print('STAGE',zp.stat().st_size)
if __name__=='__main__':run(Path(sys.argv[2]),Path(sys.argv[1]),sys.argv[3])
