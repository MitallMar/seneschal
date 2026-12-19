"""Use horizontal sections through the hanging hands. Record connected closed contours only."""
import sys,json,bpy,numpy as np
from pathlib import Path
base=Path(sys.argv[sys.argv.index('--')+1])
for path in sorted((base/'Models').glob('*_p2.fbx')):
    out=base/'Reports'/(path.stem+'_sections.json')
    if out.exists(): continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert 'FINISHED' in bpy.ops.import_scene.fbx(filepath=str(path),use_anim=False,use_image_search=False)
    bpy.context.view_layer.update()
    mesh=max((o for o in bpy.context.scene.objects if o.type=='MESH'),key=lambda o:len(o.data.vertices))
    coords=np.array([list(mesh.matrix_world@v.co) for v in mesh.data.vertices],float)
    mesh.data.calc_loop_triangles()
    faces=np.array([t.vertices[:] for t in mesh.data.loop_triangles])
    h=np.ptp(coords[:,2])
    coords[:,2]-=coords[:,2].min()
    coords[:,:2]-=.5*(coords[:,:2].max(axis=0)+coords[:,:2].min(axis=0))
    coords/=h
    long_axis=np.argmax(np.ptp(coords[:,:2],axis=0))
    width=np.max(np.abs(coords[:,long_axis]))
    low=coords[faces,2].min(1)
    high=coords[faces,2].max(1)
    sides=[]
    for sign in (-1,1):
        values=[]
        candidate=(sign*coords[faces,long_axis]).max(1)>.56*width
        for z in np.arange(.35023,.641,.001):
            aa=faces[(low<z)&(high>z)&candidate]
            graph={};xy={}
            for face in aa:
                edge=[]
                for x,y in [(0,1),(1,2),(2,0)]:
                    a,b=sorted((int(face[x]),int(face[y])))
                    u,v=coords[a],coords[b]
                    if (u[2]-z)*(v[2]-z)>=0:continue
                    ident=(a,b)
                    xy[ident]=(u+(z-u[2])/(v[2]-u[2])*(v-u))[:2]
                    edge.append(ident)
                if len(edge)==2:
                    left,right=edge
                    graph.setdefault(left,[]).append(right)
                    graph.setdefault(right,[]).append(left)
            unvisited=set(graph);small=[];large=[];broken=0
            while unvisited:
                stack=[unvisited.pop()];chain=[]
                while stack:
                    e=stack.pop();chain.append(e)
                    for other in graph[e]:
                        if other in unvisited:
                            unvisited.remove(other);stack.append(other)
                v=np.array([xy[e] for e in chain])
                if v[:,long_axis].mean()*sign<.61*width: continue
                if any(len(graph[e])!=2 for e in chain):broken+=1;continue
                size=np.ptp(v,axis=0).max()
                if len(chain)>=5 and .003<size<.036:small.append(round(size*1000,3))
                elif size>=.036:large.append(round(size*1000,3))
            if small or large or broken:
                values.append(dict(z=round(float(z),5),small=small,large=large,open=broken))
        runs=[];last=-1
        for row in values:
            if len(row['small'])>=4 and not row['large']:
                if row['z']-last>.0011:runs.append([row['z'],row['z']])
                else:runs[-1][1]=row['z']
                last=row['z']
        sides.append(dict(side=sign,peak=max((len(v['small']) for v in values),default=0),bands=runs,rows=values))
    print("SLICES",path.stem,[(s['peak'],s['bands'][:4]) for s in sides])
    out.write_text(json.dumps(sides,indent=1))
