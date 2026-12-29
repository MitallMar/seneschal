"""Forward map shared by the two numerical back ends. No collision constants here."""
from __future__ import annotations
from pathlib import Path
import sys
import numpy as np
from scipy.sparse import csr_matrix
from scipy.spatial.transform import Rotation as R
from assets import Asset, HERE, RATE, LABEL, read, k2, rot, quat, sample_keys

sys.path.insert(0, str(HERE.parent / "volumes"))
from fit import split

HLEGS = ("FR", "FL", "HR", "HL")


def basis(x, weights):
    coords = np.column_stack((x, np.ones(len(x))))
    return csr_matrix((weights[:, :, None] * coords[:, None, :]).reshape(len(x), -1))


def skin_points(mat, skin):
    batch = mat[:, :, :3]
    tx = batch.transpose(1, 3, 0, 2).reshape(-1, 3 * len(batch))
    return (skin @ tx).reshape(skin.shape[0], len(batch), 3).transpose(1, 0, 2)


def windows(mask):
    return [tuple(map(int, row)) for row in np.flatnonzero(
        np.diff(np.r_[False, mask, False])).reshape(-1, 2)]


class Body:
    def __init__(self, base, species):
        self.base, self.species = Path(base), species
        self.dog = species == "hound"
        self.rate = RATE[species]
        self.a = a = Asset(self.base / (LABEL[species]+".glb"))
        self.rig = a
        self.index = a.index
        self.names = a.names
        self.inv = a.inv
        self.book = read(self.base / ("motion.json" if self.dog else "route.json"))
        self.scale = self.book.get("parent_scale", 1.)
        assert set(self.book["clips"]) == set(a.clips)
        if self.dog:
            fields = dict(xyz=a.x, ids=a.ids, weights=a.w, names=a.names, faces=a.f)
            self.x, self.f, self.part, self.weight, self.first = split(fields)
            self.legs = list(HLEGS)
            self.centres = {l: ("Paw"+l, np.array(self.book["paw_rest"][l])) for l in self.legs}
            self.chains = {l: [self.index(j+l[-1]) for j in
                              (("Arm","Radius","Carpus") if l[0]=="F" else ("Thigh","Shin","Tarsus"))]
                           for l in self.legs}
            self.pairs = {side: ("F"+side,"H"+side) for side in "LR"}
        else:
            assert np.min(a.w[:,0]) > .99999
            source, self.first, remap = np.unique(np.column_stack((a.x, a.ids[:,0])),
                                                    axis=0,return_index=True,return_inverse=True)
            self.x, self.part, self.f = source[:,:3], source[:,3].astype(int), remap[a.f]
            self.weight = np.eye(a.J)[self.part]
            self.legs = [side+str(i) for side in "LR" for i in range(1, 5)]
            self.chains = {l:[a.index(j+"."+l) for j in ("merus","propus","tip")]
                           for l in self.legs}
            self.pairs = {side: (side+"1",side+"2") for side in "LR"}
            feet = read(self.base / "feet.json")
            self.centres = {}
            for l in self.legs:
                name = "tip."+l
                pt = a.bind[a.index(name)] @ np.r_[feet[name]["local"],1.]
                self.centres[l] = (name,pt[:3])
        self.fp = self.part[self.f[:,0]]
        assert (self.part[self.f] == self.fp[:,None]).all()
        self.owner = self.weight.argmax(1)
        self.skin = basis(self.x,self.weight)
        self.vid = {}
        self.faces = {}
        self.local = {}
        self.sole = {}
        for tag in self.legs:
            group = [HLEGS.index(tag)+1] if self.dog else self.chains[tag]
            vi = self.vid[tag] = np.flatnonzero(np.isin(self.part,group))
            tri = self.f[np.isin(self.fp,group)]
            self.faces[tag] = np.searchsorted(vi,tri).astype(np.int64)
            self.local[tag] = self.skin[vi]
            if self.dog:
                point = self.centres[tag][1]
                sel = (k2.norm(self.x-point)<.215)&(self.x[:,1]<.107*abs(point[2]/.438))
                self.sole[tag] = np.flatnonzero(sel)
            else:
                self.sole[tag] = np.flatnonzero(self.part == group[-1])
        self.leg_skin = {s: self.skin[np.r_[self.vid[first],self.vid[second]]]
                         for s,(first,second) in self.pairs.items()}

    def clip(self, name):
        return Clip(self,name)


