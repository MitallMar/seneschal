"""One-to-one QA crops at native game distance. No scaling, annotation, or exposure change."""
from pathlib import Path
import cv2,numpy as np,json,sys
def sheet(folder):
    spec=json.loads((folder/"field/show.json").read_text())
    rows=[]
    for j in spec["jobs"]:
        if j["yaw"]==0 and j["span"]==16 and j["light"]==0:
            label=j["clip"].split("_")[1]
            frame=j["tick"]//4
            row=[]
            for light,yaw,span in ((0,0,16),(2,90,16),(1,270,16),(0,180,32),(2,0,32)):
                img=cv2.imread(str(folder/"field"/f"{label}-{frame}-{yaw}-{light}-{span}.png"))
                assert img.shape==(1080,1920,3)
                cx=960
                half=191 if span==16 else 119
                row.append(img[414:666,cx-half:cx+half])
            rows.append(np.hstack(row))
    assert cv2.imwrite(str(folder/"distance.png"),np.vstack(rows))
    print("SHEET",len(rows))
if __name__=="__main__":
    sheet(Path(sys.argv[1])/sys.argv[2]/sys.argv[3])
