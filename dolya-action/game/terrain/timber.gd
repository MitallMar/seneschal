extends RefCounted
## Static workshop pieces are batched by place, not by nail. UV.x follows
## the fibre or the run of the rope. Material tags live in vertex alpha.
const LANDING := Vector2(2.6,-2.1)
const TURN := 1.19
const WOOD := 0
const METAL := 1
const TWINE := 2
const LINEN := 3
const LIGHT := 4
const PAINT := 5
const OAK := "725038"
const END := "553727"
const DARK := "493025"
const BAND := "504b45"
const IRON := "363638"
const NAIL := "887b63"
const BRASS := "c19353"
const ROPE := "b99a6d"
const RED := "903528"
const CREAM := "eedbb1"
const PLANKS := ["79553a","8d6645","77503a","886244","715039","85654d"]
var points := PackedVector3Array()
var normals := PackedVector3Array()
var colors := PackedColorArray()
var tex := PackedVector2Array()
var indices := PackedInt32Array()
var rng := RandomNumberGenerator.new()
var marks := PackedVector3Array()

static func finish_material() -> ShaderMaterial:
    var mat := ShaderMaterial.new()
    mat.shader = load("res://terrain/timber.gdshader")
    mat.set_shader_parameter("grain",load("res://terrain/rocky_trail_diff_1k.jpg"))
    mat.set_shader_parameter("grit",load("res://terrain/gravelly_sand_rough_1k.jpg"))
    return mat

func _init(seed_value: int):
    rng.seed = seed_value

func mount(parent: Node3D, mat: Material):
    if points.is_empty(): return
    var data := []
    data.resize(Mesh.ARRAY_MAX)
    data[Mesh.ARRAY_VERTEX] = points
    data[Mesh.ARRAY_NORMAL] = normals
    data[Mesh.ARRAY_COLOR] = colors
    data[Mesh.ARRAY_TEX_UV] = tex
    data[Mesh.ARRAY_INDEX] = indices
    var mesh := ArrayMesh.new()
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,data)
    var body := MeshInstance3D.new()
    body.mesh = mesh
    body.material_override = mat
    parent.add_child(body)

func _ink(col: String, kind: int, variation := .085) -> Color:
    var c := Color(col).srgb_to_linear()*rng.randf_range(1.-variation,1.+variation)
    c.a = kind*.1
    return c

func _face(a: Vector3,b: Vector3,c: Vector3,d: Vector3,color: Color,shift := Vector2.ZERO):
    var i := points.size()
    var n := (b-a).cross(d-a).normalized()
    if n.is_zero_approx(): return
    var length := a.distance_to(d)
    var width := a.distance_to(b)
    points.append_array(PackedVector3Array([a,b,c,d]))
    for k in 4:
        colors.append(color)
        normals.append(n)
    tex.append_array(PackedVector2Array([shift,shift+Vector2(0,width),
        shift+Vector2(length,width),shift+Vector2(length,0)]))
    indices.append_array(PackedInt32Array([i,i+2,i+1,i,i+3,i+2]))

func _cap(verts: PackedVector3Array, normal: Vector3, color: Color):
    var i := points.size()
    var u := verts[0].direction_to(verts[1])
    var v := u.cross(normal)
    points.append_array(verts)
    for k in verts.size():
        var p := verts[k]-verts[0]
        tex.append(Vector2(p.dot(u),p.dot(v)))
        colors.append(color)
        normals.append(normal)
        if k >= 2: indices.append_array(PackedInt32Array([i,i+k,i+k-1]))

