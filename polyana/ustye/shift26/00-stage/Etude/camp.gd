extends Node3D
## Visual comparisons only. State changes are reversible and never edit source scenes.
var index={}
var base={}
var packed={}
var board
func setup(stage):
    board=stage
    var seats=[
        ["C01",Vector2(-1.36,-1.92),-19.],
        ["C02",Vector2(1.47,-2.14),-6.],
        ["C03",Vector2(3.43,.34),-73.],
        ["C04",Vector2(1.21,2.14),-6.]
    ]
    for d in seats:
        var scene=load("res://camp/"+d[0]+".glb").instantiate()
        add_child(scene)
        scene.position=stage.floor_at(stage.DRY+d[1],.004)
        scene.rotation.y=deg_to_rad(d[2])
        base[d[0]]=scene
        for m in scene.find_children("*","MeshInstance3D",true,false):
            index[String(m.name)]=m
            packed[m.name]=m.transform
    print("CAL camp ",index.keys())
func set_stage(version:String):
    for k in index:
        index[k].visible=true
        index[k].transform=packed[k]
    index.C04_Line.set_blend_shape_value(0,0.)
    if version=="open":
        index.C01_Lock.visible=false
        index.C01_Lid.rotation_degrees.x=-104.
    if version in ["neglect","empty"]:
        for k in ["C01_Tag","C01_Lock","C01_Stores","C02_Roll","C02_Pillow","C02_Cover","C02_Mat","C02_Repair","C03_Binding","C03_Panel","C04_Signal"]:index[k].visible=false
        index.C04_Line.set_blend_shape_value(0,1.)
        index.C01_Lid.rotation_degrees.x=-14.
    if version=="empty":
        for k in index:
            index[k].visible=k in ["C02_Frame","C03_Base","C04_Base"]
    if version=="bivouac":
        for k in index:index[k].visible=k.begins_with("C02_")
    var count=0
    for m in index.values():
        if m.visible:count+=1
    print("QA ",version," visible ",count," slack ",index.C04_Line.get_blend_shape_value(0)," lid ",index.C01_Lid.rotation_degrees.x)
