"""Shared kinematic outer pass. No clock times or angles specific to an individual hit."""
from __future__ import annotations
import numpy as np
from rigdata import windows
from sections import Sections
from contacts import PairCheck
from solvers import solve
from scipy.ndimage import distance_transform_edt
from time import perf_counter


class Correction:
    def __init__(self, path, clip, side, sign=1, mode="guard"):
        self.mode = mode
        self.ratio = .60 if mode != "initial" else 1.
        clip.compensate = .22 if mode != "initial" else 0.
        self.clip, self.side = clip,side
        self.pair = PairCheck(path,clip.body,side)
        self.sec = Sections(path,clip.body,side,sign)
        self.fps = clip.body.rate
        self.term = 3 if clip.body.dog else 2
        self.scale = clip.body.scale
        self.zero = np.zeros((clip.n,self.term))
        self.w0 = np.zeros((clip.n,4))
        self.basis = self.w0.copy()
        self.cols = [0,1,3] if clip.body.dog else [0,2]
        self.sign = sign
        self.src = clip.points(side)
        self.ref = self.pair.counts(self.src)
        self.t0 = np.flatnonzero(self.ref>0)
        clip.transport = mode in ("protected","axial")
        clip.axial = 0.
        self.policy()

    def close(self):
        self.pair.close()

    def policy(self):
        c = self.clip
        q = 1 if self.side=="L" else -1
        ramp = lambda d: np.sin(np.minimum(d,1.)*np.pi/2)**2
        i = np.arange(c.n)
        ends = ramp(np.maximum(0,np.minimum(i,c.n-1-i)-1)/3.)
        if c.body.dog:
            # Positive controls mean the foreleg takes the outside lane.
            self.basis[:,0] = 15.*q
            for idx,leg in enumerate(c.body.pairs[self.side]):
                planted=c.hold[leg][::4]
                free=ramp(distance_transform_edt(~planted)/3.)
                self.basis[:,idx*2+1] = (1 if idx else -1)*q*6.*free
            self.weights=(5.,18.,2400.)
        else:
            self.basis[:,0] = 7.*q*self.ratio
            self.basis[:,2] = -7.*q
            self.weights=(10.,45.,2400.)
        if self.mode != "initial" and len(self.t0):
            # Leave the rest of the action unchanged outside each adjustment window.
            distance = abs(i[:,None] - self.t0[None,:]/4.).min(1)
            ends *= ramp(np.clip((6.-distance)/5.,0.,1.))
        self.basis *= ends[:,None]
        # Swings of the rear foot are unnecessary for a proximal-only crossing.
        if self.mode in ("protected","axial") and c.body.dog and len(self.t0):
            _, conflicts = self.pair.counts(self.src,True)
            if not any(("Paw" in label or "Tarsus" in label or "Carpus" in label)
                       for label in conflicts):
                self.basis[:,3] = 0.

    def values(self,cmd):
        vals = self.w0.copy()
        vals[:,self.cols] = cmd * self.basis[:,self.cols]
        return vals

    def points(self,cmd,ids=None):
        pose = self.clip.sample(self.side,self.values(cmd))
        return self.clip.points(self.side,pose if ids is None else pose[ids])

    def planes(self,cmd,pts,ticks,slack):
        """Generate local half-spaces from actual triangle witnesses and a shared
        directional derivative. Inequalities at subframes go to both adjacent keys.
        Always re-evaluate after spherical interpolation.
        """
        sec = self.sec
        rows = sec.witness(*pts,ticks,slack*1.1)
        if not rows:
            return []
        idx,fam,group,dist,u,v,wu,wv = (np.asarray(z) for z in zip(*rows))
        use = np.unique(idx)
        compact = np.searchsorted(use,idx)
        def values(pair):
            x,y = pair
            p1 = np.einsum("ni,nij->nj",wu,x[compact[:,None],u])
            p2 = np.einsum("ni,nij->nj",wv,y[compact[:,None],v])
            return (p1-p2)@sec.target
        derivative = []
        for j in range(self.term):
            delta = np.zeros_like(cmd)
            delta[:,j]=.002
            derivative.append((values(self.points(cmd+delta,use))-dist)/.002)
        grad=np.stack(derivative,axis=1)
        length=np.linalg.norm(grad,axis=1)
        # Keep all independent regions, one strictest cut per key and region.
        cuts = {}
        for k,t in enumerate(idx):
            if length[k] < .0004:
                continue
            normal = grad[k] / length[k]
            left = t//4
            right = min((t+3)//4,len(cmd)-1)
            local = cmd[left]+(cmd[right]-cmd[left])*(t%4)/4
            target = normal@local+(slack-dist[k])/length[k]
            for key in {left,right}:
                tag=(int(key),int(fam[k]),int(group[k]))
                if tag not in cuts or target>cuts[tag][2]:
                    cuts[tag]=(int(key),normal.copy(),float(target))
        return list(cuts.values())

    def run(self,backend,max_steps=5,clearance=.0035,verbose=False):
        cmd = self.zero.copy()
        if not len(self.t0):
            return self.values(cmd), []
        measurements = []
        constraints = []
        pts = self.src
        active = self.t0
        start = perf_counter()
        for step in range(max_steps):
            t1 = perf_counter()
            more = self.planes(cmd,pts,active,clearance/self.scale)
            if not more:
                break
            constraints.extend(more)
            candidate, stats = solve(backend,cmd,constraints,self.weights)
            stats.update(planes=len(more),secs_setup=perf_counter()-t1-stats["time"])
            cmd=candidate
            pts=self.points(cmd)
            count=self.pair.counts(pts)
            active=np.flatnonzero(count)
            stats.update(remains=len(active),cells=int(count.sum()),
                         worst=int(count.max()),peak=np.max(abs(self.values(cmd)),axis=0),
                         seconds=perf_counter()-start)
            measurements.append(stats)
            if verbose:
                print(self.clip.name,self.side,backend,step,
                      "remain",len(active),"cells",stats["cells"],"peak",stats["peak"].round(3),
                      "cost",round(sum(stats["cost"]),3),"core",round(stats["time"],4),
                      "total",round(stats["seconds"],3),flush=True)
            if not len(active):
                break
        return self.values(cmd),measurements
