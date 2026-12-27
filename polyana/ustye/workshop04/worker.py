"""Check exported triangles in Blender and save an editable, grouped assembly."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from build import *
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
LINKS=(('board','face'),('board','rim'),('rim','ties'),('face','heart'),('board','hold'))
def contacts(p):
    data=reload(Glb(p))
    trees={}
    for s,parts in data.items():
        tri=np.concatenate([v[f] for v,n,f in parts.values()])
        pts=tri.reshape(-1,3)
        idx=np.arange(len(pts)).reshape(-1,3)
        trees[s]=BVHTree.FromPolygons(pts.tolist(),idx.tolist(),all_triangles=True)
    return {k+'-'+t:len(trees[k].overlap(trees[t])) for k,t in LINKS}
def verify():
    scene=bpy.context.scene
    col=scene.collection.children
    require(len(col)==2 and sum(not c.hide_viewport for c in col)==1,'wrong collections')
    for c in col:
        require({o['slot'] for o in c.objects}==set(SLOTS) and len(c.objects)==6,'missing slot')
        require(all(o.data.polygons and len(o.data.materials) for o in c.objects),'empty group')
    require(not bpy.utils.blend_paths(absolute=True,packed=False),'external dependencies')
    print('SHIELD_MASTER_OK',flush=True)
def create(source,dest):
    card=read(source/'card.json')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    graph={}
    for level in LEVELS:
        path=source/level/'shield.glb'
        graph[level]=contacts(path)
        print(level,graph[level],flush=True)
        require(min(graph[level].values())>0,'unconnected modules')
        before=set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(path),merge_vertices=False)
        collection=bpy.data.collections.new(level)
        bpy.context.scene.collection.children.link(collection)
        for obj in set(bpy.data.objects)-before:
            require(obj.type=='MESH','mesh expected')
            s=obj.name.split('.')[0]
            obj['slot']=s
            obj['library_id']=card[s]
            obj.name=LIB['slots'][s]+' · '+card[s]+' · '+level
            for old in list(obj.users_collection):old.objects.unlink(obj)
            collection.objects.link(obj)
            require(not obj.data.validate(verbose=False),'invalid geometry '+s)
        collection.hide_render=collection.hide_viewport=level=='lod'
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=None
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.overlay.show_overlays=False
                space.shading.type='MATERIAL'
                r=space.region_3d
                r.view_rotation=Vector((-.38,1,-.12)).to_track_quat('-Z','Y')
                r.view_perspective='ORTHO'
                r.view_location=(0,0,0)
                r.view_distance=card['size'][1]*.0017
    verify()
    save(dest/'joints.json',graph)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/'edit.blend'),compress=True)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    if args[0]=='verify':verify()
    elif args[0]=='test':
        for name,path in read(Path(args[1])).items():
            for level in LEVELS:print(name,level,contacts(Path(path)/level/'shield.glb'),flush=True)
    else:create(*map(Path,args))
