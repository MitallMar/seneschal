# pot_swing.py — заранее записанное качание котелка на цепи для роликов (09.12.2026). НЕ ДОДЕЛАНО, отложено.
# Состояние: запись работает (push3 — 16 с), bake и проверочный рендер не запускались. Качание гаснет за 4–5 с —
# и в рендере MRQ так же; проба с подшагами физики 1/120 (push4) прервана. Сейчас подвеска в режиме 'playback'
# (физика выключена, котелок просто висит). Вернуть физику: mode('physics').
# Физика (pot_rig.py) записывается один раз в режиме Simulate, толчок — импульсом по котелку; потом запись
# кладётся ключами в секвенцию, и в рендере качание каждый раз одинаковое (физика в рендере выключена).
#
#   record(name, seconds, push_at, push)  — Simulate, толчок (скорость котелка, см/с, мировые оси) всей подвеске как маятнику,
#                                            запись положений всех тел в координатах треноги → Saved/PotSwing/<name>.json
#   ВРЕМЯ — физическое, а не игровое: редактор в фоне тикает ~3 раза в секунду, игровое время уходит на 0,33 с за тик,
#   а физика за тик шагает не больше MaxPhysicsDeltaTime (1/30 с). Считаем t += min(dt, 1/30) — тогда запись верна
#   при любой частоте кадров редактора (по игровому времени качание вышло в 10 раз медленнее).
#   status()                               — идёт ли запись, сколько кадров
#   bake(name, seq)                        — секвенция с дорожками положения тел (30 к/с), качание с кадра 0;
#                                            в ролик вставляется подсеквенцией с нужного места
#   mode('playback' | 'physics')           — выключить физику тел для проигрывания записи / вернуть
#   test_shot(), go(tag)                   — проверочный план из глаз и рендер (уровень L_TerrainTest)
import json
import math
import os
import shutil

import unreal

BODIES = ['Pot_Seg%d' % i for i in range(5)] + ['Pot_Handle', 'Pot_Body']
MAX_PHYS_DT = unreal.get_default_object(unreal.PhysicsSettings).get_editor_property('max_physics_delta_time')
FRAME = 'Pot_Frame'
DATA = 'C:/Polyana/Unreal/Polyana/Saved/PotSwing'
SEQ = '/Game/Polyana/Cinematics/LS_GF_PotSwing'
TEST_SEQ = '/Game/Polyana/Cinematics/LS_GF_PotSwingTest'
LEVEL = '/Game/Polyana/Maps/L_TerrainTest'
OUT = 'C:/Polyana/Renders/PotSwing'
FPS = 30
_S = {'h': None}


def _eas():
    return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def _les():
    return unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def _actors():
    return {a.get_actor_label(): a for a in _eas().get_all_level_actors()}


def mode(m):
    """'physics' — тела симулируются (игра, запись); 'playback' — физика выключена, тела ведёт секвенция."""
    A = _actors()
    for k in BODIES:
        A[k].static_mesh_component.set_simulate_physics(m == 'physics')
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, False)
    return m


# ---------- запись ----------

def _push(acts, v):
    """Толчок всей подвеске как маятнику: котелок получает скорость v (см/с), остальные тела — по жёсткому повороту
    вокруг точки подвеса. Толчок одного котелка раскачивал изгибы цепи и петли, качание гасло за 4 с."""
    import pot_rig
    A = acts[FRAME].get_actor_transform().transform_location(unreal.Vector(0, 0, pot_rig.SEG_Z[0]))
    a = (A.x, A.y, A.z)
    def com(k):
        c = acts[k].static_mesh_component.get_center_of_mass('')
        return (c.x - a[0], c.y - a[1], c.z - a[2])
    def cross(u, w):
        return (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
    r = com('Pot_Body')
    rr = sum(x * x for x in r)
    om = tuple(x / rr for x in cross(r, v))            # ω ⟂ r, ω × r = v (для горизонтального v)
    for k in BODIES:
        c = acts[k].static_mesh_component
        vi = cross(om, com(k))
        c.set_physics_linear_velocity(unreal.Vector(*vi), True, '')
        c.set_physics_angular_velocity_in_radians(unreal.Vector(*om), True, '')
    return om


def record(name='push1', seconds=14.0, push_at=1.0, push=(-34.6, 5.1, 0.0)):
    if _S.get('h'):
        return 'busy'
    mode('physics')
    _S.update(name=name, seconds=seconds, push_at=push_at, push=list(push), rows=[], pushed=False, push_t=None,
              acts=None, done=False, err=None, ended=False, gt=None, tp=0.0, ticks=0)
    _les().editor_play_simulate()
    _S['h'] = unreal.register_slate_post_tick_callback(_tick)
    return 'started'


def status():
    return dict(running=bool(_S.get('h')), done=_S.get('done'), rows=len(_S.get('rows') or []),
                t=round(_S['rows'][-1][0], 2) if _S.get('rows') else None, err=_S.get('err'), push_t=_S.get('push_t'))


def _tick(dt):
    try:
        if _S.get('ended'):
            return
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            return
        if _S['acts'] is None:
            acts = {}
            for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.StaticMeshActor):
                lb = a.get_actor_label()
                if lb in BODIES or lb == FRAME:
                    acts[lb] = a
            if len(acts) < len(BODIES) + 1:
                return
            _S['acts'] = acts
        acts = _S['acts']
        gt = unreal.GameplayStatics.get_time_seconds(w)
        if _S['gt'] is not None and gt <= _S['gt']:
            return                                  # мир не тикал
        if _S['gt'] is not None:
            _S['tp'] += min(unreal.GameplayStatics.get_world_delta_seconds(w), MAX_PHYS_DT)
        _S['gt'] = gt; _S['ticks'] += 1
        t = _S['tp']
        if not _S['pushed'] and t >= _S['push_at']:
            _S['omega'] = _push(acts, _S['push'])
            _S['pushed'] = True; _S['push_t'] = t
        inv = unreal.MathLibrary.invert_transform(acts[FRAME].get_actor_transform())
        row = [t]
        for k in BODIES:
            L = unreal.MathLibrary.compose_transforms(acts[k].get_actor_transform(), inv)
            p, q = L.translation, L.rotation
            row += [p.x, p.y, p.z, q.x, q.y, q.z, q.w]
        _S['rows'].append(row)
        if t >= _S['seconds']:
            _end()
    except Exception as e:
        _S['err'] = repr(e)
        _end()


