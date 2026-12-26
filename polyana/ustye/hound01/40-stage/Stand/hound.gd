extends Node3D
## Poses come from Godot's imported animation library. Only this parent follows
## the exported path. Seeking is absolute, so a held frame cannot move the body.
const PAWS=["FL","FR","HL","HR"]
var actor:Node3D
var skeleton:Skeleton3D
var player:AnimationPlayer
var meshes=[]
var book:Dictionary
var clips:Dictionary
var level:String
var atlas:String
var phase=""
var local_sec=0.
var origin=Transform3D.IDENTITY
var handles={}
var materials={}
var palette:Material
var triangles=0
var rest_origin=Transform3D.IDENTITY
var xform=Transform3D.IDENTITY
var footprint:MeshInstance3D
var shadow_mat:ShaderMaterial

static func data(chapter:String="motion"):
    var file="res://Hound/"+chapter+".json"
    var d=JSON.parse_string(FileAccess.get_file_as_string(file))
    assert(d is Dictionary and d.has("clips"),"No motion index "+file)
    return d

static func paint(name_k:String):
    var prefix="res://Hound/"+name_k+"/"
    var paint_set=ORMMaterial3D.new()
    paint_set.albedo_texture=load(prefix+"albedo.png")
    paint_set.orm_texture=load(prefix+"orm.png")
    paint_set.normal_texture=load(prefix+"normal.png")
    paint_set.normal_enabled=true
    paint_set.normal_scale=1.
    paint_set.metallic_specular=.32
    paint_set.ao_light_affect=.15
    paint_set.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
    return paint_set

func setup(lod:String, tex:String, source:Dictionary, shared:Material=null):
    book=source
    clips=book.clips
    level=lod
    actor=load("res://Hound/"+lod+".glb").instantiate()
    add_child(actor)
    skeleton=actor.find_children("*","Skeleton3D",true,false)[0]
    player=actor.find_children("*","AnimationPlayer",true,false)[0]
    player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
    player.playback_default_blend_time=0.
    player.root_motion_track=NodePath("")
    rest_origin=global_transform.affine_inverse()*skeleton.global_transform
    for label in ["Head","Jaw","PawFL","PawFR","PawHL","PawHR","Chest","Pelvis"]:
        var ix=skeleton.find_bone(label)
        if ix>=0:handles[label]=[ix,(rest_origin*skeleton.get_bone_global_rest(ix)).affine_inverse()]
    meshes=actor.find_children("*","MeshInstance3D",true,false)
    for m in meshes:
        for i in m.mesh.get_surface_count():
            var a=m.mesh.surface_get_arrays(i)
            triangles+=int((a[Mesh.ARRAY_INDEX].size() if a[Mesh.ARRAY_INDEX]!=null else a[Mesh.ARRAY_VERTEX].size())/3.)
        m.extra_cull_margin=1.27
    if tex!="":
        dress(tex,shared)
    return self

func dress(tex:String, shared:Material=null):
    atlas=tex
    if shared!=null:materials[tex]=shared
    if not materials.has(tex):materials[tex]=paint(tex)
    palette=materials[tex]
    override_paint(palette)

func override_paint(mat:Material):
    for mesh in meshes:mesh.material_override=mat

func contact_shade(enabled:bool):
    if footprint:footprint.visible=enabled
    if not enabled or footprint:return
    footprint=MeshInstance3D.new()
    footprint.mesh=PlaneMesh.new()
    footprint.mesh.size=Vector2(2.4,3.8)
    footprint.position.y=.0012
    footprint.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    shadow_mat=ShaderMaterial.new()
    shadow_mat.shader=preload("res://contact.gdshader")
    footprint.material_override=shadow_mat
    add_child(footprint)

static func path_sample(keys:Array,time:float)->Vector3:
    var j=clampi(int(time*(keys.size()-1)/keys[-1][0]),0,keys.size()-2)
    var a=keys[j]
    var b=keys[j+1]
    var f=clampf((time-a[0])/(b[0]-a[0]),0.,1.)
    return Vector3(lerpf(a[1],b[1],f),lerpf(a[2],b[2],f),lerpf(a[3],b[3],f))

static func travel(keys:Array,time:float)->Transform3D:
    var point=path_sample(keys,time)
    return Transform3D(Basis(Vector3.UP,point.z),Vector3(point.x,0.,point.y))

static func at(loc:Vector3,yaw=0.)->Transform3D:
    return Transform3D(Basis(Vector3.UP,yaw),loc)

func marker(label:String,rest_point:Vector3)->Vector3:
    var item=handles[label]
    return skeleton.global_transform*(skeleton.get_bone_global_pose(item[0])*(item[1]*rest_point))

func paw(i:int)->Vector3:
    var p=book.paw_rest[PAWS[i]]
    return marker("Paw"+PAWS[i],Vector3(p[0],p[1],p[2]))

func fang(right:=false)->Vector3:
    var p=book.fangR_rest if right else book.fang_rest
    return marker("Head",Vector3(p[0],p[1],p[2]))

func edge()->Vector3:
    # First point of contact on the canine. Derived from the shield and H mesh.
    return marker("Head",Vector3(-.04861568,.60719509,-1.0061135))

func pose(key:String,sec:float,base:=Transform3D.IDENTITY,advance_root:=true):
    var track=clips[key]
    local_sec=clampf(sec,0.,track.duration)
    origin=base
    xform=travel(track.root,local_sec)
    transform=base*xform if advance_root else base
    if phase!=key:
        phase=key
        player.play(key,0.)
    player.seek(local_sec,true)
    if footprint and footprint.visible:
        var supports=PackedVector3Array()
        for i in 4:supports.append(to_local(paw(i)))
        shadow_mat.set_shader_parameter("sole",supports)
    return transform

func route(order:Array):
    var timeline=[]
    var sec=0.
    var base=Transform3D.IDENTITY
    for key in order:
        var part=clips[key]
        timeline.append([key,sec,base])
        base=base*travel(part.root,part.duration)
        sec+=part.duration
    return {"start":timeline,"length":sec,"end":base}

func sample(sequence:Dictionary,time:float,base:=Transform3D.IDENTITY):
    var entries=sequence.start
    var i=entries.size()-1
    while i>0 and entries[i][1]>time:i-=1
    var step=entries[i]
    return pose(step[0],time-step[1],base*step[2])
