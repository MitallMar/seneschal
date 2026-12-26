"""Dimensions of rest skin, withers, support patches, fang and endpoints."""
import bpy,numpy as np
mesh={o.name:o.data for o in bpy.context.scene.objects if o.type=='MESH'}
def co(data):
    a=np.empty(3*len(data.vertices),'f')
    data.vertices.foreach_get('co',a)
    return a.reshape(-1,3)
points={k:co(me) for k,me in mesh.items()}
xyz=np.vstack(list(points.values()))
body=points['Body']
Y=body[:,1]
withers=body[(Y>.18)&(Y<.45),2].max()
print('M2_BOUNDS',xyz.min(axis=0),xyz.max(axis=0),'length',np.ptp(xyz[:,1]),'withers',withers)
print('triangles',sum(len(m.loop_triangles) for m in mesh.values()))
for part in ['Fore.L','Fore.R','Hind.L','Hind.R','PawFore.L','PawFore.R','PawHind.L','PawHind.R']:
    v=points[part]
    print(part,float(v[:,2].min()),int((v[:,2]<.00001).sum()))
target=np.array([-.046,.976,.581])
print('Saber distance to target (mm)',np.linalg.norm(points['Head']-target,axis=1).min()*1e3)
print('max longitudinal axis (Y)',xyz[np.argmax(xyz[:,1])])
print('min longitudinal axis (Y)',xyz[np.argmin(xyz[:,1])])
assert abs(np.ptp(xyz[:,1])-2.25)<.003
assert abs(withers-1.04)<.003
assert -.00001<=xyz[:,2].min()<=.00001
