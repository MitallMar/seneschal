"""One articulated side. glTF axes in mm during construction; anatomical left +X."""
from pathlib import Path
import numpy as np
import sys, os, hashlib
BASE=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(BASE/'creature-design/trident03'),str(BASE/'roll01'),str(BASE/'creatures01')]
sys.path.append(os.environ.get('MANIFOLD_PACKAGES','C:/Polyana/Tools/Seneschal/.venv/Lib/site-packages'))
import manifold3d as mf
import kinetic as k
from mesh import geometry

PIN='190dc0311cd5db64f87d6208ffb28ebd6fcf0d07f2a4c43a1465bc2a482b31dd'
PIVOT=np.array([34.,124.,111.])
ROOT=np.array([47.,65.,80.])


def check(b):
    if b.status()!=mf.Error.NoError or b.is_empty():
        raise ValueError(b.status())
    return b


def load(path):
    assert hashlib.sha256(path.read_bytes()).hexdigest()==PIN
    p,t,a,i,tf=geometry(path)
    scale=550/np.ptp(p[:,2].astype(float))
    data=np.column_stack([a['POSITION'].astype(float)*scale,a['TEXCOORD_0'],a['NORMAL'],a['TANGENT'],a['COLOR_0'],np.ones(len(i))])
    first=np.unique(i,return_index=True)[1]
    dup=np.flatnonzero(first[i]!=np.arange(len(i)))
    m=mf.Mesh64(np.ascontiguousarray(data),tf.astype(np.uint64),dup.astype(np.uint64),first[i[dup]].astype(np.uint64))
    return check(mf.Manifold(m))


def cutter(clearance):
    # A shallow underside and a curved transition behind the head. All new faces
    # keep a separate material flag, distinct from the original UV-mapped carapace.
    def bend(v):
        x,y,z=v.T
        h=y+.00014*(z+25)**2
        # Both halves use the same contoured cut offset by a narrow kerf.
        h+=16*np.exp(-x/21.)*k.fade(z,-252,-172)
        h+=1.6*np.cos((x-5+.025*z)*.177)+.95*np.sin(z*.09+.022*x)*np.exp(-x/100.)
        h-=2.2*np.exp(-((x-81)/26)**2)
        if clearance:h+=.85
        return np.column_stack([x,h,z-.0028*x*x])
    cube=mf.Manifold.cube((228.,300.,450.)).refine(76)
    return check(cube.translate((clearance,36+clearance,-335-clearance)).warp_batch(bend))


def skin(path):
    full=load(path)
    half=check(full.trim_by_plane((1.,0.,0.),0.))
    body=check(half+half.mirror((1.,0.,0.)))
    assert abs(body.volume()-2*half.volume())<.05
    # A 2 mm kerf between shell and body. A slightly smaller copy of the
    # outside surface defines the cavity, then new internal faces are shaded separately.
    deck=check(body-cutter(0.))
    solid=check(half^cutter(2.))
    core=half.scale((.950,1.,.959)).translate((0.,-7.,-2.6))
    core=core.set_properties(0,lambda *_: [])
    cap=check(solid-core)
    # Resolve slivers on the rim before float32 glTF export (millimetres).
    return body,check(deck.simplify(.003)),check(cap.simplify(.003))


def split_info(s):
    return [(v.num_tri(),round(v.volume(),2),np.round(v.bounding_box(),1).tolist()) for v in s.decompose()][:4]


if __name__=='__main__':
    body,deck,cap=skin(Path(sys.argv[1]))
    for tag,a in zip(['full','deck','cover'],[body,deck,cap]):
        print(tag,split_info(a))
        m=a.to_mesh64()
        print(m.vert_properties.shape,np.unique(m.vert_properties[:,-1])[:5])
    for ang in [0,2,5,12,25,40,55,71]:
        lid=cap.translate(-PIVOT).rotate((ang,0,0)).translate(PIVOT)
        gap=deck.min_gap(lid,3.)
        print(ang,round(gap,4),round((deck^lid).volume(),4) if gap<.0001 else '')
