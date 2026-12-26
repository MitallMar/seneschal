extends RefCounted

# One warped lattice shared by floor, cliff feet, shore and crown.
const SUB := 8
const RINGS := 18
const LEVEL := -2.05
var field
var width:int
var depth:int
var stride:int
var gap:float
var terrain:=PackedVector3Array()
var ceiling:=PackedVector3Array()
var bank:=PackedColorArray()
var floor_ix:=PackedInt32Array()
var water_ix:=PackedInt32Array()
var roof_ix:=PackedInt32Array()
var walls:=PackedVector3Array()
var wall_ix:=PackedInt32Array()
var borders:Array=[]
var shore:Array=[]
var eps:=1e-5
var noise:=FastNoiseLite.new()
var area_min:=1.
var shift_max:=0.

func sample(x:int,z:int)->int:
    return x+z*stride

func offset(c:Vector2i)->Vector2:
    var pat:=Vector2.ZERO
    for target in [0,2]:
        var count:=0
        var v:=Vector2.ZERO
        for d in [Vector2i(-1,-1),Vector2i(0,-1),Vector2i(-1,0),Vector2i.ZERO]:
            if field.tile(c+d)==target:
                count+=1
                v+=Vector2(d)+Vector2(.5,.5)
        if count==1 or count==3:
            pat=v*(1. if count==1 else -1.)*.76
            break
    return pat

func wave(at:Vector2,freq:float)->float:
    return noise.get_noise_2d(at.x*freq,at.y*freq)

func profile(pos:Vector2, top:float, base:float, f:float)->Vector3:
    var height:=lerpf(base,top,f)
    var w:=sin(f*PI)
    var warp:=wave(pos+.25*Vector2(height,-height),.21)
    var bend:=Vector2(wave(pos+Vector2(45.,height*.76),.26),wave(pos+Vector2(.66*height,-72.),.27))
    var grain:=Vector2(wave(pos+Vector2(2.,height),.78),wave(pos-Vector2(height,2.),.74))
    var pt:=pos+(bend*.89+grain*.19)*smoothstep(0.,.42,f)+w*.23*Vector2(warp,-warp)
    return Vector3(pt.x,height+warp*w*.39,pt.y)

func _init(grid):
    field=grid
    noise.seed=grid.data.seed
    noise.frequency=1.
    noise.fractal_octaves=3
    width=field.size.x*SUB
    depth=field.size.y*SUB
    stride=width+1
    gap=field.step/SUB
    var displace:={}
    for j in field.size.y+1:
        for i in field.size.x+1:
            var corner:Vector2i=field.origin+Vector2i(i,j)
            displace[corner]=offset(corner)
    for z in depth+1:
        for x in width+1:
            var unit:=Vector2(x,z)/SUB
            var pos:Vector2=unit*field.step-field.offset+Vector2(field.origin)*field.step
            var knot:=Vector2i(unit.round())+Vector2i(field.origin)
            var diff:Vector2=unit-unit.round()
            var q:Vector2=displace[knot]
            var warp:Vector2=q*maxf(0.,1.-2.*absf(diff.x))*maxf(0.,1.-2.*absf(diff.y))
            var rough:=Vector2(wave(pos,.38),wave(pos+Vector2(18.,-7.),.41))*.23
            warp+=rough*(1.-smoothstep(.15,.5,minf(absf(diff.x),absf(diff.y))))
            if x==0 or x==width:warp.x=0.
            if z==0 or z==depth:warp.y=0.
            shift_max=maxf(shift_max,warp.length())
            var p:=pos+warp
            var distance_lake:=9.
            var distance_land:=9.
            var distance_edge:=9.
            var total:=0.
            var level:=0.
            var lake_sum:=0.
            var lake_height:=0.
            var frac:=diff+Vector2(.5,.5)
            for j in 2:
                for i in 2:
                    var c:=knot+Vector2i(i-1,j-1)
                    var k:int=field.index(c)
                    if k<0:continue
                    var weight:float=(frac.x if i else 1.-frac.x)*(frac.y if j else 1.-frac.y)
                    var side:=(diff-Vector2(i-.5,j-.5)).abs()-Vector2(.5,.5)
                    var dist:float=side.max(Vector2.ZERO).length()*field.step
                    if field.mat[k]==1:
                        distance_land=minf(distance_land,dist)
                        total+=weight
                        level+=weight*field.dm[k]*.1
                    elif field.mat[k]==2:
                        distance_lake=minf(distance_lake,dist)
                        lake_sum+=weight
                        lake_height+=weight*field.dm[k]*.1
                    else:distance_edge=minf(dist,distance_edge)
            var y:=level/total if total>eps else -.95
            var rim:=1.-smoothstep(.0,1.25,distance_edge)
            var wet:=1.-smoothstep(.0,1.25,distance_lake)
            if distance_lake<eps:
                # The packet stores bed elevations, not a water surface.
                var d:=smoothstep(.0,1.25,distance_land)
                y=lerpf(LEVEL,lake_height/maxf(.001,lake_sum),d)
            elif total>eps:
                var blend:=smoothstep(.0,1.23,distance_lake)
                var relief:float=.046*wave(p,.89)*smoothstep(.0,.42,.7071068-diff.length())+.11*rim*rim
                y=lerpf(LEVEL,y+relief,blend)
            var top:=6.15+wave(p,.062)*3.2+wave(p,.31)*1.12+wave(p,.68)*.53
            terrain.append(Vector3(p.x,y,p.y))
            ceiling.append(profile(p,top,y,1.))
            bank.append(Color(rim,wet,0.5+.5*wave(p,.13)))
    for z in depth:
        for x in width:
            var idx:=sample(x,z)
            var c:Vector2i=field.origin+Vector2i(x/SUB,z/SUB)
            var code:int=field.tile(c)
            var surf:=floor_ix if code else roof_ix
            quad(surf,idx,idx+1,idx+stride,idx+stride+1)
            if code==2:quad(water_ix,idx,idx+1,idx+stride,idx+stride+1)
            if code==1:continue
            if z%SUB==0:add_side(c,Vector2i.UP,idx,idx+1,code)
            if x%SUB==SUB-1:add_side(c,Vector2i.RIGHT,idx+1,idx+stride+1,code)
            if z%SUB==SUB-1:add_side(c,Vector2i.DOWN,idx+stride+1,idx+stride,code)
            if x%SUB==0:add_side(c,Vector2i.LEFT,idx+stride,idx,code)

