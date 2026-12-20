"""Remove only the side conditions for the two-view control."""
import json,sys
from pathlib import Path
src,dst=map(Path,sys.argv[1:])
stem='03_MV_Pixal3D'
api=json.loads((src/(stem+'_api.json')).read_text(encoding="utf-8"))
ui=json.loads((src/(stem+'.json')).read_text(encoding="utf-8"))
for key in ('left','right'):
    del api['324']['inputs'][key]
drop={341,344,345,346}
for k in drop: del api[str(k)]
ui['nodes']=[n for n in ui['nodes'] if n['id'] not in drop]
ui['links']=[e for e in ui['links'] if e[1] not in drop and e[3] not in drop]
ids={e[0] for e in ui['links']}
for n in ui['nodes']:
    for i in n['inputs']:
        if i['link'] not in ids: i['link']=None
    for o in n['outputs']:
        o['links']=[i for i in o['links'] or [] if i in ids] or None
    if n["id"]==324: n["title"]="Анфас и оборот"
dst.mkdir(parents=True,exist_ok=False)
for suffix,data in [('',ui),('_api',api)]:
    (dst/(stem+suffix+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2).replace("Seneschal/hybrid_v1/mesh","Seneschal/hybrid_pair/mesh"),encoding='utf-8')
