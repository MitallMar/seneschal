"""Contact sheet of original camera crops. No colour processing."""
import subprocess as sp,json,sys
from pathlib import Path
import numpy as np
from PIL import Image
root=Path("C:/Polyana/_work/AnnaForest01/Live/fringe")
out=Path("C:/Polyana/00/03_Codex/Anna_C1/Forest01")
rows=json.loads((root/"data.json").read_text())
assert len(rows)==15
for scene in ["camp","bank","path"]:
    views=[row for row in rows if row['name'].startswith(scene)]
    assert [row['name'] for row in views]==[scene+t for t in "OABCR"]
    assert views[0]['parameters']==views[-1]['parameters']
    for k in ('eye','actor','head'):
        print(scene,k,np.ptp([r[k] for r in views],axis=0).round(3))
    for row in views:
        with Image.open(root/(row['name']+'.png')) as im:
            assert im.size==(1355,790)
            im.load()
def sheet(scenes,filename):
    args=[]
    graph=''
    layout=[]
    for scene in scenes:
        for i,(tag,title) in enumerate(zip('OABC',['Исходная','А   Белая','Б   Матовая','В   Холодная'])):
            args+=['-i',str(root/(scene+tag+'.png'))]
            n=len(layout)
            graph+=f"[{n}:v]crop=356:370:511:35,pad=360:416:2:44:color=0x17181a,drawtext=fontfile='C\\:/Windows/Fonts/segoeui.ttf':text='{title}':fontsize=21:fontcolor=white:x=15:y=10[p{n}];"
            layout.append(f"{i*360}_{n//4*416}")
    graph+=''.join(f'[p{i}]' for i in range(len(layout)))+f'xstack=inputs={len(layout)}:layout='+'|'.join(layout)+'[v]'
    sp.run(['ffmpeg','-n','-v','error']+args+['-filter_complex',graph,'-map','[v]','-frames:v','1',str(out/filename)],check=True)
sheet(['camp','bank'],'Fringe.png')
sheet(['path'],'FringePath.png')