func quad(indices:PackedInt32Array,a:int,b:int,c:int,d:int):
    indices.append_array(PackedInt32Array([a,b,c,c,b,d]))

func add_side(cell:Vector2i,outward:Vector2i,i:int,j:int,code:int):
    var other:int=field.tile(cell+outward)
    if other<1:return
    var p:=terrain[i]
    var q:=terrain[j]
    if code==2:
        if other==1:shore.append([p,q,Vector2(outward)])
        return
    borders.append([p,q,Vector2(outward),other])
    var start:=walls.size()
    for ring in range(RINGS+1):
        for id in [i,j]:
            var g:=terrain[id]
            var t:=ceiling[id]
            walls.append(profile(Vector2(g.x,g.z),t.y,g.y,float(ring)/RINGS))
        if ring:
            var a:=start+2*(ring-1)
            quad(wall_ix,a,a+1,a+2,a+3)

# Build indexed surfaces with area-weighted normals. Only used indices contribute.
func build(points:PackedVector3Array,ix:PackedInt32Array,colors:=PackedColorArray())->ArrayMesh:
    var vectors:=PackedVector3Array()
    vectors.resize(points.size())
    for i in range(0,ix.size(),3):
        var a:=ix[i]
        var b:=ix[i+1]
        var c:=ix[i+2]
        var v:=(points[c]-points[a]).cross(points[b]-points[a])
        if points.size()==terrain.size() and colors.size()>0:area_min=minf(area_min,v.y)
        vectors[a]+=v
        vectors[b]+=v
        vectors[c]+=v
    for i in vectors.size():
        vectors[i]=vectors[i].normalized() if vectors[i].length_squared()>1e-10 else Vector3.UP
    var arrays:=[]
    arrays.resize(Mesh.ARRAY_MAX)
    arrays[Mesh.ARRAY_VERTEX]=points
    arrays[Mesh.ARRAY_NORMAL]=vectors
    arrays[Mesh.ARRAY_INDEX]=ix
    if not colors.is_empty():arrays[Mesh.ARRAY_COLOR]=colors
    var result:=ArrayMesh.new()
    result.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
    return result

# Exact barycentric interpolation on the same triangles that are sent to the GPU.
func height(at:Vector2)->float:
    var uv:Vector2=(at+Vector2(field.size)*field.step*.5)/gap
    var x:=floori(uv.x)
    var z:=floori(uv.y)
    for ring in 4:
        for j in range(maxi(z-ring,0),mini(z+ring+1,depth)):
            for i in range(maxi(x-ring,0),mini(x+ring+1,width)):
                if maxi(absi(i-x),absi(j-z))!=ring:continue
                var a:=sample(i,j)
                for k in 2:
                    var p:=terrain[a if not k else a+stride+1]
                    var q:=terrain[a+1]
                    var r:=terrain[a+stride]
                    var s:=Vector2(p.x,p.z)
                    var u:=Vector2(q.x,q.z)-s
                    var v:=Vector2(r.x,r.z)-s
                    var num:=u.cross(v)
                    if absf(num)<1e-8:continue
                    var f:=(at-s).cross(v)/num
                    var g:=u.cross(at-s)/num
                    if f>=-eps and g>=-eps and f+g<=1.+eps:
                        return p.y+(q.y-p.y)*f+(r.y-p.y)*g
    return -100.
