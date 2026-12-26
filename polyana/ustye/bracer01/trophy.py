"""Recover the actual scapular shells and their colour from DI-0001@v09. Blender."""
import sys,json,hashlib
from pathlib import Path
import bpy,numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'rig01'))
from glb import Glb
def raw_pixels(p):
    im=bpy.data.images.load(str(p));im.colorspace_settings.name='Non-Color'
    data=np.empty(im.size[1]*im.size[0]*4,dtype=np.float32)
    im.pixels.foreach_get(data)
    return data.reshape(im.size[1],im.size[0],4)
def strip(v,faces,uv,start,length,image):
    # The outer flank follows profile vertices 8...17,0. UVs are per corner.
    # Rectify each panel separately so that UV cuts never interpolate through fur.
    pts=v[start:start+length*18].reshape(length,18,3)*1000
    shape=[]
    for row in pts:
        x=row[8]-row[0];w=np.linalg.norm(x);x/=w
        z=np.cross(x,[0,1,0])
        coords=np.array([row[k]-row[0] for k in (0,16,15,14,13,12,11,10,9,8)])
        shape.append([row[0,1],w,(coords@z).max(),*(coords@z)])
    shape=np.array(shape)
    ids=np.where((faces[:,0]>=start)&(faces[:,0]<start+length*18))[0]
    lookup={tuple(sorted(faces[i])):i for i in ids}
    tex=np.zeros((length-1,10,18,16,3),np.uint8)
    s,t=np.meshgrid((np.arange(16)+.5)/16,(np.arange(18)+.5)/18)
    for i in range(length-1):
        for j in range(10):
            a=start+18*i+8+j;b=start+18*i+(9+j)%18
            quad=[a,b,a+18,b+18]
            # Test both triangles and all UV corners on the uncut side panel.
            chart={}
            for omit in range(4):
                face=tuple(sorted(q for n,q in enumerate(quad) if n!=omit))
                if face in lookup:
                    l=lookup[face]
                    for vertex,u in zip(faces[l],uv[l]):chart[int(vertex)]=u
            assert len(chart)==4
            A,B,C,D=[chart[k] for k in quad]
            U=((1-s)*(1-t))[...,None]*A+(s*(1-t))[...,None]*B+((1-s)*t)[...,None]*C+(s*t)[...,None]*D
            sample=image[(U[:,:,1]*image.shape[0]).astype(int),(U[:,:,0]*image.shape[1]).astype(int),:3]
            tex[i,j]=np.clip(sample*255+.5,0,255).astype(np.uint8)
    tex=tex.transpose(0,2,1,3,4).reshape(-1,160,3)[:,::-1].copy()
    print('BR_LEAF',start,shape.shape,tex.shape,np.percentile(tex.reshape(-1,3),[5,50,95],axis=0).round().astype(int).tolist())
    return shape.round(3).tolist(),tex
def go(w):
    base=w/'selected/base';d=w/'trophy02';d.mkdir()
    ledger=json.loads((w/'selected/incoming.json').read_text('utf8'))
    cage=base/ledger['M-cage']['path']
    assert hashlib.sha256(cage.read_bytes()).hexdigest()=='2c891d9c0b410e6eaa2a789a2089600058f5c16e9aea3b376ad99dbb8d359782'
    bpy.ops.wm.open_mainfile(filepath=str(cage),load_ui=False,use_scripts=False)
    o=bpy.data.objects['Plate.R']
    v=np.array([p.co[:] for p in o.data.vertices])
    f=np.array([p.vertices[:] for p in o.data.polygons])
    uv=np.array([c.uv[:] for c in o.data.uv_layers.active.data]).reshape(-1,3,2)
    src=base/'Borzye01/v02'
    g=Glb(src/'Hound/Hound.glb')
    assert g.sha==ledger['DI-0001@v09/glb']['sha256']
    xy,ff=g.mesh();xy/=1000.
    st=g.arr(g.j['meshes'][0]['primitives'][0]['attributes']['TEXCOORD_0']).astype(float);st[:,1]=1-st[:,1]
    matches={tuple(t):i for i,t in enumerate(v)}
    index=np.asarray([matches.get(tuple(p),-1) for p in xy])
    bodyfaces=index[ff]
    sel=(bodyfaces>=0).all(1)
    tris={tuple(sorted(ids)):dict(zip(ids,k)) for ids,k in zip(bodyfaces[sel],ff[sel])}
    assert len(tris)==len(f)==1968
    mapped=np.array([[tris[tuple(sorted(face))][j] for j in face] for face in f])
    diff=abs(st[mapped]-uv).max()
    assert diff<1e-6 and np.array_equal(xy[mapped],v[f])
    print("BR_DONOR",len(v),len(f),diff)
    for im in g.j['images']:
        tag=im['name'].split('_')[-1];path=src/'maps'/(tag+'.png')
        assert g.block(im['bufferView'])==path.read_bytes(),tag
    alb=raw_pixels(src/'maps/albedo.png')
    shapes=[];maps={}
    for i,(start,n) in enumerate([(0,20),(360,17),(666,18)]):
        rows,tex=strip(v,f,uv,start,n,alb)
        shapes.append(rows);maps['leaf'+str(i)]=tex
    np.savez_compressed(d/'horn.npz',**maps)
    (d/'leaves.json').write_text(json.dumps(dict(donor=g.sha,cage=ledger['M-cage']['sha256'],component='Plate.R',uv_error=float(diff),profiles=shapes),separators=(',',':'))+'\n',encoding='utf8')
    mat=o.data.materials[0]
    nodes=mat.node_tree.nodes;link=mat.node_tree.links.new
    bs=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    for tag in ('albedo','normal','orm'):
        tex=nodes.new('ShaderNodeTexImage');im=bpy.data.images.load(str(src/'maps'/(tag+'.png')),check_existing=False)
        im.colorspace_settings.name='sRGB' if tag=='albedo' else 'Non-Color'
        tex.image=im
        if tag=='albedo':link(tex.outputs[0],bs.inputs['Base Color'])
        if tag=='normal':
            node=nodes.new('ShaderNodeNormalMap');link(tex.outputs[0],node.inputs['Color']);link(node.outputs[0],bs.inputs['Normal'])
        if tag=='orm':
            node=nodes.new('ShaderNodeSeparateColor');link(tex.outputs[0],node.inputs[0]);link(node.outputs[1],bs.inputs['Roughness']);link(node.outputs[2],bs.inputs['Metallic'])

    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True);bpy.context.view_layer.objects.active=o
    bpy.ops.export_scene.gltf(filepath=str(d/'scutes.glb'),export_format='GLB',use_selection=True,
        export_animations=False,export_tangents=True,export_yup=True)
    for a in bpy.context.scene.objects:
        if a.type=='MESH':a.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(d/'hunter.glb'),export_format='GLB',use_selection=True,
        export_animations=False,export_tangents=True,export_yup=True)
    for filename in ('scutes.glb','hunter.glb'):
        out=Glb(d/filename)
        assert {out.block(i['bufferView']) for i in out.j['images']}=={g.block(i['bufferView']) for i in g.j['images']}
        print('BR_MAP',filename,3)
if __name__=='__main__':go(Path(sys.argv[-1]))