func _loft(start: Vector3,end: Vector3,profile: PackedVector2Array,col: String, kind: int, end_scale := 1., roll := 0.):
    var z := start.direction_to(end)
    var x := z.cross(Vector3.UP if absf(z.y)<.97 else Vector3.FORWARD).normalized().rotated(z,roll)
    var y := z.cross(x)
    var a := PackedVector3Array()
    var b := PackedVector3Array()
    var off := Vector2(rng.randf()*9.,rng.randf()*8.)
    for position in profile:
        var offset := x*position.x + y*position.y
        a.append(start+offset)
        b.append(end+offset*end_scale)
    for i in a.size():
        var j := (i+1)%a.size()
        _face(a[i],a[j],b[j],b[i],_ink(col,kind),off)
        off.y += a[i].distance_to(a[j])
    a.reverse()
    _cap(a,-z,_ink(col,kind))
    _cap(b,z,_ink(col,kind))

func _profile(width: float,height: float) -> PackedVector2Array:
    var w := width*.5
    var h := height*.5
    var bevel := minf(.023,minf(width,height)*.13)
    var shape := PackedVector2Array([
        Vector2(-w+bevel,-h),Vector2(w-bevel,-h),Vector2(w,-h+bevel),Vector2(w,h-bevel),
        Vector2(w-bevel,h),Vector2(-w+bevel,h),Vector2(-w,h-bevel),Vector2(-w,-h+bevel)])
    return shape

func beam(start: Vector3,end: Vector3,width: float,height: float,col:=OAK,kind:=WOOD,roll:=0.):
    _loft(start,end,_profile(width,height),col,kind,1.,roll)

func shaft(a: Vector3,b: Vector3,r: float,col:=OAK,kind:=WOOD,ratio:=1.,sides:=10):
    var shape := PackedVector2Array()
    for i in sides: shape.append(Vector2.from_angle(i*TAU/sides)*r)
    _loft(a,b,shape,col,kind,ratio)

func hoop(center: Vector3,axis: Vector3,r: float,width: float,depth: float,col: String,kind: int,n:=24):
    var x := axis.cross(Vector3.FORWARD if absf(axis.y)>.97 else Vector3.UP).normalized()
    var y := axis.cross(x)
    var h := .5*depth*axis
    var a := x
    var stamp := _ink(col,kind)
    for i in range(1,n+1):
        var t := i*TAU/n
        var b := x*cos(t)+y*sin(t)
        var p := center + a*r
        var q := center + b*r
        var u := p - a*width
        var v := q - b*width
        var uv := Vector2(t*r,0.)
        # Outer and inner rims. The end grain is hidden under iron hoops.
        _face(p-h,q-h,q+h,p+h,stamp,uv)
        _face(v-h,u-h,u+h,v+h,stamp,uv)
        _face(p+h,q+h,v+h,u+h,stamp,uv)
        _face(p-h,u-h,v-h,q-h,stamp,uv)
        a = b

func peg(p: Vector3,axis:=Vector3.UP,r:=.037):
    shaft(p-axis*.018,p+axis*.022,r,NAIL,METAL,.87,6)

func cable(a: Vector3,b: Vector3,droop: float,r:=.035,color:=ROPE):
    var previous := a
    var n := maxi(2,ceili(a.distance_to(b)*3.))
    for j in range(1,n+1):
        var t := j/float(n)
        var point := a.lerp(b,t)-Vector3.UP*droop*4.*t*(1.-t)
        shaft(previous,point,r,color,TWINE,1.,6)
        previous = point

func wraps(p: Vector3,axis: Vector3,outer: float,spacing: float,n: int):
    for i in n:
        var v := p + axis*spacing*(i-.5*(n-1))
        hoop(v,axis,outer+rng.randf_range(-.005,.005),spacing*.82,spacing*.89,ROPE,TWINE,14)

func coil(p: Vector3,outer: float):
    for i in 4:
        hoop(p+Vector3.UP*(.023+.015*i),Vector3.UP,outer-.055*i,.052,.052,ROPE,TWINE,19)
    cable(p+Vector3.RIGHT*outer,p+Vector3(.34,.035,.68),-.046,.027)

