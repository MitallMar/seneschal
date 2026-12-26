extends RefCounted

var w
var grid
var base
var test
var floor_hit:TriangleMesh
var roof_hit:TriangleMesh
var wall_hit:TriangleMesh
var lake_hit:TriangleMesh
var decor:={}
var min_decor:=10.
var min_separation:=9.
var jumps:=0.
var max_y_error:=0.
var contacts:=0
var misses:=0
var sample_count:=0
var offset_count:=0

func check(ok:bool,what:String):
    test.valid(ok,what)

func probe(mesh:TriangleMesh,p:Vector2,top:=20.,bottom:=-15.)->float:
    var hit:=mesh.intersect_segment(Vector3(p.x,top,p.y),Vector3(p.x,bottom,p.y))
    return -100. if hit.is_empty() else hit.position.y

func run(world,driver):
    w=world
    grid=w.field
    base=w.base
    test=driver
    floor_hit=w.ground.mesh.generate_triangle_mesh()
    wall_hit=w.cliffs.mesh.generate_triangle_mesh()
    roof_hit=w.roof.mesh.generate_triangle_mesh()
    lake_hit=w.pool.mesh.generate_triangle_mesh()
    check(base.area_min>.001,"terrain folded")
    check(w.scatter.pinches==1,"missing diagonal marker")
    var stored:=FileAccess.get_sha256("res://data.json")
    check(stored=="e7376b420d197e951bea0a02f03395f458633a6c47edd585c43cdc179a194392","input hash")
    index_decor()
    cells()
    for path in 2:walk(path)
    w.scatter.lighter(true)
    decor.clear()
    index_decor()
    cells()
    for path in 2:walk(path)
    w.scatter.lighter(false)
    check(jumps<.07,"jump in procession")
    check(min_separation>1.18,"formation overlaps")
    check(min_decor>.43 and min_decor<1.6,"rock intrusion at passage")
    check(max_y_error<.001,"collision height differs from mesh")
    check(not contacts,"blocked path in scene")
    check(not misses,"hole in floor")
    test.note("Probes %d + %d lateral, obstruction %d, holes %d, height error max %.6f m, minimum prop bound %.3f m"%[sample_count,offset_count,contacts,misses,max_y_error,min_decor])
    test.note("Movement 60 Hz max displacement %.5f m, minimum spacing %.4f m"%[jumps,min_separation])

func index_decor():
    var count:=0
    var readback:=0
    var window:=DisplayServer.get_name()!="headless"
    for part in w.scatter.get_children():
        var mm:MultiMesh=part.multimesh
        for i in mm.instance_count:
            var transform:Transform3D=w.scatter.groups[part.get_meta("cluster")][i]
            if mm.get_instance_transform(i).is_equal_approx(transform):readback+=1
            if window:transform=mm.get_instance_transform(i)
            var box:AABB=part.global_transform*transform*mm.mesh.get_aabb()
            var rect:=Rect2(box.position.x,box.position.z,box.size.x,box.size.z)
            var lo:Vector2i=grid.cell(rect.position-Vector2.ONE*1.6)
            var hi:Vector2i=grid.cell(rect.end+Vector2.ONE*1.6)
            for x in range(lo.x,hi.x+1):
                for z in range(lo.y,hi.y+1):
                    var key:=Vector2i(x,z)
                    if not decor.has(key):decor[key]=[]
                    decor[key].append(rect)
            count+=1
    test.note("MultiMesh readback %d/%d window=%s"%[readback,count,window])
    if window:check(readback==count,"renderer transforms")
    check(count==w.scatter.bounds.size() and count>100,"incomplete MultiMesh")
    test.note("MultiMesh %d rocks in %d groups, %d triangles, %d rejected placements"%[count,w.scatter.get_child_count(),w.scatter.lite_tri if w.scatter.simplified else w.scatter.triangles,w.scatter.rejected])

func clear_at(at:Vector2,expected:float,across:Vector2):
    sample_count+=1
    var y:=probe(floor_hit,at)
    if y<-50.:
        misses+=1
        return
    max_y_error=maxf(max_y_error,absf(y-expected))
    for box in decor.get(grid.cell(at),[]):
        min_decor=minf(min_decor,at.distance_to(at.clamp(box.position,box.end)))
    for lane in [-1,0,1]:
        var p:Vector2=at+across*.42*lane
        if lane:
            if probe(floor_hit,p)<-50.:misses+=1
            offset_count+=1
        if probe(roof_hit,p)>-50. or probe(wall_hit,p,y+2.25,y-.11)>-50. or probe(lake_hit,p)>-50.:
            contacts+=1
            if contacts<4:test.note("Obstacle "+str(p))

