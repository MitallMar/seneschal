"""Self-contained local report from measured 2048² sheets. Does not submit jobs."""
import argparse,base64,io,json,sys
from pathlib import Path
import numpy as np
from PIL import Image
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import geometry as geo

def encode(im,fmt):
    buf=io.BytesIO()
    im.info.clear()
    im.save(buf,format=fmt,quality=92,subsampling=0)
    return 'data:image/'+fmt.lower()+';base64,'+base64.b64encode(buf.getvalue()).decode('ascii')

def overlay(a,b):
    def normalized(panel,mirror):
        bounds=panel.public['bbox']
        mask=panel.mask
        if mirror:
            bounds=geo._mirror_x_box(bounds,geo.PANEL_SIZE)
            mask=mask[:,::-1]
        return geo._canonicalize(mask,mask,bounds)[0]
    m,n=normalized(a,False),normalized(b,True)
    w,h=max(m.shape[1],n.shape[1])+16,geo.CANONICAL_HEIGHT+16
    m=geo._paste_center(m,w,h)[0]
    n=geo._paste_center(n,w,h)[0]
    palette=np.array([[15,22,25],[255,160,63],[77,216,231],[100,119,124]],dtype=np.uint8)
    im=Image.fromarray(palette[m.astype(np.uint8)+2*n])
    return encode(im,'PNG')

def build(folder,labels,rules,output):
    result=geo.analyze_directory(folder)
    if rules: geo.apply_rules(result,rules)
    cards=[]
    for k,o in result['objects'].items():
        dim=o['dimensions']
        c=dict(id=k,name=labels.get(k,{}).get('name',k),issues=o['warnings'],
               checks=o.get('rules',{}).get('checks',[]),ratio=dim.get('depth_to_width_height_normalized'),
               width=dim.get('front_width_px'),depth=dim.get('profile_depth_px'),
               reliable=dim.get('reliable',False),images=[],split=[],pairs=[])
        cards.append(c)
        if not o['format_valid']: continue
        with Image.open(folder/o['file']) as im:
            panels={}
            for i,s in enumerate('FLBR'):
                x,y=i%2*1024,i//2*1024
                pic=im.crop((x,y,x+1024,y+1024))
                panels[s]=geo.analyze_panel(np.asarray(pic).max(axis=2),s)
                c['images'].append(encode(pic.resize((640,640),Image.Resampling.LANCZOS),'JPEG'))
        if not c['reliable']: continue
        c['split']=[o['profile_structure'][s]['open_split_height_fraction'] for s in 'LR']
        for pair in ('FB','LR'):
            a,b=pair
            shape=o['pairs'][pair]['shape']
            c['pairs'].append(dict(img=overlay(panels[a],panels[b]),loss=shape['silhouette_iou_loss'],
                                   miss=shape['tolerant_miss_max'],holes=[shape['hole_count_a'],shape['hole_count_b']]))
    if not cards: raise ValueError('No sheets')
    cards.sort(key=lambda c:(c['reliable'],not any(x['status']=='fail' for x in c['checks']),-len(c['issues']),c['name']))
    payload=json.dumps(cards,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<','\\u003c')
    template=(here/'layout.html').read_text(encoding='utf-8')
    with output.open('x',encoding='utf-8') as f:
        f.write(template.replace('/*DATA*/',payload))
    print(len(cards),'sheets,',sum(len(c['images'])+len(c['pairs']) for c in cards),'images')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--input',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--labels',type=Path)
    parser.add_argument('--rules',type=Path)
    args=parser.parse_args()
    def load(p): return json.loads(p.read_text(encoding='utf-8-sig')) if p else {}
    build(args.input,load(args.labels),load(args.rules),args.output)
