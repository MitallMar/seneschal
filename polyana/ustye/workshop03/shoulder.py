"""Matched reference for the visible E37.L / E39.L overlap. One binding changed."""
import copy,shutil
import numpy as np
from PIL import Image
from forge import work,finish
from roots import *
from carry import Arm,gl
from stage import write,run

def compare(folder,stage):
    room=stage.path/'room'
    control=folder/'uncorrected'
    control.mkdir()
    for f in ('project.godot','room.gd'):shutil.copyfile(room/f,control/f)
    cast=read(room/'cast.json')
    for paths in cast.values():
        for k,v in paths.items():
            if isinstance(v,str):
                paths[k]=Path(os.path.relpath((room/v).resolve(),control)).as_posix()
    shots=[]
    for i,c in enumerate(CARD['fittings']):
        item=cast[c+'/detail']
        tables=read(control/item['grip_pose'])
        cfg=copy.deepcopy(CARD)
        cfg['fittings'][c]['shell']=[0,0,0]
        arm=Arm(Actor(control/item['actor']),c,True,cfg)
        tables['pauldron']=gl(arm.pauldron)
        write(control/(c+'.json'),tables)
        item['grip_pose']=c+'.json'
        distance=(.45,.32)[i]
        center=([.246,1.588,-.043],[.167,1.338,-.039])[i]
        for tag,time in [('idle',0),('cover',2.4)]:
            for name,view,az,el,size in [('cloth',4,187,18,distance),('torso',2,101,18,distance*1.36)]:
                shots.append(dict(id=f'{i}_{tag}_{name}',view=view,mode=2,body=i,aim=center,
                                  time=time,az=az,el=el,size=size))
    save(control/'cast.json',cast)
    original=run(control,folder/'before',shots,'1280x800')
    fixed=run(room,folder/'after',shots,'1280x800')
    require(original==fixed,'pose, camera or layers changed')
    changes={}
    for s in shots:
        name=s['id']
        a,b=[np.asarray(Image.open(folder/side/(name+'.png')),float) for side in ['before','after']]
        changes[name]=int((np.abs(a-b).max(2)>15).sum())
        require(changes[name]>500,'no shoulder correction')
    return dict(pairs=len(shots),pixels=changes)
def shoulders(store,stages):
    src=stages['stand']
    stages['shoulder']=store.run('shoulder','03',src.hashes,[D/'shoulder.py',D/'carry.py',D/'stage.py'],
        lambda d:compare(d,src),[ENGINE])
if __name__=='__main__':
    store=Store(WORK/'store')
    stages=work(store,'stand')
    shoulders(store,stages)
    finish(store,stages)
