from pathlib import Path
import collections,json,sys
def score(keys,predictions):
    data=json.loads(keys.read_text())
    act,axis=[s.replace(" ","") for s in predictions.read_text(encoding="utf-8-sig").strip().splitlines()]
    assert len(data)==len(act)==len(axis)==72
    count=collections.Counter()
    confusion=collections.Counter()
    for r,a,b in zip(data,act,axis):
        # Godot camera at 224 degrees sees the forward line down-left, exit down-right.
        x={"start":"S","stop":"T","prepare":"B"}[r["pose"]]
        y="D" if r["yaw"] in (224,44) else "A"
        for label in ["all",str(int(r["span"])),x,"mask" if r["silhouette"] else "warm" if r["torch"] else "day"]:
            count[label]+=1
            if a==x:count[label+"_action"]+=1
            if b==y:count[label+"_exit"]+=1
        confusion[x+a]+=1
    print(dict(count),dict(confusion))
    (keys.parent/"readability.json").write_text(json.dumps({"count":count,"confusion":confusion},indent=2))
if __name__=="__main__":score(*(Path(x) for x in sys.argv[1:]))
