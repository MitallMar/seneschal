extends Node3D
## A small, rolling window on the full expedition grid. Once generated, stone,
## debris, damp and light patches depend only on the place, never on a frame.
const Banks = preload("res://terrain/banks.gd")
const Joinery = preload("res://terrain/timber.gd")
const CHUNK := 8
const ANGLES := 512
const REACH := 60.
const PARTY := 6
const ASSETS := "res://terrain/"
const PLATES := ["comb","crown","terraces","gate","buttress","talus"]
const CHIPS := 6
const SIDES := [Vector2i.UP, Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT]
const CORNERS := [Vector2i.ZERO, Vector2i.RIGHT, Vector2i.ONE, Vector2i.DOWN]

var land
var step := 2.5
var chunks := {}
var last := Vector2.INF
var queue: Array[Vector2i] = []
var rng := RandomNumberGenerator.new()
var materials: Array[ShaderMaterial] = []
var sources: Array[Mesh] = []
var silt: ShaderMaterial
var cliff: ShaderMaterial
var block: ShaderMaterial
var pool: ShaderMaterial
var bank: ShaderMaterial
var sun: DirectionalLight3D
var air := Environment.new()

var observers := PackedVector2Array()
var origins := PackedVector2Array()
var cuts := PackedByteArray()
var azimuth := PackedVector2Array()
var image: Image
var horizons: ImageTexture
var eye_index := 0
var count := -1
var landing := Vector2.INF
var bridge := Vector2.INF
var tracks := PackedByteArray()
var track_size := Vector2i.ZERO
var track_start := Vector2.ZERO
var meter := 3.

# Small batches per chunk. Only floor vertices need a tangent basis.
class TerrainSkin:
    var positions := PackedVector3Array()
    var uv2 := PackedVector2Array()
    var colors := PackedColorArray()
    var triangles := PackedInt32Array()
    var normals := PackedVector3Array()

    func vertex(p: Vector3, fade: Vector2, c: Color = Color.WHITE):
        positions.append(p)
        uv2.append(fade)
        colors.append(c)

    func quad():
        # NW, NE, SE, SW. Same diagonal and heights as ground.altitude().
        var i := positions.size() - 4
        triangles.append_array(PackedInt32Array([i,i+1,i+2,i,i+2,i+3]))

    func build(parent: Node3D, mat: Material, with_tangents: bool):
        if positions.is_empty(): return
        var st := SurfaceTool.new()
        st.begin(Mesh.PRIMITIVE_TRIANGLES)
        for k in positions.size():
            st.set_uv2(uv2[k])
            st.set_color(colors[k])
            if with_tangents:
                st.set_uv(Vector2(positions[k].x, positions[k].z)*.27)
                st.set_normal(normals[k])
            st.add_vertex(positions[k])
        for i in triangles: st.add_index(i)
        if with_tangents:
            st.generate_tangents()
        else:
            st.generate_normals()
        var body := MeshInstance3D.new()
        body.mesh = st.commit()
        body.material_override = mat
        body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        parent.add_child(body)

func _material(shader_name: String, images: Dictionary) -> ShaderMaterial:
    var mat := ShaderMaterial.new()
    mat.shader = load(ASSETS + shader_name + ".gdshader")
    for slot in images:
        var suffixes := {"":"diff","_r":"rough","_n":"nor_gl"}
        for ext in suffixes:
            var suffix: String = suffixes[ext]
            mat.set_shader_parameter(slot + ext, load(ASSETS + images[slot] + "_" + suffix + "_1k.jpg"))
    mat.set_shader_parameter("horizons", horizons)
    materials.append(mat)
    return mat

func _illumination():
    var sky := WorldEnvironment.new()
    sky.environment = air
    air.background_mode = Environment.BG_COLOR
    air.background_color = Color("06090c")
    air.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    air.ambient_light_color = Color("97afc4")
    air.ambient_light_energy = .165
    air.tonemap_mode = Environment.TONE_MAPPER_FILMIC
    air.tonemap_exposure = 1.
    air.ssao_enabled = true
    air.ssao_radius = 1.37
    air.ssao_intensity = 3.
    air.glow_enabled = true
    air.glow_intensity = .37
    air.glow_strength = .96
    air.glow_bloom = .03
    add_child(sky)
    for i in 2:
        var key := DirectionalLight3D.new()
        key.light_color = Color("c2d2e0" if i == 0 else "adc4d6")
        key.light_energy = .33 if i == 0 else .17
        key.position = Vector3(-8.,7.,3.) if i == 0 else Vector3(2.,4.,-6.)
        add_child(key)
        key.look_at(Vector3.ZERO)
        if i == 0:
            sun = key
            key.shadow_enabled = true
            key.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
            key.shadow_bias = .061
            key.shadow_normal_bias = 1.34
            key.directional_shadow_max_distance = 126.