def _end():
    _S['ended'] = True
    _S['acts'] = None
    try:
        _les().editor_request_end_play()
    except Exception:
        pass
    if _S.get('h'):
        unreal.unregister_slate_post_tick_callback(_S['h'])
        _S['h'] = None
    os.makedirs(DATA, exist_ok=True)
    with open(DATA + '/' + _S['name'] + '.json', 'w') as f:
        json.dump(dict(name=_S['name'], bodies=BODIES, push=_S['push'], push_t=_S['push_t'], omega=_S.get('omega'),
                       rows=_S['rows']), f)
    _S['done'] = True


# ---------- запекание в секвенцию ----------

def _slerp(a, b, u):
    d = sum(x * y for x, y in zip(a, b))
    if d < 0:
        b = [-x for x in b]; d = -d
    if d > 0.9995:
        r = [x + (y - x) * u for x, y in zip(a, b)]
    else:
        th = math.acos(d); s = math.sin(th)
        r = [(math.sin((1 - u) * th) * x + math.sin(u * th) * y) / s for x, y in zip(a, b)]
    n = math.sqrt(sum(x * x for x in r))
    return [x / n for x in r]


def _sample(rows, t, i):
    """Положение и кватернион тела i в момент t (линейно между записанными кадрами)."""
    lo, hi = 0, len(rows) - 1
    if t <= rows[0][0]:
        r = rows[0]; o = 1 + 7 * i
        return r[o:o + 3], r[o + 3:o + 7]
    if t >= rows[-1][0]:
        r = rows[-1]; o = 1 + 7 * i
        return r[o:o + 3], r[o + 3:o + 7]
    while hi - lo > 1:
        m = (lo + hi) // 2
        if rows[m][0] <= t:
            lo = m
        else:
            hi = m
    a, b = rows[lo], rows[hi]
    u = (t - a[0]) / (b[0] - a[0])
    o = 1 + 7 * i
    p = [x + (y - x) * u for x, y in zip(a[o:o + 3], b[o:o + 3])]
    return p, _slerp(a[o + 3:o + 7], b[o + 3:o + 7], u)


def _unwind(v, prev):
    if prev is None:
        return v
    while v - prev > 180:
        v -= 360
    while v - prev < -180:
        v += 360
    return v


