"""Verify sample counts and calculate medians from the saved local observations."""
import json,sys,statistics
from pathlib import Path
from PIL import Image,ImageChops
median=statistics.median
first,second=map(Path,sys.argv[1:3])
d=json.loads((first/'results.json').read_text())
p=json.loads((second/'paired.json').read_text())
r=json.loads((first/'shapes.json').read_text())
for item in ('brus','svod2'):
    print(item)
    for tag in ('cold-sc','cold-bl','warm-cli','warm-server','warm-bl','build-bl'):
        sample=[row['ms'] for row in d if row['key']==item and row['route']==tag]
        assert len(sample)==(7 if tag.startswith('cold-') else 15)
        print(tag,round(median(sample),2))
    t={}
    for mode in ('sc','bl'):
        sample=[row for row in p if row['item']==item and row['mode']==mode and row['index']>0]
        assert [x['index'] for x in sample]==list(range(1,9))
        t[mode]=[x['total'] for x in sample]
        print(mode,'to UV',round(median([x['mesh']+x['handoff'] for x in sample]),1),
              'total',round(median(t[mode]),1),'range',round(min(t[mode])),round(max(t[mode])))
    print('SC wins',sum(a<b for a,b in zip(t['sc'],t['bl'])))
    x,y=[Image.open(second/(item+'-'+k+'.png')).getchannel('A').point(lambda i:255 if i>=128 else 0) for k in ('sc','bl')]
    print('silhouette',ImageChops.darker(x,y).histogram()[255],ImageChops.lighter(x,y).histogram()[255])
    for s in ('','_lod'):
        print(s,'max mm',round(r[item+s]['maximum_mm'],4))
        assert r[item+s]['maximum_mm']<.2