func barrel(p: Vector3,size := 1.):
    var mid := p+Vector3.UP*.54*size
    var r := .45*size
    shaft(p,mid,r*.88,"744c30",WOOD,1.14,16)
    shaft(mid,p+Vector3.UP*size*1.08,r,"835535",WOOD,.88,16)
    for i in 3:
        var v: Vector3 = p+Vector3.UP*size*[.11,.52,.985][i]
        hoop(v,Vector3.UP,r*(1.053 if i == 1 else .955),.043*size,.084*size,BAND,METAL,16)
    shaft(p+Vector3.UP*1.056*size,p+Vector3.UP*1.09*size,r*.79,"9c7150",WOOD,1.,16)
    for dx: float in [-.16,.16]:
        var v := p+Vector3(dx,1.094,0)*size
        beam(v-Vector3.FORWARD*.31*size,v+Vector3.FORWARD*.31*size,.017,.007,DARK)
    peg(p+Vector3(.12,1.09,-.16)*size,Vector3.UP,.055*size)

func chest(p: Vector3,size:=1.):
    var x := Vector3.RIGHT*size
    var z := Vector3.BACK*size
    var y := Vector3.UP*size
    for i in 5:
        var v := p+z*(i-2)*.164
        beam(v-x*.53+y*.723,v+x*.53+y*.723,.156*size,.055*size,PLANKS[i])
    for s: float in [-1.,1.]:
        for i in 4:
            var v := p+y*(.1+.179*i)
            beam(v-x*.49+z*.37*s,v+x*.49+z*.37*s,.071*size,.173*size,PLANKS[i])
            beam(v+x*.49*s-z*.41,v+x*.49*s+z*.41,.072*size,.173*size,PLANKS[i+1])
        for t: float in [-1.,1.]:
            var v := p+x*.47*s+z*.40*t
            beam(v,v+y*.78,.12*size,.104*size,DARK)
            peg(v+y*.66+z*.05*t,Vector3.BACK*t)
        var u := p+x*.425*s+y*.775
        beam(u-z*.45,u+z*.45,.072*size,.046*size,BAND,METAL)
        beam(p+z*.42*s-x*.44+y*.09,p+z*.42*s+x*.44+y*.69,.057*size,.093*size,"956c49")
    beam(p-x*.36-z*.32+y*.77,p+x*.36+z*.32+y*.77,.13*size,.044*size,"966d49")

func lamp(p: Vector3):
    var up := Vector3.UP
    shaft(p-up*.17,p+up*.17,.126,"ffad36",LIGHT,1.,6)
    shaft(p-up*.203,p-up*.141,.167,BRASS,METAL,1.,8)
    shaft(p+up*.153,p+up*.256,.194,BAND,METAL,.32,8)
    shaft(p+up*.249,p+up*.295,.059,BRASS,METAL,1.,7)
    hoop(p+up*.348,Vector3.FORWARD,.072,.022,.028,BRASS,METAL,9)
    for i in 6:
        var v := p+.134*Vector3(cos(i*PI/3.),0,sin(i*PI/3.))
        shaft(v-up*.154,v+up*.165,.014,IRON,METAL,1.,4)
    marks.append(p)

func _wheel(center: Vector3,side: float):
    var x := Vector3.RIGHT*side
    var y := Vector3.UP
    var z := Vector3.BACK
    hoop(center,x,1.04,.132,.18,OAK,WOOD,24)
    hoop(center,x,1.069,.046,.16,BAND,METAL,24)
    for i in 10:
        var angle := i*TAU/10.
        var radial := y*cos(angle)+z*sin(angle)
        shaft(center+radial*.14,center+radial*.94,.081,"9c7042",WOOD,.72,7)
        peg(center+x*.094+radial*.971,x,.033)
    shaft(center-x*.14,center+x*.17,.239,END,WOOD,1.,14)
    hoop(center+x*.157,x,.262,.064,.073,BRASS,METAL,14)
    shaft(center+x*.164,center+x*.43,.108,BAND,METAL,1.,12)
    var crank := center+x*.414
    var handle := crank+y*.36-z*.31
    beam(crank,handle,.122,.083,NAIL,METAL)
    shaft(handle,handle+x*.247,.053,"b1844c",WOOD,1.,9)
    peg(handle+x*.248,x,.059)

