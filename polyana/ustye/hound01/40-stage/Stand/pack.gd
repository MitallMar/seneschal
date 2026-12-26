extends Node3D
## Fixed route per dog, independent playback clocks. All instances share an asset
## and its material, except in the six-palette comparison.
const Actor=preload("res://hound.gd")
var animals=[]
var paints=[]
var clocks=[]
var offsets=[]
var paths=[]
var cycle
var phases=[]
var anchor
var model
var atlas
var mixed=false
var palette_tints=["ffffff","c6d6f1","eac099","eedee0","afbec8","b49a88"]
var saved_triangles=0

func make(count:int,slug:String,texture_id:String,source:Dictionary,many:=false,contact:=true):
    model=slug
    atlas=texture_id
    mixed=many
    if not count:return
    var ref=Actor.paint(atlas)
    for i in (6 if many else 1):
        var mat=ref.duplicate(false) if i else ref
        mat.albedo_color=Color(palette_tints[i])
        paints.append(mat)
    for i in count:
        var a=Actor.new()
        add_child(a)
        a.setup(slug,texture_id,source,paints[i%paints.size()])
        a.contact_shade(contact)
        animals.append(a)
        saved_triangles+=a.triangles
        var route=a.route(["alert","start","run","stop","left180","alert","start","run","stop","left180"])
        paths.append(route)
        cycle=route.length
        var col=int(i%6)
        var row=floori(i/6.)
        var z=-(ceili(count/6.)-1)*1.64+row*3.28
        var x=(col-(mini(count,6)-1)*.5)*1.72
        # Individuals in one lane stay in phase and separated by 3.28 m or more.
        var start=Actor.at(Vector3(x,0,z+2.6))
        offsets.append(start)
        phases.append(fmod(.117+i%6*1.14,cycle))
    apply(0.)

func apply(sec:float):
    for i in animals.size():
        animals[i].sample(paths[i],fposmod(sec+phases[i],cycle),offsets[i])

func freeze(clip:String):
    for i in animals.size():
        var pos=offsets[i].origin
        pos.z-=2.6
        animals[i].pose(clip,0.,Actor.at(pos))

func trot(sec:float,clip:String):
    for i in animals.size():
        var a=animals[i]
        var p=offsets[i].origin
        p.z-=2.6
        a.pose(clip,fposmod(sec+phases[i],a.clips[clip].duration),Actor.at(p),false)
