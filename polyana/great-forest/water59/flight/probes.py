"""Only changes shot-local PIE camera or MID, never saves either."""

from pathlib import Path

w = Path.cwd()
f = w / "film.py"
s = f.read_text()
a = s.index('            if tag.startswith("Olive")')
b = s.index('            current["values"]', a)
s = (
    s[:a]
    + """            if tag.startswith("Rough"):
                mid.set_scalar_parameter_value("Roughness",.12)
            if tag.startswith("Calm"):
                mid.set_scalar_parameter_value("NormalStrength",.02)
            if tag.startswith("Lock"):
                ev=int(tag[4:].replace("m","-"))/100
                cam_actor,=[a for a in g.get_all_actors_of_class(world,u.CineCameraActor) if a.get_actor_label()=="Cine_W_Low"]
                assert cam_actor.get_world()==world
                c=cam_actor.get_cine_camera_component()
                pp=c.get_editor_property("post_process_settings")
                for k in ("auto_exposure_min_brightness","auto_exposure_max_brightness"):
                    pp.set_editor_property("override_"+k,True)
                    pp.set_editor_property(k,ev)
                c.set_editor_property("post_process_settings",pp)
                assert abs(c.get_editor_property("post_process_settings").get_editor_property(k)-ev)<.001
                current["ev"]=ev
"""
    + s[b:]
)
s = s.replace(
    'lake=current["values"],',
    'lake=current["values"], ev=current.get("ev"), roughness=lake(world).get_scalar_parameter_value("Roughness"),',
)
f.write_text(s)
