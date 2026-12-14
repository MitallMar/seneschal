"""Деление готовых островов v02 по границам деталей Acc. Только для проверенного меша."""
import bpy,bmesh,numpy as np
from mathutils import Vector as V, Matrix as M

def separate(source,count,parts,collection):
    obj=bpy.data.objects['M01.'+source]
    me=obj.data
    n=len(me.vertices)
    tags=np.empty(n,'f')
    me.attributes['lograndom'].data.foreach_get('value',tags)
    starts=np.r_[0,np.flatnonzero(tags[1:]!=tags[:-1])+1,n]
    assert len(starts)==count+1,(source,len(starts)-1)
    bm=bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    bm.loops.layers.uv.verify()
    remove=set()
    previous=len(bm.faces)
    moving=[]
    for name,pieces,pivot,motion in parts:
        indices=[i for k in pieces for i in range(starts[k],starts[k+1])]
        ids={index:j for j,index in enumerate(indices)}
        assert not remove.intersection(indices)
        remove.update(indices)
        faces=sorted({f for i in indices for f in bm.verts[i].link_faces},key=lambda f:f.index)
        vs=[bm.verts[i].co.copy() for i in indices]
        if pivot is None:
            pivot=(vs[0]+vs[1])*.5
        pivot=V(pivot)
        new=bpy.data.meshes.new('M03.'+name)
        new.from_pydata([v-pivot for v in vs],[],[[ids[v.index] for v in f.verts] for f in faces])
        for mat in me.materials:new.materials.append(mat)
        for poly,f in zip(new.polygons,faces):
            poly.material_index=f.material_index
            poly.use_smooth=f.smooth
        for uv in me.uv_layers:
            layer=bm.loops.layers.uv[uv.name]
            nuv=new.uv_layers.new(name=uv.name)
            nuv.data.foreach_set('uv',np.asarray([l[layer].uv[:] for f in faces for l in f.loops],'f').ravel())
        new.uv_layers.active_index=me.uv_layers.active_index
        for attr in ('lograndom','hgt'):
            field=bm.verts.layers.float[attr]
            new.attributes.new(attr,'FLOAT','POINT').data.foreach_set('value',np.array([bm.verts[i][field] for i in indices],'f'))
        new.update()
        child=obj.copy()
        child.name=new.name
        child.data=new
        collection.objects.link(child)
        child.matrix_world=obj.matrix_world@M.Translation(pivot)
        for prop in list(child.keys()):
            if prop.startswith(('window_','pcg_')):del child[prop]
        child['pcg_id']='mill.'+name
        child['pcg_kind']='part'
        child['motion']=motion
        child['owner']='mill'
        moving.append(child)
    bmesh.ops.delete(bm,geom=[bm.verts[i] for i in remove],context='VERTS')
    assert len(bm.faces)+sum(len(o.data.polygons) for o in moving)==previous
    bm.to_mesh(me)
    bm.free()
    me.update()
    print('SPLIT',source,len(moving),previous,'faces retained',flush=True)
    return moving

def split_mill(collection):
    leaves=[('door_leaf',range(376,387),(-3.801,-.018,2.42),'hinge_z')]
    for j,k in enumerate([282,300,318,336,354,388,406,424]):
        for i in range(2):
            start=k+4+i*7
            leaves.append(('shutter_%02d_%d'%(j+1,i+1),range(start,start+7),None,'hinge_z'))
    out=separate('House',4908,leaves,collection)
    out+=separate('Hoist',540,[
        ('loft_a',range(269,277),(2.035,1.10,4.89),'hinge_z'),
        ('loft_b',range(517,525),(3.205,1.10,4.89),'hinge_z'),
        ('pulley',[534],(2.62,-.286,6.84),'spin_x'),
        ('rope',[536,537],(2.62,-.286,6.84),'rope'),
        ('load',[538,539],(2.62,-.418,3.124),'slide_z')],collection)
    out+=separate('Headgate',93,[
        ('sluice',[40,82,83,84,85,86,87],(-3.49,0,.532),'slide_z'),
        ('cords',[41,88],(-3.44,0,1.66),'rope'),
        ('winch',[90,91,92],(-3.44,0,1.661),'spin_y')],collection)
    out+=separate('Gallery',659,[
        ('sack_a',[655,656],(3.76,1.79,2.398),'prop'),
        ('sack_b',[657,658],(4.21,1.93,2.399),'prop')],collection)
    return out