def bake(name='push1', seq=SEQ, seconds=None):
    d = json.load(open(DATA + '/' + name + '.json'))
    rows = d['rows']
    dur = seconds or rows[-1][0]
    n = int(dur * FPS)
    A = _actors()
    F = A[FRAME].get_actor_transform()
    lib = unreal.EditorAssetLibrary
    if lib.does_asset_exist(seq):
        lib.delete_asset(seq)
    s = unreal.AssetToolsHelpers.get_asset_tools().create_asset(seq.split('/')[-1], seq.rsplit('/', 1)[0],
                                                                 unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
    s.set_display_rate(unreal.FrameRate(FPS, 1)); s.set_playback_start(0); s.set_playback_end(n)
    lin = unreal.MovieSceneKeyInterpolation.LINEAR
    for i, k in enumerate(BODIES):
        b = s.add_possessable(A[k])
        tr = b.add_track(unreal.MovieScene3DTransformTrack)
        sec = tr.add_section(); sec.set_range(0, n)
        ch = {str(c.channel_name): c for c in sec.get_all_channels()}
        prev = [None, None, None]
        for f in range(n + 1):
            p, q = _sample(rows, f / FPS, i)
            L = unreal.Transform()
            L.translation = unreal.Vector(*p)
            L.rotation = unreal.Quat(*q)
            W = unreal.MathLibrary.compose_transforms(L, F)
            r = W.rotation.rotator()
            vals = [_unwind(r.roll, prev[0]), _unwind(r.pitch, prev[1]), _unwind(r.yaw, prev[2])]
            prev = vals
            fn = unreal.FrameNumber(f)
            ch['Location.X'].add_key(fn, W.translation.x, 0.0, unreal.SequenceTimeUnit.DISPLAY_RATE, lin)
            ch['Location.Y'].add_key(fn, W.translation.y, 0.0, unreal.SequenceTimeUnit.DISPLAY_RATE, lin)
            ch['Location.Z'].add_key(fn, W.translation.z, 0.0, unreal.SequenceTimeUnit.DISPLAY_RATE, lin)
            ch['Rotation.X'].add_key(fn, vals[0], 0.0, unreal.SequenceTimeUnit.DISPLAY_RATE, lin)
            ch['Rotation.Y'].add_key(fn, vals[1], 0.0, unreal.SequenceTimeUnit.DISPLAY_RATE, lin)
            ch['Rotation.Z'].add_key(fn, vals[2], 0.0, unreal.SequenceTimeUnit.DISPLAY_RATE, lin)
        for c in ('Scale.X', 'Scale.Y', 'Scale.Z'):
            ch[c].add_key(unreal.FrameNumber(0), 1.0, 0.0, unreal.SequenceTimeUnit.DISPLAY_RATE, lin)
    lib.save_loaded_asset(s, False)
    return dict(frames=n, push_frame=round(d['push_t'] * FPS, 1), samples=len(rows))


# ---------- проверка ----------

def test_shot(swing_seq=SEQ, start_swing=0, frames=150, cam=(80.0, 665.0, 138.0), target=(-4.0, 484.0, 25.0),
              focal=35.0):
    """План «из глаз»: стоим со стороны болота, смотрим на котелок, за ним шатёр. Качание — подсеквенцией."""
    lib = unreal.EditorAssetLibrary
    A = _actors()
    if 'Cine_GF_PotEye' in A:
        _eas().destroy_actor(A['Cine_GF_PotEye'])
    p = unreal.Vector(*cam); t = unreal.Vector(*target); dv = t - p
    c = _eas().spawn_actor_from_class(unreal.CineCameraActor, p, unreal.Rotator(
        roll=0, pitch=math.degrees(math.atan2(dv.z, math.hypot(dv.x, dv.y))), yaw=math.degrees(math.atan2(dv.y, dv.x))))
    c.set_actor_label('Cine_GF_PotEye'); c.set_folder_path('_Cine')
    cc = c.get_cine_camera_component()
    cc.set_editor_property('current_focal_length', focal)
    fs = cc.get_editor_property('focus_settings')
    fs.set_editor_property('focus_method', unreal.CameraFocusMethod.MANUAL)
    fs.set_editor_property('manual_focus_distance', dv.length())
    cc.set_editor_property('focus_settings', fs)
    cc.set_editor_property('current_aperture', 5.6)
    if lib.does_asset_exist(TEST_SEQ):
        lib.delete_asset(TEST_SEQ)
    s = unreal.AssetToolsHelpers.get_asset_tools().create_asset(TEST_SEQ.split('/')[-1], TEST_SEQ.rsplit('/', 1)[0],
                                                                 unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
    s.set_display_rate(unreal.FrameRate(FPS, 1)); s.set_playback_start(0); s.set_playback_end(frames)
    b = s.add_possessable(c)
    cut = s.add_track(unreal.MovieSceneCameraCutTrack)
    cs = cut.add_section(); cs.set_range(0, frames); cs.set_camera_binding_id(s.get_binding_id(b))
    sub = s.add_track(unreal.MovieSceneSubTrack)
    ss = sub.add_section(); ss.set_sequence(unreal.load_asset(swing_seq)); ss.set_range(start_swing, frames)
    lib.save_loaded_asset(s, False)


def go(tag, frames=None, w=1280, h=720):
    import luzhok_render as R
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    d = OUT + '/' + tag
    if os.path.isdir(d):
        shutil.rmtree(d, ignore_errors=True)
    return R.render(TEST_SEQ, d, w, h, temporal=2, warmup=150, mp4=True, png=True, level=LEVEL)
