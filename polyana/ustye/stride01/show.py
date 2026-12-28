"""One measured field and one slower close view of each specific gesture."""
from plans import *
import subprocess,os

def configure(base):
    stage=base/'qa/stage'
    shutil.copyfile(ROOT/'show.gd',stage/'show.gd')
    shutil.copyfile(ROOT/'stone.gdshader',stage/'stone.gdshader')
    shutil.copyfile(ROOT.parent/'kosohod01/stage/strap.gdshader',stage/'strap.gdshader')
    q=stage/'project.godot'
    text=q.read_text(encoding='utf-8-sig')
    if 'gl_compatibility' in text:
        q.write_text(text.replace('gl_compatibility','forward_plus')+'\nlights_and_shadows/directional_shadow/size=4096\n',encoding='utf8')
    return {d['key']:d for d in read(stage/'program.json')}

def run(work,base,dst,jobs,video=None):
    dst.mkdir(parents=True,exist_ok=False)
    write(dst/'shots.json',jobs)
    t=base/'qa'
    engine(exe(work),t,dst.name,['--windowed','--single-window','--position','-4600,-3000','--resolution','1920x1080',
        '--disable-vsync','--script','res://show.gd','--',(dst/'shots.json').as_posix(),dst.as_posix()]+
        ([str(video)] if video else []),'STRIDE VIEW '+str(sum(d['count'] for d in jobs)))

def shot(key,role,tick,file,**kw):
    d=dict(key=key,role=role,frame=tick,az=VIEWS[key][0],el=VIEWS[key][1],span=SPANS[key],
           light='day',file=file,crop=[1760,1080],count=1)
    d.update(kw)
    return d

HERO={'K01':[('Hide',72),('Poise',54),('SweepOut',56),('Nip',76)],
      'K02':[('Reach',60),('Tension',72),('Draw',40),('Slip',40)],
      'K03':[('Raise',103),('Rock',28),('Strain',72),('Free',184)],
      'K04':[('Measure',124),('Press',84),('PivotR',352),('TurnR',352)]}
MOVES={
    'K01':'StartL StepL BrakeL Wind Lower Nip Hide Lurk Surface Poise SweepOut PivotR',
    'K02':'StartR StepR BrakeR Hit Reach Slip Reach Latch Tension Draw Release PivotL',
    'K03':'StartL StepL BrakeL Raise Rock Raise Sink Strain Free PivotR',
    'K04':'Measure Close Press TurnL Open PivotR',
}
EXPLAIN={'K01':'Малая клешня, выход из засады и удар лопатой','K02':'Промах, натяжение и тяга за ремень',
         'K03':'Два исхода удара и рывок застрявшего молота','K04':'Проба, толчок и разворот с разными створками'}

def movie(data,k):
    jobs=[]
    last=None
    base=[0.,0.,0.]
    for role in MOVES[k].split():
        m=data[k]['moves'][role]
        angle=VIEWS[k][0]
        if k=='K04':angle=0.
        jobs.append(shot(k,role,0,'clip',base=base,note=EXPLAIN[k],step=4,count=m['ticks']//4,
                         az=angle,el=VIEWS[k][1],span=SPANS[k]*1.19))
        dx,dz,yaw=m['root'][-1]
        a,b,c=base
        base=[a+dx*np.cos(c)+dz*np.sin(c),b+dz*np.cos(c)-dx*np.sin(c),c+yaw]
    return jobs

def plates(data,mode):
    jobs=[]
    for k in KEYS:
        for i,(role,t) in enumerate(HERO[k]):
            if mode=='sample':
                jobs.append(shot(k,role,t,k+'-'+role))
            elif mode=='field':
                for az in (0,90,180,270):
                    for span,el,box in [(16.,49,[374,300]),(32.,54,[187,150])]:
                        for light in ['day','mask','fire']:
                            jobs.append(shot(k,role,t,f'{k}-{role}-{az}-{int(span)}-{light}',az=az,span=span,el=el,light=light,crop=box))
        if mode=='sample':
            for j in ('PivotR','PivotL','Hit','StartL','StartR','StepL','StepR'):
                jobs.append(shot(k,j,round(data[k]['moves'][j]['ticks']*.44),k+'-test-'+j,el=49,az=0.,span=SPANS[k]*1.42))
    return jobs

def shoot_film(work,base,data,release):
    tmp=base/'movie'
    tmp.mkdir(exist_ok=True)
    total=0
    cuts=[]
    for k in KEYS:
        jobs=movie(data,k)
        n=sum(j['count'] for j in jobs)
        raw=tmp/(k+'.rgb')
        run(work,base,tmp/k,jobs,raw)
        assert raw.stat().st_size==n*1920*1080*3
        dst=release/k/(k+'.mp4')
        subprocess.run(['ffmpeg','-loglevel','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080',
            '-framerate','30','-i',str(raw),'-an','-vcodec','libx264','-preset','veryfast','-threads','5','-crf','15',
            '-movflags','+faststart','-pix_fmt','yuv420p',str(dst)],check=True)
        total+=n
        cuts.append("file '"+dst.as_posix()+"'")
        print(k,n,flush=True)
    (tmp/'list.txt').write_text('\n'.join(cuts),encoding='utf-8')
    dest=release/'Боковой ход.mp4'
    subprocess.run(['ffmpeg','-loglevel','error','-n','-f','concat','-safe','0','-i',str(tmp/'list.txt'),
                    '-c','copy','-movflags','+faststart',str(dest)],check=True)
    raw=subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries','stream=nb_read_frames','-of','json',str(dest)])
    assert int(json.loads(raw)['streams'][0]['nb_read_frames'])==total
    print('MOVIE',total,flush=True)

if __name__=='__main__':
    work,base,release=map(Path,sys.argv[1:4])
    data=configure(base)
    mode=sys.argv[4]
    if mode=='movie':shoot_film(work,base,data,release)
    else:
        jobs=plates(data,mode)
        run(work,base,base/sys.argv[5],jobs)
        print(mode,len(jobs))