class Clip:
    def __init__(self, body, name):
        self.body, self.name = body, name
        self.rig = body.a
        self.meta = body.book["clips"][name]
        self.keys = self.rig.keys(name,body.rate)
        self.n = n = len(self.keys[0])
        self.times = np.arange(4*n-3) / (body.rate*4)
        assert abs(self.times[-1] - self.meta["duration"]) < 1.e-5
        self.keys_g = self.rig.global_poses(self.keys,1)
        self.original = self.rig.global_poses(self.keys)
        root = np.asarray(self.meta["root"])
        self.path = np.column_stack([np.interp(self.times,root[:,0],col) for col in root[:,1:].T])
        self.hold = {}
        for leg in body.legs:
            tag = leg if body.dog else "tip."+leg
            mask = np.zeros(len(self.times),bool)
            for x,y in self.meta["contacts"][tag]:
                mask[round(x*body.rate*4):round(y*body.rate*4)+1] = True
            self.hold[leg] = mask

    def points(self, side, poses=None):
        if poses is None:
            poses = self.original
        body = self.body
        x = skin_points(poses @ body.inv,body.leg_skin[side])
        n = len(body.vid[body.pairs[side][0]])
        return x[:,:n], x[:,n:]

    def anchor(self, leg, poses):
        bone, point = self.body.centres[leg]
        j = self.rig.index(bone)
        return (poses[:,j] @ (self.body.inv[j] @ np.r_[point,1.]))[:,:3]

    def world(self, pts):
        loc = self.path[:,[0,0,1]].copy()
        loc[:,1] = 0
        return (k2.act(k2.Y(np.rad2deg(self.path[:,2])), pts) + loc)*self.body.scale

    def adjust(self, side, values, partial=False):
        """Two articulated chains. Coordinates per leg in degrees: swivel, abduction/toe roll.

        A swivel moves only the intermediate joint around the root-to-distal axis.
        The dog's distal pair can additionally swing when the foot is not planted.
        A crab toe rolls about its actual support point. Kinetic.hinge recloses the
        merus and propus with their own lengths. No edit to translation or scale.
        """
        body, rig = self.body, self.rig
        q, trans, scales = self.keys
        out = q.copy()
        poses = self.keys_g
        for offset, tag in enumerate(body.pairs[side]):
            u,v = values[:,2*offset:2*offset+2].T
            use = (abs(u) + abs(v)) > 1e-10
            if not np.any(use):
                continue
            ia, ib, ic = body.chains[tag]
            ap,bp,cp = [poses[:,j,:3,3] for j in (ia,ib,ic)]
            old = k2.unit(cp-ap)
            if body.dog:
                # Tilt the limb around a horizontal/vertical axis in the sagittal plane.
                if not partial and abs(v[self.hold[tag][::4]]).max(initial=0.) > 1e-6:
                    raise ValueError(f"Sway during support {tag}")
                dest = self.anchor(tag,poses)
                ax = k2.unit(np.cross(dest-ap, np.array([1.,0,0])))
                sway = k2.spin(ax, v)
                if tag.startswith("H") and getattr(self,"compensate",0.) and np.any(v):
                    # Keep the upper shin clear while the swinging foot moves
                    # inward. Solve the transverse position of a reference point
                    # on the proximal link pair by rotating the bend plane.
                    point = (1-self.compensate)*(bp-ap) + self.compensate*(cp-ap)
                    transverse = point - old*k2.dot(old,point)[:,None]
                    derivative = np.cross(old,transverse)
                    corr = np.zeros(len(u))
                    for _ in range(3):
                        rotation = sway @ k2.spin(old,corr)
                        residual = (k2.act(rotation,point)-point)[:,0]
                        gain = k2.act(rotation,derivative)[:,0]
                        corr -= np.rad2deg(residual*gain/(gain**2+.03**2))
                    u = u + np.clip(corr,-22.,22.)
                turn = sway @ k2.spin(old, u)
                rot_a, rot_b, rot_c = turn, turn, sway
                if getattr(self,"transport",False):
                    # Only carry the axis of the upper segment. Suppress the
                    # extra axial twist folded into a large pole adjustment.
                    rot_a = k2.aim(bp-ap, k2.act(turn,bp-ap))
                    if tag.startswith("F"):
                        twist = getattr(self,"axial",0.)*u
                        if hasattr(self,"twists") and side in self.twists:
                            twist = self.twists[side]
                        rot_a = rot_a @ k2.spin(k2.unit(bp-ap), twist)
            else:
                anchor = self.anchor(tag,poses)
                rot_c = k2.X(v)
                goal = anchor + k2.act(rot_c, cp-anchor)
                new = k2.unit(goal-ap)
                carry = k2.aim(old,new)
                turn = k2.spin(new, u) @ carry
                pole = k2.act(turn, bp-ap)
                elbow, end, extra = k2.hinge(ap,goal,pole,k2.norm(bp-ap),k2.norm(cp-bp))
                if np.max(abs(extra)) > 2e-6:
                    raise ValueError(f"Unreachable {self.name} {tag}: {max(abs(extra))}")
                rot_a = k2.aim(k2.act(turn,bp-ap),elbow-ap) @ turn
                rot_b = k2.aim(k2.act(turn,cp-bp),end-elbow) @ turn
            # Compute only rotation deltas, preserving the original zero-control keys.
            pa = rig.parent[ia]
            for joint, par, before, now in [(ia,pa,None,rot_a),(ib,ia,rot_a,rot_b),(ic,ib,rot_b,rot_c)]:
                if now is before:
                    continue
                parent = poses[:,par,:3,:3]
                parent = parent/np.linalg.norm(parent,axis=-2,keepdims=True)
                rel = now if before is None else k2.tr(before) @ now
                correction = k2.tr(parent) @ rel @ parent
                prv = q[:,joint]
                out[use,joint] = quat(correction[use] @ rot(prv[use]),prv[use])
            if body.dog and tag.startswith("F") and hasattr(self,"scapula") and side in self.scapula:
                scap = rig.parent[ia]
                angle = self.scapula[side]
                active = abs(angle)>1e-10
                twist = k2.spin(k2.unit(trans[:,ia]),angle)
                out[active,scap] = quat((rot(q[:,scap]) @ twist)[active],q[active,scap])
                out[active,ia] = quat((k2.tr(twist) @ rot(out[:,ia]))[active],q[active,ia])
        return out, trans, scales

    def sample(self, side, values, partial=False):
        return self.rig.global_poses(self.adjust(side,values,partial))

    def apply(self, edits):
        q, t, s = self.keys
        final = q.copy()
        for side, values in edits.items():
            trial = self.adjust(side, values)[0]
            idx = np.any(trial != q,axis=(0,2))
            assert np.array_equal(final[:,idx], q[:,idx])
            final[:,idx] = trial[:,idx]
        return final,t,s
