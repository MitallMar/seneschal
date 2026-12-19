"""Report assembled from matched Unreal captures, with no interpolation of poses."""
from pathlib import Path
import numpy as np,json,subprocess as sp,sys,shutil
from PIL import Image
out=Path(sys.argv[1])
root=Path("final/review01")
rows=json.loads((root/'data.json').read_text())
assert len(rows)==305 and all(r['form']==[1,0] and r['loc']==r['follow'] and r['hair']==5 for r in rows)
assert np.allclose(np.max([r['drape'] for r in rows],axis=0),[1,1])
for row in rows:
    with Image.open(root/(row['name']+'.png')) as im:
        im.load()
        assert im.size==(1014,550)
def sheet(name,files):
    args=[]
    graph=''
    for i,(path,x,y,width,h) in enumerate(files):
        args+=['-i',str(path)]
        graph+=f'[{i}:v]crop={width}:{h}:{x}:{y}[p{i}];'
    graph+=''.join(f'[p{i}]' for i in range(len(files)))+f'hstack=inputs={len(files)}[v]'
    sp.run(['ffmpeg','-v','error','-n']+args+['-filter_complex',graph,'-map','[v]','-frames:v','1',str(out/(name+'.png'))],check=True)
sheet('W',[(root/(n+'.png'),507-width//2,0,width,550) for n,width in [('Tfront',340),('Tthree',300),('Tside',220),('Tback',340)]])
sheet('Compare',[(Path(run,n+'.png'),507-width//2,82,width,210) for n,width in [('Tfront',324),('Tside',188)] for run in ['base','CutW2']])
sheet('Sleeves',[(Path(run,'Twaist.png'),214,0,594,482) for run in ['base','CutW2']])
sheet('Fit',[(root/(n+'.png'),507-width//2,0,width,550) for n,width in [('Tfit',518),('Tcut',472)]])
for file in ['Tprofile','Tbackfit','Tcut','hand022']:
    dst=out/(file+'.png')
    assert not dst.exists()
    shutil.copyfile(root/dst.name,dst)
def movie(src,dst):
    args=[]
    graph=''
    for i,tag in enumerate(["walk","run","rear","jog","hand"]):
        args+=["-framerate","30","-i",str(src/(tag+"%03d.png"))]
        count=45 if tag in ("walk","rear") else 53
        graph+=f"[{i}:v]loop=loop=1:size={count}:start=0,setpts=N/(30*TB)[v{i}];"
    graph+="[v0][v1][v2][v3][v4]concat=n=5:v=1:a=0[v]"
    sp.run(["ffmpeg","-v","error","-n"]+args+["-filter_complex",graph,"-map","[v]","-c:v","libx264","-preset","fast","-crf","13","-pix_fmt","yuv420p","-movflags","+faststart",dst],check=True)
    sp.run(["ffmpeg","-v","error","-xerror","-i",dst,"-f","null","-"],check=True)
    assert int(sp.check_output(["ffprobe","-v","error","-show_entries","stream=nb_frames","-of","csv=p=0",dst]))==498
    print(dst,498)
movie(root,out/"Motion.mp4")
movie(Path("baked"),out/"Lab.mp4")
