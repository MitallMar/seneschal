"""One cached film per item. Full size comparison uses three columns, independent of collection size."""
import shutil
import subprocess
from room02 import *
def reel(folder,item):
    from presentation import driver
    temp=fresh(WORK/'movies'/folder.name)
    install(temp/'room',{'sample':item})
    shots=[]
    for i in range(288):
        t=i/287
        row=dict(item='sample',id='f%04d'%i,mode=0,frame=0,az=0,el=0,size=2.57)
        if i<78:row.update(frame=i*.70,az=-9+19*i/78)
        elif i<135:row.update(guard=True,az=17*(i-78)/57)
        elif i<235:row.update(mode=2,az=190*((i-135)/100),el=7,size=1.30)
        else:row.update(alt=True,guard=True,az=-8+16*(i-235)/53)
        shots.append(row)
    data=run(temp/'room',temp/'frames',shots,'640x900')
    require(all(v['resolution']==[640,900] for v in data.values()),'capture resolution')
    ffmpeg=['ffmpeg','-hide_banner','-v','error','-nostdin','-n']
    dest=folder/'view.mp4'
    subprocess.run(ffmpeg+['-framerate','24','-i',temp/'frames/f%04d.png','-threads','3',
                          '-c:v','libx264','-preset','fast','-crf','15','-pix_fmt','yuv420p',dest],check=True)
    subprocess.run(ffmpeg+['-xerror','-i',dest,'-f','null','-'],check=True)
    count=int(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',dest]))
    require(count==len(shots),'movie length')
    save(folder/'camera.json',shots)
    return dict(frames=count)

def reels(batch,members):
    from presentation import driver
    result={}
    for k,item in members.items():
        name=item['bind']['orc_m']
        spec=dict(grade=name,angle=item.get('angles',{}).get('orc_m',-28),cant=item['cant'],
                  right=item.get('right',{}).get('orc_m',0),driver=driver(),
                  actor=batch.actors['orc_m']['detail']['sha256'],mid=item['sizes'][name]['mid'],
                  assets={n:sha(p) for n,p in item['sizes'][name]['models'].items()})
        result[k]=batch.store.run('film',k,spec,[HERE/'film02.py',HERE/'room02.py',SH/'stand.py',SH/'shield.gd',SH/'project.godot'],
                        lambda p:reel(p,item),[ENGINE,ENGINE.with_name(ENGINE.name.replace('_console','')),Path(shutil.which('ffmpeg')).resolve()])
    return result

def montage(movies,members,path):
    chosen=[k for k in movies if '.' not in k][:3]
    inputs=[]; overlays=[]
    for i,k in enumerate(chosen):
        title=members[k]['title']
        import re
        require(re.fullmatch(r'[а-яА-ЯёЁA-Za-z0-9 .–—-]+',title) is not None,'movie heading')
        inputs+=['-i',movies[k].at('view.mp4')]
        overlays.append(f"drawtext=fontfile='C\\:/Windows/Fonts/georgia.ttf':text='{title}   ·   {members[k]['bind']['orc_m']}':fontsize=35:fontcolor=0xffdeac:x={320+640*i}-tw/2:y=24")
        if i:overlays.append(f"drawbox=x={640*i}:y=0:w=1:h=990:c=0xbd945b@0.52:t=fill")
    filters=([f'hstack=inputs={len(chosen)}'] if len(chosen)>1 else [])+['pad=iw:990:0:90:color=0x122127']+overlays
    cmd=['ffmpeg','-v','error','-nostdin','-n']
    subprocess.run(cmd+inputs+['-filter_complex',','.join(filters),'-threads','4','-c:v','libx264','-preset','fast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',path],check=True)
    subprocess.run(cmd+['-xerror','-i',path,'-f','null','-'],check=True)
