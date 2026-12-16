from pathlib import Path
import subprocess as sp
import sys
import json

def render(src,graph,out,still=False):
    cmd=['ffmpeg','-nostdin','-loglevel','error','-n']
    for path in src:
        if not still:cmd+=['-framerate','60','-threads','3']
        cmd+=['-i',path]
    cmd+=['-filter_complex',graph,'-map','[out]']
    if still:cmd+=['-frames:v','1','-update','1']
    else:cmd+=['-c:v','libx264','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart']
    sp.run(cmd+[out],check=True)
    if not still:
        values=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',out]))['streams'][0]
        print(out,values['width'],values['height'],values['nb_frames'],flush=True)
        assert values['r_frame_rate']=='60/1' and int(values['nb_frames'])==(960 if '11_12' in out else 240)

def single(i,title,side,still):
    select="" if still else "select='not(eq(n,1))',setpts=N/(60*TB),"
    return (f'[{i}:v]{select}crop=1280:1280:383:0,scale={side}:{side}:flags=lanczos,setsar=1,'
            "pad=iw:ih+56:0:56:color=0x17181c,drawtext=fontfile='C\\:/Windows/Fonts/segoeui.ttf':"
            f"text='{title}':x=24:y=12:fontsize=24:fontcolor=0xf5dfbe[s{i}];")

def pair(frame):
    name='UE_'+frame+'.png'
    src=[folder+'/'+frame+'.png' for folder in ('before','final')]
    graph=single(0,'11   /   UE 5.9',900,True)+single(1,'12Г   /   UE 5.9',900,True)
    render(src,graph+'[s0][s1]hstack=2[out]',name,True)

def movies():
    labels=['Анфас','Профиль I','Профиль II','Со спины']
    paths=[folder+'/'+tag+'%03d.png' for tag in 'frlb' for folder in ('before','final')]
    graph=''
    for i,title in enumerate(labels):
        a=2*i
        graph+=single(a,'11   /   '+title,900,False)+single(a+1,'12Г   /   '+title,900,False)
        graph+=f'[s{a}][s{a+1}]hstack=2[p{i}];'
    render(paths,graph+'[p0][p1][p2][p3]concat=n=4:v=1:a=0[out]','Anna_11_12G.mp4')
    graph=''.join(single(i,'12Г   /   '+labels[i],760,False) for i in range(4))
    graph+='[s0][s3]hstack=2[top];[s1][s2]hstack=2[bottom];[top][bottom]vstack=2[out]'
    render(paths[1::2],graph,'Anna_12G_views.mp4')
for arg in sys.argv[1:]:
    if arg=='movies':movies()
    else:pair(arg)
