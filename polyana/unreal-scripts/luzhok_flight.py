
# Пролёт по поляне с крупным планом штандарта в конце.
import unreal, math
SRC = '/Game/Polyana/Cinematics/LS_Luzhok_Standard'
DST = '/Game/Polyana/Cinematics/LS_Luzhok_Flight'
SX, SY = 118.0, -118.0
END = 600
# (кадр, угол от штандарта °, дистанция см, высота камеры, высота цели, сдвиг цели вбок)
KEYS = [(0,  -40, 1150,  50,  95, 0),
        (150, -28,  850,  65, 140, 0),
        (300, -12,  540, 110, 172, 0),
        (420,   5,  380, 165, 200, 0),
        (510,  13,  310, 185, 212, 0),
        (600,  18,  255, 195, 218, 0)]

def cam(k):
    f, ang, d, z, tz, sh = k
    a = math.radians(ang)
    x, y = SX + d*math.cos(a), SY + d*math.sin(a)
    tx, ty = SX - sh*math.sin(a), SY + sh*math.cos(a)
    dx, dy, dz = tx-x, ty-y, tz-z
    yaw = math.degrees(math.atan2(dy, dx))
    pitch = math.degrees(math.atan2(dz, math.hypot(dx, dy)))
    return f, (x, y, z), pitch, yaw

def build():
    EAL = unreal.EditorAssetLibrary
    if not EAL.does_asset_exist(DST):
        EAL.duplicate_asset(SRC, DST)
    seq = unreal.load_asset(DST)
    seq.set_playback_start(0); seq.set_playback_end(END)
    for t in seq.get_tracks():
        for s in t.get_sections():
            s.set_range(0, END)
    tr = None
    for b in seq.get_bindings():
        for t in b.get_tracks():
            if isinstance(t, unreal.MovieScene3DTransformTrack): tr = t
    sec = tr.get_sections()[0]; sec.set_range(0, END)
    ch = sec.get_all_channels()
    for c in ch[:6]:
        for k in list(c.get_keys()): c.remove_key(k)
    prev = None
    for k in KEYS:
        f, (x, y, z), pitch, yaw = cam(k)
        if prev is not None:
            while yaw - prev > 180: yaw -= 360
            while yaw - prev < -180: yaw += 360
        prev = yaw
        fn = unreal.FrameNumber(f)
        for c, v in zip(ch[:6], (x, y, z, 0.0, pitch, yaw)):
            c.add_key(fn, v, interpolation=unreal.MovieSceneKeyInterpolation.AUTO)
    EAL.save_asset(DST, only_if_is_dirty=False)
    return [cam(k) for k in KEYS]
