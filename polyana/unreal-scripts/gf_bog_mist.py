# gf_bog_mist.py - dymka nad bolotom: LocalFogVolume nad vodoy (08.12.2026). build(); dlya utra/nochi - gushche (density).
import unreal
LABEL = 'GF_BogMist'

def build(density=1.0, extinction=0.35, falloff=900.0, offset=0.0):
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in eas.get_all_level_actors():
        if a.get_actor_label().startswith(LABEL):
            eas.destroy_actor(a)
    out = []
    # glavnyy ob'em: nad vsem bolotom (Y 12..52 m), nizkiy; vtoroy - u dal'nego kraya, plotnee (pryachet kray mira)
    for name, loc, scl, k in [(LABEL, (0, 3200, -125), (46, 20, 4), 1.0), (LABEL + '_Far', (0, 4400, -125), (55, 10, 8), 1.8)]:
        a = eas.spawn_actor_from_class(unreal.LocalFogVolume, unreal.Vector(*loc))
        a.set_actor_label(name); a.set_folder_path('Lighting')
        a.set_actor_scale3d(unreal.Vector(*scl))
        c = a.get_component_by_class(unreal.LocalFogVolumeComponent)
        c.set_radial_fog_extinction(0.02 * density * k)
        c.set_height_fog_extinction(extinction * density * k)
        c.set_height_fog_falloff(falloff / k)
        c.set_height_fog_offset(offset)
        c.set_fog_albedo(unreal.LinearColor(0.85, 0.85, 0.82, 1))
        c.set_fog_phase_g(0.3)
        out.append(a)
    return out
