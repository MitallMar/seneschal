"""Read approved image alpha only for form measurement, and assemble rendered proof pages."""
from PIL import Image,ImageDraw,ImageFont,ImageChops
from pathlib import Path
import json,sys
folder=Path(sys.argv[1])
id=folder.parents[1].name
names=['01_front','02_nose_left','03_back','04_nose_right','05_top','06_bottom','07_diagonal']
def sheets(out,items,cols,w,h):
    rows=(len(items)+cols-1)//cols
    sheet=Image.new('RGB',(w*cols,h*rows),(31,31,34))
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
    draw=ImageDraw.Draw(sheet)
    for i,name in enumerate(items):
        img=Image.open(folder/(name+'.png')).convert('RGB')
        x=i%cols*w;y=i//cols*h
        tw,th=w-4,h-32
        side=min(1.,tw/img.width,th/img.height)
        if id in ['F01','F03'] and not ('top' in name or 'bottom' in name or '_1_' in name or 'diagonal' in name):
            side=min(tw/img.width,th/img.height*1.35)
        if id=='F02' and not ('top' in name or 'bottom' in name or '_1_' in name or 'diagonal' in name):
            side=min(tw/img.width,th/img.height*1.33)
        img=img.resize((round(img.width*side),round(img.height*side)),Image.Resampling.LANCZOS)
        img=img.crop((0,max(0,(img.height-th)//2),img.width,min(img.height,(img.height+th)//2)))
        sheet.paste(img,(x+(w-img.width)//2,y+(th-img.height)//2))
        draw.text((x+12,y+h-28),name.replace('_','  '),font=font,fill=(227,222,210))
    sheet.save(folder/(out+'.jpg'),quality=92,subsampling=0)
def measure(reference,span,px,py):
    surf=json.loads((folder/'silhouette.json').read_text())
    metrics={}
    for i,name in enumerate(names[:4]):
        img=Image.open(reference/(name+'.png'))
        alpha=img.getchannel('A').point(lambda x:255 if x>=128 else 0)
        mask=Image.new('L',img.size)
        draw=ImageDraw.Draw(mask)
        uv=[(round(px+[x,y-(.115 if id=='F02' else .24 if id=='F05' else 0),-x,-y+(.115 if id=='F02' else .24 if id=='F05' else 0)][i]*img.width/span),round(py-z*img.width/span)) for x,y,z in surf['verts']]
        for face in surf['faces']:draw.polygon([uv[p] for p in face],fill=255)
        both=ImageChops.darker(alpha,mask)
        either=ImageChops.lighter(alpha,mask)
        metrics[name]=dict(iou=both.histogram()[255]/either.histogram()[255],art=alpha.getbbox(),mesh=mask.getbbox())
        summary=Image.merge('RGB',(alpha,mask,both))
        summary.thumbnail((620,620),Image.Resampling.LANCZOS)
        summary.save(folder/('test_'+name+'.png'))
    print(json.dumps(metrics,indent=1))
    (folder/'comparison.json').write_text(json.dumps(metrics,indent=2))
if __name__=='__main__':
    if len(sys.argv)>2:
        measure(Path(sys.argv[2]),*map(float,sys.argv[3:]))
        sheets('Comparison',['test_'+n for n in names[:4]],2,550,450)
    sheets('Overview',names+['clay_07_diagonal'],2,540,435)
    if id=='F05':clips=['Wait','Turn','Slap']
    elif id=='F04':clips=['Perch','Open','Launch']
    elif id!='F02':clips=['Sidestep','Sweep' if id=='F01' else 'Snatch']
    else:clips=['Run','Duck']
    if id=='F05':
        sheets('Family',['Fit_0','Fit_1','Fit_2','Fit_3','Bare_2','Bare_3'],2,540,570)
    if (folder/'Brake_0_01.png').exists():clips.append('Brake')
    for clip in clips:
        items=sorted(p.stem for p in folder.glob(clip+'_*.png'))
        assert len(items)==14,(clip,len(items))
        sheets(clip,items[:4]+items[7:11]+items[4:7]+[items[0]]+items[11:]+[items[7]],4,380,320)