func setup(ground):
    land = ground
    step = land.scale_m
    _illumination()
    for i in ANGLES:
        azimuth.append(Vector2.from_angle(TAU*(i+.5)/ANGLES))
    cuts.resize(ANGLES*PARTY)
    cuts.fill(255)
    origins.resize(PARTY)
    image = Image.create_from_data(ANGLES,PARTY,false,Image.FORMAT_R8,cuts)
    horizons = ImageTexture.create_from_image(image)
    silt = _material("floor",{"silt":"gravelly_sand","road":"rocky_trail"})
    pool = _material("water",{})
    bank = _material("bank",{})
    bank.set_shader_parameter("fiber",load(ASSETS+"rocky_trail_diff_1k.jpg"))
    cliff = _material("stone",{"slate":"rock_face_03"})
    cliff.set_shader_parameter("rim",true)
    block = cliff.duplicate()
    block.set_shader_parameter("boulders",true)
    materials.append(block)
    var openness: PackedByteArray = land.tile.duplicate()
    for i in openness.size():
        openness[i] = 255 if openness[i] == land.FLOOR or openness[i] == land.DECK else 0
    var mask := ImageTexture.create_from_image(Image.create_from_data(land.w,land.h,false,Image.FORMAT_R8,openness))
    for mat in [block,cliff]:
        mat.set_shader_parameter("tiles",mask)
        mat.set_shader_parameter("extent",land.extent)
    for n in PLATES:
        var model: Node = load(ASSETS + n + ".glb").instantiate()
        var piece: MeshInstance3D = model.find_children("*","MeshInstance3D",true,false)[0]
        sources.append(piece.mesh)
        model.free()
    sources.append(_chip_mesh())

func set_trail(sites: Array):
    # Draw only the known cart track marked by roadside stakes, never the
    # path to a deposit. Store a distance strip, then weather it in the shader.
    if not land.places.has("mouth") or sites.is_empty(): return
    var here: Vector2 = land.places.mouth
    landing = here+Joinery.LANDING+Vector2(0,4.55).rotated(-Joinery.TURN)
    bridge = land.places.get("bridge",Vector2.INF)
    silt.set_shader_parameter("landing",Vector4(landing.x,landing.y,cos(Joinery.TURN),sin(Joinery.TURN)))
    var path := PackedVector2Array([here])
    var bounds := Rect2(here,Vector2.ZERO)
    for place in sites:
        if not land.places.has(place): return
        var next: Vector2 = land.places[place]
        if next == here: continue
        var segment: PackedVector2Array = land.path(here,next)
        if segment.is_empty(): return
        for p in segment:
            path.append(p)
            bounds = bounds.expand(p)
        here = next
    bounds = bounds.grow(5.)
    track_start = bounds.position
    meter = minf(3.,2048./maxf(bounds.size.x,bounds.size.y))
    track_size = Vector2i((bounds.size*meter).ceil())
    tracks.resize(track_size.x*track_size.y)
    tracks.fill(0)
    var radius := 3.2*meter
    for i in range(1,path.size()):
        var a := (path[i-1]-track_start)*meter
        var b := (path[i]-track_start)*meter
        var count_steps := maxi(1,ceili(a.distance_to(b)/9.))
        for j in count_steps:
            _wheel(a.lerp(b,float(j)/count_steps),a.lerp(b,float(j+1)/count_steps),radius)
    var img := Image.create_from_data(track_size.x,track_size.y,false,Image.FORMAT_R8,tracks)
    silt.set_shader_parameter("track",ImageTexture.create_from_image(img))
    silt.set_shader_parameter("track_rect",Vector4(track_start.x,track_start.y,meter/track_size.x,meter/track_size.y))
    silt.set_shader_parameter("old_road",true)

