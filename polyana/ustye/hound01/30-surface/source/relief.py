"""Write the sculpt's packed UV, displaced and undisplaced normals, and height masks."""
import bpy,numpy as np
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from atlas import attr,log
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()/'bake'
out.mkdir(parents=True,exist_ok=True)
count=0
with (out/'sculpt.bin').open('wb') as f:
    for obj in sorted((o for o in bpy.context.scene.objects if o.type=='MESH'),key=lambda o:o.name):
        mesh=obj.data
        mesh.calc_loop_triangles()
        tri=attr(mesh.loop_triangles,'loops',3,'i')
        vid=attr(mesh.loops,'vertex_index',dtype='i')
        points=np.empty((len(mesh.vertices),11),'f')
        points[:,:3]=attr(mesh.vertex_normals,'vector',3)
        points[:,3:6]=attr(mesh.attributes['BasisNormal'].data,'vector',3)
        points[:,6]=attr(mesh.attributes['Anatomy_mm'].data,'value')
        points[:,7]=attr(mesh.attributes['Tool_mm'].data,'value')
        points[:,8:11]=attr(mesh.vertices,'co',3)
        uv=attr(mesh.uv_layers['GameAtlas'].data,'uv',2)
        assert np.isfinite(points).all() and uv.min()>0 and uv.max()<1
        for start in range(0,len(tri),32768):
            corners=tri[start:start+32768].ravel()
            block=np.column_stack([points[vid[corners]],uv[corners]]).astype('f')
            block.tofile(f)
        count+=len(tri)
log('SCULPT',count,'triangles',out)
