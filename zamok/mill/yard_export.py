"""Экспорт намерений планировки, без запуска редактора UE и без геометрии."""
import sys,json,math
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from mill_site import *
import numpy as np
assert path.name in ('Bedzin mill v03.blend','Bedzin mill v04.blend','Bedzin mill v05.blend','Bedzin mill v06.blend','Bedzin mill v07.blend','Bedzin mill v08.blend','Bedzin mill v09.blend','Bedzin mill v10.blend','Bedzin mill v11.blend')
base=M.Translation(O)@M.Rotation(a,4,'Z')
local=base.inverted()
def xyz(p):
    return [round(float(c),5) for c in p]
def export():
    s.frame_set(1)
    service=bpy.data.collections['M03 • PCGEx · разметка']
    service.hide_viewport=False
    bpy.context.view_layer.layer_collection.children['M03 • Двор · схема'].children[service.name].hide_viewport=False
    bpy.context.view_layer.update()
    record={
        'schema':'seneschal.farm/1','asset':'bedzin_mill','reference_frame':1,
        'space':{'units':'m','axes':['downstream','left_bank','up'],'handedness':'right',
                 'origin':'water_below_wheel','to_blender_world_rows':[list(r) for r in base],
                 'proposed_ue_local_cm_per_m':[100,-100,100]},
        'modules':[], 'parts':[], 'points':[], 'paths':[], 'zones':[]}
    objects={}
    for ob in s.objects:
        key=ob.get('pcg_id')
        if not key:continue
        assert key not in objects,key
        objects[key]=ob
        kind=ob['pcg_kind']
        item={'id':key}
        for prop in ('role','owner','pivot','motion','stroke_m','animated','width_m','stock','access','road','direction','side','asset','exclude_plants','source_id','target_id','door_width_m','size_m','floor_m','wall_m','rise_m','surface','area_m2'):
            if prop in ob:
                v=ob[prop]
                item[prop]=list(v) if hasattr(v,'to_list') else v
        mat=local@ob.matrix_world
        if kind in ('path','zone'):
            assert ob.type=='CURVE' and len(ob.data.splines)==1
            spline=ob.data.splines[0]
            assert spline.type=='POLY'
            item['closed']=bool(spline.use_cyclic_u)
            item['points_m']=[xyz(mat@v.co.to_3d()) for v in spline.points]
        else:
            item['origin_m']=xyz(mat.translation)
            item['x_axis']=xyz(mat.to_3x3().col[0].normalized())
            item['z_axis']=xyz(mat.to_3x3().col[2].normalized())
            if kind in ('module','part'):
                item['scale']=xyz(mat.to_scale())
                if ob.type=='MESH':
                    bb=np.asarray(ob.bound_box)
                    item['bounds_local_m']=[xyz(bb.min(axis=0)),xyz(bb.max(axis=0))]
        record[kind+'s'].append(item)
    for k in ('modules','parts','points','paths','zones'):record[k].sort(key=lambda it:it['id'])
    return record,objects

