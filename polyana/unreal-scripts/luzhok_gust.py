
# Порывы ветра для ткани штандарта: каждый кадр меняет WindVelocity у ChaosClothComponent.
import unreal, math
BASE_ANG = 65.0      # 08.12: было 19.3 — штандарт развёрнут лицом к костру      # направление ветра (как у травы), градусы
_state = {'h': None, 'cache': {}, 'amp': 0.55, 'mean': 3.4}

def wind(t):
    m = _state['mean']; a = _state['amp']
    s = m + a*(1.3*math.sin(2*math.pi*t/7.3) + 0.8*math.sin(2*math.pi*t/2.9 + 1.0))
    # редкие порывы
    g = math.sin(2*math.pi*t/11.0 + 0.5)
    if g > 0.6: s += a*2.2*((g-0.6)/0.4)**2
    s = max(1.2, s)
    ang = math.radians(BASE_ANG + a*(9*math.sin(2*math.pi*t/5.1) + 2*math.sin(2*math.pi*t/3.3 + 0.7)))
    vz = a*0.2*math.sin(2*math.pi*t/4.1)
    return unreal.Vector(s*math.cos(ang), s*math.sin(ang), vz)

def _comps(world):
    key = world.get_path_name()
    c = _state['cache'].get(key)
    if c is None or not all(x.is_valid() if hasattr(x,'is_valid') else True for x in c):
        acts = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor)
        c = []
        for a in acts:
            cc = a.get_component_by_class(unreal.ChaosClothComponent)
            if cc: c.append(cc)
        _state['cache'] = {key: c}
    return c

def _tick(dt):
    try:
        ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        w = ues.get_game_world() or ues.get_editor_world()
        if not w: return
        t = unreal.GameplayStatics.get_time_seconds(w)
        v = wind(t)
        for cc in _comps(w):
            it = cc.get_cloth_outfit_interactor()
            if it: it.set_vector_property_value('WindVelocity', -1, v)
    except Exception as e:
        _state['err'] = str(e)

def start():
    stop()
    _state['h'] = unreal.register_slate_post_tick_callback(_tick)
    return 'gusts on'

def stop():
    if _state['h'] is not None:
        unreal.unregister_slate_post_tick_callback(_state['h']); _state['h'] = None
    _state['cache'] = {}
