extends Node3D
# Cluster in normalized source space. Keep the fully detailed original GLBs immutable.
var rng:=RandomNumberGenerator.new()
var variants:Array=[]
var light:Array=[[],[],[]]
var lite_tri:=0
var simplified:=false
var groups:Dictionary={}
var bounds:Array[AABB]=[]
var grid
var surface
var rejected:=0
var triangles:=0
var accents:=0
var pinches:=0

func compact(src:Mesh,res:int)->ArrayMesh:
    var data:=src.surface_get_arrays(0)
    var p:PackedVector3Array=data[Mesh.ARRAY_VERTEX]
    var ix:PackedInt32Array=data[Mesh.ARRAY_INDEX]
    var box:=src.get_aabb()
    var ids:={}
    var remap:=PackedInt32Array()
    var count:=PackedInt32Array()
    var pts:=PackedVector3Array()
    var order:=PackedInt32Array()
    for v in p:
        var q:Vector3=(v-box.get_center())/box.size
        var key:=Vector3i((q*res).round())
        if not ids.has(key):
            ids[key]=pts.size()
            count.append(0)
            pts.append(Vector3.ZERO)
        var a:int=ids[key]
        pts[a]+=q
        count[a]+=1
        remap.append(a)
    for i in pts.size():pts[i]/=float(count[i])
    for i in range(0,ix.size(),3):
        var a:=remap[ix[i]]
        var b:=remap[ix[i+1]]
        var c:=remap[ix[i+2]]
        if a!=b and a!=c and b!=c:order.append_array(PackedInt32Array([a,b,c]))
    return surface.build(pts,order)

# The reserved strips around every legal link include the rounded turns.
func clear_strip(box:AABB)->bool:
    var minp:=Vector2(box.position.x,box.position.z)-Vector2(.69,.69)
    var maxp:=Vector2(box.end.x,box.end.z)+Vector2(.69,.69)
    var a:Vector2i=grid.cell(minp)
    var b:Vector2i=grid.cell(maxp)
    for y in range(a.y,b.y+1):
        for x in range(a.x,b.x+1):
            var c:=Vector2i(x,y)
            if grid.tile(c)!=1:continue
            var mid:Vector2=grid.center(c)
            var half:float=grid.step*.5
            for k in 4:
                if not grid.allowed(c,k,0):continue
                var end:Vector2=mid+Vector2(grid.DIR[k])*half
                if mid.min(end).x<=maxp.x and mid.max(end).x>=minp.x and mid.min(end).y<=maxp.y and mid.max(end).y>=minp.y:
                    return false
    return true

func put(p:Vector3,dim:Vector3,angle:float,tier:int,slant:float=0.)->bool:
    var id:=rng.randi_range(0,variants[tier].size()-1)
    var spin:=Basis(Vector3.UP,angle)*Basis(Vector3.FORWARD,slant)
    var tr:=Transform3D(spin*Basis.from_scale(dim),p)
    var key:=Vector2i(tier,id)
    var box:AABB=tr*variants[tier][id].get_aabb()
    if not clear_strip(box):
        rejected+=1
        return false
    bounds.append(box)
    if not groups.has(key):groups[key]=[]
    groups[key].append(tr)
    return true

func sort_scree(p:Vector3,out:Vector2,radius:float):
    var at:=Vector2(p.x,p.z)
    var axis:=out.orthogonal()
    for i in rng.randi_range(18,46):
        var d:=rng.randf()
        var pt:=at+axis*rng.randf_range(-radius,radius)+out*radius*(.07+d*d*.93)
        if grid.tile(grid.cell(pt))!=1:continue
        var y:float=surface.height(pt)
        if y<-2.06:continue
        var size:=rng.randf_range(.075,.78)*lerpf(1.,.33,d)
        var dim:=Vector3(1.,rng.randf_range(.23,.71),rng.randf_range(.54,.91))*size
        put(Vector3(pt.x,y+.02,pt.y),dim,rng.randf_range(-PI,PI),0,rng.randf_range(-.29,.29))

