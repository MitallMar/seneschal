"""Temporary portrait-stage lighting, adapted from the Fit01 preview, never save map."""
for name,p,k in [
    ("PointLight",(-125,158,708),4.6),
    ("PointLight2",(135,130,570),3.7),
    ("PointLight3",(-55,-183,672),5.2)
]:
    lamp,=[a for a in tools.get_all_level_actors() if a.get_actor_label()==name]
    lamp.set_actor_location(u.Vector(*p),False,False)
    light=lamp.get_component_by_class(u.PointLightComponent)
    light.set_intensity(k)
    light.set_source_radius(22.0)
exec((w/"views.py").read_text(encoding="utf-8-sig").replace('run="views"','run="studio"').replace("Offset -0.75","Offset -1.5"))
