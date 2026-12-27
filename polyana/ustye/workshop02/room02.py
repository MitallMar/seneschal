"""Adapt the existing fitting room, using one ordered manifest for any number of shields."""
from base02 import *
from stand import run
from ledger import digest
from process02 import copy
from coverage02 import AZ
import json

def substitute(s,old,new):
    require(old in s,'shield template changed: '+old[:46])
    return s.replace(old,new)

def template():
    text=(SH/'shield.gd').read_text('utf8')
    for key in ('IDS','TITLES','MID','RANGES'):
        text='\n'.join('var '+key if l.startswith('const '+key+' ') else l for l in text.split('\n'))
    for old,new in [
        ('var item=2','var item=0'),('var pin=1','var pin=0'),
        ('var t=.28','var t=0.'),
        ('[12.,132.','[28.,132.'),('[6.,11.','[0.,11.'),
        ('alt and item!=1','alt and cfg.extra[IDS[item]]'),
        ('if item==1 else','if not cfg.extra[IDS[item]] else'),
        ('file=cfg.pieces[IDS[item]][k]','file=cfg.pieces[IDS[item]][base][k]'),
        ('RANGES[item]','RANGES[item][base]'),('MID[item]','MID[item][base]'),
        ('"    "+TITLES[item]','"    "+TITLES[item]+"  ·  "+cfg.grades[IDS[item]][base]'),
        ('k<=KEY_4:item=k-KEY_1','k<=KEY_9 and k-KEY_1<IDS.size():item=k-KEY_1'),
        ('KEY_ESCAPE:quit()','KEY_Q:item=posmod(item-1,IDS.size())\n            KEY_E:item=posmod(item+1,IDS.size())\n            KEY_ESCAPE:quit()'),
        ('1–4   щит','Q / E   щит'),
        ('ЩИТЫ УСТЬЯ','МАСТЕРСКАЯ 02'),
        ('for code in cfg.pieces:\n        for key in cfg.pieces[code]:\n            cfg.pieces[code][key]=here.path_join(cfg.pieces[code][key]).simplify_path()',
         'IDS=cfg.order\n    TITLES=cfg.titles\n    RANGES=cfg.ranges\n    MID=cfg.mid\n    for code in cfg.pieces:\n        for sample in cfg.pieces[code]:\n            for key in sample:\n                sample[key]=here.path_join(sample[key]).simplify_path()'),
        ('KEY_P,KEY_4,KEY_V','KEY_P,KEY_E,KEY_V'),
        ('pin==3','pin==posmod(1,IDS.size())'),
        ('assert(path.ends_with("special_lod.glb"))','assert(path.ends_with("special_lod.glb") or not cfg.extra[IDS[item]])')
    ]: text=substitute(text,old,new)
    for old,new in [
        ('var held_frame=false','var held_frame=false\nvar guard=false'),
        ('F   обхват','F   хват   G   защита'),
        ('var seat=rig.global_transform*rig.get_bone_global_pose(hook)','''var seat=rig.global_transform*rig.get_bone_global_pose(hook)
    if guard:
        var idx=rig.find_bone("UpperArm.L")
        var origin_arm=rig.global_transform*rig.get_bone_global_pose(idx)
        var angle=deg_to_rad(cfg.guard[IDS[item]][base])
        var turn=Basis(Vector3.UP,angle)
        var joint_motion=Transform3D(turn,origin_arm.origin-turn*origin_arm.origin)
        rig.set_bone_global_pose(idx,rig.global_transform.affine_inverse()*joint_motion*origin_arm)
        var rightidx=rig.find_bone("UpperArm.R")
        var maul=rig.find_bone("MaulHook")
        var right_origin=rig.global_transform*rig.get_bone_global_pose(rightidx)
        var right_angle=deg_to_rad(cfg.right[IDS[item]][base])
        var right_turn=Basis(Vector3.UP,right_angle)
        var motion=Transform3D(right_turn,right_origin.origin-right_turn*right_origin.origin)
        rig.set_bone_global_pose(rightidx,rig.global_transform.affine_inverse()*motion*right_origin)
        rig.set_bone_global_pose(maul,rig.global_transform.affine_inverse()*motion*rig.global_transform*rig.get_bone_global_pose(maul))
        seat=joint_motion*seat
        rig.set_bone_global_pose(hook,rig.global_transform.affine_inverse()*seat)
        rig.force_update_all_bone_transforms()'''),
        ('animator.seek(t,true)','animator.seek(0. if guard else t,true)'),
        ('"Обхват" if clip=="Grasp" else "Стойка"','"Прикрытие" if guard else ("Обхват" if clip=="Grasp" else "Стойка")'),
        ('[28.,132.','[0.,132.'),
        ('KEY_SPACE:held_frame=not held_frame','''KEY_SPACE:
                guard=false
                held_frame=not held_frame
            KEY_G:
                guard=not guard
                clip="Watch"
                t=0.
                held_frame=true
                mode=0
                reset_camera()'''),
        ('KEY_F:\n                mode=1','KEY_F:\n                guard=false\n                mode=1'),
        ('KEY_0:\n                reset_camera()','KEY_0:\n                guard=false\n                reset_camera()'),
        ('KEY_UP,KEY_DOWN:\n                held_frame=true','KEY_UP,KEY_DOWN:\n                guard=false\n                held_frame=true'),
        ('base=int(row.get("person",0))','base=int(row.get("person",0))\n    guard=row.get("guard",false)'),
        ('KEY_1,KEY_M,KEY_P,KEY_E','KEY_G,KEY_G,KEY_1,KEY_M,KEY_P,KEY_E'),
        ('"resolution":[im.get_width(),im.get_height()]','"guard":guard,"resolution":[im.get_width(),im.get_height()]')
    ]:text=substitute(text,old,new)
    text=substitute(text,'    if guard:\n        var idx=', '''    if not guard and clip=="Watch" and cfg.clearance[IDS[item]][base]!=0:
        var w=clampf(minf((t*60.-66.)/24.,(152.-t*60.)/20.),0.,1.)
        var turn_r=Basis(Vector3.UP,deg_to_rad(cfg.clearance[IDS[item]][base]*w*w*(3.-2.*w)))
        var fix_idx=rig.find_bone("UpperArm.R")
        var weapon=rig.find_bone("MaulHook")
        var org=(rig.global_transform*rig.get_bone_global_pose(fix_idx)).origin
        var transform_r=rig.global_transform.affine_inverse()*Transform3D(turn_r,org-turn_r*org)*rig.global_transform
        for bone in [fix_idx,weapon]:
            rig.set_bone_global_pose(bone,transform_r*rig.get_bone_global_pose(bone))
        rig.force_update_all_bone_transforms()
    if guard:
        var idx=''')
    return substitute(text,'"E11","EQ13.L","EQ13_L"','"E11","EQ13.L","EQ13_L","E31"')

