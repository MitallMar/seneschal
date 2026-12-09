# gf_wind_test.py — проба силы ветра (09.12.2026): неподвижная камера на нашем берегу смотрит на рогоз,
# траву у воды, болото и деревья дальнего берега. Три уровня ветра по 5 с — пользователь выбирает, какой ставить везде.
#
#   import gf_wind_test as WT
#   WT.setup()          — камера Cine_GF_WindTest + секвенция LS_GF_WindTest (150 кадров, дорожка ветра трав)
#   WT.run(0)           — уровень 0 → рендер 960×540 в C:/Polyana/Renders/WindTest/L0 ; затем run(1), run(2)
#                         (по одному: рендер асинхронный, следующий — когда luzhok_render.busy() == False)
#   WT.apply(i)         — поставить уровень i в сцену (GF_Wind) и в LS_GF_Flight (дорожка трав)
#   WT.restore()        — вернуть уровень, который был до пробы
import unreal

SEQ = '/Game/Polyana/Cinematics/LS_GF_WindTest'
CAM = 'Cine_GF_WindTest'
LEVEL = '/Game/Polyana/Maps/L_TerrainTest'
MPC = '/Game/Fab/MaterialParameterCollection/QMPC_GlobalFoliageActor'
OUT = 'C:/Polyana/Renders/WindTest'
FRAMES = 150
# (сила, скорость, порыв мин, порыв макс) GF_Wind; сила травы Megascans (по умолчанию 2); скорость травы;
# tree — скорость ветра деревьев PVE (Dynamic Wind), м/с: DynamicWind.OverrideSpeed (-1 = как есть, по умолчанию 5).
# GF_Wind на Dynamic Wind НЕ действует (проба 09.12: кроны одинаковы при силе 1.0 и 1.8).
LEVELS = [
    dict(name='сейчас', strength=1.0, speed=0.7, gmin=0.25, gmax=0.8, plants=6.0, pspeed=0.7, tree=-1),
    dict(name='сильнее', strength=1.4, speed=0.85, gmin=0.35, gmax=1.0, plants=8.0, pspeed=0.8, tree=7.5),
    dict(name='заметно сильнее', strength=1.8, speed=1.0, gmin=0.45, gmax=1.2, plants=10.0, pspeed=0.9, tree=10.0),
]
CAM_XY, CAM_YAW, CAM_PITCH, CAM_FOCAL = (400.0, 1150.0), 70.0, -6.0, 28.0
_saved = {}


def _wind():
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_actor_label() == 'GF_Wind':
            return a, a.get_component_by_class(unreal.WindDirectionalSourceComponent)
    return None, None


def tree_wind(speed):
    """Скорость ветра деревьев PVE (м/с); -1 — выключить подмену. Консольная переменная действует и в PIE/MRQ."""
    unreal.SystemLibrary.execute_console_command(None, 'DynamicWind.OverrideSpeed %s' % speed)
    return 'DynamicWind.OverrideSpeed %s' % speed


def _set_wind(L):
    print(tree_wind(L.get('tree', -1)))
    a, wc = _wind()
    if not wc:
        return 'no GF_Wind'
    if not _saved:
        _saved.update({p: wc.get_editor_property(p) for p in ('strength', 'speed', 'min_gust_amount', 'max_gust_amount')})
    a.modify()
    wc.set_editor_property('strength', L['strength']); wc.set_editor_property('speed', L['speed'])
    wc.set_editor_property('min_gust_amount', L['gmin']); wc.set_editor_property('max_gust_amount', L['gmax'])
    return 'GF_Wind %s' % L['name']


def _plants_track(seq, L, end):
    for t in list(seq.get_tracks()):
        if isinstance(t, unreal.MovieSceneMaterialParameterCollectionTrack):
            seq.remove_track(t)
    mt = seq.add_track(unreal.MovieSceneMaterialParameterCollectionTrack)
    mt.set_editor_property('mpc', unreal.load_asset(MPC))
    ms = mt.add_section(); ms.set_range(0, end)
    ms.add_scalar_parameter_key('Wind Strength Plants', unreal.FrameNumber(0), L['plants'])
    ms.add_scalar_parameter_key('Wind Speed Plants', unreal.FrameNumber(0), L['pspeed'])


