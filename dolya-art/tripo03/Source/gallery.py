"""Build a local static contact sheet of original Tripo P2 exports. Uses only verified files."""
from pathlib import Path
import json,sys,hashlib
base=Path(sys.argv[1]).resolve()
names=['human_m','human_f','saive_m','saive_f','orc_m','orc_f','tull_m','tull_f']
folk=['Люди','Сайвэ','Орки','Туллы']
labels=['Мужская','Женская']
data=[]
for i,name in enumerate(names):
    stem=name+'_p2'
    files=['Frames/'+stem+'_'+tag+'.png' for tag in ('pair','front','back','side','portrait','detail','soft','clay','hand_a','hand_b')]+[f'Models/{stem}.fbx',f'GLB/{stem}.glb',f'Reports/{stem}.json']
    if not all((base/f).is_file() and (base/f).stat().st_size>100 for f in files):continue
    report=json.loads((base/files[-1]).read_text('utf-8'))
    assert report['glb']['uv']
    row={'stem':stem,'key':i,'race':folk[i//2],'label':labels[i%2],'files':files}
    for k in ('quads','vertices','triangles','faces','open_edges','multi_edges','degenerate'):
        row[k]=sum(p[k] for p in report['parts'])
    row['maps']=' · '.join(sorted(set(' × '.join(map(str,x[1])) for x in report['images'])))
    data.append(row)
assert data
page=Path(__file__).with_name('gallery.in').read_text('utf-8')
dst=base/'Фигуры.html'
dst.write_text(page.replace('@@DATA@@',json.dumps(data,ensure_ascii=False,separators=(',',':'))),encoding='utf-8')
print(dst,len(data))
