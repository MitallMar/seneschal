"""Broad-phase and exact body-pair checks on the deformed local geometry."""
from itertools import combinations
import numpy as np
from rigdata import Body, skin_points, windows, HLEGS
from surface import Tree, test
from model import ZONES, zones
import igl


class PairCheck:
    """Same-side limb vs limb. Match the broader independent checks in score.py."""
    def __init__(self, path, body, side):
        self.body, self.side = body, side
        a, b = body.pairs[side]
        self.a, self.b = body.faces[a], body.faces[b]
        self.n = n = len(body.vid[a])
        v = body.x[np.r_[body.vid[a], body.vid[b]]]
        f = np.concatenate([self.a, self.b+n])
        self.split = len(self.a)
        self.tree = Tree(path, v, f)
        self.fa, self.fb = body.owner[body.vid[a]][self.a], body.owner[body.vid[b]][self.b]

    def close(self):
        self.tree.close()

    def hits(self, x, y):
        out = self.tree.hits(np.concatenate([x, y]))
        i,j = out[:, :2].astype(int).T
        choose = (i >= self.split) != (j >= self.split)
        return out[choose]

    def counts(self, pts, extra=False):
        x,y = pts
        mask = ((x.min(1)<=y.max(1)) & (y.min(1)<=x.max(1))).all(1)
        n = np.zeros(len(x),dtype=int)
        hist = {}
        for i in np.flatnonzero(mask):
            h = self.hits(x[i], y[i])
            n[i] = len(h)
            if extra and len(h):
                a,b = np.sort(h[:,:2].astype(int), axis=1).T
                oa = self.fa[a,0]
                ob = self.fb[b-self.split,0]
                for r,s in set(zip(oa,ob)):
                    label = self.body.names[r]+"/"+self.body.names[s]
                    hist.setdefault(label,[]).append(int(i))
        return (n,hist) if extra else n

    def cgal(self, pts):
        from igl.copyleft.cgal import intersect_other
        x,y = pts
        n = np.zeros(len(x),int)
        possible = ((x.min(1)<=y.max(1)) & (y.min(1)<=x.max(1))).all(1)
        for i in np.flatnonzero(possible):
            n[i] = len(intersect_other(x[i],self.a,y[i],self.b,detect_only=True,cutoff=5000)[0])
        return n

    def penetration_mm(self, pts, idx):
        x,y = pts
        value = igl.SignedDistanceType.SIGNED_DISTANCE_TYPE_WINDING_NUMBER
        rows = []
        for i in idx:
            row = []
            for v,w,f in ((x[i],y[i],self.b),(y[i],x[i],self.a)):
                d = igl.signed_distance(v,w,f,value)[0]
                row.append(-min(0.,float(d.min())) * 1000*self.body.scale)
            rows.append(row)
        return np.asarray(rows)


class BodyCheck:
    """Same 19 regions as HoundVolumes01. For K02, check non-neighbours and joints."""
    def __init__(self,work,body):
        self.body = body
        valid = body.fp >= 0
        self.f = f = body.f[valid]
        self.fp = fp = body.fp[valid]
        x = body.x
        self.tree = Tree(work, x, f)
        if body.dog:
            cut = np.r_[-10., [body.a.bind[body.chains[l][1],1,3]-.020 for l in HLEGS]]
            self.far = x[f].mean(1)[:,1] < cut[fp]
            self.near = np.zeros((len(f),5),dtype=bool)
            for i in range(5):
                vi = np.where(body.part==i)[0]
                other = np.where(body.part!=i)[0]
                d = np.full(len(x),1.)
                d[other] = igl.signed_distance(x[other],x[vi],np.searchsorted(vi,f[fp==i]),
                          igl.SignedDistanceType.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[0]
                self.near[:,i] = d[f].min(1) <= .020
            self.labels = ZONES
        else:
            assert min(fp) >= 1
            self.pairs = list(combinations(range(1,body.a.J),2))
            self.mask = np.zeros((body.a.J,body.a.J),int)
            for k,(i,j) in enumerate(self.pairs):
                self.mask[i,j] = self.mask[j,i] = k
            self.labels = [body.names[a]+"/"+body.names[b] for a,b in self.pairs]
            self.direct = np.array([body.a.parent[j]==i for i,j in self.pairs])

    def classify(self, h):
        i,j = h[:,:2].astype(int).T
        a,b = self.fp[i], self.fp[j]
        if self.body.dog:
            z = zones(a,b,self.far[i],self.far[j])
            exempt = ((z<5)&(h[:,3]<=.050)) | ((z>=5)&(z<9)&self.near[i,b]&self.near[j,a])
            return z, exempt
        return self.mask[a,b], a==b

    def frame(self, x):
        h = self.tree.hits(x)
        z,exempt = self.classify(h)
        return np.bincount(z[~exempt], minlength=len(self.labels))

    def arrays(self, clip, poses, mask=None, baseline=None):
        out = np.zeros((len(poses),len(self.labels)),int) if baseline is None else baseline.copy()
        ids = np.arange(len(poses)) if mask is None else np.flatnonzero(mask)
        for i in range(0,len(ids),32):
            idx = ids[i:i+32]
            pts = skin_points(poses[idx] @ self.body.inv,self.body.skin)
            for j, v in zip(idx,pts):
                out[j] = self.frame(v)
        return out

    def summarize(self, counts):
        okay = counts > 0
        if not self.body.dog:
            okay[:,self.direct] = False
        return {key: (int(m.sum()),len(windows(m)),int(n.max())) for key,m,n
                in zip(self.labels,okay.T,counts.T) if m.any()}

    def close(self):
        self.tree.close()


def contacts(clip, poses, check_all=False):
    """Continuous support windows in world space. Query the sole and actual contact point."""
    body = clip.body
    stats = []
    floor = np.inf
    n = len(poses)
    soles = {l:[] for l in body.legs}
    low = np.zeros(n)
    for start in range(0,n,32):
        xyz = skin_points(poses[start:start+32] @ body.inv,body.skin)
        low[start:start+32] = xyz[:,:,1].min(1)
        for leg in body.legs:
            group = xyz[:,body.sole[leg]]
            soles[leg].append(group[np.arange(len(group)),group[:,:,1].argmin(1)])
    for leg in body.legs:
        marker = clip.world(clip.anchor(leg,poses)) * 1000.
        sole = clip.world(np.concatenate(soles[leg])) * 1000.
        for i,j in windows(clip.hold[leg]):
            m,u = marker[i:j],sole[i:j]
            a = float(np.linalg.norm(m-m[0], axis=1).max())
            b = float(np.abs(u[:,1]).max())
            c = float(np.linalg.norm((u-u[0])[:,[0,2]],axis=1).max())
            stats.append(dict(leg=leg,start=i,end=j-1,marker=a,sole=b,surface=c))
    summary = {k:max((r[k] for r in stats),default=0.) for k in ("marker","sole","surface")}
    summary.update(low=float(low.min()*1000*body.scale),windows=len(stats))
    if check_all:
        summary["rows"] = stats
    return summary
