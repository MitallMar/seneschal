"""Capture actual Godot pixels with the project camera protocol."""
import sys,shutil,json
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from port import engine
from PIL import Image
def shoot(exe,folder,mode,target):
    out=folder/'lab';stage=out/'stage'
    cap=HERE.parents[2]/'tools/capture01'
    sys.path.insert(0,str(cap))
    import frame
    for p in (cap/'godot_capture.gd',HERE/'plate.gd'):shutil.copyfile(p,stage/p.name)
    dest=folder/target;dest.mkdir(exist_ok=False)
    res='960x768' if mode=='detail' else '512x448'
    engine(exe,out,target,['--windowed','--single-window','--position','-3800,-2400','--resolution',res,
        '--disable-vsync','--script','res://plate.gd','--',dest.as_posix(),mode],'PLATES OK')
    for metadata in dest.glob('*.png.frame.json'):frame.read(Path(str(metadata)[:-11]))
    if mode!='detail':
        print((dest/'pixels.json').read_text())
        for h in (150,200,250,300):
            im=Image.open(dest/(str(h)+'-rest.png'))
            box=im.getbbox()
            assert abs((box[3]-box[1])-h)<=2,(h,box)
if __name__=='__main__':shoot(Path(sys.argv[2]),Path(sys.argv[1])/sys.argv[3],*sys.argv[4:])
