import json, math, numpy as np
fr = json.load(open('/mnt/user-data/uploads/Export/_scripts/flight_frames_0-450.json'))
H = math.tan(math.atan(11.88/24)); V = math.tan(math.atan(6.6825/24))
def basis(f):
    p, y = math.radians(f['pitch']), math.radians(f['yaw'])
    F = np.array([math.cos(p)*math.cos(y), math.cos(p)*math.sin(y), math.sin(p)])
    R = np.array([-math.sin(y), math.cos(y), 0.0])
    U = np.cross(R, F)   # Unreal левосторонняя: проверим знак по z
    if U[2] < 0: U = -U
    return np.array([f['x'], f['y'], f['z']]), F, R, U
def world(fi, sx, sy, D):
    C, F, R, U = basis(fr[fi]); d = F + R*sx*H + U*sy*V
    return C + d/np.linalg.norm(d)*D
def screen(fi, P):
    C, F, R, U = basis(fr[fi]); v = P - C
    z = v @ F
    return (v @ R)/z/H, (v @ U)/z/V, np.linalg.norm(v)
best = None
for Db in np.arange(8000, 30001, 1000):
    Pa = world(30, -0.55, 0.42, 20000.0); Pb = world(270, 0.6, 0.38, Db)
    sp = np.linalg.norm(Pb - Pa)/8.0/100
    print(Db/100, 'speed m/s', round(sp,1), 'climb', round((Pb-Pa)[2]/800,1))
Pa = world(30, -0.55, 0.42, 20000.0); Pb = world(270, 0.6, 0.38, 12000.0)
v = (Pb - Pa)/240.0
P0 = Pa - v*30; P1 = Pa + v*(420-30)
for fi in range(0, 450, 30):
    P = P0 + v*fi
    sx, sy, d = screen(fi, P)
    print(fi, round(sx,2), round(sy,2), round(d/100), 'px wingspan@1920', round(200/d/H*960,1))
print('P0', P0.round(), 'P1(420)', P1.round(), 'yaw', math.degrees(math.atan2(v[1], v[0])), 'pitch', math.degrees(math.atan2(v[2], np.hypot(v[0],v[1]))))