func _wheel(a: Vector2, b: Vector2, radius: float):
    var lo := Vector2i((a.min(b)-Vector2.ONE*radius).floor()).max(Vector2i.ZERO)
    var hi := Vector2i((a.max(b)+Vector2.ONE*radius).ceil()).min(track_size)
    var span := b-a
    var along := span/maxf(.0001,span.length_squared())
    for y in range(lo.y,hi.y):
        for x in range(lo.x,hi.x):
            var p := Vector2(x+.5,y+.5)-a
            var delta := p - span*clampf(along.dot(p),0.,1.)
            var signal_value := roundi(255.*(1.-delta.length()/radius))
            var k := x+y*track_size.x
            if signal_value > tracks[k]: tracks[k] = signal_value

func _on_track(p: Vector2) -> bool:
    if tracks.is_empty(): return false
    var grid := Vector2i(((p-track_start)*meter).floor())
    return grid.x >= 0 and grid.y >= 0 and grid.x < track_size.x and grid.y < track_size.y and tracks[grid.x+grid.y*track_size.x] > 126

func set_observers(points: PackedVector2Array):
    observers = points

func _horizon(which: int, p: Vector2):
    # Polar DDA in grid space. Terrain visibility only, interaction runs exact
    # rays on the original grid. One moving observer refreshed per frame.
    origins[which] = p
    var w: int = land.w
    var h: int = land.h
    var cells: PackedByteArray = land.tile
    var q := p/step
    var u := floori(q.x)
    var v := floori(q.y)
    var max_d := REACH/step
    for i in ANGLES:
        var dir := azimuth[i]
        var sx := 1 if dir.x > 0 else -1
        var sy := 1 if dir.y > 0 else -1
        var dx := absf(1./dir.x)
        var dy := absf(1./dir.y)
        var tx := (u+1-q.x if sx > 0 else q.x-u)*dx
        var ty := (v+1-q.y if sy > 0 else q.y-v)*dy
        var x := u
        var y := v
        var t := 0.
        while t < max_d:
            if tx < ty:
                x += sx
                t = tx
                tx += dx
            else:
                y += sy
                t = ty
                ty += dy
            if x < 0 or y < 0 or x >= w or y >= h or cells[x+y*w] == 0: break
        cuts[i+which*ANGLES] = mini(255,roundi(t*255./max_d))

func _sight(center: Vector2):
    var party := observers
    if party.is_empty(): party = PackedVector2Array([center])
    var n := mini(PARTY,party.size())
    var dirty := false
    for i in n:
        if n != count or origins[i].distance_squared_to(party[i]) > 5.:
            _horizon(i,party[i])
            dirty = true
    count = n
    # Keep wall cutaways on actual positions, including between horizon updates.
    var bodies := party.duplicate()
    bodies.resize(PARTY)
    block.set_shader_parameter("bodies",bodies)
    for i in n:
        eye_index = (eye_index+1)%n
        var p := party[eye_index]
        if p.distance_squared_to(origins[eye_index]) > .036:
            _horizon(eye_index,p)
            dirty = true
            break
    if dirty:
        image.set_data(ANGLES,PARTY,false,Image.FORMAT_R8,cuts)
        horizons.update(image)
    for mat in materials:
        if dirty:
            mat.set_shader_parameter("observers",origins)
            mat.set_shader_parameter("eyes",n)
        mat.set_shader_parameter("center",center)

func _distance(id: Vector2i, p: Vector2) -> float:
    return p.distance_squared_to((Vector2(id)+Vector2(.5,.5))*(CHUNK*step))

func _plan(center: Vector2):
    var span := CHUNK*step
    var home := Vector2i((center/span).floor())
    var reach := ceili((REACH+span)/span)
    var limit := REACH + span * .75
    queue.clear()
    for y in range(maxi(0,home.y-reach),mini(ceili(land.h/float(CHUNK)),home.y+reach+1)):
        for x in range(maxi(0,home.x-reach),mini(ceili(land.w/float(CHUNK)),home.x+reach+1)):
            var id := Vector2i(x,y)
            if not chunks.has(id) and _distance(id,center) <= limit*limit:
                queue.append(id)
    # Closest chunk is popped first. Keep a buffer to avoid border thrashing.
    queue.sort_custom(func(a,b): return _distance(a,center) > _distance(b,center))
    for id in chunks.keys():
        if _distance(id,center) > (limit+span)*(limit+span):
            chunks[id].queue_free()
            chunks.erase(id)

