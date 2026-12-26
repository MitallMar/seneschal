"""Check every encoded video frame and compare a fixed sample with rendered frames."""
from pathlib import Path
import cv2,numpy as np,sys,json,hashlib
cv2.setNumThreads(2)
def inspect(folder,source):
    stats={}
    for entry in json.loads((folder/"info.json").read_text(encoding="utf-8-sig")):
        name=entry["film"]
        path=folder/(name+".mp4")
        assert hashlib.sha256(path.read_bytes()).hexdigest().lower()==entry["sha256"].lower()
        stream=cv2.VideoCapture(str(path))
        assert abs(stream.get(cv2.CAP_PROP_FPS)-60)<.01
        total=0
        jumps=[]
        last=None
        lowest=1e9
        differences=[]
        shots=entry["chapters"]
        cuts={s[0] for s in shots}
        worst=0
        while True:
            ok,frame=stream.read()
            if not ok:break
            assert frame.shape==(1080,1920,3)
            thumb=cv2.resize(frame,(240,135),interpolation=cv2.INTER_AREA).astype(np.int16)
            assert thumb.std()>6
            if last is not None and total not in cuts:
                jumps.append((float(np.abs(thumb-last).mean()),total))
            if total%59==0 or total in cuts:
                p=source/name/("%05d.jpg"%total)
                rgb=cv2.imread(str(p),cv2.IMREAD_COLOR)
                err=float(cv2.absdiff(rgb,frame).mean())
                differences.append(err)
            last=thumb
            total+=1
        stream.release()
        assert total==int(entry["stream"]["nb_read_frames"])
        assert max(differences)<9
        stats[name]=dict(frames=total,checks=len(differences),max_mae=round(max(differences),4),max_change=max(jumps),static=sum(diff<.004 for diff,i in jumps))
        print(name,stats[name])
    (folder/"decoded.json").write_text(json.dumps(stats,indent=2))
if __name__=="__main__":inspect(Path(sys.argv[1]),Path(sys.argv[2]))
