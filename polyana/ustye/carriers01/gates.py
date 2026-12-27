"""Independent measurements of the imported gates and clearance in a test lane."""
import numpy as np
from scipy.spatial.transform import Rotation

def bound(a,x):
    n=len(x["P"])
    lows=np.full((n,3),np.inf)
    highs=-lows.copy()
    yaw=Rotation.from_euler("z",x["path"][:,3,None]).as_matrix()
    planes=[]
    zmins=[]
    for j in range(1,len(a["names"])):
        xyz=a["verts"][a["owner"]==j]
        mat=x["mat"][:,j]
        v=xyz@mat[:,:3,:3].transpose(0,2,1)+mat[:,None,:3,3]
        if a["names"][j] in ("palm.R","palm.L"):
            # Caps, side facets and the joint all count. No interpolated bounding boxes.
            d=-v[:,:,0].max(1) if a["names"][j]=="palm.R" else v[:,:,0].min(1)
            planes.append(d)
            zmins.append(v[:,:,2].min(1))
        v=v@yaw.transpose(0,2,1)
        lows=np.minimum(lows,v.min(1))
        highs=np.maximum(highs,v.max(1))
    return np.stack(planes,1),np.stack(zmins,1),lows,highs

def gates(a,x,name,p):
    mode=name.split("_")[1]
    planes,bottom,lo,hi=bound(a,x)
    gap=planes.sum(1)
    wall=p["width_test"]*.5
    gauge=p["gauge"]
    side=np.stack([wall+lo[:,0],wall-hi[:,0]],1)
    turn=mode.startswith("Turn")
    # Local clearance centered at the stationary test site. Walking is a separate open-floor test.
    assert gap.min()>.008 and bottom.min()>.006 and x["low"].min()>=-.004
    result=dict(gap_m=[gap.min(),gap.max()],low_m=bottom.min(),side_m=side.min())
    if mode in ("Idle","Open","Close","Hold"):
        assert side.max()<gauge and side.min()>.002
        # A follow-up opening while facing ±90° must not drive the edge into the wall.
        room=min(wall+lo[:,1].min(),wall-hi[:,1].max())
        assert room>.002,(mode,room)
        result["after_turn_m"]=room
    if mode in ("Close","Open"):
        f=1 if mode=="Close" else -1
        seq=gap[::f]
        assert seq[0]>=gauge and seq[-1]<.08
        assert np.diff(seq).max()<.00015
        closed=planes[::f][-1]
        assert abs(closed[0]-closed[1])<.001
        ticks=[int(np.flatnonzero(v<.04)[0]) for v in planes[::f].T]
        assert abs(ticks[0]-ticks[1])<=1
        result.update(loss_of_gauge_s=np.where(gap<gauge)[0][0]/120 if f==1 else None,
                      free_s=np.where(gap>=gauge)[0][0]/120 if f==-1 else None,
                      half_sync_tick=abs(ticks[0]-ticks[1]),open_m=seq[0],locked_m=seq[-1])
    if turn or mode=="Hold":
        assert gap.max()<.08 and np.ptp(gap)<.001 and np.ptp(bottom,axis=0).max()<.001
    if turn:
        direction=1 if mode=="TurnL" else -1
        angle=direction*np.rad2deg(x["path"][:,3])
        assert abs(angle[-1]-90)<1.e-5 and (np.diff(angle)>0).all()
        assert side.min()>0 and side[0].max()<gauge
        # At a left turn, the creature faces +X and the straight free lane is on -X.
        k=0 if direction==1 else 1
        assert side[-1,k]>gauge and side[-1,1-k]<gauge
        ok=side[:,k]>=gauge
        first=len(ok)-int(np.cumprod(ok[::-1]).sum())
        result.update(lane_start=side[0],lane_end=side[-1],behind="−X" if k==0 else "+X",
                      clear_s=first/120,clear_deg=angle[first],detour_m=side[-1,k],
                      min_count=x["mask"].sum(1).min())
    return result

def description(s):
    if s=="Close":
        return ["Свести","Закрытие прохода","Кромки разнесены",[[6,"Корпус опускается перед смыканием"],
                [10,"Светлые края движутся навстречу"],[32,"Створки сведены. Остаётся узкая щель"]]]
    if s=="Hold":
        return ["Заслон","Удержание заслона","Обе плиты стоят перед мордой",[]]
    if s=="Open":
        return ["Развести","Раскрытие створок","Щель закрыта для прохода",[[5,"Плиты расходятся"],[37,"Возврат в стойку"]]]
    if s in ("TurnR","TurnL"):
        return ["Разворот "+("П" if s=="TurnR" else "Л"),"Поворот "+("вправо" if s=="TurnR" else "влево"),
            "Створки остаются сомкнутыми",[[6,"Четвёрки ног поочерёдно меняют опору"],[72,"Проверка обхода со стороны спины"],[144,"Поворот на 90° завершён"]]]
    raise ValueError(s)

def review_poses():
    return [("Idle",0),("Close",21),("Hold",18),("TurnR",72),("TurnR",144),("TurnL",144),("Open",28)]

def shots():
    return [("Idle",1,22,32,31),("StepR",1,32,21,34),("BrakeR",1,21,18,34),
            ("Close",2,18,-15,33),("Hold",1,-15,-19,23),("Open",1,-19,0,31),
            ("Close",1,0,0,52),("TurnR",1,0,0,52),("TurnL",1,0,0,52),
            ("StepL",1,23,37,32),("BrakeL",1,37,31,32)]

def lanes(folder):
    from evaluate import read,write
    info=read(folder/"motion.json")
    shape=dict(np.load(folder/"shape.npz"))
    wall=info["profile"]["width_test"]*.5
    output={}
    for name in info["clips"]:
        x=dict(np.load(folder/"trace"/(name+".npz")))
        gap,bottom,lo,hi=bound(shape,x)
        # Native view, then a linked 90° turn to the left or to the right.
        lanes=np.stack([wall+lo[:,0],wall-hi[:,0],wall-hi[:,1],wall+lo[:,1],
                        wall+lo[:,1],wall-hi[:,1],gap.sum(1)],1)
        output[name]=lanes.round(6)
    write(folder/"lanes.json",output)
if __name__=="__main__":
    from pathlib import Path
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    lanes(Path(sys.argv[1])/sys.argv[2]/sys.argv[3])