func update_view(center: Vector2, camera: Camera3D, _dt: float):
    _sight(center)
    var facing := camera.global_basis.z
    block.set_shader_parameter("view_back",Vector2(facing.x,facing.z).normalized())
    var leap := last.distance_squared_to(center)
    if leap > 16.:
        _plan(center)
        last = center
    var budget := Time.get_ticks_usec() + 1800
    var first_view := camera.size*1.1 + step*CHUNK*.75
    while not queue.is_empty():
        if Time.get_ticks_usec() > budget and (leap < 100. or _distance(queue.back(),center)>first_view*first_view): break
        var id: Vector2i = queue.pop_back()
        chunks[id] = _make_chunk(id)

func _chip_mesh() -> ArrayMesh:
    # Fractured, squat slabs. Shared by tiny splinters and loose banks.
    var st := SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    var low := PackedVector3Array()
    var high := PackedVector3Array()
    for i in 7:
        var a := i*TAU/7.
        var radius := 1.+.17*sin(i*7.+.9)
        low.append(Vector3(radius*cos(a),.12*sin(2.*a),radius*sin(a)))
        high.append(Vector3(.76*radius*cos(a)-.11,.8+.22*sin(2.*a),.72*radius*sin(a)+.11))
    st.set_smooth_group(-1)
    for i in 7:
        var j := (i+1)%7
        for v in [low[i],low[j],high[i],high[i],low[j],high[j],high[i],high[j],Vector3(-.2,1.14,.1),low[j],low[i],Vector3(0.,-.66,0.)]:
            st.add_vertex(v)
    st.generate_normals()
    return st.commit()

func _place(batches: Array, index: int, pos: Vector3, size: Vector3, yaw: float,
        tone: float, base: float, lower := false, tilt := 0.):
    var frame := Basis.from_euler(Vector3(tilt,yaw,0.)).scaled_local(size)
    batches[index].append(Transform3D(frame,pos))
    batches[index].append(Color(base,1. if lower else 0.,tone,1.))

func _build_stones(owner_chunk: Node3D, batches: Array):
    for i in batches.size():
        var items: Array = batches[i]
        if items.is_empty(): continue
        var mm := MultiMesh.new()
        mm.transform_format = MultiMesh.TRANSFORM_3D
        mm.use_custom_data = true
        mm.mesh = sources[i]
        mm.instance_count = items.size() >> 1
        for k in mm.instance_count:
            mm.set_instance_transform(k,items[k*2])
            mm.set_instance_custom_data(k,items[k*2+1])
        var rocks := MultiMeshInstance3D.new()
        rocks.multimesh = mm
        rocks.material_override = block
        if i == CHIPS:
            rocks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        owner_chunk.add_child(rocks)

func _corner(x: int, z: int) -> Vector4:
    var wet := 0
    var lip := 0
    var mass := 0
    var water_y := 0
    var shoreline := 0
    var walk := 0
    for v in range(z-1,z+1):
        for u in range(x-1,x+1):
            var i: int = land.id_at(u,v)
            if i < 0: continue
            if land.links[i]:
                walk += 1
                mass += land.high[i]-96
            elif land.tile[i] == land.WATER:
                wet += 1
                water_y += land.high[i]-96+79
                lip += 1
            else:
                lip += 1
                shoreline += land.high[i]-96
    var y := mass*.1/walk if walk > 0 else shoreline*.1/maxi(1,lip-wet)
    var bank := y if walk > 0 or wet == 0 else water_y*.1/wet
    return Vector4(y,minf(1.,lip*.64),minf(1.,wet*.74),bank-.49)

func _platform(p: Vector2) -> bool:
    if p.distance_squared_to(bridge)<19.:
        var offset := (p-bridge).abs()
        if offset.x<2.82 and offset.y<2.96: return true
    if p.distance_squared_to(landing)<27.:
        var local := (p-landing).rotated(Joinery.TURN).abs()
        if local.x<4.2 and local.y<2.89: return true
    return false

