"""Reuse the PIE fixture, leave the original tank top and shorts on."""
import math
run="views"
base=(w/"play.py").read_text(encoding="utf-8-sig")
start=base.index('    record("default")')
end=base.index("    yield from wait(12)",start)
assert not hasattr(u,"AnnaLabLibrary") and w.name=="target"
exec(base[:start]+"""
    sync.forced_lod=0
    cmd("r.ExposureOffset -0.75")
    manager=u.GameplayStatics.get_player_camera_manager(game,0)
    for name,degrees in [("front",0),("three",-38),("profile",-90),("rear",180)]:
        a=math.radians(degrees)
        focus=u.Vector(0,0,592.5)
        pos=focus+u.Vector(687*math.sin(a),687*math.cos(a),0)
        camera.set_actor_location_and_rotation(pos,u.MathLibrary.find_look_at_rotation(pos,focus),False,False)
        yield from wait(55)
        assert (manager.get_camera_location()-pos).length()<0.02
        record(name,False,True)
        yield from wait(5)
"""+base[end:])