func _hoist():
    var x := Vector3.RIGHT
    var y := Vector3.UP
    var z := Vector3.BACK
    var axle := Vector3(0,1.34,6.22)
    shaft(axle-x*2.7,axle+x*2.7,.135,BAND,METAL,1.,12)
    shaft(axle-x*1.14,axle+x*1.14,.42,END,WOOD,1.,18)
    wraps(axle,x,.514,.092,20)
    for side: float in [-1.,1.]:
        var bearing := axle+x*1.21*side
        shaft(bearing-x*.13,bearing+x*.13,.60,OAK,WOOD,1.,20)
        hoop(bearing,x,.64,.074,.219,BAND,METAL,20)
        for t: float in [-.6,.6]:
            var foot := bearing-y*1.19+z*t
            beam(foot,bearing,.23,.22,DARK)
            peg(foot+y*.11,x*side,.052)
        _wheel(axle+x*1.79*side,side)
        var pulley := Vector3(.69*side,4.31,5.54)
        beam(pulley-x*.25+y*.28,pulley+x*.25+y*.28,.34,.15,NAIL,METAL)
        shaft(pulley-x*.22,pulley+x*.22,.221,BAND,METAL,1.,12)
        for s: float in [-1.,1.]:
            hoop(pulley+x*s*.097,x,.28,.071,.061,BRASS,METAL,16)
        cable(axle+x*.69*side-z*.49,pulley+z*.213,.0,.054)
        cable(pulley+y*.231,Vector3(1.11*side,4.22,2.52),.057,.05)
        # Iron pawl and locking handle beside the winding drum.
        var toe := Vector3(side*2.22,.19,5.54)
        beam(toe-z*.37,toe+z*.47,.35,.21,END)
        var jaw := toe+y*.69
        beam(toe,jaw,.152,.142,BAND,METAL)
        shaft(jaw-x*.14,jaw+x*.14,.128,BRASS,METAL,1.,9)
        var grip := jaw+y*.58-z*.43
        beam(jaw,grip,.073,.065,BAND,METAL)
        shaft(grip-x*.17,grip+x*.17,.071,"a67845",WOOD,1.,9)

func _banner(p: Vector3,across: Vector3,out: Vector3,w: float,drop: float):
    # A cut linen pennon with the guild's two chalk strokes, readable from above.
    var y := Vector3.UP
    var left := p-across*w*.5
    var right := p+across*w*.5
    var bottom := p-y*drop+out*.143+across*.023
    _face(left,right,bottom+across*w*.45,bottom-across*w*.45,_ink(RED,LINEN))
    for s: float in [-1.,1.]:
        var side := across*(w*s)
        beam(p+side*.47,bottom+side*.416,.03,.021,"bf8952",TWINE)
        var v := p+side*.13
        beam(v-y*(drop*.65)+out*.12-across*.084,v-y*(drop*.29)+out*.065+across*.084,.066,.044,CREAM,PAINT)


func _floor(ground,frame: Transform3D,local: Vector3) -> Vector3:
    var p := frame*local
    return Vector3(local.x,ground.altitude(Vector2(p.x,p.z))-frame.origin.y,local.z)