func _chips(batches: Array, p: Vector2, axis: Vector2, n: int, size: float, lean: float):
    for i in n:
        var radius := rng.randf_range(.022,size)
        radius *= radius/size
        if radius < .036: continue
        var d := rng.randf()
        var at := p + axis.orthogonal()*rng.randf_range(-1.28,1.28) + axis*d*d*lean
        if not land.open(at,0.) or _platform(at): continue
        var q: Vector3 = land.point(at,-radius*.17)
        _place(batches,CHIPS,q,Vector3(radius,radius*rng.randf_range(.3,.87),radius*rng.randf_range(.5,.91)),
            rng.randf()*TAU,rng.randf(),q.y,false,rng.randf_range(-.37,.37))

func _cliff_stones(batches: Array, grid_pos: Vector2i, corners: Array, near: Array):
    var toward := Vector2.ZERO
    var height := -100.
    var free := 0
    for j in 4:
        if near[j] != land.ROCK:
            toward += Vector2(SIDES[j])
            height = maxf(height,maxf(corners[j].x,corners[(j+1)%4].x))
            free += 1
    if not free: return
    var p := (Vector2(grid_pos)+Vector2(.5,.5))*step
    if toward.is_zero_approx(): toward = Vector2.RIGHT
    var yaw := atan2(toward.x,toward.y) + rng.randf_range(-.22,.22)+PI*(rng.randi()%2)
    var long := rng.randf_range(3.6,5.1) if free == 1 else rng.randf_range(2.66,3.54)
    var wide := rng.randf_range(2.43,2.88)
    var h := rng.randf_range(4.5,8.4)
    var which := rng.randi_range(0,PLATES.size()-1)
    var dims := Vector3(long,h,wide)/sources[which].get_aabb().size
    _place(batches,which,Vector3(p.x,height-.43,p.y),dims,yaw,
        rng.randf(),height,true)
    for j in 4:
        if near[j] == land.ROCK: continue
        var front := Vector2(SIDES[j])
        var edge := p + front*step*.5
        var axis := front.orthogonal()
        for k in 6:
            var toe := edge-front*rng.randf_range(.1,.55)+axis*(k-2.5)*.49
            var slab := Vector3(rng.randf_range(.31,.53),rng.randf_range(.18,.37),rng.randf_range(.28,.47))
            _place(batches,CHIPS,Vector3(toe.x,height-.08,toe.y),slab,atan2(front.x,front.y)+rng.randf_range(-.45,.45),.23,height)
        var shelf := edge-front*.36+axis*rng.randf_range(-.37,.37)
        var s := rng.randf_range(.72,1.3)
        _place(batches,5,Vector3(shelf.x,height-.33,shelf.y),Vector3(.33,.22,.165)*s,
            atan2(front.x,front.y)+rng.randf_range(-.16,.16),rng.randf(),height,true)
        _chips(batches,edge,front,18,.41,1.64)
        _chips(batches,edge,front,25,.13,2.14)