def setup():
    import gf_flight as FL
    g, _, _ = FL._terrain_ground()
    x, y = CAM_XY
    z = g(x, y) + 160.0
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in eas.get_all_level_actors():
        if a.get_actor_label() == CAM:
            eas.destroy_actor(a)
    cam = eas.spawn_actor_from_class(unreal.CineCameraActor, unreal.Vector(x, y, z),
                                     unreal.Rotator(roll=0, pitch=CAM_PITCH, yaw=CAM_YAW))
    cam.set_actor_label(CAM); cam.set_folder_path('_Cine')
    cc = cam.get_cine_camera_component()
    cc.set_editor_property('current_focal_length', CAM_FOCAL)
    cc.set_editor_property('current_aperture', 8.0)
    wide = next((a for a in eas.get_all_level_actors() if a.get_actor_label() == 'Cine_GF_Wide'), None)
    if wide:
        cc.set_editor_property('post_process_settings', wide.get_cine_camera_component().get_editor_property('post_process_settings'))
    fs = cc.get_editor_property('focus_settings')
    fs.set_editor_property('focus_method', unreal.CameraFocusMethod.MANUAL)
    fs.set_editor_property('manual_focus_distance', 1500.0)
    cc.set_editor_property('focus_settings', fs)
    lib = unreal.EditorAssetLibrary
    if lib.does_asset_exist(SEQ):
        lib.delete_asset(SEQ)
    seq = unreal.AssetToolsHelpers.get_asset_tools().create_asset(SEQ.split('/')[-1], SEQ.rsplit('/', 1)[0],
                                                                   unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
    seq.set_display_rate(unreal.FrameRate(30, 1)); seq.set_playback_start(0); seq.set_playback_end(FRAMES)
    b = seq.add_possessable(cam)
    cut = seq.add_track(unreal.MovieSceneCameraCutTrack)
    cs = cut.add_section(); cs.set_range(0, FRAMES); cs.set_camera_binding_id(seq.get_binding_id(b))
    _plants_track(seq, LEVELS[0], FRAMES)
    lib.save_loaded_asset(seq, False)
    return 'camera z %.0f (ground %.0f)' % (z, z - 160.0)


def run(i, w=960, h=540):
    import luzhok_render as R, luzhok_gust as G
    L = LEVELS[i]
    print(_set_wind(L))
    seq = unreal.load_asset(SEQ)
    _plants_track(seq, L, FRAMES)
    unreal.EditorAssetLibrary.save_loaded_asset(seq, False)
    if G._state['h'] is None:
        G.start()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    return R.render(seq=SEQ, out_dir='%s/L%d' % (OUT, i), w=w, h=h, temporal=2, spatial=1, warmup=150,
                    mp4=True, png=False, crf=18, level=LEVEL)


def apply(i):
    """Выбранный уровень — в сцену (GF_Wind) и в секвенцию пролёта (дорожка трав) + в gf_flight.PLANT_WIND."""
    import gf_flight as FL
    L = LEVELS[i]
    r = _set_wind(L)
    FL.PLANT_WIND = {'Wind Strength Plants': L['plants'], 'Wind Speed Plants': L['pspeed']}
    seq = unreal.load_asset(FL.SEQ)
    if seq:
        end = seq.get_playback_end()
        _plants_track(seq, L, end)
        unreal.EditorAssetLibrary.save_loaded_asset(seq, False)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    return r + ' | plants %s' % FL.PLANT_WIND


def restore():
    a, wc = _wind()
    if wc and _saved:
        a.modify()
        for k, v in _saved.items():
            wc.set_editor_property(k, v)
    return _saved
