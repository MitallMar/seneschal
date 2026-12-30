"""A matched Godot 4.8 take. Take a fresh copy of the input with its own configured import."""
import sys,json,hashlib,shutil
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'spitter01'
sys.path.insert(0,str(OLD))
from port import init,engine
from cut import camera,Image,ImageDraw,lettering,Encoder,gold,ivory,grey,dark
def run(root,exe,label):
    folder=root/label
    if label=='Original':
        folder.mkdir(exist_ok=False)
        old=root.parent/'Spitter01/Lite02/Spitter.glb'
        assert hashlib.sha256(old.read_bytes()).hexdigest().startswith('201a56aefece')
        shutil.copyfile(old,folder/'Spitter.glb')
        init(exe,folder)
    out=folder/'lab';stage=out/'stage'
    cap=HERE.parents[2]/'tools/capture01'
    shutil.copyfile(cap/'godot_capture.gd',stage/'godot_capture.gd')
    gd=(OLD/'plate.gd').read_text(encoding='utf8')
    gd=gd[:gd.index("    if args[1]=='detail':")]+"""
    for h in [150,200,300]:
        position_cam(34,49)
        cam.size={150:3.62299323,200:2.70596433,300:1.80248916}[h]
        var rest=await capture_frame('Idle',0,str(h)+'-rest')
        height_data[h]=[cam.size,rest.size.y]
        for i in 108:
            var rect=await capture_frame("Spit",i*2,"%s-%03d"%[h,i],i in [0,45,49,53,75,107])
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
    dest=folder/'movie'
    dest.mkdir(exist_ok=False)
    engine(exe,out,'movie',['--windowed','--single-window','--position','-3800,-2400',
        '--resolution','512x448','--disable-vsync','--script','res://compare.gd','--',dest.as_posix(),'capture'],'PLATES OK')
    print(label,[v[1] for v in json.loads((dest/'sizes.json').read_text()).values()])
def film(root):
    cases=['Original','A','B']
    levels=[150,200,300]
    names=['Первая модель','А   ·   Известняк','Б   ·   Охра']
    count=0
    for h in levels:
        reference,_=camera.decode(root/'Original'/'movie'/(str(h)+'-rest.png'))
        for case in cases:
            for path in (root/case/'movie').glob(str(h)+'-*.png.frame.json'):
                doc,_=camera.decode(Path(str(path)[:-11]))
                assert camera.compare(reference,doc)['same_pixel_map']
                count+=1
    assert count==63
    w,H=1536,1044
    video=Encoder(root/'Movement.mp4',w,H)
    for it in range(216):
        i=it%108
        sheet=Image.new('RGB',(w,H),dark)
        d=ImageDraw.Draw(sheet)
        for k,name in enumerate(names):
            x=328+k*462
            lettering(sheet,x,59,name,36,ivory,'georgia','mm')
            if k>0:d.line((x-231,34,x-231,936),fill='#344745',width=1)
            for h,y in zip(levels,[178,395,709]):
                im=Image.open(root/cases[k]/'movie'/('%d-%03d.png'%(h,i)))
                sheet.paste(im,(x-256,y-224),im)
                actual={150:159,200:213,300:321}[h] if k else h
                lettering(sheet,x-210,y-15,str(actual),21,gold,'seguisb')
        for y in [293,542,930]:d.line((24,y,1512,y),fill='#344745',width=1)
        lettering(sheet,32,989,'Плевун    /    Камера 49°    /    Высота силуэта в покое, пиксели',24,grey,'segoeui')
        lettering(sheet,1500,989,'Обычная скорость' if it<108 else 'Повтор вдвое медленнее',26,ivory,'seguisb','rm')
        video.add(sheet)
        if it>=108:video.add(sheet)
        if it in (0,45,53):sheet.save(root/('Frame%02d.png'%i))
    video.close(count)
if __name__=='__main__':
    root=Path(sys.argv[1])
    if sys.argv[2]=='film':film(root)
    else:
        for label in sys.argv[3:]:run(root,Path(sys.argv[2]),label)
