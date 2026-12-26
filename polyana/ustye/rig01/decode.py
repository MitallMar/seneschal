"""Use Blender's glTF/meshopt importer. Record donor joints in Blender space."""
import sys,json,hashlib
import bpy,numpy as np
from pathlib import Path
src,out=map(Path,sys.argv[sys.argv.index('--')+1:])
out.mkdir(exist_ok=True,parents=True)
lock=json.loads(Path(__file__).with_name('donors.json').read_text('utf8'))
for key,row in lock.items():
    path=src/Path(key).name
    if hashlib.sha256(path.read_bytes()).hexdigest()!=row['sha256']:raise ValueError(path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.render.fps=120
    bpy.ops.import_scene.gltf(filepath=str(path),bone_heuristic='BLENDER')
    rig,=[ob for ob in sc.objects if ob.type=='ARMATURE']
    assert len(rig.data.bones)==66
    names=[b.name for b in rig.data.bones]
    parent=[b.parent.name if b.parent else '' for b in rig.data.bones]
    bind=np.array([np.array(rig.matrix_world@b.matrix_local) for b in rig.data.bones])
    take=dict(names=names,parent=parent,bind=bind)
    if len(bpy.data.actions):
        act,=bpy.data.actions
        assert rig.animation_data.action==act
        n=round(act.frame_range[1]-act.frame_range[0])
        assert n>2 and act.frame_range[0]==0
        # 24-Hz source, 60-Hz study. End point retained when between frames.
        frames=np.linspace(0,n,round(n/2)+1)
        world=[]
        for t in frames:
            sc.frame_set(int(t),subframe=float(t%1))
            world.append([np.array(rig.matrix_world@b.matrix) for b in rig.pose.bones])
        world=np.asarray(world);take.update(world=world,source_frames=frames,action=act.name)
        assert np.isfinite(world).all() and np.abs(world).max()<20
        print('BR_CLIP',path.stem,act.name,n,len(frames),'root',np.round(world[[0,-1],names.index('root'),:3,3].ravel(),3),'hips',np.round(world[[0,-1],names.index('pelvis'),:3,3].ravel(),3))
    else:print('BR_TPOSE',path.stem,bind[names.index('hand_l'),:3,3].round(4))
    np.savez(out/(path.stem+'.npz'),**take)
