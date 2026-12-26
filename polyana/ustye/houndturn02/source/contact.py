"""Count torso intersections in the two versions using fixed regions and actual sampled matrices."""
from pathlib import Path
import sys,json,numpy as np
from mathutils.bvhtree import BVHTree
home=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Path(sys.argv[sys.argv.index('--')+1]).resolve()))
from ground import read_skin
groups=json.loads((home/'review/regions.json').read_text())
def create(part,x):
    return BVHTree.FromPolygons(x,groups[part],all_triangles=True,epsilon=0.)
initial='--initial' in sys.argv
result={}
for tag in ['Original','Hound']:
    data,mat,_,_,weights=read_skin(home/'50-trials'/(tag if initial or tag=='Original' else 'Hound02'))
    for name,(offset,n) in data['clips'].items():
        if not name.startswith('leap'):continue
        dst=result.setdefault(name,{})[tag]={part:[] for part in groups if part!='body'}
        for k in range(offset,offset+n):
            v=(weights@mat[k]).tolist()
            body=create('body',v)
            for part,rows in dst.items():rows.append(len(body.overlap(create(part,v))))
for name,item in result.items():
    for part in item['Original']:
        a,b=[np.array(item[tag][part]) for tag in ['Original','Hound']]
        print(name,part,np.sum(a>0),np.sum(b>0),'new',np.where((a==0)&(b>0))[0]/4,'peak',max(a),max(b))
(home/'review'/('chest.json' if initial else 'chest02.json')).write_text(json.dumps(result))
print('PASS BVH',len(result))
