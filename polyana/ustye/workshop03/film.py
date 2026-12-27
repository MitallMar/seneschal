"""Four paired, frame-synchronous Godot views. Real poses at 30 Hz, no image morphing."""
from forge import work,finish
from roots import *
from stage import run
from pathlib import Path
import shutil,subprocess
FPS=30
FRAMES=144
FONT=Path('C:/Windows/Fonts/seguisb.ttf')
FF=Path(shutil.which('ffmpeg'))
PROBE=Path(shutil.which('ffprobe'))
TITLE=[('Две лямки','Наруч и запястье'),('Лямка и хват','Кисть на рукояти'),
       ('Поворот плеча','Прикрытие сверху'),('Изнанка   /   две лямки','Изнанка   /   лямка и хват')]
def rows(which,step=1):
    out=[]
    for phase in range(4):
        for j in range(0,FRAMES,step):
            i=j+phase*FRAMES
            progress=j/(FRAMES-1)
            u=progress**2*(3-2*progress)
            mode=1 if phase==0 else 2
            if phase<2:
                if not which:d=dict(az=3+23*u,el=4,size=2.58)
                elif phase==0:d=dict(view=4,az=245+30*u,el=27-15*u,size=1.16)
                else:d=dict(view=9,az=230+54*u,el=12+6*u,size=.61)
            elif phase==2:
                d=dict(view=7,az=15+25*u,el=60,size=2.65) if which else dict(view=1,az=82+50*u,el=10,size=2.66)
            else:
                d=dict(view=6,az=117+107*u,el=7+6*u,size=1.21)
                mode=which+1
            out.append(dict(id=f'f{i:04}',mode=mode,time=j/FPS,**d))
    return out
def render(store,stages):
    src=stages['stand']
    films=[]
    for side in range(2):
        poses=rows(side)
        def record(d):
            stats=run(src.path/'room',d,poses,'1440x900')
            require(all(x['resolution']==[1440,900] for x in stats.values()),'wrong film resolution')
            return dict(count=len(stats))
        take=store.run('take','03 '+str(side),dict(src=src.hashes,frames=poses,size='1440x900'),
                       [D/'stage.py'],record,[ENGINE])
        films.append(take)
    def encode(d):
        observations=[read(t.at('observations.json')) for t in films]
        for j in range(3*FRAMES):
            a,b=[o[f'f{j:04}'] for o in observations]
            require(a['bones']==b['bones'] and a['board']==b['board'],'out of sync')
        font=FONT.as_posix().replace(':','\\:')
        vf='[0:v]crop=768:864:336:18[l];[1:v]crop=768:864:336:18[r];[l][r]hstack=inputs=2'
        vf+=',drawbox=x=767:y=0:w=2:h=ih:color=0xbaa475@0.60:t=fill'
        for part,titles in enumerate(TITLE):
            for i,text in enumerate(titles):
                x=768*i
                enable=f"between(n,{part*FRAMES},{(part+1)*FRAMES-1})"
                vf+=f",drawtext=fontfile='{font}':text='{text}':x={x+26}:y=26:fontsize=23:fontcolor=0xf5dfb6:box=1:boxborderw=11:boxcolor=0x162529@0.86:enable='{enable}'"
        cmd=[FF,'-hide_banner','-v','error','-nostdin','-n']
        for t in films:cmd+=['-framerate',str(FPS),'-i',str(t.path/'f%04d.png')]
        movie=d/'Плетень.mp4'
        cmd+=['-filter_complex',vf,'-threads','4','-c:v','libx264','-preset','fast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',movie]
        subprocess.run(cmd,check=True,creationflags=HIDDEN,timeout=500)
        return inspect(movie)
    stages['film']=store.run('film','03',dict(frames=[t.hashes for t in films],font=sha(FONT)),
                      [D/'film.py'],encode,[FF,PROBE])
def inspect(movie):
    info=subprocess.check_output([PROBE,'-v','error','-select_streams','v:0','-show_entries','stream=nb_frames,width,height,r_frame_rate',
                        '-of','csv=p=0',movie],creationflags=HIDDEN).decode().strip()
    require(info=='1536,864,30/1,576','movie count '+info)
    subprocess.run([FF,'-v','error','-xerror','-i',movie,'-f','null','-'],check=True,creationflags=HIDDEN)
    return dict(frames=576,seconds=19.2)
if __name__=='__main__':
    store=Store(WORK/'store')
    stages=work(store,'stand')
    render(store,stages)
    finish(store,stages)
