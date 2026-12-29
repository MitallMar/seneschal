"""Directional clearance. The exact final triangle test is independent of this fit."""
from pathlib import Path
import ctypes as ct
import numpy as np


class Sections:
    def __init__(self, path, body, side, sign=1):
        self.target = np.array(((-1 if side=="L" else 1)*sign,0.,0.)) if body.dog else np.array((0.,0.,sign))
        self.axes = [1,2,0] if body.dog else [0,1,2]
        self.sign = self.target[self.axes[2]]
        self.groups = 9 if body.dog else 3
        self.faces = []
        for tag in body.pairs[side]:
            f = body.faces[tag]
            ids = body.vid[tag]
            if body.dog:
                sort = np.argsort(body.x[ids[f], 1].mean(axis=1),kind="stable")
                label = np.empty(len(f), int)
                for k,sub in enumerate(np.array_split(sort,self.groups)):
                    label[sub]=k
            else:
                label = body.owner[ids[f[:,0]]] - body.chains[tag][0]
            self.faces.append(np.ascontiguousarray(np.column_stack((f,label)),dtype=np.int32))
        self.handle = lib = ct.CDLL(str((Path(path)/"sections.dll").resolve()))
        lib.sections.restype = ct.c_int
        lib.sections.argtypes = [ct.c_void_p,ct.c_void_p,ct.c_void_p,ct.c_int,
                                 ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_int]

    def value(self,x,y):
        a,b = [np.ascontiguousarray(v[:, self.axes], dtype=np.float64) for v in (x,y)]
        a[:,2]*=self.sign
        b[:,2]*=self.sign
        mat = np.ones((self.groups,self.groups,9))
        f,g = self.faces
        assert max(f[:,:3].max(),0)<len(a) and max(g[:,:3].max(),0)<len(b)
        if self.handle.sections(a.ctypes.data,b.ctypes.data,f.ctypes.data,len(f),
                               g.ctypes.data,len(g),mat.ctypes.data,self.groups):
            raise ValueError("Surface group mismatch")
        return mat

    def witness(self,x,y,ticks,limit):
        rows = []
        for tick in ticks:
            m = self.value(x[tick],y[tick])
            ids = np.argwhere(m[:,:,0] < limit)
            for i,j in ids:
                d,a,b,*w = m[i,j]
                u,v = self.faces[0][int(a),:3],self.faces[1][int(b),:3]
                xa,xb = np.asarray(w[:3])@x[tick,u], np.asarray(w[3:])@y[tick,v]
                assert np.linalg.norm(xa - xb - d*self.target) < 1e-6
                rows.append((tick,int(i),int(j),d,u,v,np.array(w[:3]),np.array(w[3:])))
        return rows
