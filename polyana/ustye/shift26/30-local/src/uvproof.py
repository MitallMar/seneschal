"""Verify UTX output uses the exact input UV domain before placing colour on the working mesh."""
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import sys
sys.path.insert(0,str(Path(__file__).parent))
from skin import *
def flatten(g):
    uv=[];xyz=[]
    for p in g[0]['meshes'][0]['primitives']:
        ids=read(g,p['indices']).ravel()
        uv.append(read(g,p['attributes']['TEXCOORD_0'])[ids]);xyz.append(read(g,p['attributes']['POSITION'])[ids])
    return np.concatenate(uv),np.concatenate(xyz)
def check(trial):
    result=load(trial/'result.json')
    input_path=stage/'ComfyUI/input/F01_static.glb'
    output_path=trial/result['files']['10']['file']
    a,b=glb(input_path),glb(output_path)
    auv,axyz=flatten(a);buv,bxyz=flatten(b)
    assert auv.shape==buv.shape,(auv.shape,buv.shape)
    records=dict(input=sha(input_path),output=sha(output_path),triangles=len(auv)//3)
    records['uv_direct']=float(np.max(np.abs(auv-buv)))
    records['position_direct']=float(np.max(np.abs(axyz-bxyz)))
    def match(a,b):
        at=a.reshape(-1,3,a.shape[1]).mean(axis=1)
        bt=b.reshape(-1,3,b.shape[1]).mean(axis=1)
        return float(max(cKDTree(at).query(bt)[0].max(),cKDTree(bt).query(at)[0].max()))
    records['uv_centroids']=match(auv,buv)
    records['joint_centroids']=match(np.column_stack([auv,axyz]),np.column_stack([buv,bxyz]))
    print(records)
    assert records['joint_centroids']<1e-5 and records['uv_centroids']<1e-5
    with Image.open(trial/result['files']['12']['file']) as image: assert image.size==(2048,2048)
    save(trial/'uvproof.json',records)
if __name__=='__main__':check(Path(sys.argv[1]))
