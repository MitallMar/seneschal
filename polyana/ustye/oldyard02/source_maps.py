"""Material sources for Old Yard. Cache only the CC0 maps and attribution fields."""
import hashlib, json, concurrent.futures, sys, time
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlparse
work=Path(sys.argv[1]);work.mkdir(exist_ok=True,parents=True)
def get(url):
    assert urlparse(url).hostname in ['api.polyhaven.com','dl.polyhaven.org','dl.polyhaven.com']
    for i in range(3):
        try:
            with urlopen(Request(url,headers={'User-Agent':'OldYardStudy/1.0 (architecture materials; https://github.com/MitallMar/seneschal)'}),timeout=30) as f:return f.read()
        except Exception:
            if i>=2:raise
            time.sleep(i+1)
def api(path):return json.loads(get('https://api.polyhaven.com/'+path))
index=api('assets?t=textures')
def entry(name):
    meta=index[name]; src=api('files/'+name)
    rec={'id':name,'title':meta['name'],'page':'https://polyhaven.com/a/'+name,'authors':meta['authors'],'mm':meta.get('dimensions'),'license':'CC0','maps':{}}
    for key in ['Diffuse','nor_gl','Rough','AO']:
        if key not in src:continue
        row=src[key]['2k'].get('jpg') or src[key]['2k'].get('png')
        fname=name+'_'+key+Path(row['url']).suffix
        target=work/fname
        if not target.is_file() or hashlib.md5(target.read_bytes()).hexdigest()!=row['md5']:
            data=get(row['url'])
            assert len(data)==row['size'] and hashlib.md5(data).hexdigest()==row['md5']
            target.write_bytes(data)
        rec['maps'][key]={'file':fname,'url':row['url'],'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
    print(name,len(rec['maps']),flush=True)
    (work/(name+'.json')).write_text(json.dumps(rec,ensure_ascii=False,indent=2),'utf8')
    return rec
names=sys.argv[2:] or ['rough_wood','medieval_wood','old_stone_wall_02','rustic_stone_wall','rough_plaster_03','rusty_metal_03','medieval_red_brick','sandstone_cracks','weathered_peeling_timber','mossy_stone_wall','roof_slates_03']
with concurrent.futures.ThreadPoolExecutor(3) as pool:list(pool.map(entry,names))
