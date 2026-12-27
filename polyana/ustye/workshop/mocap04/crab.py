"""Neutral-only rig and camera contract. No source animation or contact files."""
import os
for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"
os.environ.update(HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1", USE_HUB_KERNELS="NO")
import sys
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
import cv2

cv2.setNumThreads(1)
HERE = Path(__file__).resolve().parent
OLD = Path("C:/Polyana/Dolya/qa/MoCap02")
FORMS = ("F01", "F03", "K01")
SCALE = dict(F01=1., F03=1.38, K01=1.5)
C = np.array([[1.,0,0],[0,0,1],[0,-1,0]])  # Blender to Godot
LEGS = [f"{s}{i}" for s in "RL" for i in range(1,5)]
TIPS = ["tip."+n for n in LEGS]
TOOLS = ["palm.R","finger.R","palm.L","finger.L"]
NAMES = ["root","body"]
for side in "RL":
    NAMES.extend(b+"."+side+str(i) for i in range(1,5) for b in ("merus","propus","tip"))
    NAMES.extend(b+"."+side for b in ("arm","wrist","palm","finger"))
END = TIPS + TOOLS
MARKS = NAMES[1:] + [n+"/end" for n in END]
MARKS += ["body/"+d for d in ("front","back","R","L")]
MARKS += [n+"/side" for n in TOOLS + ["wrist.R","wrist.L"]]
N, M = len(NAMES), len(MARKS)
assert N == 34 and M == 55
# Distinct broad swatches. R warm, L cool. The face label never goes into the solver.
COLORS = ("545454 95B689 "
          "E38341 EF476E F8DE66 F3BB5E CD4949 F48FB3 "
          "B05279 E79C45 E94B68 E47170 F9CC88 CB7935 "
          "DA4058 F5B654 F07832 FFDA97 "
          "3552CB 47CBDF 9780DA 21B398 5D77EB 93D8F4 "
          "7F6BD0 3DA7CE 44DFB0 3C8ED3 33B48A 9F98FA "
          "77ADE1 8281DF 4BCDA8 8BF2F0").split()
BGR = np.array([list(bytes.fromhex(c))[::-1] for c in COLORS], np.uint8)
BG = np.array([48,39,34],np.uint8)
assert len(COLORS) == len(set(COLORS)) == N
FOV = 2.45
MID = np.array([0.,-.16,.29])
EYES = np.array([[.25,-1.,.43],[-1.,-.32,.58],[.90,.62,1.48]])
MODES = {"pair":(448,2), "trio":(448,3), "budget":(365,3)}

def digest(f):
    with open(f, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def read(f):
    return json.loads(Path(f).read_text(encoding="utf-8-sig"))

def write(f, obj):
    f = Path(f)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False,
                  default=lambda v: v.tolist())+"\n", encoding="utf-8")

def save(f, **kw):
    f.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(f, **kw)

def load(f):
    with np.load(f, allow_pickle=False) as d:
        return {k:d[k] for k in d.files}

def norm(x):
    return np.linalg.norm(x, axis=-1)

def unit(x):
    return x/np.maximum(norm(x)[...,None], 1e-12)

def tr(x):
    return np.swapaxes(x,-2,-1)

def mv(a,b):
    return (a @ b[...,None])[...,0]

def rotvec(v):
    return Rotation.from_rotvec(v.reshape(-1,3)).as_matrix().reshape(v.shape+(3,))

def logrot(R):
    return Rotation.from_matrix(R.reshape(-1,3,3)).as_rotvec().reshape(R.shape[:-1])

def angle(R, G):
    return np.rad2deg(norm(logrot(R@tr(G))))

def quant(x):
    return np.percentile(x,[50,95,100]).tolist() if np.size(x) else None

def cameras(size, eyes=EYES):
    z = unit(eyes)
    x = unit(np.cross([0,0,1], z))
    y = np.cross(x, z)
    m = np.stack([x,y,z],1)* (size/FOV)
    b = size/2 - m @ MID
    b[:,2] = 0
    return np.concatenate([m,b[...,None]],-1)

def project(x, cam):
    return np.einsum("...mj,vij->...vmi",x,cam[:,:2,:3])+cam[:,None,:2,3]

