"""Acceptance checks on the actual deliverable. No rendering or catalogue edits."""
from pathlib import Path
import base64, hashlib, json, struct
from PIL import Image,ImageChops,ImageStat
import sys
a=Path(sys.argv[1]) if len(sys.argv)>1 else Path('C:/Polyana/Dolya/art/Gear26')
q=Path(sys.argv[2]) if len(sys.argv)>2 else Path('C:/Polyana/_work/Ustye/Gear26')
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def glb(p):
    data=p.read_bytes()
    sig,v,n,jlen,typ=struct.unpack_from('<4sIIII',data)
    assert sig==b'glTF' and n==len(data) and v==2 and typ==0x4e4f534a,p
    doc=json.loads(data[20:20+jlen])
    assert not any('uri' in i for k in ('buffers','images') for i in doc.get(k,[]))
    result={}
    for m in doc['meshes']:
        total=0
        for primitive in m['primitives']:
            assert 'material' in primitive and 'NORMAL' in primitive['attributes']
            assert 'TEXCOORD_0' in primitive['attributes']
            idx=doc['accessors'][primitive['indices']]
            assert idx['count']%3==0 and primitive.get('mode',4)==4
            total+=idx['count']//3
        result[m['name'].split('.')[0]]=total
    assert not doc.get('animations')
    return result
items={'E02':'arms','E11':'arms','E37':'tailor','E21':'leather','EQ34':'leather'}
imgs=[]
for id in items:
    for size in ('',64,128,256,512):
        p=a/'icons'/str(size)/(id+'.png')
        with Image.open(p) as im:
            assert im.mode=='RGBA' and im.getchannel('A').getextrema()[0]==0
            if size:assert im.size==(size,size)
            assert sum(im.getchannel('A').histogram()[245:])>im.size[0]*im.size[1]*.03
        imgs.append(p)
print('RGBA',len(imgs))
log=(q/'gdfinal.out').read_text(encoding='utf-8-sig')
assert 'GEAR26_OK' in log and not (q/'gdfinal.err').stat().st_size
assert log.count('IMAGE ')==24 and log.count('PART ')==10
report={}
for suf,alias,count in [('', 'full',87644),('_lod','low',12403)]:
    path=a/'scene'/('team'+suf+'.glb')
    scene=glb(path)
    assert sum(scene.values())==count and len(scene)==7 and 'KIT '+suf+' '+str(count) in log,scene
    embedded=(a/'scene'/(alias+'.js')).read_text(encoding='ascii').split("'")[1]
    assert base64.b64decode(embedded)==path.read_bytes()
    check=read(q/('assembled'+suf+'.json'))
    for part,stats in check['models'].items():
        assert stats['triangles']==scene[part] and not stats['degenerate'],(part,stats)
    for pair,stats in check['pairs'].items():
        if pair not in ('E02/Base','E11/Base','E37/Base','E21/Harness'):assert not stats['pairs'],pair
        else:assert stats['pairs']>0,pair
    for code,sub in items.items():
        p=a/sub/(code+suf+'.glb')
        assert sum(glb(p).values())==scene[code]
        if code=='E37':assert sum(glb(a/sub/('E37_display'+suf+'.glb')).values())==scene[code]
        with Image.open(a/'studio'/(code+suf+'.png')) as im:
            assert im.mode=='RGBA' and im.getchannel('A').getextrema()==(0,255)
    print(alias,scene)
    diffs={}
    for angle in ('front','back'):
        for field in (4,16,32):
            prefix=angle+str(field)+suf
            shots=[]
            for tag in ('','_drop'):
                with Image.open(a/'frames'/(prefix+tag+'.png')) as im:
                    assert im.size==(1920,1080)
                    shots.append(im.convert('RGB'))
            diff=ImageChops.difference(*shots).convert('L')
            r=int(1180/field)
            roi=diff.crop((960-r,540-r,960+r,540+r))
            amount=sum(roi.histogram()[12:]);assert amount>4
            diffs[prefix]=amount
    report[alias]=dict(scene=scene,pack_delta_pixels=diffs)
    print('pack delta',diffs)
for b in (q/'browser3'/'result.json',):
    s=read(b)
    assert s['all']=='OK' and not s['errs'] and all(row[2]<=row[0] for row in s['screens'])
(q/'acceptance.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('OK')
