"""Check both new channels and record the actual Godot view."""
from pathlib import Path
import sys,json,shutil
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'spitter01'
sys.path.insert(0,str(OLD))
from port import engine
def inspect(root,tag):
    folder=root/tag
    lab=folder/'lab'
    knots=json.loads((folder/'contacts.json').read_text())
    obj=json.loads((lab/'imported.json').read_text())
    names=[(m['name'],k)for m in obj['meshes']for k in m['keys']]
    assert len(names)==10
    previous=root.parent/'Spitter02/B/lab'
    maxerr=0.
    for name,c in knots.items():
        n=c['frames']
        x=np.fromfile(lab/(name+'.bin'),'<f').reshape(n,130)
        prev=np.fromfile(previous/(name+'.bin'),'<f').reshape(n,128)
        assert not c['errors'] and np.array_equal(prev[:,:120],x[:,:120])
        prev_bags=x[:,[120+i for i,k in enumerate(names) if k[1]!='Petals']]
        assert np.array_equal(prev_bags,prev[:,120:])
        for part in ('Teeth','Body'):
            j=names.index((part,'Petals'))
            maxerr=max(maxerr,float(abs(np.array(c['opening'])[:,1]-x[:,120+j]).max()))
    print('channel error',maxerr,flush=True)
    assert maxerr<.0002
    return lab
def record(lab,exe):
    stage=lab/'stage'
    cap=HERE.parents[2]/'tools/capture01'
    shutil.copyfile(cap/'godot_capture.gd',stage/'godot_capture.gd')
    gd=(OLD/'plate.gd').read_text(encoding='utf8')
    gd=gd[:gd.index("    if args[1]=='detail':")]+"""
    for h in [200,300]:
        position_cam(34,49)
        cam.size=2.85
        cam.v_offset=0.
        for i in range(10):
            var pic=await show_pose("Idle",0)
            var rect=pic.get_used_rect()
            if rect.size.y==h:break
            cam.size*=lerpf(1.,float(rect.size.y)/h,1. if i<2 else .5)
            if i>=3:cam.v_offset=cam.size/root.size.y*(.25 if i%2 else -.25)
        var rest=await capture_frame('Idle',0,str(h)+'-rest')
        height_data[h]=[cam.size,rest.size.y]
        for i in 108:
            var rect=await capture_frame("Spit",i*2,"%s-%03d"%[h,i*2],i in [0,19,32,39,44,46,49,53,60,88,107])
            height_data[h].append(rect.size.y)
    var file=FileAccess.open(out.path_join("sizes.json"),FileAccess.WRITE)
    file.store_string(JSON.stringify(height_data))
    file.close()
    print("PLATES OK")
    animal_cleanup()
func animal_cleanup():
    sp.free()
    quit()
"""
    (stage/'compare.gd').write_text(gd,encoding='utf8')
    dest=lab.parent/'camera'
    dest.mkdir(exist_ok=False)
    engine(exe,lab,'movie',['--windowed','--single-window','--position','-3800,-2400',
        '--resolution','512x448','--disable-vsync','--script','res://compare.gd','--',dest.as_posix(),'capture'],'PLATES OK')
    print([v[1] for v in json.loads((dest/'sizes.json').read_text()).values()])
if __name__=='__main__':record(inspect(Path(sys.argv[1]),sys.argv[2]),Path(sys.argv[3]))
