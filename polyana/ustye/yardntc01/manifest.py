from pathlib import Path
import sys,json
from collections import defaultdict
root=Path(sys.argv[1])
source=root/'mips'
doc=json.loads((source/(sys.argv[2]+'.json')).read_text('utf8'))
sets=defaultdict(list)
types={'base':('Base',{'Albedo':'RGB'}),'normal':('Normal',{'Normal':'RGB'}),'orm':('Orm',{'AO':'R','Roughness':'G','Metalness':'B'})}
for filename,(_,fmt,mips,w,h) in doc.items():
    k=filename.split('_')[0]
    part=filename.split('_')[1]
    if k=='rock':part='normal' if '_n_' in filename else 'base'
    sets[k].append(dict(stem=Path(filename).stem,slot=part,mips=mips,width=w,height=h))
for key,rows in sets.items():
    assert len(rows)==(2 if key=='rock' else 3)
    assert len(set((a['width'],a['height'],a['mips']) for a in rows))==1
    items=[]
    rows.sort(key=lambda t:list(types).index(t['slot']))
    for level in range(rows[0]['mips']):
        for i,row in enumerate(rows):
            role=row['slot'];name,labels=types[role]
            file=f"../mips/raw/{row['stem']}/{level:02d}.png"
            assert (root/'manifest'/file).is_file()
            items.append(dict(name=name,fileName=file,channelSwizzle="RGB",firstChannel=i*3,isSRGB=role=='base',semantics=labels,mipLevel=level))
    (root/'manifest'/(key+'.json')).write_text(json.dumps({'textures':items},indent=1),'utf8')
(root/'manifest'/(sys.argv[2]+'_index.json')).write_text(json.dumps(sets,indent=2),'utf8')
print('NTC manifests',list(sets.keys()))