func _lip(wall: TerrainSkin, batches: Array, grid_pos: Vector2i, j: int, p: Vector3, q: Vector3, neighbor: int):
    var water: bool = neighbor == land.WATER
    var stone: bool = neighbor == land.ROCK
    var depth := .88 if water else 8.
    var top := .08 if stone else 0.
    var band := Vector2(SIDES[j])
    var main := (Vector2(grid_pos)+Vector2(.5,.5))*step+band*step*.5
    var right := band.orthogonal()
    var a := Color(.35,.68,.3)
    var b := Color(.18,.29 if water else .01,.3)
    wall.vertex(p+Vector3.UP*top,Vector2.ZERO,a)
    wall.vertex(q+Vector3.UP*top,Vector2.ZERO,a)
    wall.vertex(q-Vector3.UP*depth,Vector2.ZERO,b)
    wall.vertex(p-Vector3.UP*depth,Vector2.ZERO,b)
    wall.quad()
    if stone or land.get_kind(main-band*.5) == land.DECK: return
    var deep: int = land.id_at(grid_pos.x+SIDES[j].x*2,grid_pos.y+SIDES[j].y*2)
    var wide: bool = deep >= 0 and not land.links[deep]
    var count := rng.randi_range(5,9)
    var yaw := atan2(band.x,band.y)
    # Clustered shelves, submerged and broken at different heights. Vary both
    # sides of a channel without altering its traversable collision boundary.
    for k in count:
        var t := (k+rng.randf())/count
        var along := main+right*(t-.5)*step
        var wave := sin(1.42*along.x+1.54*along.y)+.41*sin(4.22*along.x+3.03*along.y)
        var size := rng.randf_range(.32,.83) * (.8+.21*wave)
        var reach := (.17+.17*wave+rng.randf_range(-.13,.14)) if wide else (.03+.11*wave)
        var at := along+band*reach
        var base := lerpf(p.y,q.y,1.-t)
        var rad := size*rng.randf_range(.73,1.18)
        var rise := size*rng.randf_range(.47,1.14)
        var low := base-rise+rng.randf_range(-.21,.06)
        var tilt := rng.randf_range(-.42,.4)
        _place(batches,CHIPS,Vector3(at.x,low,at.y),Vector3(rad,rise,.67*size),
            yaw+rng.randf_range(-1.,1.),rng.randf()*.51,base,false,tilt)
        if water and rng.randf() < .55:
            # Shingles in the shallows; keep single-cell streams open.
            var toe := along+band*(reach+rng.randf_range(.16,.53)*float(wide))
            _place(batches,CHIPS,Vector3(toe.x,base-.6,toe.y),Vector3(rad,.12+.17*size,.34*size),
                yaw+rng.randf_range(-.43,.43),.17,base)
    if water:
        var y := (p.y+q.y)*.5
        var at := main + band*(.16 if wide else .03)
        var size := rng.randf_range(.57,1.13)
        _place(batches,5,Vector3(at.x,y-.69,at.y),
            Vector3(.35,.15,.19 if wide else .11)*size,yaw+rng.randf_range(-.46,.46),.25,y)
        for dir in [-1,1]:
            var turn := main + right*step*.5*float(dir)
            var outer := turn + band*.65 - right*.64*float(dir)
            if land.get_kind(outer + right*step*float(dir)) != land.FLOOR: continue
            # Fill the square inside corners with an underground diagonal shelf.
            var n := rng.randi_range(1,2)
            var lip := turn + band*.33 - right*.31*float(dir)
            _place(batches,n,Vector3(lip.x,y-.68,lip.y),
                Vector3(.34,.096,.27),yaw+float(dir)*.77,.14,y)
    else:
        var y := (p.y+q.y)*.5
        var v := main - band*.48
        _place(batches,rng.randi_range(0,4),Vector3(v.x,y-7.5,v.y),Vector3(.42,.77,.48),
            atan2(band.x,band.y)+rng.randf_range(-.12,.12),.11,y)
    _chips(batches,main,-band,19,.19,1.18)


func _shale(batches: Array, origin: Vector2):
    # Near-flat splinters from one formation. Keep gait and cursor readable.
    var p := origin+Vector2(rng.randf(),rng.randf())*step
    if _on_track(p) or _platform(p): return
    var yaw := .36*sin(p.x*.13+p.y*.045) + .64*cos(p.y*.111)
    var along := Vector2(cos(yaw),-sin(yaw))
    var across := along.orthogonal()
    var length := rng.randf_range(.54,1.9)
    var lead := rng.randf()
    for i in rng.randi_range(4,9):
        var at := p + along*rng.randf_range(-length,length)+across*rng.randf_range(-.55,.55)
        if not land.open(at,.16) or _platform(at): continue
        var v: Vector3 = land.point(at,-.05)
        var radius := rng.randf_range(.19,.62)
        var rise := radius*rng.randf_range(.22,.41)
        _place(batches,CHIPS,v,Vector3(radius,rise,radius*.53),yaw+rng.randf_range(-.24,.24),
            lead*.8,v.y,false,rng.randf_range(-.48,.22))
    _chips(batches,p,across,29,.17,1.04)
    _chips(batches,p,-across,22,.12,.92)

func _shafts(parent: Node3D, id: Vector2i):
    # Broad, cool pools. Warm light follows the hand-held lanterns.
    rng.seed = (id.x*28307 + id.y*7537 + 401)*13
    for j in 3:
        var p := (Vector2(id)+Vector2(rng.randf(),rng.randf()))*CHUNK*step
        if not land.open(p,0.): continue
        var light := OmniLight3D.new()
        light.position = land.point(p,rng.randf_range(3.5,6.8))
        light.light_color = Color("99c8ed" if rng.randf() < .7 else "9cd4d2")
        light.light_energy = rng.randf_range(2.6,6.8)
        light.omni_range = rng.randf_range(8.7,12.9)
        light.omni_attenuation = 1.65
        parent.add_child(light)

