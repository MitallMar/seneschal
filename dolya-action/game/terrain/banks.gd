extends RefCounted
## Low decoration on the bank only. Never marks a resource or an interaction.
const WOOD := Color(.115,.062,.032)
const END := Color(.176,.114,.064)
const CORD := Color(.242,.177,.109)
const IRON := Color(.059,.049,.043)
const GLINT := Color(.196,.204,.132)
const LEAF := Color(.038,.062,.039)

var rng := RandomNumberGenerator.new()
var stream := SurfaceTool.new()
var empty := true

func _init():
    stream.begin(Mesh.PRIMITIVE_TRIANGLES)
    stream.set_smooth_group(-1)

func _piece(a: Vector3, b: Vector3, c: Vector3, tint: Color):
    stream.set_color(tint)
    stream.add_vertex(a)
    stream.add_vertex(b)
    stream.add_vertex(c)
    empty = false

func _shaft(a: Vector3, b: Vector3, r: float, top: float, tint: Color, sides: int):
    var axis := (b-a).normalized()
    var right := axis.cross(Vector3.FORWARD if absf(axis.y) > .67 else Vector3.UP).normalized()
    var ahead := axis.cross(right)
    var prev := right
    for i in range(1,sides+1):
        var angle := TAU*i/sides
        var next := right*cos(angle)+ahead*sin(angle)
        var shade := tint*rng.randf_range(.79,1.14)
        _piece(a+prev*r,b+prev*top,b+next*top,shade)
        _piece(a+next*r,a+prev*r,b+next*top,shade)
        if top > .08: _piece(b,b+next*top,b+prev*top,END)
        prev = next

func _post(ground, p: Vector2) -> Vector3:
    var origin: Vector3 = ground.point(p,-.61)
    var axis := Vector3(rng.randf_range(-.14,.14),1.,rng.randf_range(-.15,.15))
    var h := rng.randf_range(1.34,1.59)
    var end := origin + axis*h
    var joint := end - axis*.147
    _shaft(origin,end,.126,.093,WOOD,9)
    _shaft(end-axis*.061,end-axis*.027,.109,.106,IRON,9)
    for k in 3:
        var tie := joint + axis*(k-1)*.036
        _shaft(tie-axis*.018,tie+axis*.018,.131,.126,CORD,8)
    return joint

func _lifeline(ground, a: Vector2, b: Vector2):
    var start := _post(ground,a)
    var end := _post(ground,b)
    var drop := rng.randf_range(.26,.39)
    var prev := start
    for j in range(1,11):
        var t := j*.1
        var point := start.lerp(end,t) - Vector3.UP*(drop*4.*t*(1.-t))
        _shaft(prev,point,.033,.033,CORD,6)
        prev = point
    _shaft(start,start+Vector3(.11,-.32,-.06),.033,.021,CORD,6)

func _rushes(ground, root: Vector2):
    var foot: Vector3 = ground.point(root,-.073)
    var height := rng.randf_range(.21,.57)
    for k in rng.randi_range(10,19):
        var angle := rng.randf()*TAU
        var lean := Vector3(cos(angle),0.,sin(angle))
        var across := lean.cross(Vector3.UP)*rng.randf_range(.012,.036)
        var base := foot + lean*rng.randf_range(.034,.12)
        var span := rng.randf_range(.53,1.13)
        var joint := base + (Vector3.UP*.54+lean*.19)*height*span
        var tip := joint + (Vector3.UP*rng.randf_range(-.17,.54)+lean*.39)*height*span
        var stem := LEAF.lerp(GLINT,rng.randf_range(.11,.61))
        _piece(base-across,joint-across,joint+across,stem*.66)
        _piece(base-across,joint+across,base+across,stem*.66)
        _piece(joint-across,tip,joint+across,stem)
        if k%8 == 3:
            _shaft(base,tip+Vector3.UP*.15,.009,.006,LEAF,3)
            _shaft(tip+Vector3.UP*.15,tip+Vector3.UP*.234,.021,.015,END,4)

func add(ground, grid_pos: Vector2i, side: Vector2i):
    var step: float = ground.scale_m
    var normal := Vector2(side)
    var right := normal.orthogonal()
    var p := (Vector2(grid_pos)+Vector2(.5,.5)+normal*.5)*step
    rng.seed = (grid_pos.x*27803+grid_pos.y*2371+side.x*617+side.y*5171)*17
    if rng.randf() < .47:
        for i in rng.randi_range(2,7):
            var root := p+right*rng.randf_range(-1.28,1.28)-normal*rng.randf_range(.0,.54)
            if ground.get_kind(root) == ground.FLOOR: _rushes(ground,root)
    # Pairs of posts on straight reaches only. Leave room at the crossing.
    var n := grid_pos.x if side.x == 0 else grid_pos.y
    if n%4 != 2 or ground.get_kind(p+normal*(step+.5)) != ground.WATER: return
    if ground.get_kind(p+right*step+normal*.57) != ground.WATER: return
    if ground.get_kind(p+right*step-normal*.57) != ground.FLOOR: return
    if p.distance_to(ground.places.get("bridge",Vector2.INF)) < 8.: return
    var a := p-right*.49-normal*.34
    var b := p+right*(step+.4)-normal*.34
    if ground.open(a,.17) and ground.open(b,.17): _lifeline(ground,a,b)

func finish(parent: Node3D, mat: Material):
    if empty: return
    stream.generate_normals()
    var result := MeshInstance3D.new()
    result.mesh = stream.commit()
    result.material_override = mat
    parent.add_child(result)
