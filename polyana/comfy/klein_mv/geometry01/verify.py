"""Independent checks for the 15-sheet trial, including threshold sensitivity."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
from PIL import Image
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import geometry as geo

def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))

def fixtures(p):
    o=read(p)["objects"]
    assert len(o)==13
    for k in ("exact","dust","paint"):
        assert not o[k]["warnings"]
        assert abs(o[k]["dimensions"]["depth_to_width_height_normalized"]-58/152)<1e-6
        assert all(o[k]["panels"][s]["major_hole_count"]==1 for s in "FLBR")
    for k,code in {"plug":"HOLE_TOPOLOGY_MISMATCH","copied_front":"SILHOUETTE_MISMATCH",
        "slide":"HORIZONTAL_PLACEMENT_MISMATCH","scale":"HEIGHT_SCALE_MISMATCH",
        "side_pair_low":"CROSS_VERTICAL_OFFSET","side_pair_scale":"CROSS_HEIGHT_MISMATCH",
        "touch":"CLIPPED_SILHOUETTE","thin_line":"INSUFFICIENT_HEIGHT","empty":"EMPTY_VIEW"}.items():
        assert code in o[k]["warning_codes"],k
    assert o["side_pair_low"]["dimensions"]["profile_center_dy_px"]==72
    assert o["slide"]["pairs"]["LR"]["placement"]["center_dx_px"]==-128
    assert o["slide"]["pairs"]["LR"]["shape"]["silhouette_iou"]==1
    for k in ("touch","thin_line","empty"):
        assert o[k]["analysis_status"]=="uncertain"
    for s in "LR":
        assert o["joined_fork"]["profile_structure"][s]["longest_open_split_rows"]==452
        assert o["joined_fork"]["profile_structure"][s]["persistent_open_split"]
        assert not o["exact"]["profile_structure"][s]["persistent_open_split"]
    assert o["joined_fork"]["profile_structure"]["gap_branch_or_opening_present"]
    for bad in [{"version":True},{"version":1,"defaults":{"max_height_rel_diff":-1}},
                {"version":1,"defaults":{"min_depth_width_ratio":0.8},"objects":{"x":{"max_depth_width_ratio":0.4}}}]:
        try: geo.validate_rules(bad)
        except ValueError: pass
        else: raise AssertionError("invalid rule passed")
    print("13 synthetic controls and 3 invalid rules verified")

def measure(root):
    results=read(root/"checked/results.json")
    manifest=read(root/"manifest.json")
    data=results["objects"]
    assert set(manifest)==set(data) and len(data)==15
    old=read(root/"replay.json")["objects"]
    rules=read(here/"rules.json")["objects"]
    assert rules=={key:{a.replace("depth_over_width","depth_width_ratio"):b for a,b in v.items() if a!="items"}
                   for v in read(here/"hypotheses.json")["profiles"].values() for key in v["items"]}
    assert {k for k in data if data[k]["rules"]["summary"]["fail"]}=={"pin","prong"}
    summary={}
    for k,o in data.items():
        p=root/"sheets"/(k+".png")
        assert hashlib.sha256(p.read_bytes()).hexdigest()==manifest[k]["sha256"]
        assert o["analysis_status"]=="measured"
        assert o["warnings"]==old[k]["warnings"]
        assert o["pairs"]==old[k]["pairs"]
        # Independently derive raw extents from line occupancy, without the component code.
        with Image.open(p) as im:
            a=np.asarray(im).max(axis=2).reshape(2,1024,2,1024).transpose(0,2,1,3).reshape(4,1024,1024)
        ratios=[]
        for threshold in (4,8,16):
            mask=a>=threshold
            widths=[np.ptp(np.flatnonzero(m.any(axis=0)))+1 for m in mask]
            heights=[np.ptp(np.flatnonzero(m.any(axis=1)))+1 for m in mask]
            aspect=np.array(widths)/heights
            ratios.append(round(float((aspect[1]+aspect[3])/(aspect[0]+aspect[2])),4))
        d=o["dimensions"]
        value=d["depth_to_width_height_normalized"]
        assert abs(value-ratios[1])<.01,(k,ratios,value)
        summary[k]={"depth_width":value,"raw_at_4_8_16":ratios,
                    "profile_open_split":[o["profile_structure"][s]["open_split_height_fraction"] for s in "LR"],
                    "warnings":[w["pair"]+" "+w["code"] for w in o["warnings"]],
                    "rule_alert":bool(o["rules"]["summary"]["fail"])}
        print(k,ratios,summary[k]["rule_alert"])
    return summary

if __name__=="__main__":
    root=Path(sys.argv[1])
    fixtures(root/"checked/fixtures.json")
    summary=measure(root)
    if "--save" in sys.argv:
        p=here/"summary.json"
        if p.exists(): assert read(p)==summary
        else: p.write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
