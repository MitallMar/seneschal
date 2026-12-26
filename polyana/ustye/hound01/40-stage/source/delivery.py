"""Check the materialized delivery against the decisions recorded in the study."""
from pathlib import Path
import hashlib,sys,csv,json
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))
def release(h):
    rows={}
    def add(f,kind):
        path=h/f
        assert path.is_file() and not path.is_symlink() and path.stat().st_size>0,f
        rows[f]=(kind,path.stat().st_size,digest(path))
        return rows[f][-1]
    contract=h/"00-contract"
    spec=load(contract/"workshop.json")["models"][0]
    assert add("00-contract/"+spec["file"],"review")==spec["sha256"]
    assert add("00-contract/"+spec["anchors"],"anchors")==spec["anchors_sha256"]
    for path in ["M2/01.png","M2/03.png","construction-v01.png","workshop.json","M2/placement.csv"]:
        add("00-contract/"+path,"reference")
    assert add("30-surface/v05/"+spec["file"],"packed")==spec["sha256"]
    for model in ["10-master/v05/Hound.blend","10-master/v05/sculpt3b/Master.blend","20-motion/v08/Hound-Controls.blend","30-surface/v05/Proof-Hound-v08.blend","30-surface/v05/Proof-Master.blend","10-master/v04/matron/Hound.blend"]:
        add(model,"editing")
    for item in load(h/"20-motion/donor/manifest.json"):
        assert add("20-motion/donor/"+item["file"],"Mesh2Motion")==item["sha256"]
    q=h/"50-trials"
    shared=add("40-stage/Stand/Hound/motion.json","path")
    for level,count in [("H",48668),("M",26792),("L",13698)]:
        src="20-motion/v08/"+level+"/"
        assert add(src+"Hound.glb","animation")==add("40-stage/Stand/Hound/"+level+".glb","import")
        assert add(src+"motion.json","path")==shared
        check=load(q/("inspect08"+level)/"import.json")
        assert check["tris"]==count and len(check["bones"])==32 and len(check["clips"])==25
        assert all(t["verts"]==t["tangents"]==t["uv"] for m in check["meshes"] for t in m['surfaces'])
        result=load(q/("poses08"+level)/"ground.json")
        assert result["samples"]==5365 and result["passed"] and len(result["joins"])==193
        for r in ["1k","2k","4k"]:
            for name in ["albedo.png","normal.png","orm.png"]:
                f=r+"/"+name
                assert add("30-surface/v05/maps/"+f,"baked")==add("40-stage/Stand/Hound/"+f,"import")
    assert add("20-motion/v07/Matron/Hound.glb","transfer")==add("40-stage/Stand/Hound/E.glb","import")
    assert add("20-motion/v07/Matron/motion.json","transfer")==add("40-stage/Stand/Hound/mature.json","import")
    assert load(q/"poses07E/ground.json")["passed"]
    assert digest(q/"poses08M/binds.bin")==digest(q/"posespacked/binds.bin")
    for entry in load(h/"60-gallery/films/info.json"):
        assert add("60-gallery/films/"+entry["film"]+".mp4","film")==entry["sha256"].lower()
    for name in ["M2-1-Godot48.zip","index.html","60-gallery/data.js","60-gallery/journal.css","60-gallery/journal.js","Гончая.lnk"]:
        add(name,"delivery")
    for name in ["ready08-import","ready08-smoke","readyUI08-ui","finalfilm08-capture","hit08-capture","matrix08-capture","exchange08-check","kit08-import","kit08-smoke","kitview08-capture","packedmaps-smoke",*[f"field08{span}{mode}-bench" for span in (16,32) for mode in ("s","r")]]:
        logs=h/"40-stage/logs"
        item=load(logs/(name+".json"))
        assert item["code"]==0 and not (logs/(name+".err")).read_bytes(),name
        output=(logs/(name+".out")).read_text(encoding="utf-8-sig")
        if item["mode"] not in ("import","smoke"):assert "RESULT PASS" in output
    for path,sha in load(h/"90-review/clean-import.json").items():
        if path.endswith(".import"):continue
        assert digest(h/"40-stage/Stand"/path)==sha,path
    assert len(load(q/"matrix08/matrix.json")["frames"])==708
    assert load(q/"exchange08/branches.json")["fail"]==[]
    with (h/"90-review/manifest.csv").open("w",encoding="utf-8-sig",newline="") as fp:
        w=csv.writer(fp)
        w.writerow(["file","role","bytes","sha256"])
        for f in sorted(rows):w.writerow([f,*rows[f]])
    print("PASS",len(rows),"delivery entries")
if __name__=="__main__":release(Path(sys.argv[1]))