func _make_chunk(id: Vector2i) -> Node3D:
    var child := Node3D.new()
    var floor_skin := TerrainSkin.new()
    var wall_skin := TerrainSkin.new()
    var lake_skin := TerrainSkin.new()
    var reeds := Banks.new()
    var cells: Array[Vector4] = []
    var normals := PackedVector3Array()
    var batches := []
    for i in sources.size(): batches.append([])
    var start := id*CHUNK
    var end := Vector2i(mini(start.x+CHUNK,land.w),mini(start.y+CHUNK,land.h))
    var width := end.x-start.x+3
    for z in range(start.y-1,end.y+2):
        for x in range(start.x-1,end.x+2):
            cells.append(_corner(x,z))
    # A halo of one tile makes the central differences match at chunk edges.
    normals.resize(cells.size())
    for z in range(start.y,end.y+1):
        for x in range(start.x,end.x+1):
            var k := (z-start.y+1)*width+x-start.x+1
            var y := cells[k].x
            var left := y if cells[k-1].y >= 1. else cells[k-1].x
            var right := y if cells[k+1].y >= 1. else cells[k+1].x
            var up := y if cells[k-width].y >= 1. else cells[k-width].x
            var down := y if cells[k+width].y >= 1. else cells[k+width].x
            normals[k] = Vector3(left-right,2.*step,up-down).normalized()
    for z in range(start.y,end.y):
        for x in range(start.x,end.x):
            var idx: int = x+land.w*z
            var tile: int = land.tile[idx]
            var grid_pos := Vector2i(x,z)
            var origin := Vector2(grid_pos)*step
            var index := (z-start.y+1)*width+x-start.x+1
            var corners := [cells[index],cells[index+1],cells[index+width+1],cells[index+width]]
            var near := []
            var edge := false
            for d in SIDES:
                var test: int = land.id_at(x+d.x,z+d.y)
                var kind: int = land.tile[test] if test >= 0 else land.ROCK
                near.append(kind)
                if kind != tile: edge = true
            rng.seed = idx*433+1701
            if land.links[idx]:
                var points: Array[Vector3] = []
                for i in 4:
                    var v: Vector4 = corners[i]
                    var at := origin+Vector2(CORNERS[i])*step
                    points.append(Vector3(at.x,v.x,at.y))
                    floor_skin.vertex(points[i],Vector2(v.y,v.z))
                    floor_skin.normals.append(normals[index+CORNERS[i].x+width*CORNERS[i].y])
                floor_skin.quad()
                if edge:
                    for j in 4:
                        if near[j] != land.FLOOR and near[j] != land.DECK:
                            _lip(wall_skin,batches,grid_pos,j,points[j],points[(j+1)%4],near[j])
                            if near[j] == land.WATER and tile != land.DECK: reeds.add(land,grid_pos,SIDES[j])
                if tile == land.DECK: continue
                if rng.randf() < .17:
                    var spot := origin+Vector2(rng.randf(),rng.randf())*step
                    var angle := Vector2.from_angle(rng.randf()*TAU)
                    _chips(batches,spot,angle,17,.265,.68)
                if not edge and rng.randf() < .061:
                    _shale(batches,origin)
                _chips(batches,origin + Vector2(step*.5,0),Vector2.DOWN,6,.092,step)
            elif tile == land.ROCK:
                if not edge: continue
                _cliff_stones(batches,grid_pos,corners,near)
                for j in 4:
                    var at := origin+Vector2(CORNERS[j])*step
                    wall_skin.vertex(Vector3(at.x,corners[j].x+.08,at.y),Vector2.ZERO,Color(.25,.46,.3))
                wall_skin.quad()
            else:
                var tint := 0. if tile == land.WATER else (1. if tile == land.RIFT else .14)
                for i in 4:
                    var v: Vector4 = corners[i]
                    var at := origin+Vector2(CORNERS[i])*step
                    var level := v.w if tile == land.WATER else v.x-6.
                    lake_skin.vertex(Vector3(at.x,level,at.y),Vector2(1.-v.z*.67,tint))
                lake_skin.quad()
    floor_skin.build(child,silt,true)
    wall_skin.build(child,cliff,false)
    lake_skin.build(child,pool,false)
    _build_stones(child,batches)
    reeds.finish(child,bank)
    _shafts(child,id)
    add_child(child)
    return child
