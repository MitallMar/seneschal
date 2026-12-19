extends SceneTree
# Extract the notices from the same engine build used to export the prototype.
func _initialize():
    var args=OS.get_cmdline_user_args()
    if args.size()!=1 or FileAccess.file_exists(args[0]):
        quit(1)
        return
    var file=FileAccess.open(args[0],FileAccess.WRITE)
    if not file:
        quit(1)
        return
    file.store_line("Godot Engine  ·  "+str(Engine.get_version_info().string))
    file.store_line(Engine.get_license_text())
    for item in Engine.get_copyright_info():
        file.store_line("\n"+item.name)
        for part in item.parts:
            for credit in part.copyright:file.store_line(credit)
            file.store_line(part.license)
    var licences=Engine.get_license_info()
    for key in licences:
        file.store_line("\n"+key+"\n"+licences[key])
    print("GODOT NOTICES ",licences.size())
    file.close()
    quit()
