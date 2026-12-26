"""K01: independent times, projected claw outlines and marker locations in Godot metres after a 1.5x parent transform."""
from pathlib import Path
import bpy,sys,json,math
from mathutils import Vector as V
from mathutils.geometry import convex_hull_2d
sys.path.insert(0,str(Path(__file__).parent))
from check import rig,ob,scene,patches,folder
rows={p['label']:p for p in patches}
def points():
    return [V((p.co.x,p.co.z,-p.co.y))*1.5 for p in ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices]
def group(v,k):
    p=rows[k]
    return v[p['point']:p['point_end']]
def triple(p):return [round(float(c),6) for c in p]
def hull(verts):
    coords=[V((v.x,v.z)) for v in verts]
    if len(coords)<3:return []
    return [triple(coords[i]) for i in convex_hull_2d(coords)]
def extremes(v):return [triple(map(fn,zip(*v))) for fn in (min,max)]
def distance(p,q):
    return max((u-v).length for u,v in zip(p,q))
def frame(k):
    scene.frame_set(1+k//4,subframe=.25*(k%4))
    return points()
rig.animation_data.action=bpy.data.actions['K01_Ambush']
markers=json.loads((folder/'anchors.json').read_text())
for name,m in markers.items():
    t0=.3 if m['phase_offset']<.5 else .5
    m['ambush_air_seconds']=[t0,t0+.2]
    m['ambush_air_normalized']=[t0/1.9,(t0+.2)/1.9]
(folder/'ambush_anchors.json').write_text(json.dumps(markers,indent=2))
v0=frame(0);v1=frame(84);v2=frame(168);v3=frame(228)
samples=[];hidden_delta=warn_delta=0
for k in range(229):
    vs=frame(k)
    if k<=36:hidden_delta=max(hidden_delta,distance(vs,v0))
    if 84<=k<=132:warn_delta=max(warn_delta,distance(vs,v1))
    palm=group(vs,'palm.R');edge=sum((group(vs,'tooth.'+str(i)) for i in range(6)),[])
    finger=group(vs,'finger.R')
    shoe=palm+edge
    low=min(shoe,key=lambda v:v.y)
    tip=palm[-1]
    near=[v for v in shoe if v.y<=.20]
    pose=dict(t=round(k/120,6),frame=1+k/4,tip=triple(tip),lowest=triple(low),last_tooth=triple(edge[-1]),finger=triple(finger[-1]),
              below_0_2=hull(near),palm_outline=hull(shoe),palm_bounds=extremes(shoe),whole=extremes(vs))
    if k in (0,84,132,138,144,150,156,162,168,180,228):
        print('t',pose['t'],'tip',pose['tip'],'lowest',pose['lowest'],'bounds',pose['palm_bounds'])
    samples.append(pose)
rig.animation_data.action=bpy.data.actions['F01_Sweep']
end_delta=distance(v3,frame(0))
strike_delta=distance(v2,frame(128))
active=[p for p in samples[132:181] if p['lowest'][1]<=.20]
summary=dict(axes='Godot local XYZ, +Z forward',parent_scale_included=1.5,units='m',rate_hz=120,
             timing=dict(hidden=[0,.3],reveal=[.3,.7],warning=[.7,1.1],pause=.9,sweep=[1.1,1.4],strike=[1.4,1.5],return_neutral=1.9),
             hidden_drift_m=hidden_delta,warning_drift_m=warn_delta,exit_vs_neutral_m=end_delta,strike_vs_original_m=strike_delta,
             warning_bounds=extremes(v1),hidden_bounds=extremes(v0),first_below_0_2=active[0]['t'],
             lowest=min(active,key=lambda p:p['lowest'][1])['lowest'])
print(summary)
assert hidden_delta<1e-5 and warn_delta<1e-5 and end_delta<1e-5
(folder/'sweep.json').write_text(json.dumps(dict(**summary,samples=samples),indent=1))
