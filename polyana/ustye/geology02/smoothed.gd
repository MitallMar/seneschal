extends RefCounted

# A separate indexed preview mesh. Retain the source buffers for comparison.
static func soften(src:Mesh)->ArrayMesh:
    var data:=src.surface_get_arrays(0)
    var xyz:PackedVector3Array=data[Mesh.ARRAY_VERTEX]
    var ix:PackedInt32Array=data[Mesh.ARRAY_INDEX]
    var target:=ArrayMesh.new()
    var weight:=PackedFloat32Array()
    weight.resize(xyz.size())
    for i in ix.size():weight[ix[i]]+=2.
    for pass_id in 3:
        var sums:=PackedVector3Array()
        sums.resize(xyz.size())
        for i in range(0,ix.size(),3):
            var a:=ix[i]
            var b:=ix[i+1]
            var c:=ix[i+2]
            sums[a]+=xyz[b]+xyz[c]
            sums[b]+=xyz[c]+xyz[a]
            sums[c]+=xyz[a]+xyz[b]
        for j in xyz.size():
            if weight[j]>0.:
                xyz[j]=xyz[j].lerp(sums[j]/weight[j],.64 if pass_id!=1 else -.24)
    var normals:=PackedVector3Array()
    normals.resize(xyz.size())
    var ref:PackedVector3Array=data[Mesh.ARRAY_NORMAL]
    for i in range(0,ix.size(),3):
        var a:=ix[i]
        var b:=ix[i+1]
        var c:=ix[i+2]
        var normal:=(xyz[c]-xyz[a]).cross(xyz[b]-xyz[a])
        if normal.dot(ref[a]+ref[b]+ref[c])<0.:normal=-normal
        normals[a]+=normal
        normals[b]+=normal
        normals[c]+=normal
    for i in normals.size():
        normals[i]=normals[i].normalized() if normals[i].length_squared()>1e-14 else ref[i]
    var arrays:=[]
    arrays.resize(Mesh.ARRAY_MAX)
    arrays[Mesh.ARRAY_VERTEX]=xyz
    arrays[Mesh.ARRAY_NORMAL]=normals
    arrays[Mesh.ARRAY_INDEX]=ix
    target.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
    return target
