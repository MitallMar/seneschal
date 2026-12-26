"""Compare every staged image against its decoded, ordered frame before disposal."""
from pathlib import Path
import cv2, json, numpy as np, sys
cv2.setNumThreads(2)
folder,video,out=map(Path,sys.argv[1:])
manifest=json.loads((folder/'shots.json').read_text())
assert not manifest['proof'] and not manifest['errors']
paths=sorted((folder/'frames').iterdir())
assert len(paths)==manifest['frames']==sum(s[2] for s in manifest['shots'])
cap=cv2.VideoCapture(str(video))
assert cap.isOpened() and abs(cap.get(cv2.CAP_PROP_FPS)-60)<.01
result=[]
for i,p in enumerate(paths):
    assert p.name==f'{i:05d}.jpg' and not p.is_symlink() and p.is_file()
    im=cv2.imdecode(np.fromfile(p,np.uint8),cv2.IMREAD_COLOR)
    ok,decoded=cap.read()
    assert ok and im.shape==decoded.shape==(1080,1920,3)
    a,b=[cv2.resize(x,(192,108),interpolation=cv2.INTER_AREA).astype(np.int16) for x in (im,decoded)]
    err=float(np.abs(a-b).mean())
    result.append(err)
    assert err<4 and a.std()>6,(i,err)
assert not cap.read()[0]
cap.release()
report=dict(frames=len(paths),size=sum(p.stat().st_size for p in paths),mae=float(np.mean(result)),worst=int(np.argmax(result)),max_mae=max(result))
print(report)
out.write_text(json.dumps(report,indent=2))