def audit(record,objects):
    entities={i['id']:i for k in ('modules','parts','points','paths','zones') for i in record[k]}
    coords=[]
    for key,item in entities.items():
        owner=item.get('owner','yard')
        assert owner=='yard' or owner in entities and objects[key].parent==objects[owner],key
        if 'points_m' in item:
            ps=item['points_m']
            assert len(ps)>=(3 if item['closed'] else 2) and math.dist(ps[0],ps[-1])>.001,key
            for p,q in zip(ps,ps[1:]):assert math.dist(p,q)>.001,key
            for label,i in (('source_id',0),('target_id',0 if item['closed'] else -1)):
                if label in item:assert math.dist(ps[i],entities[item[label]]['origin_m'])<.002,key
            coords.extend(ps)
        else:
            coords.append(item['origin_m'])
    for item in record['zones']:
        ps=item['points_m']
        assert item['closed']
        def orient(a,b,c):
            return (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
        edges=list(zip(ps,ps[1:]+ps[:1]))
        assert abs(sum(p[0]*q[1]-p[1]*q[0] for p,q in edges))>.01,item['id']
        for n,(p,q) in enumerate(edges):
            for r,t in edges[n+1:]:
                assert not (orient(p,q,r)*orient(p,q,t)<0 and orient(r,t,p)*orient(r,t,q)<0),item['id']
    # Контур сухопутной части двора должен охватывать площадки построек.
    boundary=entities['yard.boundary']['points_m']
    def inside(x,y,z):
        count=0
        for p,q in zip(boundary,boundary[1:]+boundary[:1]):
            if (p[1]>y)!=(q[1]>y) and x<p[0]+(y-p[1])*(q[0]-p[0])/(q[1]-p[1]):
                count+=1
        return count%2==1
    for item in record['zones']:
        if item['id'].endswith('.pad'):
            assert all(inside(*p) for p in item['points_m']),item['id']
    # Математическая проверка единиц и осей. Проверка не выполняет экспорт FBX.
    factors=np.array(record['space']['proposed_ue_local_cm_per_m'])
    p=np.asarray(coords)
    ue=(p*factors).astype('f')
    diff=np.linalg.norm(ue/factors-p,axis=1)*1000
    print('AXES',len(diff),'mm p50/p95/max',np.percentile(diff,[50,95,100]))
    assert max(diff)<.01
    door=entities['mill.door']['origin_m']
    assert math.dist(np.array(door)*factors,[505,-693,242])<.05
    assert math.dist(entities['mill.wheel']['origin_m'],[0,0,2.02])<.001
    assert len([p for p in record['points'] if p['role']=='door'])==6
    for side in ('left','right'):
        for name in ('brook','bank','race'):
            ps=entities[name+'.'+side]['points_m']
            assert all(p[0]<q[0] for p,q in zip(ps,ps[1:]))
            assert all(p[1]*(1 if side=='left' else -1)>0 for p in ps)
    # Габарит полосы телеги против прямоугольников зданий в плане, без имитации упряжки.
    for route in record['paths']:
        if route['role']!='cart':continue
        pts=route['points_m']
        calc=pts+[pts[0]] if route['closed'] else pts
        samples=np.vstack([np.linspace(p,q,101) for p,q in zip(calc,calc[1:])])
        minimum=1e6
        steps=np.diff(calc,axis=0)
        slope=np.abs(steps[:,2])/np.linalg.norm(steps[:,:2],axis=1)
        print('GRADE',route['id'],round(slope.max()*100,2),'%')
        for ob in record['modules']+[entities['entry.north'],entities['entry.south']]:
            if ob.get('role') in ('fence','gate'):continue
            u,v=ob['x_axis'][:2]
            delta=(samples[:,:2]-ob['origin_m'][:2])@np.array([[u,-v],[v,u]])
            def clearance(xy,lo,hi):
                return np.linalg.norm(np.maximum(np.maximum(lo-xy,xy-hi),0),axis=1).min()-route['width_m']/2
            if ob['id']=='mill':
                half=np.array(ob['size_m'][:2])/2
                margin=min(clearance(delta,-half,half),clearance(samples[:,:2],[5.05,1.42],[7.99,9.55]))
            else:
                lo,hi=np.asarray(ob['bounds_local_m'])[:,:2]
                margin=clearance(delta,lo,hi)
            if margin<.8:print('LIMIT',route['id'],ob['id'],round(margin,3))
            minimum=min(minimum,margin)
            assert margin>.15,(route['id'],ob['id'],margin)
        print('CLEAR',route['id'],round(minimum,3))
    print('TOTAL',[(k,len(record[k])) for k in ('modules','parts','points','paths','zones')])
if __name__=='__main__':
    data,objects=export()
    payload=json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)
    audit(json.loads(payload),objects)
    (out/'bedzin_mill.json').write_text(payload+'\n',encoding='utf8')
    print('JSON OK')
