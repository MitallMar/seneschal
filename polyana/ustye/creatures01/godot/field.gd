extends "res://stage.gd"

func show_frame(take):
    super.show_frame(take)
    # Orthographic size is independent of distance. Keep the floor in front of the near plane.
    camera.translate_object_local(Vector3(0.,0.,8.))
    if take.get("bare",false):
        models[take.id].pivot.visible=false
