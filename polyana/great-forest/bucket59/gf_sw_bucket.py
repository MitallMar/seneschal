"""UE 5.9, только редактор. Существующий обработчик F8 импортирует этот модуль."""
import runpy
import unreal as u

_legacy = runpy.run_path('C:/Polyana/Unreal/Polyana/Saved/Scripts/gf_sw_bucket.py')
start = _legacy['start']
_find = _legacy['_find']
_clip = '/Game/Polyana/Cinematics/Bucket01/LS_WaterOnly'
_state = {}


def _stop():
    handle = _state.pop('handle', None)
    if handle is not None:
        u.unregister_slate_post_tick_callback(handle)
    if _state.get('world') == u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
        player = _state.get('player')
        if player and u.SystemLibrary.is_valid(player):
            player.stop()
        actor = _state.get('actor')
        if actor and u.SystemLibrary.is_valid(actor):
            actor.destroy_actor()
    _state.clear()


def drop(w):
    # При повторном броске старый проигрыватель останавливаем до перемещения камня.
    if not w or w != u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
        return 'Требуется игровой мир'
    if u.get_editor_subsystem(u.MoviePipelineQueueSubsystem).is_rendering():
        return 'Идёт рендер'
    _stop()
    p = _find(w, 'Camp_BucketPebble')
    clip = u.load_asset(_clip)
    if not p or not clip:
        return 'Нет камня или секвенции воды'
    c = p.static_mesh_component
    c.set_simulate_physics(False)
    p.set_actor_location_and_rotation(u.Vector(-117,542,60),u.Rotator(roll=-10,pitch=-30,yaw=0),False,True)
    body = c.get_editor_property('body_instance')
    body.set_editor_property('use_ccd',True)
    c.set_editor_property('body_instance',body)
    c.set_simulate_physics(True)
    now = u.GameplayStatics.get_time_seconds(w)
    _state.update(world=w,stone=p,clip=clip,t0=now,prev=(now,60.0))
    _state['handle'] = u.register_slate_post_tick_callback(_tick)
    return 'Bucket59: drop'


def _tick(dt):
    try:
        w = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
        if not w or w != _state['world']:
            _stop()
            return
        t = u.GameplayStatics.get_time_seconds(w)
        if t - _state['t0'] > 4:
            _stop()
            return
        if 'player' in _state:
            return
        loc = _state['stone'].get_actor_location()
        last, z = _state['prev']
        _state['prev'] = t, loc.z
        threshold = 15.0 + 1.6
        if not (z > threshold >= loc.z):
            return
        if (loc.x+117)**2 + (loc.y-542)**2 > 1:
            u.log_warning('Bucket59: траектория ушла за пределы подготовленного удара')
            _stop()
            return
        # Учитываем долю прошедшего кадра после пересечения поверхности.
        lag = (t-last)*(threshold-loc.z)/(z-loc.z)
        settings = u.MovieSceneSequencePlaybackSettings()
        settings.set_editor_property('disable_camera_cuts',True)
        settings.set_editor_property('start_time',.6+lag)
        player, actor = u.LevelSequencePlayer.create_level_sequence_player(w,_state['clip'],settings)
        _state.update(player=player,actor=actor)
        player.play()
        u.log('Bucket59: impact %.4f, lag %.4f' % (t-_state['t0']-lag,lag))
    except Exception:
        import traceback
        u.log_error(traceback.format_exc())
        _stop()