def manifest(room,members):
    def rel(p):
        return Path(os.path.relpath(p,room)).as_posix()
    actors=[{k:rel(ROOM/b/(k+'.glb')) for k in ('detail','lod')} for b in CODES]
    cfg=dict(actors=actors,order=list(members),titles=[],ranges=[],mid=[],grades={},extra={},pieces={},tilt={},labels={},guard={},right={},clearance={})
    for code,item in members.items():
        cfg['titles'].append(item['title'])
        cfg['labels'][code]=item['labels']
        cfg['tilt'][code]=item['cant']
        cfg['clearance'][code]=item.get('correction',[0]*len(CODES))
        cfg['right'][code]=[item.get('right',{}).get(b,0) for b in CODES]
        cfg['extra'][code]=len(item['labels'])==2
        cfg['grades'][code]=[item['bind'][b] for b in CODES]
        cfg['guard'][code]=[item.get('angles',{}).get(b,-28) for b in CODES]
        sizes=[item['sizes'][grade] for grade in cfg['grades'][code]]
        cfg['ranges'].append([max(s['h'],s['w'])*.00128 for s in sizes])
        cfg['mid'].append([s['mid']*.001 for s in sizes])
        cfg['pieces'][code]=[{k:rel(p) for k,p in s['models'].items()} for s in sizes]
    return cfg

def install(room,members):
    fresh(room)
    copy(SH/'project.godot',room/'project.godot')
    (room/'shield.gd').write_text(template(),'utf8',newline='\n')
    save(room/'cast.json',manifest(room,members))

def from_batch(batch):
    result={}
    for k,r in batch.items.items():
        result[k]=m=dict(title=r['title'],labels=r['labels'],cant=r['cant'],bind=batch.bindings[k],sizes={})
        m['right']={b:-24 for b in ('human_f','human_m','saive_m')} if r['shape']=='weave' else {}
        from watch import correction
        m['correction']=[correction(r['code'],b) for b in CODES]
        m['angles']={b:v['candidates'][v['grade']]['yaw'] for b,v in batch.coverage[k].items()}
        for grade in sorted(set(m['bind'].values())):
            raw,audit,layers,model,icons=batch.stages[k,grade]
            rec=read(raw.at('recipe.json'))
            dims=audit.result['amount']
            models={n:model.at('coat/'+n+'.glb') for n in ('steel','special','steel_lod','special_lod')}
            m['sizes'][grade]=dict(models=models,w=round(dims[0]),h=round(dims[2]),mid=-dims[2]*r.get('drop',0))
    return result

def old_refs(cat):
    out={}
    for code,ref,title,mid in [('old','DI-0115@v01','Омут · исходный',0),
                                 ('shore',BASE,'Спуск',-89),('deep','DI-0116@v01','Глубокий спуск',-108),
                                 ('gate','DI-0117@v01','Теснина',-234)]:
        models={x:cat.file(ref,y) for x,y in [('steel','glb'),('steel_lod','lod')]}
        w,h,cant=484,691,0
        if ref!=BASE:
            models.update({k:cat.file(ref,k) for k in ('special','special_lod')})
            rec=read(cat.file(ref,'recipe'))
            w,h,cant=rec.get('width',404),rec.get('height',404),rec['cant']
        out[code]=dict(title=title,ref=ref,labels=['Исходная']+(['Вторая'] if ref!=BASE else []),
                       cant=cant,bind=dict.fromkeys(CODES,'A'),
                       sizes={'A':dict(w=w,h=h,mid=mid,models=models)})
    return out
