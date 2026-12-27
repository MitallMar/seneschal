"""Count connected surfaces directly from the raw GLB indices. No welding or edits."""
import hashlib,json,struct,sys
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

root=Path(sys.argv[1])
r=json.loads((root/"measurement.json").read_text())
p=root/r["file"]
with p.open("rb") as f:
    assert hashlib.file_digest(f,"sha256").hexdigest()==r["sha256"]
    f.seek(0)
    magic,v,size,n,chunk=struct.unpack("<4sIII4s",f.read(20))
    assert magic==b"glTF" and v==2 and size==p.stat().st_size and chunk==b"JSON"
    g=json.loads(f.read(n))
    assert f.read(8)[4:]==b"BIN\0"
    start=f.tell()
mesh,=g["meshes"]
prim,=mesh["primitives"]
def array(i,width,component,dtype):
    a=g["accessors"][i]
    b=g["bufferViews"][a["bufferView"]]
    assert a["componentType"]==component and "byteStride" not in b
    off=start+a.get("byteOffset",0)+b.get("byteOffset",0)
    return np.memmap(p,mode="r",offset=off,dtype=dtype,shape=(a["count"],width))
xyz=array(prim["attributes"]["POSITION"],3,5126,"<f4")
f=array(prim["indices"],1,5125,"<u4").reshape(-1,3)
assert f.max()<len(xyz) and np.isfinite(xyz).all()
adj=csr_matrix((np.ones(f.size,np.uint8),(f.ravel(),np.roll(f,-1,axis=1).ravel())),shape=(len(xyz),)*2)
_,label=connected_components(adj,directed=False)
inv=np.bincount(label[f[:,0]])
active=np.flatnonzero(inv)
ranking=active[np.argsort(-inv[active])]
info=dict(triangles=len(f),positions=len(xyz),unreferenced=int(np.sum(np.bincount(f.ravel(),minlength=len(xyz))==0)),
          components=len(active),textures=len(g.get("images",[])),skins=len(g.get("skins",[])),largest=[])
for j in ranking[:6]:
    x=xyz[label==j]
    info["largest"].append(dict(faces=int(inv[j]),bounds=np.round([x.min(0),x.max(0)],3).tolist()))
(root/"components.json").write_text(json.dumps(info,indent=2))
print({k:v for k,v in info.items() if k!="largest"})
for row in info["largest"]:
    print(row["faces"],np.array(row["bounds"]).round(3).ravel())
