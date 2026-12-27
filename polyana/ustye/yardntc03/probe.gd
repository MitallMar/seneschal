extends SceneTree
func _initialize():
    if RenderingServer.get_current_rendering_driver_name()!="vulkan":
        quit(2)
        return
    print("YARD_ENGINE ",Engine.get_version_info()["string"]," ",RenderingServer.get_video_adapter_name())
    var code=GDExtensionManager.load_extension("res://probe.gdextension")
    print("YARD_EXTENSION ",code)
    quit(0 if code==GDExtensionManager.LOAD_STATUS_OK else 3)
