"""Assemble reviewed source assets, local workflow inputs and exports. Keep diagnostics outside."""
import sys,json,shutil,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from batch import items,kit,out,Image,ImageChops,shared
run=Path(sys.argv[1]).resolve()
dest=run/"Delivery"
def data(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def write(p,x):
    payload=json.dumps(x,ensure_ascii=False,indent=2)
    if p.exists() and p.read_text(encoding="utf-8")!=payload:raise FileExistsError(p)
    p.write_text(payload,encoding="utf-8")
def copy(p,q):
    q.parent.mkdir(exist_ok=True,parents=True)
    if not q.exists():shutil.copyfile(p,q)
    assert p.read_bytes()==q.read_bytes()
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
ids=data(run/'ids.json')
import re
assert len(set(ids.values()))==len(ids) and all(re.fullmatch(r"[a-z0-9_]{1,48}",v) for v in ids.values())
selection=data(run/'selection.json')
notes=data(run/'notes.json')
manifest=[]
for index,(obj,d) in enumerate(items(run),1):
    key=obj['id']
    tag=ids[key]
    base=dest/tag
    output=out/d.name
    chosen=selection[key]
    if chosen=="rebuild":
        copy(output/"rebuild/text_00001_.png",base/"references/revised.png")
        copy(d/"alternate.json",base/"revised.json")
    qa=data(d/'qa.json')
    copy(output/'mesh/PBR_00001.glb',base/(tag+'.glb'))
    assert sha(base/(tag+'.glb'))==qa["sha256"].lower()
    copy(output/'text/text_00001_.png',base/'references/concept.png')
    copy(output/'turn/Sheet_00001_.png',base/'references/mv.png')
    copy(output/chosen/'Sheet_00001_.png',base/'references/approved.png')
    for label,record in [("mv",d)]+([("revised",run/"rebuild02"/("rebuild02_"+key))] if chosen=="rebuild" else []):
        span=data(record/"turn.json")
        caption=(record/"subject.txt").read_text(encoding="utf-8").strip()
        candidates=[p for p in (out/"MV/raw").iterdir()
                    if (p/"subject.txt").is_file() and (p/"run.json").is_file()
                    and span['start']-1 <= (p/"subject.txt").stat().st_mtime <= span['start']+span['seconds']+1
                    and (p/"subject.txt").read_text(encoding="utf-8").strip()==caption]
        raw,=candidates
        assert len(list(raw.glob("angle_*.png")))==6
        for p in [*raw.glob("angle_*.png"),raw/"ref.png",raw/"condition.png",raw/"run.json",raw/"subject.txt"]:
            copy(p,base/"references"/label/p.name)
    if chosen in ("fix","alt"):
        copy(output/chosen/"Raw_00001_.png",base/"references/klein_edit.png")
        copy(d/chosen/"checked.json",base/"references/edit_check.json")
    for i,angle in enumerate(['front','left','back','right'],1):
        copy(output/'mesh'/f'{i}_00001.png',base/'references'/f'{i:02}_{angle}.png')
    for shot in (d/'shots').glob('*.png'):copy(shot,base/'preview'/shot.name)
    assert len(list((base/'preview').glob('*.png')))==10
    for stage in dict.fromkeys(['text','turn',chosen,'mesh']):
        for graph in (d/stage).glob("*.json"):
            if graph.name=="checked.json":continue
            g=data(graph)
            for n in (g.values() if graph.stem.endswith('_api') else g["nodes"]):
                if n.get("class_type",n.get('type'))=="LoadImage":
                    src=n.get('widgets_values_named',{}).get('image') or n["inputs"]["image"]
                    path=(shared/"input"/src).resolve()
                    assert path.is_relative_to((shared/"input").resolve())
                    copy(path,base/'workflows/input'/src)
            copy(graph,base/'workflows'/stage/graph.name)
    meta=dict(**obj,asset_id=tag,source_id="atlas_oil" if key=="vessel" else tag,
              variant=chosen,mesh=qa,review=notes[key],status="draft")
    pair_dir=run/"pair01"/("pair01_"+key)
    if (pair_dir/"qa.json").exists():
        alt=base/"two_views"
        alt_id=tag+"_pair"
        copy(out/pair_dir.name/"mesh/PBR_00001.glb",alt/(alt_id+".glb"))
        for shot in (pair_dir/"shots").glob("*.png"):
            copy(shot,alt/"preview"/shot.name)
        for graph in (pair_dir/"mesh").glob('*.json'):
            copy(graph,alt/"workflows"/graph.name)
        alt_meta=dict(meta,asset_id=alt_id,mesh=data(pair_dir/"qa.json"),variant="front_back")
        assert sha(alt/(alt_id+".glb"))==alt_meta["mesh"]["sha256"].lower()
        write(alt/"asset.json",alt_meta)
        meta["alternative"]=f"two_views/{alt_id}.blend"
        meta["preferred"]=meta["alternative"]
    write(base/'asset.json',meta)
    preferred=meta.get("preferred",tag+".blend")
    manifest.append(dict(asset_id=tag,name=obj["name"],status="draft",blend=f"{tag}/{tag}.blend",glb=f"{tag}/{tag}.glb",preferred=f"{tag}/{preferred}",review=notes[key]))
write(dest/'manifest.json',manifest)
for file in ("__init__.py","mv_worker.py"):
    copy(kit.parent/file,dest/"tools/SeneschalMV"/file)
copy(kit.parent/"SETUP.md",dest/"tools/SETUP.md")
print('Packaged',len(manifest))
