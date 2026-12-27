"""Editable stance and the proven Kryazh03 animation graph. Coordinates in metres, Blender Z up."""
from pathlib import Path
import os,sys
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/"creatures01"
LAB=HERE.parent/"creatures02"
sys.path[:0]=[str(BASE),str(LAB)]
import numpy as np
from forge.actions import *
from forge.card import merge
from forge.io_core import ART, read, require, write, sha
from forge.forearm import Forearm,plane,mirrored,X,Y
from forge.surface import circle,power,basis,PI
from forge.sculpt import body,leg
from forge.pigment import mix,rgb
from guard import compile_design
from forge.gltf import homogeneous

BASIS=ART/"Creatures02/Kryazh03"
REFERENCE=ART/"ShiftI26/20-motion/ready/M3/семейство/v01/03.png"
basic=Forearm.sample
PASS=compile_design((LAB/"studio_final/design.py").read_text("utf-8-sig"),globals().copy())


def contract(stance=True):
    require(sha(REFERENCE)=="c7a1113ff0b9184ec203af9ac2acd35e233afda9bd7035b4de230c927b9a6dfb","reference differs")
    require(sha(BASIS/"stage/kryazh.glb")=="04af518b046f205ab5915819ebf8ec1374bfe96ad8ec562767b11abb06324908" and
            sha(BASIS/"stage/kryazh.json")=="2d8ef166c9b116089450c31eb20059be22601e06b21c646d3e0d0e15f57f2408",
            "Kryazh03 source differs")
    src=read(BASIS/"stage/kryazh.json")
    spec=src["spec"]
    if stance:
        spec["trigger"]["tilt"]=.044
        spec["travel"]["Drive"].update(rise=.122,ease=1.62)
        spec["tool"]["edge"]=(np.array([0.,-2.455,.392])/[1.08,4.12/3.12,2.43/1.72]).tolist()
        spec["limbs"]["1"].update(base=[.625,-.657,1.08],sole=[1.448,-.813,0],
                                 pole=[1.,.22,.06],lengths=[.843,.747])
        spec["limbs"]["2"].update(base=[.348,.71,1.058],sole=[.522,.978,0],
                                 pole=[.68,-.54,-.22],lengths=[.6,.544])
        spec["choice"]="Уступить дорогу широкому лбу и зайти со стороны крупа, пока зверь теснит по прямой."
        spec["title"]="Кряж"
    return spec


class Animal(Forearm):
    def __init__(self,s):
        super().__init__(merge(s,{"tool":{"type":"wedge"}}))
        self.spec=s

    def sample(self,name,stride=1):
        m,r,y,on=PASS["motion"](self,name,stride)
        # A low sloping blade needs its own floor constraint. The neck rotates around
        # the moving socket; mouth and plate receive the same rigid correction.
        n=list(self.bones)
        j=n.index("wedge")
        jaw=n.index("jaw")
        socket=apply(m[:,j],self.home("wedge"))
        point=apply(m[:,jaw],[0.,-2.294,.037])
        dz=.015-point[:,2]
        extra=.5*(dz+np.sqrt(dz*dz+.007**2))
        lever=point-socket
        alpha=-extra/(-lever[:,1]+.045)
        q=pose(rotate(X,alpha),socket,socket)
        m[:,j]=q@m[:,j]
        m[:,jaw]=q@m[:,jaw]
        return m,r,y,on


def posekit():
    a=Animal(contract())
    return a,a.build()
