# gf_plant_wind.py - veter dlya skanov Megascans (M_MS_Foliage): v igre/rendere MRQ kazhdyy kadr zadaet
# QMPC_GlobalFoliageActor (defolty kollektsii iz Python ne menyayutsya). 09.12.2026.
# import gf_plant_wind as PW; PW.start(strength=4.0, speed=0.8); PW.stop()
import unreal
MPC = '/Game/Fab/MaterialParameterCollection/QMPC_GlobalFoliageActor'
_s = {'h': None, 'vals': {}, 'mpc': None, 'err': None}

def _tick(dt):
    try:
        ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        for w in (ues.get_game_world(), ues.get_editor_world()):
            if w:
                for n, v in _s['vals'].items():
                    unreal.KismetMaterialLibrary.set_scalar_parameter_value(w, _s['mpc'], n, v)
    except Exception as e:
        _s['err'] = str(e)

def start(strength=4.0, speed=0.8, trees_strength=None):
    stop()
    _s['mpc'] = unreal.load_asset(MPC)
    _s['vals'] = {'Wind Strength Plants': strength, 'Wind Speed Plants': speed}
    if trees_strength is not None:
        _s['vals']['Wind Strength Trees'] = trees_strength
    _s['h'] = unreal.register_slate_post_tick_callback(_tick)
    return 'plant wind on %s' % _s['vals']

def stop():
    if _s['h'] is not None:
        unreal.unregister_slate_post_tick_callback(_s['h']); _s['h'] = None
