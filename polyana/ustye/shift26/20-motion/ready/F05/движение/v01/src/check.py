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
if id=='F05':
    from beaver import Beaver
    animal=Beaver(id)
elif id=='F04':
    from owl import Owl
    animal=Owl(id)
elif id in ['F01','F03']:
    from crab import Crab
    animal=Crab(id)
else:
    from vole import Vole
    animal=Vole(id)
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
def geometry(tree,verts,sub):
    key=tuple(sub)
    if key not in tree:
        faces=[polys[i] for p in patches if p['label'] in sub for i in range(p['face'],p['face_end'])]
        assert faces,sub
        tree[key]=BVH.FromPolygons(verts,faces,all_triangles=False)
    return tree[key]
def crab_contacts(verts,summary,frame):
    tree={}
    def group(names):return geometry(tree,verts,names)
    def pair(a,b,k):
        hit=group(a).overlap(group(b))
        if hit:
            prev=summary.setdefault(k,dict(peak=0,start=frame))
            prev['end']=frame
            if len(hit)>prev['peak']:prev.update(peak=len(hit),frame=frame)
    for side in ['R','L']:
        legs=[[tag+'.'+side+str(i) for tag in ['merus','knee','propus','ankle','tip']] for i in range(1,5)]
        alllegs=sum(legs,[])
        hand=['palm.'+side,'finger.'+side,'carpus.'+side]+[p['label'] for p in patches if p['label'].startswith('tooth.') and side=='R']
        pair(hand,alllegs,side+'-claw-vs-legs')
        pair(['wrist.'+side,'elbow.'+side],alllegs,side+'-wrist-vs-legs')
        pair(['arm.'+side],legs[0][1:],side+'-arm-vs-knee')
        for i in range(3):
            pair(legs[i],legs[i+1],side+'-adjacent-'+str(i+1))
        pair(hand,['shield','shield_top'],side+'-claw-vs-plate')
        if side=='R':pair(hand,['palm.L','finger.L','wrist.L'],'R-claw-vs-L-claw')
def vole_contacts(verts,summary,frame,measure):
    tree={}
    def pair(a,b,k,expect=True):
        hits=geometry(tree,verts,a).overlap(geometry(tree,verts,b))
        if bool(hits)!=expect:
            prev=summary.setdefault(k,dict(peak=0,start=frame))
            prev['end']=frame
            if len(hits)>prev['peak']:prev.update(peak=len(hits),frame=frame)
    for k in animal.limbs:
        upper,lower,heel,pad=['%s.%s'%(p,k) for p in ['upper','lower','heel','pad']]
        pair([upper],['coat'],'open shoulder '+k)
        pair([upper],[lower],'open elbow '+k)
        pair([heel],[lower],'open heel '+k)
        pair([heel],[pad],'open pad '+k)
        if k[1]=='2':
            pair(['tail'],[upper,lower,heel,pad],'tail against rear '+k,False)
            pair(['haunch.'+k],['coat'],'detached haunch '+k)
            pair(['lower.'+k[0]+'1','pad.'+k[0]+'1'],[lower,heel,pad],'elbow vs knee '+k,False)
    pair(['coat'],['tail'],'tail root gap')
    pair(['incisor.L'],['incisor.R'],'joined teeth',False)
    for p in patches:
        label=p['label'].split('.')[0]
        if label in ['coat','tail','incisor','haunch','upper','lower']:
            pts=verts[p['point']:p['point_end']]
            measure[label]=min(measure.get(label,10),min(x.z for x in pts))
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
    markers={}
    if id in ['F01','F03']:
        for k,(a,b,c,d,pole,phase) in animal.legs.items():
            name='tip.'+k
            markers[name]=dict(local=local_marker(name,d),bind_blender=list(d),phase_offset=phase+1/30,brake_air=[2/12,1] if phase else [])
    else:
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
            if clip.endswith('Duck') and i==72:crouch37=vs
            low,high=extent(vs)
            lows.append(low[2]);tops.append(high[2]);bounds.extend([low,high])
            if id in ['F01','F03']:crab_contacts(vs,bad,1+i*.5)
            elif id=='F02':vole_contacts(vs,bad,1+i*.5,measure)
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
        if clip.endswith('Duck'):measure['duck_apex']=max(tops[count//2:3*count//2+1])
        report['clips'][clip]=dict(extent=extent(bounds),zones=measure,ground=min(lows),worst_frame=1+lows.index(min(lows))/2,apex=max(tops),
                                       min_support=min(planted),support_gap=gap,slide_half_step=skate,pose_error=un,
                                       loop_delta=match,collisions=bad)
    report['junctions']={}
    if id+'_Brake' in endpoints or id in ('F04','F05'):
        names=list(animal.clips)
        for a,b in zip(names,names[1:]):
            start=crouch37 if b.endswith('Crawl') else endpoints[a][1]
            report['junctions'][a+' to '+b]=max((x-y).length for x,y in zip(start,endpoints[b][0]))
            if b.endswith('Crawl'):
                report['junctions'][b+' to '+a]=max((x-y).length for x,y in zip(endpoints[b][1],crouch37))
    report['seconds']=time.perf_counter()-t0
    print(json.dumps(report,indent=1))
    (folder/'check.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':sample(animal)
