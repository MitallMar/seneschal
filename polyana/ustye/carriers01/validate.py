"""Final read-back. The optional frame comparison runs before any cleanup queue entry."""
from pathlib import Path
import sys,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent))
from evaluate import *
from gates import bound
import cv2
cv2.setNumThreads(1)

def validate_movie(path,film):
    track,=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(path)]))["streams"]
    n=int(track["nb_frames"])
    assert track["codec_name"]=="h264" and track["avg_frame_rate"]=="30/1"
    assert (track["width"],track["height"])==(1280,720)
    assert n in (612,759)
    result=dict(frames=n,seconds=float(track["duration"]),sha=digest(path))
    if film is None:
        subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(path),"-f","null","-"],check=True)
        return result
    expected={f"{i:04}.png" for i in range(n)}|{"show.json","cameras.json"}
    assert expected=={p.name for p in film.iterdir()}
    jobs=read(film/"show.json")
    assert jobs["film"] and all(j["file"] in expected for j in jobs["jobs"])
    assert set(read(film/"cameras.json"))=={j["file"] for j in jobs["jobs"]}
    stream=cv2.VideoCapture(str(path))
    errors=[]
    for i in range(n):
        p=film/f"{i:04}.png"
        assert not p.is_symlink() and p.is_file()
        src=cv2.imread(str(p))
        ok,ref=stream.read()
        assert ok and src.shape==ref.shape==(720,1280,3) and np.ptp(ref)>40
        diff=np.mean(cv2.absdiff(src,ref))
        assert diff<7,(i,diff)
        errors.append(diff)
    assert not stream.read()[0]
    stream.release()
    result["max_mean_difference"]=max(errors)
    result["intermediate_bytes"]=sum(p.stat().st_size for p in film.iterdir())
    return result

def validate(root,work,key,rev,before):
    folder=work/key/rev
    live=root/key/"v01"
    proof=read(live/"proof.json")
    spec=read(folder/"motion.json")
    route=read(live/"route.json")
    anchors=read(live/"anchors.json")
    cast=read(root/"Show/stage/cast.json")[key]
    assert set(cast["clips"])==set(proof["clips"])==set(spec["clips"])==set(route["clips"])
    assert spec["feet"]==anchors==cast["feet"]
    assert not read(folder/"shape.json")["self_folds"]
    assert len(spec["names"])==34 and len(anchors)==8
    for name,h in read(folder/"checksums.json").items():
        assert digest(live/name)==h
    assert digest(root/"Show/stage"/(key+".glb"))==digest(live/(key+".glb"))==proof["sha"]
    actual=read(folder/"actual-contacts.json")
    mesh=dict(np.load(folder/"shape.npz"))
    assert np.allclose(mesh["base"][0],np.eye(4),atol=1.e-6)
    for clip,row in spec["clips"].items():
        t=dict(np.load(folder/"trace"/(clip+".npz")))
        assert actual[clip]["n"]==len(t["P"]) and not actual[clip]["issues"]
        assert np.allclose(t["path"],cast["clips"][clip]["path"],atol=1.e-8)
        side=route["clips"][clip]
        assert np.allclose(side["root"],np.column_stack([np.arange(len(t["P"]))/120,t["path"][:,[0,2,3]]]))
        times=np.asarray(side["root"])[:,0]
        for j,k in enumerate(anchors):
            mask=np.zeros(len(times),bool)
            for a,b in side["contacts"][k]:
                mask|=(times>=a)&(times<=b)
            assert np.array_equal(mask,t["mask"][:,j])
        if key=="K04":
            planes,z,low,high=bound(mesh,t)
            matches=np.array(cast["clips"][clip]["lanes"])
            assert norm(matches[:,-1,None]-planes.sum(1,keepdims=True)).max()<1.e-6
            assert np.max(abs(matches[:,:2]-np.column_stack([2.10+low[:,0],2.10-high[:,0]])))<1.e-6
        else:
            assert max(proof["checks"]["K03_Bury"]["slip_mm"],proof["checks"]["K03_Cleave"]["brace_mm"])<4
    for fmt in ("blend","glb"):
        x=read(folder/"reopen-final.json")[fmt]
        assert x["packed"]==3 and set(x["sample"])==set(proof["clips"]) and x["max_mm"]<.05
    for loc in (folder/"engine",root/"Show"):
        for step in (["first","exact","read","ui","test","distance"] if loc.name=="engine" else ["first","exact","ui","launch","screen"]):
            assert not (loc/(step+".err")).read_bytes().strip()
            assert (loc/(step+".exit")).read_text().strip()=="0"
    assert "UI OK 17" in (root/"Show/ui.out").read_text()
    assert len(proof["seams"])==len(spec["seams"])
    assert proof["max_slip_mm"]<4 and proof["max_height_mm"]<4 and proof["false_double_mm"]>150
    assert proof["samples"]==sum(s["n"] for s in proof["clips"].values())
    movie=validate_movie(live/(key+".mp4"),folder/"film" if before else None)
    return dict(model=key,sha=proof["sha"],movie=movie,clips=len(proof["clips"]),seams=len(proof["seams"]),
           samples=proof["samples"],slip_mm=proof["max_slip_mm"],height_mm=proof["max_height_mm"],
           min_support=min(r["stance"] for r in proof["clips"].values()),
           max_key_mm=max(r["key_mm"] for r in proof["clips"].values()),
           max_key_deg=max(r["key_deg"] for r in proof["clips"].values()),
           max_bone_mm=max(r["bone_mm"] for r in proof["clips"].values()),checks=proof["checks"])

if __name__=="__main__":
    work,root=map(Path,sys.argv[1:3])
    before="--frames" in sys.argv
    items=[validate(root,work,key,rev,before) for key,rev in zip(("K03","K04"),sys.argv[3:5])]
    assert sum(x["clips"] for x in items)==17 and sum(x["seams"] for x in items)==43
    assert sum(x["samples"] for x in items)==4253
    assert "WEB_OK K04" in (root/"Show/qa/web.log").read_text(encoding="utf-8-sig")
    assert (root/"Косоходы.lnk").is_file()
    write(work/("frames.json" if before else "validated.json"),items)
    print("READBACK_OK",[(x["model"],x["samples"],x["movie"]["frames"]) for x in items])
