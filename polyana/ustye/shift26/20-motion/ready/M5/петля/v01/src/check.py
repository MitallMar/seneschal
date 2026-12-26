"""Reopen the authored Blender file and inspect the deformed geometry. No scene mutations saved."""
import bpy,sys,json,time,math,struct
from collections import defaultdict
from pathlib import Path
from mathutils import Vector as V,Matrix as M
from mathutils.bvhtree import BVHTree as BVH
sys.path.insert(0,str(Path(__file__).parent))
path=Path(bpy.data.filepath)
folder=path.parent
id=path.stem
if id=='M5':
    from coil import Coil
    animal=Coil(id)
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
ob=next(o for o in scene.objects if o.type=='MESH' and o.name==id+'_Surface')
patches=json.loads((folder/'atlas.json').read_text())
raw=ob.data
polys=[tuple(p.vertices) for p in raw.polygons]
glb=(folder/(id+'.glb')).read_bytes()
ls=struct.unpack_from('<I',glb,12)[0]
doc=json.loads(glb[20:20+ls])
skin=doc['skins'][0]
access=doc['accessors'][skin['inverseBindMatrices']]
view=doc['bufferViews'][access['bufferView']]
offset=28+ls+view.get('byteOffset',0)+access.get('byteOffset',0)
ibm={}
for i,node in enumerate(skin['joints']):
    values=struct.unpack_from('<16f',glb,offset+i*64)
    ibm[doc['nodes'][node]['name']]=M([values[j*4:j*4+4] for j in range(4)]).transposed()
def local_marker(name,p):
    return list(ibm[name]@V((p.x,p.z,-p.y)))

def extent(vs):
    return [[min(p[k] for p in vs) for k in range(3)],[max(p[k] for p in vs) for k in range(3)]]
def sample(animal):
    t0=time.perf_counter()
    pts=[p.co for p in raw.vertices]
    report={'rest':extent(pts),'clips':{},'materials':[m.name for m in raw.materials]}
    raw.calc_loop_triangles()
    uv=raw.uv_layers.active
    def area(t):
        a,b,c=[uv.data[l].uv for l in t.loops]
        return .5*(b-a).cross(c-a)
    ar=[area(t) for t in raw.loop_triangles]
    report['min_uv_area']=min(ar);report['uv_flipped']=sum(a<=0 for a in ar)
    report['uv_coverage']=sum(ar)
    report['min_triangle_m2']=min(t.area for t in raw.loop_triangles)
    vols={}
    for p in patches:
        vol=0
        for i in range(p['face'],p['face_end']):
            face=polys[i]
            for j in range(1,len(face)-1):
                a,b,c=[pts[v] for v in (face[0],face[j],face[j+1])]
                vol+=a.dot(b.cross(c))/6
        vols[p['label']]=vol
    report['inside_out']=[label for label,value in vols.items() if value<=0]
    report['weights_worst']=max(abs(sum(w.weight for w in p.groups)-1) for p in raw.vertices)
    markers=animal.markers(local_marker)
    (folder/'anchors.json').write_text(json.dumps(markers,indent=2))
    endpoints={};crouch37=None
    for clip,count in animal.clips.items():
        rig.animation_data.action=bpy.data.actions[clip]
        lows=[];tops=[];bounds=[];bad={};skate=0;gap=0;un=0
        previous={};measure={}
        planted=[]
        displacements=[]
        for i in range(2*count+1):
            t=i/(2*count)
            scene.frame_set(1+i//2,subframe=(i%2)*.5)
            dg=bpy.context.evaluated_depsgraph_get()
            mesh=ob.evaluated_get(dg).data
            vs=[v.co.copy() for v in mesh.vertices]
            if i==0:first=vs
            low,high=extent(vs)
            lows.append(low[2]);tops.append(high[2]);bounds.extend([low,high])
            poses,stance=animal.pose(clip,t)
            planted.append(len(stance))
            now={}
            delta=animal.translation(clip,t)
            for name,m in markers.items():
                bone=rig.pose.bones[name]
                p=V(m['bind_blender'])
                point=bone.matrix@bone.bone.matrix_local.inverted()@p
                if name.split('.')[-1] in stance:
                    now[name]=point+delta
                    if name in previous: skate=max(skate,(now[name]-previous[name]).length)
                    gap=max(gap,abs(point.z))
                if i%2==0:
                    un=max(un,(point-poses[name]@p).length)
            previous=now
        match=max((x-y).length for x,y in zip(first,vs))
        endpoints[clip]=(first,vs)
        report['clips'][clip]=dict(extent=extent(bounds),zones=measure,ground=min(lows),worst_frame=1+lows.index(min(lows))/2,apex=max(tops),
                                       min_support=min(planted),support_gap=gap,slide_half_step=skate,pose_error=un,
                                       loop_delta=match,collisions=bad)
    report['junctions']={}
    order=list(animal.clips)
    for a,b in zip(order,order[1:]):
        report['junctions'][a+' to '+b]=max((x-y).length for x,y in zip(endpoints[a][1],endpoints[b][0]))
    report['seconds']=time.perf_counter()-t0
    print(json.dumps(report,indent=1))
    (folder/'check.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':sample(animal)
