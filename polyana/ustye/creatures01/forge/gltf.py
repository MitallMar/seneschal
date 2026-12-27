"""GLB 2.0 subset for baked, skinned characters. Decode strided and normalized buffers.
No dependence on a particular rig, bone order, or a particular FPS.
"""
import base64
import hashlib
import json
from pathlib import Path
import struct
import numpy as np
from scipy.spatial.transform import Rotation, Slerp
from .io_core import require, key

DTYPE = {5120:"i1", 5121:"u1", 5122:"<i2", 5123:"<u2", 5125:"<u4", 5126:"<f4"}
SIZE = {"SCALAR":1, "VEC2":2, "VEC3":3, "VEC4":4, "MAT4":16}


def homogeneous(r, t):
    mat = np.broadcast_to(np.eye(4), np.broadcast_shapes(r.shape[:-2], t.shape[:-1])+(4,4)).copy()
    mat[..., :3,:3], mat[..., :3,3] = r, t
    return mat


def digest(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


class GLB:
    def __init__(self, path):
        data = Path(path).read_bytes()
        magic, version, length, n, tag = struct.unpack_from("<4sIII4s", data)
        require((magic, version, length, tag) == (b"glTF",2,len(data),b"JSON"), "glb header")
        self.doc = d = json.loads(data[20:20+n])
        size, tag = struct.unpack_from("<I4s",data,20+n)
        self.bin = memoryview(data)[28+n:]
        require(tag == b"BIN\0" and size == len(self.bin) and len(d["buffers"]) == 1
                and 0 <= size-d["buffers"][0]["byteLength"] <= 3, "glb buffer")
        require(not any("uri" in entry for group in ("buffers","images") for entry in d.get(group,[])),
                "external dependency")
        require(not d.get("extensionsRequired") and not d.get("extensions"), "unsupported glTF extension")
        self.nodes = d["nodes"]
        self.parents = {}
        for i,node in enumerate(self.nodes):
            for j in node.get("children",[]):
                require(j not in self.parents and 0 <= j < len(self.nodes), "node parent")
                self.parents[j] = i
        skin, = d["skins"]
        self.ids = skin["joints"]
        self.names = [self.nodes[i]["name"] for i in self.ids]
        require(len(self.names) and len(set(self.names)) == len(self.ids), "joint naming")
        self.parent = [self.ids.index(p) if p in self.ids else -1 for p in (self.parents.get(i) for i in self.ids)]
        self.bind = self.array(skin["inverseBindMatrices"]).reshape(-1,4,4).transpose(0,2,1).astype(float)
        require(len(self.bind)==len(self.ids), "inverse binds")
        self.clips = {a["name"]:a for a in d["animations"]}
        require(self.clips and len(self.clips) == len(d["animations"]), "clip names")
        self._geometry = None

    def array(self, i):
        a = self.doc["accessors"][i]
        require("sparse" not in a, "sparse accessor")
        view = self.doc["bufferViews"][a["bufferView"]]
        dtype, width, n = np.dtype(DTYPE[a["componentType"]]), SIZE[a["type"]], a["count"]
        stride = view.get("byteStride",width*dtype.itemsize)
        offset = a.get("byteOffset",0)
        require(n>0 and view["buffer"] == 0 and stride >= width*dtype.itemsize and offset>=0 and
                offset + (n-1)*stride + width*dtype.itemsize <= view["byteLength"], "accessor range")
        result = np.ndarray((n,width), dtype=dtype, buffer=self.bin,
                            offset=offset+view.get("byteOffset",0), strides=(stride,dtype.itemsize))
        if a.get("normalized"):
            result = np.maximum(result.astype(float)/np.iinfo(dtype).max, -1.)
        require(np.isfinite(result).all(), "non-finite accessor")
        return result

    def geometry(self):
        if self._geometry is not None:
            return self._geometry
        rows, faces, offset = [], [], 0
        for node in self.nodes:
            if "mesh" not in node:
                continue
            require(node.get("skin")==0, "unskinned geometry")
            for primitive in self.doc["meshes"][node["mesh"]]["primitives"]:
                require(primitive.get("mode",4)==4 and "targets" not in primitive, "geometry mode")
                attrs = {k:self.array(i) for k,i in primitive["attributes"].items()}
                require("JOINTS_1" not in attrs and "WEIGHTS_1" not in attrs, "more than 4 influences")
                p = attrs["POSITION"]
                j, w = attrs["JOINTS_0"].astype(int), attrs["WEIGHTS_0"].astype(float)
                require(len(p)==len(j)==len(w) and (j>=0).all() and (j<len(self.names)).all()
                        and w.min()>=0 and np.abs(w.sum(1)-1).max()<2e-4, "weights")
                rows.append((p.astype(float),j,w))
                ids = self.array(primitive["indices"]).reshape(-1,3).astype(int) if "indices" in primitive else np.arange(len(p)).reshape(-1,3)
                require(ids.min()>=0 and ids.max()<len(p), "triangle indices")
                faces.append(ids+offset)
                offset += len(p)
        self._geometry = tuple(np.concatenate(a) for a in zip(*rows))+(np.concatenate(faces),)
        return self._geometry

    def signatures(self):
        """For repaint, ONLY a baseColorFactor may change, all other data including bytes are pinned."""
        d = self.doc
        copy = json.loads(json.dumps(d))
        for m in copy.get("materials",[]):
            m.get("pbrMetallicRoughness",{}).pop("baseColorFactor",None)
        p,j,w,tri = self.geometry()
        return dict(rig=key([d["nodes"],d["skins"],digest(self.bind)]),
                    geometry=key([digest(p),digest(tri)]), weights=key([digest(j),digest(w)]),
                    animation=key([[a,[digest(self.array(s[t])) for s in a["samplers"] for t in ("input","output")]]
                                   for a in d["animations"]]),
                    protected=key([copy, hashlib.sha256(self.bin).hexdigest()]),
                    appearance=key(d.get("materials")))

    def paint(self, path, factor):
        require(len(factor)==3 and all(0<=c<=1 for c in factor), "pigment")
        doc = json.loads(json.dumps(self.doc))
        for m in doc["materials"]:
            m["pbrMetallicRoughness"]["baseColorFactor"] = [*factor,1.]
        self.save(path, doc=doc)

    def save(self, path, *, doc=None, binary=None):
        data = json.dumps(self.doc if doc is None else doc, separators=(",",":")).encode()
        data += b" "*(-len(data)%4)
        buf = self.bin if binary is None else binary
        with Path(path).open("xb") as f:
            f.write(struct.pack("<4sIII4s",b"glTF",2,28+len(buf)+len(data),len(data),b"JSON"))
            f.write(data)
            f.write(struct.pack("<I4s",len(buf),b"BIN\0"))
            f.write(buf)

    def forward(self, clip=None, t=None):
        """Independent glTF world poses, including transformations outside the armature."""
        time = np.atleast_1d(np.asarray([0.] if t is None else t,float))
        channels = {}
        if clip is not None:
            a = self.clips[clip]
            for ch in a["channels"]:
                node, target = ch["target"]["node"], ch["target"]["path"]
                s = a["samplers"][ch["sampler"]]
                require(target in ("rotation","scale","translation") and s.get("interpolation","LINEAR") in ("LINEAR","STEP"), "sampler")
                xp = self.array(s["input"]).flatten().astype(float)
                data = self.array(s["output"]).astype(float)
                require(len(data)==len(xp) and np.all(np.diff(xp)>0), "key times")
                if s.get("interpolation") == "STEP" or len(xp) == 1:
                    v = data[np.maximum(0,np.searchsorted(xp,time,side="right")-1)]
                elif target=="rotation":
                    v = Slerp(xp,Rotation.from_quat(data))(time.clip(xp[0],xp[-1])).as_quat()
                else:
                    v = np.stack([np.interp(time,xp,c) for c in data.T],-1)
                require((node,target) not in channels, "duplicate channel")
                channels[node,target] = v
        cache = {}
        def pose(i, stack=()):
            if i in cache:
                return cache[i]
            require(i not in stack, "cyclic node graph")
            node = self.nodes[i]
            if "matrix" in node:
                require(not any(j==i for j,_ in channels), "animated matrix")
                a = np.broadcast_to(np.array(node["matrix"]).reshape(4,4).T, (len(time),4,4))
            else:
                def get(prop, base):
                    return np.broadcast_to(channels.get((i,prop),node.get(prop,base)),(len(time),len(base)))
                q = Rotation.from_quat(get("rotation",[0,0,0,1])).as_matrix()
                a = homogeneous(q * get("scale",[1,1,1])[:,None,:],get("translation",[0,0,0]))
            cache[i] = pose(self.parents[i],stack+(i,)) @ a if i in self.parents else a
            return cache[i]
        return np.stack([pose(j) for j in self.ids],1)


def skin(p, j, w, matrices):
    """Linear blend for a single pose or small batches. Skip empty lanes."""
    dst = np.zeros(matrices.shape[:-3]+p.shape)
    for indices, amount in zip(j.T,w.T):
        mask = amount > 0
        if not mask.any():
            continue
        bone = matrices[...,indices[mask],:3,:]
        dst[...,mask,:] += (np.einsum("...nij,nj->...ni",bone[...,:3],p[mask])+bone[...,3])*amount[mask,None]
    return dst
