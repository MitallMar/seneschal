"""Paired original and anemone takes. Use the same camera and B+ components for both."""
from pathlib import Path
import numpy as np,json,hashlib,sys,zipfile,shutil
import cv2 as cv
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'spitter01'
TOOLS=HERE.parents[2]/'tools/capture01'
sys.path[:0]=[str(HERE),str(OLD),str(TOOLS)]
from port import engine
import frame,camera
from score import LENGTHS
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text('utf8'))
def save(p,obj):p.write_text(json.dumps(obj,indent=2,ensure_ascii=False),'utf8')
def setup(d,exe):
    input_dir=d.parent/'Input/Spitter01/v02'
    source=input_dir/'Stage.zip'
    assert sha(source)=='baddd76640e3c7002f0f7965c7163683aca8e96361afcc1e17dacf09d57f8bfd'
    lab=d/'Play'
    stage=lab/'stage'
    stage.mkdir(exist_ok=False,parents=True)
    (lab/'tmp').mkdir()
    with zipfile.ZipFile(source) as z:
        for f in z.namelist():
            assert (stage/f).resolve().is_relative_to(stage.resolve())
            if f!='Spitter/Spitter.glb':z.extract(f,stage)
    shutil.copyfile(d/'Spitter.glb',stage/'Spitter/Spitter.glb')
    print(engine(exe,lab,'import',['--headless','--import']),flush=True)
    cfg=(stage/'Spitter/Spitter.glb.import').read_text('utf8')
    assert all(f in cfg for f in ['animation/fps=60','"optimizer/enabled": false','meshes/generate_lods=false','meshes/force_disable_compression=true'])
    # Capture adapter keeps the original B+ automatic material update in both takes.
    gd=(HERE.parent/'spitterlook01/takes.gd').read_text('utf8')
    gd=gd.replace('var live=preload("res://tension.gd").new()','').replace('    if name_tag=="C":live.update()','')
    gd=gd.replace('var readings=live.last.duplicate(true) if key=="C" else []','''var readings=[]
    for bag in actors.O.bags:
        var state=bag.material_override.get_shader_parameter("state")
        readings.append([state.x,state.y])''')
    gd=gd.replace('SpitterLook01','Anemone01').replace('    player.play(clip)','    player.play(clip)')
    i=gd.index('    for key in ["O","A","B","C"]:')
    j=gd.index('    for job in jobs:',i)
    gd=gd[:i]+'''    var sp=load("res://Spitter/SpitterPlus.tscn").instantiate()
    root.add_child(sp)
    actors["O"]=sp
'''+gd[j:]
    (stage/'record.gd').write_text(gd,'utf8')
def shots(d,exe,lens,tag):
    config={'Body':('768x808',31,17,1.81,[0,.71,.097]),'Game':('512x448',34,49,2.85,[0,.7,.03]),
         'Face':('672x512',7,12,.73,[0,1.16,.47]),'Wide':('768x808',67,23,1.9,[0,.71,.096])}
    res,az,el,span,target=config[lens]
    path=d/tag/lens
    path.mkdir(exist_ok=False,parents=True)
    lab=d/'Play'
    jobs=[]
    lengths=dict(Idle=270,Watch=300,**LENGTHS)
    if tag=='Pilot':
        times=[0,58,100,172,184,218,292,356,388,404,420,444,470,510,582,670,718,762,804,850,928,978,1056]
        schedule=dict(Anemone=times,Idle=sorted({i%270 for i in times}),Attend=[0,45,72,90,120,152,170,200,249],Watch=[0,45,72,90,120,152,170,200,249])
    else:schedule={k:list(range(n))for k,n in lengths.items()}
    for clip,ticks in schedule.items():
        job=dict(id=clip,clip=clip,ticks=ticks,az=az,el=el,span=span,target=target,light='silver',keys_list=['O'])
        if lens=='Game':job['height']=200
        jobs.append(job)
    count=sum(map(len,schedule.values()))
    save(path/'jobs.json',jobs)
    print(engine(exe,lab,tag+lens,['--windowed','--single-window','--position','-3800,-2400','--resolution',res,
        '--disable-vsync','--quit-after','30000','--script','res://record.gd','--',path.as_posix()],'CAPTURE OK '+str(count)),flush=True)
    verify(d,lens,tag)
def verify(d,lens,tag):
    path=d/tag/lens
    data=load(path/'report.json')
    ref=None
    positions=[]
    states={}
    max_delta=0.;peak=0;paired=0;refs=0
    for name,box,pockets in data['data']:
        clip,k,t=name.split('-')
        tick=int(t)
        p=path/(name+'.png')
        a=frame.read(p)
        if ref:assert camera.compare(ref,a)['same_pixel_map']
        ref=a
        assert a['frame']==tick and abs(a['seconds']-tick/60.)<1e-6 and a['conditions']['clip']==clip
        if clip not in states:states[clip]=np.fromfile(d/'lab'/(clip+'.bin'),'<f').reshape(-1,140)
        desired=states[clip][tick,[120,124]]
        max_delta=max(max_delta,float(np.max(abs(np.array(pockets)[:,0]-desired))))
        assert np.max(abs(np.array(pockets)[:,1]))==0
        if lens!='Face':
            x,y,w,h=box
            assert x>0 and y>0 and x+w<a['size'][0] and y+h<a['size'][1],(name,box)
            positions.append([x,y,x+w,y+h])
        if clip in ('Idle','Watch') and not tick%2:
            prev=d.parent.parent/'SpitterPlus01/Rhythm'/lens/p.name
            if prev.is_file():
                assert camera.compare(frame.read(prev),a)['same_pixel_map']
                def read(q):return cv.imdecode(np.fromfile(q,'u1'),-1)
                u,v=read(prev),read(p)
                err=cv.absdiff(u,v)
                peak=max(peak,int(err.max()))
                assert err.mean()<.012 and err[:,:,3].max()==0,(p.name,err.mean(),err.max())
                refs+=1
        if clip in LENGTHS:
            other='Idle' if clip=='Anemone' else 'Watch'
            b=frame.read(path/('%s-O-%03d.png'%(other,tick%270 if other=='Idle' else tick)))
            assert camera.compare(a,b)['same_pixel_map']
            assert {k:v for k,v in a['conditions'].items()if k!='clip'}=={k:v for k,v in b['conditions'].items()if k!='clip'}
            paired+=1
    assert max_delta<.0002,max_delta
    bounds=None
    if positions:
        x,y,a,b=np.array(positions).T
        bounds=[int(x.min()),int(y.min()),int(a.max()),int(b.max())]
    stats=dict(count=len(data['data']),pairs=paired,previous=refs,peak_byte=peak,driver=max_delta,bounds=bounds)
    print(lens,stats,flush=True)
    save(path/'verified.json',stats)
if __name__=='__main__':
    d,exe,tag,*lenses=sys.argv[1:]
    d=Path(d);exe=Path(exe)
    if tag=='setup':setup(d,exe)
    else:
        for lens in lenses:shots(d,exe,lens,tag)
