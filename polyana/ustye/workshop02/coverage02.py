"""Visual silhouette check at the start of Watch. Never used to determine a hit or armour."""
import math
import numpy as np
from base02 import ROOM,CODES,read,sha,require
from equipment.glb import Glb
from stock import outline

AZ=28

def directions(r):
    a=math.radians(r['cant'])
    return np.array([[math.cos(a),0,math.sin(a)],[0,1,0],[-math.sin(a),0,math.cos(a)]])

def view(az):
    a=math.radians(az)
    return np.array([[math.cos(a),math.sin(a),0],[0,0,1]])

def metric(poly,point):
    # Signed perpendicular margin to a CCW convex outline in projected millimetres.
    edges=np.roll(poly,-1,axis=0)-poly
    perpendicular=np.column_stack([-edges[:,1],edges[:,0]])
    return round(float(np.min(np.sum(perpendicular*(point-poly),axis=1)/np.linalg.norm(edges,axis=1))),2)

def pose(g):
    frames=g.pose('Watch',[0])[0]
    def loc(k):return frames[g.names[k],:3,3]
    return frames[g.names['ShieldHook']],dict(neck=loc('Neck'),thigh=(loc('Thigh.L')+loc('Shin.L'))/2)

def pivot(points,shoulder,yaw):
    a=math.radians(yaw)
    c,s=math.cos(a),math.sin(a)
    rot=np.array([[c,-s,0],[s,c,0],[0,0,1]])
    return (points-shoulder)@rot.T+shoulder

def check(r,g,size,az=AZ,guard=False):
    P,marks=pose(g)
    d=dict(r,**r['sizes'][size])
    drop=d['height']*r['drop']
    board=np.array([[x,-118,z-drop] for x,z in outline(d,48)])
    world=board@(P[:3,:3]@directions(r)).T+P[:3,3]
    projection=view(az)
    shoulder=g.pose('Watch',[0])[0,g.names['UpperArm.L'],:3,3]
    def margins(yaw):
        screen=pivot(world,shoulder,yaw)@projection.T
        return {k:metric(screen,projection@p) for k,p in marks.items()}
    yaw=max(range(-42,-13),key=lambda angle:min(margins(angle).values())) if guard else 0
    distances=margins(yaw)
    return dict(yaw=yaw,margin_mm=distances,accepted=min(distances.values())>=0,
                top_mm=round(float(world[:,2].max()),2),bottom_mm=round(float(world[:,2].min()),2))

def select(r,initial,figures):
    if r['shape']=='eddy':return dict(initial),{}
    result={}
    book={}
    for b in CODES:
        g=Glb(ROOM/b/'lod.glb')
        require(g.sha==figures[b]['lod']['sha256'],'changed stand body')
        exam={k:check(r,g,k,0,True) for k in 'ABC'}
        passed=[k for k in 'ABC' if k>=initial[b] and exam[k]['accepted']]
        choice=r['overrides'].get(b,passed[0] if passed else initial[b])
        book[b]=dict(proposed=initial[b],grade=choice,candidates=exam,
                     front=check(r,g,choice,0),view_az_deg=0)
        book[b]['direction']='manual' if b in r['overrides'] else 'measured'
        book[b]['shortfall']=not exam[choice]['accepted']
        require(b in r['overrides'] or passed,f'guard needs another shape for {b} {exam[choice]}')
        result[b]=choice
    return result,book
