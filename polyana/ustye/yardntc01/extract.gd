extends SceneTree
# Dump exact mip bytes as read by this engine. Compressed images are decompressed only for map metrics.
func _initialize():
    var args=OS.get_cmdline_user_args()
    var dest=args[0]
    var profile=args[1]
    var requested=args[2] if args.size()>2 else ""
    var hashes:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://hashes.json"))
    var report:Dictionary={}
    for name in hashes:
        if requested!="" and not name.begins_with(requested+"_"):continue
        var item=load("res://"+profile+"/"+name) as Texture2D
        if not item:
            push_error("No image "+name);quit(2);return
        var img:Image=item.get_image()
        var sz:=img.get_data_size()
        var fmt:=img.get_format()
        if img.is_compressed() and img.decompress()!=OK:
            push_error("Unsupported decode "+name);quit(3);return
        var levels=1+img.get_mipmap_count()
        var path=dest+"/"+profile+"/"+name.get_basename()
        DirAccess.make_dir_recursive_absolute(path)
        var data:=img.get_data()
        for level in levels:
            var start:=img.get_mipmap_offset(level)
            var end:=img.get_mipmap_offset(level+1) if level+1<levels else data.size()
            var mip:=Image.create_from_data(maxi(1,img.get_width()>>level),maxi(1,img.get_height()>>level),false,img.get_format(),data.slice(start,end))
            if mip.save_png(path+"/%02d.png"%level)!=OK:
                push_error("Write error "+path);quit(4);return
        report[name]=[sz,fmt,levels,img.get_width(),img.get_height()]
    var f=FileAccess.open(dest+"/"+profile+requested+".json",FileAccess.WRITE)
    f.store_string(JSON.stringify(report,"\t"))
    f.close()
    print("EXTRACTED ",profile," ",report.size())
    quit()