func cells():
    var edges:=[0,0]
    var blocked:=0
    var outside:=0
    var floor_count:=0
    var worst:=0.
    var surface_error:=0
    var exit_error:=0
    var edge_error:=0
    var centers:=[0,0,0]
    # North, west, south, east independently of the controller's direction table.
    for z in range(522,560):
        for x in range(381,409):
            var c:=Vector2i(x,z)
            var p:=Vector2((x-394.5)*2.5,(z-540.5)*2.5)
            var j:=(z-522)*28+x-381
            var tile:int=grid.mat[j]
            check(grid.cell(p)==c and grid.center(c)==p,"grid origin")
            var ground:=probe(floor_hit,p)
            var lake:=probe(lake_hit,p)
            var roof:=probe(roof_hit,p)
            centers[tile]+=1
            if tile==0:
                if roof<1. or ground>-50. or lake>-50.:surface_error+=1
            else:
                worst=maxf(worst,absf(ground-grid.dm[j]*.1))
                if roof>-50. or (tile==1 and lake>-50.) or (tile==2 and absf(lake-base.LEVEL)>.001):surface_error+=1
            if tile==1:floor_count+=1
            for k in [3,2,1,0]:
                var step:Vector2i=[Vector2i(1,0),Vector2i(0,1),Vector2i(-1,0),Vector2i(0,-1)][k]
                var next:=c+step
                var inside:=Rect2i(381,522,28,38).has_point(next)
                var passable:bool=inside and tile==1 and grid.mat[j+step.x+step.y*28]==1
                for shift in [0,4]:
                    var allowed:bool=grid.allowed(c,k,shift)
                    if allowed!=passable:edge_error+=1
                    if allowed:edges[shift/4]+=1
                if not inside and (grid.links[j]&(1<<k)):
                    outside+=1
                    if grid.allowed(c,k,0):exit_error+=1
                if tile==1 and inside and not passable:
                    blocked+=1
                    var q:=p+Vector2(step)*2.5
                    if grid.tile(next)==0:
                        var hit:=wall_hit.intersect_segment(Vector3(p.x,ground+1.,p.y),Vector3(q.x,ground+1.,q.y))
                        if hit.is_empty():exit_error+=1
                    elif probe(lake_hit,q)<-50.:exit_error+=1
                if passable and k<=1:
                    for tick in 11:
                        var q:=p+Vector2(step)*.25*tick
                        clear_at(q,base.height(q),Vector2(step).orthogonal())
    check(centers==[664,322,78] and floor_count==322,"tile counts")
    check(not edge_error and edges==[1130,1130],"clipped graph")
    check(outside==8 and not exit_error,"wall / water / crop")
    check(worst<.001 and not surface_error,"surface at cell centres")
    check(grid.paths[0].size()==15 and grid.haulable==[true,true],"route profiles")
    check(grid.route(grid.A,grid.B,4).size()==15 and grid.route(grid.B,grid.A,4).size()==15,"cargo detour")
    test.note("Centres "+str(centers)+" invalid %d height delta %.7f m, warp %.3f m, min signed twice-area %.6f"%( [surface_error,worst,base.shift_max,base.area_min] ))
    test.note("Legal directed edges "+str(edges)+" mismatches %d, blocked %d, clipped %d, false exits %d"%[edge_error,blocked,outside,exit_error])

func walk(id:int):
    w.set_path(id)
    var path:Array=grid.paths[id]
    var before:Array=w.members.duplicate()
    var traces:=[[],[],[]]
    var returned:=[[],[],[]]
    var travelled:=[0.,0.,0.]
    var first_seen:=-1.
    var steps:=0
    var off_link:=0
    var outbound:=true
    var saw_end:=false
    check(not w.cargo_seen,"early reveal")
    w.walking=true
    while w.walking and steps<12000:
        steps+=1
        w.advance(1./60.)
        if first_seen<0. and w.cargo_seen:first_seen=w.cursor
        for i in 3:
            var pos:Vector3=w.members[i]
            var delta:Vector3=pos-before[i]
            var at:=Vector2(pos.x,pos.z)
            var c:Vector2i=grid.cell(at)
            var record:Array=traces[i] if outbound else returned[i]
            if record.is_empty() or record[-1]!=c:
                if not record.is_empty():
                    var k:int=grid.DIR.find(c-record[-1])
                    if k<0 or not grid.allowed(record[-1],k,0 if outbound else 4):off_link+=1
                record.append(c)
            if grid.tile(c)!=1:off_link+=1
            if i>0:min_separation=minf(min_separation,pos.distance_to(w.members[i-1]))
            jumps=maxf(jumps,delta.length())
            travelled[i]+=delta.length()
            if delta.length()>.00001:
                clear_at(at,pos.y,Vector2(delta.x,delta.z).normalized().orthogonal())
            before[i]=pos
        if outbound and w.sign_dir<0:
            saw_end=true
            outbound=false
            if id==0:check(w.cargo_seen,"test case hidden even at end")
    check(saw_end and w.rounds==1 and not w.walking,"missing return")
    check(off_link==0,"illegal movement")
    check(traces[0][0]==path[0] and traces[2][-1]==path[-1],"route endpoints")
    for i in 3:
        returned[i].reverse()
        check(returned[i]==traces[i] and travelled[i]>w.path_max*1.97,"return of member "+str(i))
    if id==0:check(first_seen>5.,"premature cargo reveal")
    test.note("Route %d: %d cells, %.3f m rounded, per walker %.3f m one way, ticks %d, off-link %d, reveal %.2f m"%[id,path.size(),w.active_line.get_baked_length(),w.path_max,steps,off_link,first_seen])
