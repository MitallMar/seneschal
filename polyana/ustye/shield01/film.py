"""Synchronized Shield01 review with live poses. Run from the Seneschal checkout."""
import sys, subprocess, math
from pathlib import Path
from bridge import fresh,require,read,FAMILY
from stand import run

def scene(code):
    rows=[]
    def segment(n,mode,camera,elev,size=1.27,**kw):
        for i in range(n):
            t=i/(n-1)
            eased=t*t*(3-2*t)
            az=camera[0]+(camera[1]-camera[0])*eased
            row={k:(v(t) if callable(v) else v) for k,v in kw.items()}
            rows.append(dict(id='f%04d'%len(rows),item=code,mode=mode,az=az,el=elev,size=size,**row))
    segment(150,0,(-12,39),7,2.67,frame=lambda t:t*149)
    segment(168,2,(4,192),6)
    segment(91,1,(132,146),8,.51,clip='Grasp',frame=lambda t:1.+t*118.)
    segment(129,0,(33,-5),10,2.67,person=2,frame=lambda t:14+t*128,alt=True)
    segment(92,2,(-18,17),5,alt=True)
    return rows

def encode(work,target):
    n=len(scene('E35'))
    cmd=['ffmpeg','-hide_banner','-v','error','-nostdin','-n']
    for code in FAMILY:
        require(len(read(work/code/'observations.json'))==n,'missing samples')
        cmd+=['-framerate','30','-i',str(work/code/'f%04d.png')]
    filters=['[0:v][1:v][2:v]hstack=inputs=3,pad=1920:1080:0:98:color=0x101e20']
    for i,code in enumerate(FAMILY):
        name=FAMILY[code]['title']
        filters.append(f"drawtext=fontfile='C\\:/Windows/Fonts/georgia.ttf':text='{name}':fontsize=40:fontcolor=0xffe6bc:x={320+640*i}-tw/2:y=31")
        if i:filters.append(f"drawbox=x={640*i}:y=0:w=1:h=998:c=0xd7b471@0.52:t=fill")
    notes=['Орк   /   Стойка со «Сводом»   •   Щиты Устья','Изнанка и крепления   /   Один масштаб',
           'Левая кисть   /   Обхват и раскрытие','Человек   /   Вторая отделка в стойке','Вторая отделка   /   Один масштаб']
    for a,b,note in zip((0,150,318,409,538),(149,317,408,537,629),notes):
        filters.append(f"drawtext=fontfile='C\\:/Windows/Fonts/segoeui.ttf':text='{note}':fontsize=27:fontcolor=0xe6ca99:x=(w-tw)/2:y=1021:enable='between(n,{a},{b})'")
    cmd+=['-filter_complex',','.join(filters),'-threads','4','-c:v','libx264','-preset','fast','-crf','15','-pix_fmt','yuv420p','-an','-movflags','+faststart',str(target)]
    subprocess.run(cmd,check=True)
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',target,'-f','null','-'],check=True)
    count=int(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',target]))
    require(count==n,'frame loss')
    print('MOVIE_OK',count,flush=True)

if __name__=='__main__':
    release,work=map(Path,sys.argv[1:3])
    if '--encode' not in sys.argv:
        fresh(work)
        for code in FAMILY:
            run(release/'room',work/code,scene(code),'640x900')
    encode(work,work/'Shields.mp4')
