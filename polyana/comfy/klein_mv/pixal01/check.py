"""Cross-check rendered sheets from saved RGBA views, not Comfy previews."""
from run import Image,np,root,read,sha,put,here,Path
import math

def inspect(i):
    d=root/f'case{i}'
    sheet=Image.open(d/'views.png')
    assert sheet.size==(2048,2048) and sheet.mode=='RGB' and not sheet.info
    model=read(d/'mesh.json')
    assert model['axes']=={'F':[0,-1,0],'L':[1,0,0],'B':[0,1,0],'R':[-1,0,0]}
    assert model['base_color']==[2048,2048] and model['triangles']>0
    graph=read(d/'graph.json')
    assert graph['298']['class_type']=='Pixal3DConditioning'
    assert graph['319']['inputs']['unet_name']=='pixal3d_int8_convrot.safetensors'
    ids=read(Path('outputs/gear07a-review/inputs.json'))
    k=read(here.parent/'gear01/items.json')[i-1]['id']
    assert sha(d/'concept.png')==ids[k]['concept'] and sha(d/'task.txt')==ids[k]['task']
    masks=[]
    for j,key in enumerate('FLBR'):
        im=Image.open(d/(key+'.png'))
        x=1024*(j%2)
        y=1024*(j//2)
        ref=Image.new('RGB',im.size)
        ref.paste(im,(0,0),im)
        assert ref.tobytes()==sheet.crop((x,y,x+1024,y+1024)).tobytes()
        masks.append(np.asarray(im.getchannel('A'))>127)
    stats={}
    for mask,key in zip(masks,'FLBR'):
        y,x=np.nonzero(mask)
        stats[key]=dict(height=int(y.max()-y.min()+1),width=int(x.max()-x.min()+1))
    # Compare center sections, avoiding the apparent depth caused by blade tilt.
    if i<=3:
        for key,mask in zip('FLBR',masks):
            a=mask[550:775]
            y,x=np.nonzero(a)
            slope=np.polyfit(y,x,1)[0]
            stats[key].update(median_span=int(np.median(a.sum(1))),tilt_deg=round(math.degrees(math.atan(slope)),1))
    print(i,stats)
    return stats
if __name__=='__main__':
    data={str(i):inspect(i) for i in range(1,8) if (root/f'case{i}/lock.json').exists()}
    if len(data)==7:put(root/'sections.json',data)
