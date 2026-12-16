from measure import *

for name, x, y, yaw in [("side", 330, 190, -150), ("front", 74, 374, -101.2)]:
    send(
        tail=f"""cam=pc.get_view_target()
cam.set_actor_location_and_rotation(u.Vector({x},{y},584),u.Rotator(yaw={yaw}),False,True)
body.get_anim_instance().set_editor_property('GaitSpeed',0.0)"""
    )
    time.sleep(2)
    measure(name, True)
    time.sleep(1)
    assert len(list((r / name).glob("f*.png"))) == 300
    print(name, flush=True)