func _board(ground,frame: Transform3D,z: float,span: float,width: float,i: int):
    var col: String = PLANKS[(i*5)%PLANKS.size()]
    var shift := rng.randf_range(-.005,.005)
    var a := Vector3(-span,0.,z)
    var b := Vector3(span,0.,z)
    var profile := _profile(width,.144)
    var color := _ink(col,WOOD)
    var uv := Vector2(rng.randf()*9.,rng.randf()*7.)
    var previous := PackedVector3Array()
    for k in 7:
        var point := _floor(ground,frame,a.lerp(b,k/6.))+Vector3.UP*(-.036+shift)
        var ring := PackedVector3Array()
        for v in profile:
            ring.append(point+Vector3(0.,-v.y,v.x))
        if k == 0:
            previous = ring
            var cap := ring.duplicate()
            cap.reverse()
            _cap(cap,Vector3.LEFT,color)
            continue
        var stamp := uv
        for edge in profile.size():
            var next := (edge+1)%profile.size()
            _face(previous[edge],previous[next],ring[next],ring[edge],color,stamp)
            stamp.y += profile[edge].distance_to(profile[next])
        uv.x += span/3.
        previous = ring
    _cap(previous,Vector3.RIGHT,color)
    var nails := [span-.19,.897*span] if span>2.9 else [span-.39]
    for s: float in [-1.,1.]:
        for dx in nails:
            var v := _floor(ground,frame,Vector3(dx*s,0.,z+s*.05))
            peg(v+Vector3.UP*(.036+shift),Vector3.UP,.034)

func lift(ground,frame: Transform3D):
    var x := Vector3.RIGHT
    var y := Vector3.UP
    var z := Vector3.BACK
    # Solid sleeper bed, contrasting end grain, wrought nail heads.
    for dx: float in [-2.54,-1.23,1.23,2.54]:
        beam(Vector3(dx,-.121,1.92),Vector3(dx,-.121,7.17),.31,.27,END)
    for i in 15:
        _board(ground,frame,2.2+i*.34,3.051+.048*sin(i*8.46),.328,i)
    for s: float in [-1.,1.]:
        var dx := 2.7*s
        for depth: float in [2.4,6.65]:
            var p := Vector3(dx,0,depth)
            beam(p-y*.29,p+y*4.86,.395,.402,OAK)
            for h: float in [.25,.58,2.989,4.12,4.72]:
                beam(p+y*(h-.083),p+y*(h+.083),.449,.45,BAND,METAL)
                peg(p+y*h+x*.23*s,x*s,.045)
                peg(p+y*h-z*.23,-z,.045)
            beam(p+y*3.13,p-x*s*1.11+y*4.33,.23,.27,"886043")
            var direction := 1. if depth < 4. else -1.
            beam(p+y*3.07,p+z*direction*.876+y*4.18,.215,.258,"896141")
            if depth < 4:
                var hook := p+y*2.67-z*.46
                beam(p+y*2.67,hook,.071,.078,BAND,METAL)
                beam(p+y*2.31,hook,.042,.044,BAND,METAL)
                lamp(hook-y*.413)
                wraps(p+y*1.74,y,.276,.063,3)
        beam(Vector3(dx,4.226,2.17),Vector3(dx,4.226,6.94),.274,.303,DARK)
        for depth: float in [3.8,5.49]:
            var post := Vector3(dx,0,depth)
            beam(post,post+y*1.212,.159,.162,OAK)
            shaft(post+y*1.07,post+y*1.143,.126,BAND,METAL,1.,8)
        for h: float in [.54,1.04]:
            beam(Vector3(dx,h,2.4),Vector3(dx,h,3.8),.132,.128,OAK)
            beam(Vector3(dx,h,5.49),Vector3(dx,h,6.64),.132,.128,OAK)
            if s > 0: beam(Vector3(dx,h,3.8),Vector3(dx,h,5.49),.132,.128,OAK)
        for zz: float in [3.,5.72]:
            coil(_floor(ground,frame,Vector3(dx*.87,0.,zz))+y*.05,.32)
    for depth: float in [2.4,6.65]:
        var v := z*depth+y*4.449
        beam(v-x*3.29,v+x*3.29,.447,.41,"765035")
        beam(v-x*3.36+y*.215,v+x*3.36+y*.215,.493,.05,"674123")
        for dx: float in [-3.05,-2.391,-1.42,1.42,2.391,3.05]:
            beam(v+x*(dx-.08),v+x*(dx+.08),.494,.53,BAND,METAL)
            peg(v+x*dx+y*.264)
    var upper := y*4.29+z*5.54
    beam(upper-x*2.7,upper+x*2.7,.246,.239,END)
    _hoist()
    # Gate cloth faces the landing and catches the lamp behind it.
    _banner(Vector3(-2.87,4.07,2.94),z,-x,.78,1.33)
    _banner(Vector3(2.46,4.04,3.37),z,-x,.85,1.62)
    for i in 2:
        var foot := _floor(ground,frame,Vector3(-3.17-i*.286,0.,4.67))-y*.046
        beam(foot-z*.811,foot+z*.811,.276,.155,PLANKS[i+1])
        for end: float in [-.68,.68]: peg(foot+z*end+y*.076)
    var crate := _floor(ground,frame,Vector3(3.55,0.,3.8))
    chest(crate)
    chest(_floor(ground,frame,Vector3(3.66,0.,4.97)),1.31)
    chest(crate+Vector3(-.03,.791,-.05),.67)
    var cask := _floor(ground,frame,Vector3(-3.64,0.,3.16))
    barrel(cask)
    barrel(_floor(ground,frame,Vector3(-3.7,0.,6.02)),.91)
    barrel(_floor(ground,frame,Vector3(-3.58,0.,6.95)),.71)
    coil(cask+y*1.098,.287)
    # Iron tie plates and a recessed pull ring at the loading hatch.
    for side: float in [-1.,1.]:
        for k in 4:
            var foot := _floor(ground,frame,Vector3(side*1.65,0.,2.21+k*.78))+y*.047
            var head := _floor(ground,frame,Vector3(side*1.65,0.,2.99+k*.78))+y*.047
            beam(foot,head,.119,.022,BAND,METAL)
            peg(foot+y*.007)
    var hatch := _floor(ground,frame,Vector3(-.96,0.,3.46))+y*.044
    beam(hatch-x*.21,hatch+x*.21,.289,.03,END)
    hoop(hatch+y*.024,y,.151,.033,.031,NAIL,METAL,14)
    # Leather-topped wheel chocks beside the hand lever.
    for i in 3:
        var p := _floor(ground,frame,Vector3(.76+i*.17,0,3.47))+y*.098
        beam(p-z*.31,p+z*.34,.149,.106,DARK)
    cable(_floor(ground,frame,Vector3(.73,0.,3.55))+y*.154,
        _floor(ground,frame,Vector3(1.17,0.,3.55))+y*.154,-.069,.026)

