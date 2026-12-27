"""Final readback without learning or running the game. Compare before publication."""
from pathlib import Path
import sys
import csv
import subprocess
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import keys,csvwrite
from import04 import *
from finish import delivery

def rows(f):
    with f.open(encoding="utf-8") as file:
        return list(csv.DictReader(file))

def events(rec):
    return {(name,i) for name,points in rec["pairs"].items() for i,count in points if count}

def status(folder,steps):
    for name in steps:
        assert (folder/(name+".exit")).read_text().strip()=="0"
        assert not (folder/(name+".err")).read_bytes().strip()
        log=(folder/(name+".out")).read_text(encoding="utf-8")
        assert "Godot Engine v4.8." in log and "ERROR:" not in log and "SCRIPT ERROR" not in log

def run(base):
    rec=read(base/"network/lock.json")
    assert digest(base/"network/reader.pt")==rec["sha"]==read(base/"adapt/tune.json")["parent"]
    assert rec["marks"]==MARKS and rec["profile"]==digest(HERE/"crab.py")
    assert rec["code"]==digest(HERE/"reader.py") and rec["accepted"]==digest(base/"logs/guard.json")
    assert digest(base/"adapt/decoder.pt")==read(base/"adapt/tune.json")["sha"]
    for k in FORMS:
        sel=read(base/"source"/k/"selection.json")
        for spec in sel["files"]:
            slot(base,k,spec["slot"])
    for part in ("train","valid","check"):
        folder=base/"corpus"/part
        info=read(folder/"info.json")
        assert all(h==digest(folder/f) for f,h in info["sha"].items())
        assert digest(folder/"poses.npz")==read(folder/"input.json")["poses"]
    frozen=keys(base)
    book=read(base/"films/index.json")["cases"]
    assert len(book)==10
    for tag,rec0 in frozen.items():
        spec=book[tag]
        assert spec["profile"]==rec0["asset"]
        for size in ("448","365"):
            f=f"{tag}-{size}.npz"
            assert digest(base/"films"/f)==spec["panels"][size]
            a=load(base/"observed"/f)
            assert a["reader"]==rec["sha"] and a["film"]==spec["panels"][size]
        if rec0["asset"]=="K01" and rec0["clip"].startswith("F01"):
            other,=[k for k,item in frozen.items() if item["asset"]=="F01" and item["clip"]==rec0["clip"]]
            for size in ("448","365"):
                x,y=[load(base/"films"/f"{t}-{size}.npz")["bgr"] for t in (tag,other)]
                assert np.array_equal(x,y)
    for work in ("engine","verified","probe/godot","probe/bad","wan/five/engine"):
        status(base/work,["import","preserve","measure"]+(["locked"] if work in ("engine","verified") else []))
    src=base/"metrics"
    final=src/"final"
    tests=read(base/"probe/bad/result.json")
    assert tests["Sunk"]["sink"]>15 and tests["Roll"]["vertex"]>24 and tests["Roll"]["centre"]<.01
    before=rows(src/"godot.csv")
    after=rows(final/"godot.csv")
    assert len(before)==74 and sum(int(a["n"]) for a in before)==9566
    assert len(after)==13 and sum(int(a["n"]) for a in after)==1681
    assert len(rows(final/"seams.csv"))==12 and all(a["ok"]=="1" for a in rows(final/"seams.csv"))
    assert all(a["draft"]==a["contact_ok"]=="1" for a in after)
    assert all(int(a["valid"])==0 or float(a["dt"])<=2 for a in rows(final/"events.csv"))
    old=read(src/"overlap.json")
    new=read(final/"overlap.json")
    assert len(old)==74 and len(new)==13
    proof={}
    for variant,key,curves,_ in delivery(base):
        id=variant+"_"+key
        f=base/variant.capitalize()/(key+".glb")
        assert digest(f)==digest(base/"verified/stage"/(id+".glb"))==read(f.with_suffix(".json"))["sha"]
        validate(f,Rig(base,key),curves)
        proof[f.relative_to(base).as_posix()]=digest(f)
        for label in curves:
            a=new[id+"_"+label]
            b=old["original_"+key+"_"+label]
            assert a["frames"]==b["frames"] and events(a)==events(b)
    assert digest(base/"Gesture/F01.glb")==digest(base/"wan/five/engine/stage/Five.glb")
    assert all(not x["pairs"] for x in read(base/"wan/five/contact.json").values())
    for k,v in read(base/"wan/five/score.json").items():
        assert v["godot"]["n"]==241 and v["godot"]["floor"]>=-4 and v["godot"]["slip"]<4
    for name in ["Gesture/F01.glb","Transfer/F03.glb","Косоходы.mp4"]:
        proof[name]=digest(base/name)
    # Check visibility percentages from counts rather than trusting printed percentages.
    vision=[]
    for label,folder in (("base",src),("adapt",base/"adapt")):
        for x in rows(folder/"points.csv"):
            if x["mode"]=="trio" and x["key"]==x["clip"][:3] and x["group"] in ("legs","right","working","all"):
                vision.append(dict(reader=label,**x))
    csvwrite(src/"VISION.csv",vision)
    for group in ("locked-compare","locked-final"):
        frames=read(base/"field"/(group+".json"))
        assert len(frames)==120
        ca=read(base/"field/locked-shots.json.cameras")
        ca.update(read(base/"field/locked-after.json.cameras"))
        assert len(ca)==360
        for row in frames:
            f=row["file"]
            dst=f.replace("original","final" if group=="locked-final" else "capture")
            assert ca[f]==ca[dst]
            a,b=[cv2.imread(str(base/"field/frames"/n)) for n in (f,dst)]
            assert a.shape==b.shape==(360,640,3)
            assert int((np.max(abs(a.astype(int)-b.astype(int)),axis=2)>8).sum())==row["changed"]
    video=rows(base/"wan/results.csv")
    assert len(video)==16
    for tag in ("main","anchor","repeat","codec"):
        folder=base/"wan/runs"/tag
        report=read(folder/"metrics.json")
        assert report["events"][-1]["tag"]=="finished"
        assert all(digest(folder/(k+".npz"))==h for k,h in report["files"].items())
        assert all(digest(base/"wan/guide"/(k+".npz"))==h for k,h in report["inputs"].items())
    stream=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",
                                             str(base/"Косоходы.mp4")]))["streams"]
    v,=stream
    assert v["codec_name"]=="h264" and v["width"]==1600 and v["height"]==900 and v["nb_frames"]=="1094"
    assert all(digest(HERE/f)==digest(base/f) for f in ("display.js","viewer.css","index.html"))
    assert all((base/"view"/f).is_file() for f in ("data.js","eyes.js","videos.js","field.js","F01.js","F03.js","K01.js"))
    cols=("key clip method n key95 between95 p95 deg50 deg95 deg_max feet95 palmR fingerR palmL fingerL "
          "mesh_max mesh_bone mesh_at slip_world floor_world contact_ok draft").split()
    csvwrite(src/"RESULTS.csv",[{k:x[k] for k in cols} for x in before+after])
    write(base/"verified.json",dict(files=proof,clips=len(after),seams=12,read=rec["sha"],movie=v["nb_frames"]))
    print("VALIDATED",len(before),len(after),len(new),"contacts",len(vision),"vision rows",len(video),"video cases")
if __name__=="__main__":
    run(Path(sys.argv[1]))
