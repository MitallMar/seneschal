"""One continuous 24 s move. All poses are sampled from C2 cubic splines.
+Y forward, Z up. Last three entries are yaw from +Y, pitch, and vertical field of view."""
from pathlib import Path
import numpy as np,sys,json
from scipy.interpolate import CubicSpline
R,W=map(Path,sys.argv[1:3])
out=W/'film'
out.mkdir(parents=True,exist_ok=True)
keys=np.array([
 [0, 1.49,-3.38,1.43, -8.13,3.8,45.3],
 [2.4,1.56,-1.72,2.21,-7.16,2.15,45.5],
 [5,2.34,1.15,4.93,-8.12,-6.8,47.5],
 [8,3.89,5.71,8.29,-15.71,-16.7,51.8],
 [10.8,4.12,9.98,9.98,-21.75,-23.3,55.55],
 [13.7,2.58,14.22,8.27,-16.31,-32.5,55.4],
 [16.4,.155,17.74,5.85,-5.51,-29.95,56.3],
 [18.1,-1.29,20.06,5.43,6.52,-14.42,56.8],
 [20.6,-2.14,23.31,5.44,17.3,.15,54.1],
 [23.9,-1.61,25.65,5.03,20.4,9.3,50.75],
 [24,-1.61,25.65,5.03,20.4,9.3,50.75]
])
curve=CubicSpline(keys[:,0],keys[:,1:],bc_type=((1,[.051,.406,.19,-.12,-.14,.026]),(1,[0]*6)))
def samples(ts):
    return curve(ts).round(7).tolist()
poses=curve(np.arange(1440)/60)
speed=np.linalg.norm(curve(np.arange(1440)/60,1)[:,:3],axis=1)
assert np.all(np.isfinite(poses))
print('Velocity',speed.min(),speed.max(),'max angular speed',np.max(np.abs(curve(np.arange(1440)/60,1)[:,3:5]),axis=0))
(out/'flight.json').write_text(json.dumps(samples(np.arange(1440)/60),separators=(',',':')))