func populate(field,base,stone:Material):
    grid=field
    surface=base
    rng.seed=grid.data.seed
    variants=[[],[],[]]
    for j in 9:
        var source:Node=load("res://kits/r0%d.glb"%j).instantiate()
        var mesh:Mesh=source.find_children("*","MeshInstance3D",true,false)[0].mesh
        var soft:=preload("res://smoothed.gd").soften(mesh)
        variants[2].append(compact(soft,16))
        light[2].append(compact(soft,10))
        if j<5:light[1].append(compact(soft,4))
        if j<3:light[0].append(compact(soft,2))
        if j<5:variants[1].append(compact(soft,7))
        if j<3:variants[0].append(compact(soft,3))
        source.free()
    for e in surface.borders:
        var p:Vector3=(e[0]+e[1])*.5
        var v:Vector2=e[2]
        var axis:=Vector3(v.x,0.,v.y)
        var yaw:float=-v.angle()+rng.randf_range(-.24,.24)
        if rng.randf()<.28:
            var h:=rng.randf_range(2.2,7.3)
            var wide:=rng.randf_range(1.7,4.7)
            var thick:=rng.randf_range(1.3,3.8)
            var mid:=Vector3(p.x,maxf(p.y,-2.4)+h*.32,p.z)
            for inset in [.27,.43,.58,.78,1.04]:
                if put(mid-axis*thick*inset,Vector3(thick,h,wide),yaw,2,rng.randf_range(-.18,.18)):
                    accents+=1
                    break
        if rng.randf()<.51:
            var size:=rng.randf_range(.38,1.73)
            var center:=p+axis*rng.randf_range(-.17,.23)
            put(center+Vector3.UP*.1,Vector3(.8,rng.randf_range(.42,1.13),1.25)*size,yaw,1,.14)
        if e[3]==1 and rng.randf()<.19:sort_scree(p,v,rng.randf_range(.94,2.44))
    for e in surface.shore:
        var p:Vector3=(e[0]+e[1])*.5
        var v:Vector2=e[2]
        var bank_noise:float=surface.wave(Vector2(p.x,p.z)+Vector2(7.,15.),.13)
        if rng.randf()<.26+bank_noise*.37:
            var size:=rng.randf_range(.37,1.94)
            var center:=p-Vector3(v.x,.1,v.y)*rng.randf_range(.03,.58)
            put(center,Vector3(.84,.72,1.39)*size,-v.angle(),1,.14)
        if rng.randf()<.28:sort_scree(p,v,1.45)
    # Diagonal pinches between two blocked cells receive a rock spur.
    for y in range(grid.origin.y+1,grid.origin.y+grid.size.y):
        for x in range(grid.origin.x+1,grid.origin.x+grid.size.x):
            var c:=Vector2i(x,y)
            if grid.tile(c)==0 and grid.tile(c-Vector2i.ONE)==2 and grid.tile(c+Vector2i.LEFT)==1 and grid.tile(c+Vector2i.UP)==1:
                var at:Vector2=grid.center(c)-Vector2.ONE*grid.step*.5
                if put(Vector3(at.x,-.72,at.y),Vector3(1.04,4.52,1.01),.0,2):pinches+=1
                put(Vector3(at.x-.44,-1.52,at.y-.44),Vector3(1.65,2.86,1.18),-.31,2,.14)
    # Water-side erosion. Some clusters continue below the surface.
    var last:=Vector3(100.,0.,100.)
    for e in surface.shore:
        var p:Vector3=e[0]
        if p.distance_to(last)<6. or rng.randf()>.064:continue
        last=p
        var n:Vector2=-e[2]
        var axis:=Vector3(n.x,0.,n.y)
        var along:=Vector3(n.y,0.,-n.x)
        var middle:=p+axis*rng.randf_range(.21,.89)
        var scale_main:=rng.randf_range(1.14,2.2)
        for k in 12:
            var size:=scale_main*(1. if k==0 else rng.randf_range(.15,.83))
            var pt:=middle+along*rng.randf_range(-1.3,1.3)+axis*rng.randf_range(-.65,.4)
            if grid.tile(grid.cell(Vector2(pt.x,pt.z)))!=2:continue
            var tall:=rng.randf_range(.75,1.8)
            put(pt-Vector3.UP*.21,Vector3(.78,tall,1.15)*size,-n.angle(),2 if k<=1 else 1,.19)
    for key in groups:
        var instances:=MultiMesh.new()
        instances.transform_format=MultiMesh.TRANSFORM_3D
        instances.mesh=variants[key.x][key.y]
        instances.instance_count=groups[key].size()
        triangles+=instances.instance_count*instances.mesh.surface_get_array_index_len(0)/3
        lite_tri+=instances.instance_count*light[key.x][key.y].surface_get_array_index_len(0)/3
        for i in instances.instance_count:instances.set_instance_transform(i,groups[key][i])
        var obj:=MultiMeshInstance3D.new()
        obj.multimesh=instances
        obj.set_meta("cluster",key)
        obj.material_override=stone
        if key.x==0:obj.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        add_child(obj)
    print("Lighter version ",lite_tri," triangles")
    print("Scree ",bounds.size()," objects, ",accents," buttresses, ",triangles," tri, ",groups.size()," batches")

func lighter(on:bool):
    simplified=on
    for part in get_children():
        var k:Vector2i=part.get_meta("cluster")
        part.multimesh.mesh=light[k.x][k.y] if on else variants[k.x][k.y]