func bollard(p: Vector3, height: float):
    var top := p+Vector3.UP*height
    shaft(p-Vector3.UP*.38,top,.131,OAK,WOOD,.91,9)
    for level in [.13,height-.082]:
        shaft(p+Vector3.UP*(level-.045),p+Vector3.UP*(level+.045),.146,BAND,METAL,1.,9)
    wraps(top-Vector3.UP*.226,Vector3.UP,.171,.044,3)

func deck(ground,center: Vector2):
    # Follow the same surveyed corner height on both sides of each board.
    var y := Vector3.UP
    var h: float = ground.altitude(center)
    for i in 20:
        var z := (i-9.5)*.274
        var half := 2.53+.073*sin(2.348*i)
        var frame := Transform3D(Basis.IDENTITY,ground.point(center))
        _board(ground,frame,z,half,.256,i)
        if i in [3,4,13,14,15]:
            var x := -1.68 if i < 10 else 1.68
            var p := _floor(ground,frame,Vector3(x,0,z))+y*.042
            beam(p-Vector3.BACK*.14,p+Vector3.BACK*.14,.131,.023,BAND,METAL)
            peg(p+y*.01)
    for x: float in [-2.37,2.37]:
        var a := Vector3(x,ground.altitude(center+Vector2(x,-2.38))-h,-2.38)
        var b := Vector3(x,ground.altitude(center+Vector2(x,2.38))-h,2.38)
        beam(a-y*.141,b-y*.141,.28,.27,END)
        beam(a+y*.122,b+y*.122,.17,.138,DARK)
        for post: Vector3 in [a,b]:
            bollard(post,1.301)
            var outer := post + Vector3.RIGHT*signf(x)*.37
            beam(outer-y*.32,post+y*.57,.13,.115,OAK)
            if x*post.z>0:lamp(post+y*1.51)
        cable(a+y*1.085,b+y*1.085,.296,.043)
        cable(a+y*.656,b+y*.656,.22,.031,"937957")
        var brace := a.lerp(b,.55)
        shaft(brace-y*.44,brace+y*.821,.092,OAK,WOOD,.92,9)
        wraps(brace+y*.768,y,.119,.035,3)
        if x>0: _banner(brace+y*.77,Vector3.BACK,Vector3.RIGHT,.49,.59)
        cable(a+y*.995,a+Vector3(-.14,.44,.12),.067,.029)
        cable(b+y*1.015,b+Vector3(.14,.34,.12),.095,.032)

