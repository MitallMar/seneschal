"""Compile family selections to immutable intermediate geometry and motion."""
import numpy as np
from .forearm import Forearm
from .sculpt import create
from .pigment import texture
from .io_core import write, require


def produce(spec, out):
    require(spec["adapter"]=="forearm", "unsupported adapter")
    a=Forearm(spec)
    meta,poses=a.build()
    mesh=create(a)
    data,patches=mesh.assemble()
    points=data["vertices"]
    meta["patches"]=patches
    meta["measure"]=dict(bounds=np.ptp(points,axis=0).tolist(),
                         area=texture(mesh,spec["look"],out),vertices=len(points),
                         triangles=int(len(data["indices"])-2*len(data["sizes"])))
    write(out/"plan.json",meta)
    np.savez(out/"mesh.npz",**data)
    np.savez(out/"poses.npz",**poses)
    return meta["measure"]
