"""Decode the actual delivery and compare the selected frames to fresh canvas stills."""
from pathlib import Path
import cv2 as cv
import numpy as np
import json
cv.setNumThreads(2)
root=Path(__file__).resolve().parents[1]
import sys
line='--line' in sys.argv
film=root/('Запястье.mp4' if line else 'Лапа.mp4')
cap=cv.VideoCapture(str(film))
assert cap.isOpened() and abs(cap.get(cv.CAP_PROP_FPS)-30)<.001
summary=json.loads((root/('review/line_film.json' if line else 'review/film.json')).read_text())
stills={0:'Угол12',180:'Верх12',252:'Локоть12',420:'Сравнение6',640:'Исходная12'} if line else {0:'Ракурс',119:'Профиль',258:'Целиком',687:'Левая'}
deltas={}
low=1e6
i=0
while True:
    ok,x=cap.read()
    if not ok:break
    assert x.shape==(1080,1920,3)
    for k in (0,960):
        # Exclude labels and timeline. Look for actual proxy shapes.
        core=x[246:800:4,k+60:k+900:4]
        keep=np.count_nonzero(core.mean(axis=2)>97)
        low=min(low,keep)
        assert keep>125,(i,k,keep)
    if i in stills:
        still=cv.imdecode(np.fromfile(root/(stills[i]+'.png'),np.uint8),1)
        mean=np.abs(still.astype(float)-x).mean()
        assert mean<4,(i,mean)
        deltas[i]=round(mean,3)
    i+=1
cap.release()
assert i==summary['frames']==(705 if line else 906) and len(deltas)==len(stills)
report=dict(decoded=i,selected_mae=deltas,minimum_bright_samples=int(low))
(root/('review/line_decode.json' if line else 'review/decode.json')).write_text(json.dumps(report,indent=2))
print(report)