func marker(lit: bool):
    var y := Vector3.UP
    var x := Vector3.RIGHT
    var z := Vector3.BACK
    bollard(Vector3.ZERO,1.43)
    # A two-sided painted wayboard with the cut pair also on its upper lip.
    var p := y*.966
    for side: float in [-1.,1.]:
        var v := p+z*side*.155
        beam(v-x*.375,v+x*.375,.079,.493,"773825")
        beam(v-x*.389-y*.244,v+x*.389-y*.244,.107,.049,DARK)
        for t: float in [-.297,.297]: peg(v+x*t+z*side*.047,z*side,.026)
        for dx: float in [-.096,.096]:
            var face := v+x*dx+z*.051*side
            var slash := y*.166+x*.081*side
            beam(face-slash,face+slash,.026,.067,CREAM,PAINT)
    beam(p-x*.407+y*.25,p+x*.407+y*.25,.43,.045,END)
    for dx: float in [-.121,.121]:
        var top := p+x*dx+y*.281
        beam(top-z*.153-x*.047,top+z*.153+x*.047,.045,.02,CREAM,PAINT)
    if lit:
        lamp(y*1.643)
    else:
        shaft(y*1.39,y*1.52,.146,BRASS,METAL,.11,8)
    for dx: float in [-.156,.136]:
        beam(y*.51,Vector3(dx,.022,-.15),.067,.073,DARK)

func post():
    chest(Vector3(1.4,0,-1.3))
    chest(Vector3(2.6,.03,-1.2),1.15)
    chest(Vector3(2.5,.926,-1.2),.75)
    barrel(Vector3(3.71,-.07,-1.14),.91)
    coil(Vector3(2.55,1.544,-1.21),.296)
    lamp(Vector3(1.4,1.04,-1.3))
    var tripod := Vector3(-1.6,.07,-1.5)
    var y := Vector3.UP
    for angle: float in [0.,2.094,4.188]:
        var foot := tripod + Vector3(.66*cos(angle),-.171,.66*sin(angle))
        shaft(foot,foot.lerp(tripod+y*1.51,1.16),.051,OAK,WOOD,.85,7)
    for i in 7:
        var off := Vector3(cos(i*1.64),0,sin(i*1.64))
        var v := tripod+y*(.02+.03*i)
        shaft(v-off*.43,v+off*.43,.065,END,WOOD,.92,6)
    wraps(tripod+y*1.54,y,.128,.045,3)
    shaft(tripod+y*.36,tripod+y*.701,.239,IRON,METAL,1.45,12)
    hoop(tripod+y*.686,y,.374,.045,.104,BAND,METAL,14)
    shaft(tripod+y*.74,tripod+y*.785,.316,BAND,METAL,.24,12)
    for side: float in [-1.,1.]:
        cable(tripod+Vector3.RIGHT*side*.307+y*.666,tripod+y*1.148,.104,.018,BAND)
    shaft(tripod+y*1.084,tripod+y*1.514,.024,IRON,METAL,1.,6)
    shaft(tripod+y*.155,tripod+y*.271,.183,"ee5a12",LIGHT,.42,8)
    marks.append(tripod+y*.31)
