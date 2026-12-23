"""Compare projected spans and edge tilt, with the original camera normalization."""
from roundtrip import root,old,read,sha,put,Image
import numpy as np
def measures(d,i):
    mesh=read(d/'mesh.json')
    assert mesh['axes']=={'F':[0,-1,0],'L':[1,0,0],'B':[0,1,0],'R':[-1,0,0]}
    assert mesh['base_color']==[2048,2048]
    assert sha(d/'model.glb')==read(d/'generation.json')['model']
    assert sha(d/'views.png')==read(d/'lock.json')['image']
    x,y,z=mesh['extent']
    data={'triangles':mesh['triangles'],'depth_over_width':round(y/x,3)}
    if i<4:
        for k in 'FL':
            mask=np.asarray(Image.open(d/(k+'.png')).getchannel('A'))>127
            part=mask[550:775]
            yy,xx=np.where(part)
            data[k]=[int(np.median(part.sum(1))),round(float(np.degrees(np.arctan(np.polyfit(yy,xx,1)[0]))),1)]
    return data
results={}
for i in range(1,8):
    if (root/f'case{i}/lock.json').exists():
        results[str(i)]=[measures(a/f'case{i}',i) for a in [old,root]]
        print(i,results[str(i)])
if len(results)==7:put(root/'measure.json',results)