class Rig:
    def __init__(self, base, key):
        assert key in FORMS
        self.key = key
        a = load(base/"neutral"/f"{key}.npz")
        assert a["names"].tolist() == NAMES
        parent = self.parent = a["parent"]
        assert parent.tolist() == [-1,0] + [1 if n.startswith(("merus","arm")) else i-1
                                            for i,n in enumerate(NAMES[2:],2)]
        self.G = Rotation.from_matrix(a["rest"][:,:3,:3]).as_matrix()
        self.P = a["rest"][:,:3,3]
        assert np.allclose(self.G[:2], np.eye(3),atol=2e-6) and norm(self.P[0])<1e-7
        self.link = self.P-self.P[parent]
        self.link[0] = 0
        self.ends = a["ends"]
        self.v = a["v"]
        self.tri = np.ascontiguousarray(a["tri"], np.int32)
        assert self.tri.min() >= 0 and self.tri.max() < len(self.v)
        self.owner = a["W"].argmax(1)
        assert np.array_equal(a["W"],np.eye(N)[self.owner])
        assert (np.ptp(self.owner[self.tri],axis=1)==0).all()
        self.part = self.owner[self.tri[:,0]].astype(np.uint8)
        self.lookup = np.r_[self.part,N]
        self.local = self.v - self.P[self.owner]
        self.center = np.array([self.local[self.owner==j].mean(0) if j else np.zeros(3) for j in range(N)])
        self.feet = np.array([NAMES.index(n) for n in TIPS])
        self.tools = np.array([NAMES.index(n) for n in TOOLS])
        self.bone = np.array([NAMES.index(n.split("/")[0]) for n in MARKS])
        self.offset = np.zeros((M,3))
        self.allowed = np.zeros((M,N+1), bool)
        for k,(b,n) in enumerate(zip(self.bone,MARKS)):
            self.allowed[k,b]=True
            if n.endswith("/end"):
                self.offset[k] = self.ends[b]-self.P[b]
            elif n.startswith("body/"):
                self.offset[k] = {"front":[0,-.238,.09],"back":[0,.218,.10],
                                  "R":[-.33,0,.07],"L":[.33,0,.07]}[n.split("/")[1]]
            elif n.endswith("/side"):
                self.offset[k] = .57*(self.ends[b]-self.P[b])+self.G[b,:,0]*.046
            elif b>1 and parent[b]!=1:
                self.allowed[k,parent[b]]=True
        self.chain = np.zeros((N,N),bool)
        for j in range(1,N):
            self.chain[j]=self.chain[parent[j]]
            self.chain[j,j]=True
        self.length = norm(self.ends-self.P)
        assert (self.ends[self.feet,2]**2 < 1e-12).all()
        assert self.ends[self.tools[0],0]<0 < self.ends[self.tools[2],0]
        self.mirror = np.array([NAMES.index(n.translate(str.maketrans("RL","LR"))) for n in NAMES])
        assert np.array_equal(self.mirror[self.mirror], np.arange(N))

    # D is a global rotation relative to bind. All translations follow the tree except body.
    def fk(self, D, body):
        P = np.zeros(D.shape[:-1])
        P[...,1,:] = body
        for j in range(2,N):
            p = self.parent[j]
            P[...,j,:] = P[...,p,:]+mv(D[...,p,:,:],self.link[j])
        return P

    def markers(self,D,P):
        return P[...,self.bone,:]+mv(D[...,self.bone,:,:],self.offset)

    def skin(self,D,P):
        return P[...,self.owner,:]+mv(D[...,self.owner,:,:],self.local)

class Stage(Rig):
    def __init__(self,base,key):
        super().__init__(base,key)
        import ctypes as ct
        dll=OLD/"bin/raster.dll"
        assert digest(dll)=="0a653533673cb177e0c3c556dd4593223ce9ea9f8aee3be98b740afdb9a6164a"
        self.fn = ct.CDLL(str(dll)).draw
        self.fn.argtypes = [ct.c_int]*3 + [ct.c_void_p]*7
        self.fn.restype = None

    def draw(self,v,cam,s):
        v=np.ascontiguousarray(v,float)
        cam=np.ascontiguousarray(cam,float)
        assert v.shape==self.v.shape and np.isfinite(v).all() and cam.shape==(3,4) and 8<=s<=4096
        rgb=np.empty((s,s,3),np.uint8)
        ids=np.empty((s,s),np.int32)
        self.fn(len(v),len(self.tri),s,*(a.ctypes.data for a in (v,self.tri,cam,self.part,BGR,rgb,ids)))
        return rgb,ids

    def frames(self,D,P,size,eyes=EYES,ss=2):
        v=self.skin(D,P)
        cam=cameras(size,eyes)
        uv=project(self.markers(D,P),cam)
        r=int(np.ceil(.020*size*ss/FOV))
        y,x=np.mgrid[-r:r+1,-r:r+1]
        disk=x*x+y*y<=r*r
        offsets=np.stack([x[disk],y[disk]],-1)
        for C0,U in zip(cam,uv):
            img,ids=self.draw(v,C0*ss,size*ss)
            pix=np.floor(U*ss).astype(int)[:,None,:]+offsets
            inside=((pix>=0)&(pix<size*ss)).all(-1)
            q=pix.clip(0,size*ss-1)
            patches=self.lookup[ids[q[:,:,1],q[:,:,0]]]
            visible=((self.allowed[np.arange(M)[:,None],patches]&inside).mean(1)>=.06)&((U>=0)&(U<size)).all(-1)
            yield cv2.resize(img,(size,size),interpolation=cv2.INTER_AREA),U,visible
