"""Only the workshop checks, UV, baked finish and export happen in Blender."""
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
sys.dont_write_bytecode = True
root, scripts = sys.argv[sys.argv.index('--')+1:]
root = Path(root)
sys.path[:0] = [str(Path(__file__).parent),scripts]
from equipment import atlas, texture
from equipment.audit import load
from equipment.common import read, save, require
from skopa import blade_profile


def check(s):
    parts = load(root/('raw'+s+'.glb'))
    r = read(root/'recipe.json')
    # Require real surface overlap for load-bearing links instead of proximity.
    pairs = [('Iron_wheel','Iron_end'),('Iron_guard','Iron_gripstop'),
             ('Steel_ricasso','Iron_guard'),('Steel_blade','Steel_ricasso'),
             ('Hide_sleeve','Iron_cuff0'),('Hide_sleeve','Iron_cuff1')]
    for side in ('L','R'):
        pairs.extend((a+side,b+side) for a,b in [('Iron_quillon','Steel_guard'),
                     ('Iron_beak','Edge_tip'),('Bronze_joint','Iron_beak')])
        pairs.extend([('Iron_quillon'+side,'Iron_guard'), ('Steel_hook'+side,'Steel_ricasso')])
        for ring in ('A','B'):
            pairs.append(('Iron_guardRing'+ring,'Iron_quillon'+side))
    for hand in ('','Rear'):
        for metal in ('up','down'):
            pairs.append(('Hide_grip'+hand,'Bronze_ferrule'+metal+hand))
    misses = [(a,b) for a,b in pairs if not parts[a][0].overlap(parts[b][0])]
    require(not misses,'disjoint '+str(misses))
    rays = []
    def clear(start, direction):
        blocks = [k for k,(b,_,_) in parts.items() if b.ray_cast(Vector(start)*.001,Vector(direction),.6)[0] is not None]
        require(not blocks, 'aperture '+str(start)+' blocked by '+str(blocks))
        rays.append(start)
    for dx,dz in ((0,0),(-8,0),(8,0),(0,8),(0,-8)):
        clear((dx,-200,-333+dz),(0,1,0))
    for side in (-1,1):
        for x in (173,184,197):
            clear((side*x*r['half']/273,-200,124),(0,1,0))
        for x in (-34,0,34):
            clear((x,side*46,0),(0,0,1))
    grip = {}
    for hand in ('','Rear'):
        verts = parts['Hide_grip'+hand][1]*1000
        lo = max(parts['Bronze_ferruledown'+hand][1][:,2])*1000
        hi = min(parts['Bronze_ferruleup'+hand][1][:,2])*1000
        grip['rear' if hand else 'front'] = dict(from_mm=round(float(lo),2),to_mm=round(float(hi),2),
            free_mm=round(float(hi-lo),2), envelope_mm=np.ptp(verts,axis=0).round(2).tolist()[:2])
        require(hi-lo>120,'grip')
    return dict(contacts=pairs,clear_mm=rays,grip=grip)


def paint(field,r,low):
    # The same oxblood, polished edge, blued iron and bronze family as E31.
    core = field[:,:,3] == 8
    field[core,3] = 0
    x,y,z = field[core,:3].T
    u = abs(x)
    a = np.array(blade_profile(r))
    w,_,g = [np.interp(z,a[:,0],col) for col in a.T[1:]]
    edge = texture.smooth(u/w,.81,.875)
    fuller = (1-texture.smooth(u/g,.73,1.04))*(1-texture.smooth(z,r['tip']-343,r['tip']-230))
    # Tip of a feather and a sequence of nested wings, inscribed in the fuller.
    h = z-r['hook']
    grain = texture.noise(1.7*x+.003*z,.022*z)
    folded = np.sin(2.4*x + 1.6*np.sin(z*.038) + .05*z) + .45*np.sin(3.2*x-.114*z)
    fillet = (1-texture.smooth(abs(u-6.1),.26,.98))*(h>68)*(h<183)
    inlay = np.maximum(0.,1.55-abs(u-abs((h-104)%39-19.5)*.32))*(h>84)*(h<181)
    line = np.maximum(0.,1.35-u)*(h>179)*(h<341)
    point = np.maximum(0.,1.55-abs(u-5.8+abs(h-343)*.28))
    gold = np.clip(np.maximum.reduce([inlay,fillet,line,point]),0,1)
    maps = texture.metal(field,r,low)
    sleeve = (field[:,:,3] == 5) & (field[:,:,2] > 110)
    for alt,(base,rm,norm) in enumerate(maps):
        red = base[sleeve,0]
        base[sleeve,:3] = red[:,None]*np.array([.42,.49,.53] if not alt else [.77,.49,.27])
        # Warm white edges, cold brushed flats and recessed blackened steel.
        palette = ([165,179,187],[76,93,106]) if not alt else ([81,121,147],[25,52,68])
        steel = np.array(palette[0]) + (np.array(palette[1])-palette[0])*fuller[:,None]
        steel += (np.array([231,234,225])-steel)*edge[:,None]
        steel += ((5*grain+folded*(9 if alt else 2))*(1-edge))[:,None]
        steel += (np.array([245,186,90] if not alt else [243,223,160])-steel)*gold[:,None]
        base[core,:3] = np.clip(steel/255.,0,1)
        rm[core,1] = .34-.09*edge+.08*fuller+grain*.022
        rm[core,2] = .77
        norm[core,:2] = .5+(norm[core,:2]-.5)*.42
    return maps


save(root/'joints.json',{s or 'detail':check(s) for s in ('','_lod')})
profile = atlas.profile('E05',None)
style = atlas.Finish(profile.materials,paint,large=2048,small=1024,stamp=profile.stamp,
                     role=lambda name,kind: 8 if name.startswith('Steel_blade') else kind)
atlas.finish(root,root/'coat',style)
# Centre the whole sword on opening the editable master.
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            v = area.spaces.active.region_3d
            v.view_distance = 1.94
            v.view_location = (0,0,.56)
            v.view_rotation = Vector((.24,1.,-.08)).to_track_quat('-Z','Y')
bpy.ops.wm.save_as_mainfile(filepath=str(root/'coat/edit.blend'),compress=True,relative_remap=False)
print('SKOPA_OK')
