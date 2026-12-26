"""Metric UV charts and deterministic vegetable-tanned leather, brass, canvas and thread."""
from dataclasses import dataclass
import math
import struct
import zlib
from pathlib import Path

import numpy as np


@dataclass(eq=False)
class Chart:
    w: float
    h: float
    kind: str
    density: float = 1.0
    design: object = None

    def uv(self, xy):
        x, y = xy
        return ((self.x+self.pw*max(0., min(1., x/self.w)))/self.side,
                (self.y+self.ph*max(0., min(1., y/self.h)))/self.side)


def arrange(charts, side):
    """Best-fit shelves. All islands are unique, including the hidden returns."""
    gutter = max(3, round(side/397))

    def fit(ppm):
        for c in charts:
            c.pw = max(4, math.ceil(c.w*ppm*c.density))
            c.ph = max(4, math.ceil(c.h*ppm*c.density))
        shelves = []
        top = 0
        for c in sorted(charts, key=lambda a: (-a.ph, -a.pw)):
            height, width = c.ph + 2*gutter, c.pw + 2*gutter
            if width > side:
                return False
            shelf = min((s for s in shelves if s[0] + width <= side),
                        key=lambda a: (a[2]-height)*width + (side-a[0]-width)*height*.2, default=None)
            if shelf is None:
                if top+height > side:
                    return False
                shelf = [0, top, height]
                shelves.append(shelf)
                top += height
            c.x = shelf[0] + gutter
            c.y = shelf[1] + gutter
            c.side = side
            shelf[0] += width
        return True

    lo, hi = 1, 20000
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if fit(mid):
            lo = mid
        else:
            hi = mid
    assert fit(lo)
    print('ATLAS', len(charts), side, lo, 'texels/m', round(sum(c.pw*c.ph for c in charts)/side**2*100, 1), '%')
    return gutter


def write_png(path, data):
    def part(code, payload):
        return struct.pack('>I', len(payload))+code+payload+struct.pack('>I', zlib.crc32(code+payload))
    head = struct.pack('>IIBBBBB', data.shape[1], data.shape[0], 8, 2, 0, 0, 0)
    rows = b''.join(b'\x00'+row.tobytes() for row in data[::-1])
    Path(path).write_bytes(b'\x89PNG\r\n\x1a\n'+part(b'IHDR', head)+part(b'IDAT', zlib.compress(rows, 5))+part(b'IEND', b''))


COLORS = {
    'chestnut': ((126, 62, 33), .47, .0),
    'harness': ((85, 43, 29), .47, .0),
    'under': ((88, 46, 28), .64, .0),
    'cut': ((102, 52, 33), .55, .0),
    'edge': ((211, 159, 93), .53, .0),
    'linen': ((203, 169, 123), .86, .0),
    'oat': ((195, 164, 125), .78, .0),
    'moss': ((90, 83, 46), .62, .0),
    'brass': ((213, 152, 74), .36, .86),
    'pin': ((238, 181, 91), .28, .94),
}


def sq(x):
    return x*x


def sat(x):
    return np.minimum(1, np.maximum(0, x))


def bell(x):
    return np.exp(-x*x)


def mix(aa, bb, t):
    return aa + t*(bb-aa)


class Pigment:
    """Paint one island. Positions and relief are in millimetres."""
    def __init__(self, chart, g, rng):
        self.rng = rng
        self.mm = chart.w*1000/chart.pw
        self.nm = chart.h*1000/chart.ph
        self.w, self.h = chart.w*1000, chart.h*1000
        self.x, self.y = np.meshgrid(
            (np.arange(-g, chart.pw+g, dtype=np.float32)+.5)*self.mm,
            (np.arange(-g, chart.ph+g, dtype=np.float32)+.5)*self.nm)
        self.u, self.v = self.x/self.w, self.y/self.h
        self.dx, self.dy = np.minimum(self.x, self.w-self.x), np.minimum(self.y, self.h-self.y)
        k = chart.kind
        base, rough, metal = COLORS[k]
        self.c = np.empty((*self.u.shape, 3), dtype=np.float32)
        self.c[:] = base
        medium = self.noise(10)
        fine = self.noise(2.4)
        grain = self.noise(.82)
        speck = self.rng.standard_normal(self.x.shape, dtype=np.float32)
        hand = self.noise(39)
        self.r = np.clip(rough+.026*medium+.022*grain+.008*speck, .13, 1)
        self.m = np.full_like(self.x, metal)
        if k in ('moss', 'linen', 'oat'):
            period = 1.84 if k == 'linen' else 1.43
            taper = sat(1.53 - max(self.mm, self.nm)*2/period)
            p = (self.x + hand*1.35 + fine*.14)/period*math.tau
            q = (self.y + medium*.48 + fine*.1)/period*math.tau
            yarn = (np.sin(p)*np.sin(q)*.65+np.sin(2*p)*.2+np.cos(q*2)*.24)*taper
            self.raise_mm = .046*grain + .101*yarn + .019*speck + .055*medium
            self.tint(1 + .046*hand + .038*medium + .043*fine + .066*grain + .132*yarn + .035*speck)
        elif k in ('brass', 'pin'):
            tarnish = sat((grain+fine+medium-1.6)*.52)
            self.raise_mm = .019*grain + .014*speck - .034*tarnish
            self.tint(1 + .051*hand + .038*fine + .031*speck)
            self.color((87, 67, 37), tarnish*.85)
            self.r += tarnish*.25
        else:
            # The large streaks are fibre lines and shallow scars aligned with the grain.
            pits = sat(-(grain+.38*speck+.3*fine)-.93)
            vein = bell((medium + .36*fine + .1*grain)*6)
            scuff = self.noise(1.0, 21, .5)
            scars = sat((scuff+medium*.47+hand*.14-1.22)*1.5)
            self.raise_mm = .031*grain + .013*speck + .031*fine - .04*pits - .035*scars - .023*vein
            self.tint(1+.068*hand + .05*medium + .063*fine + .049*grain + .041*speck - .10*pits - .065*vein)
            self.color((234, 162, 103), scars*.18)
        if chart.design:
            chart.design(self)

    def noise(self, sx, sy=None, tilt=0):
        sy = sy or sx
        a = (self.x+tilt*self.y)/sx
        b = self.y/sy
        a -= a.min()
        b -= b.min()
        i, j = a.astype(np.int32), b.astype(np.int32)
        f, e = (a - i).astype(np.float32), (b - j).astype(np.float32)
        f, e = f*f*(3-2*f), e*e*(3-2*e)
        grid = self.rng.standard_normal((int(j.max())+2, int(i.max())+2), dtype=np.float32)
        return mix(mix(grid[j,i], grid[j,i+1], f), mix(grid[j+1,i], grid[j+1,i+1], f), e)

    def color(self, rgb, a):
        rgb = np.asarray(rgb, dtype=np.float32)
        self.c += np.asarray(a)[...,None]*(rgb-self.c)

    def tint(self, value):
        self.c *= np.asarray(value)[...,None]

    def thread(self, d, along, gate=1, pitch=4.25, diameter=.96):
        w = max(self.mm, self.nm) * .75
        crooked = along + self.noise(5)*.11
        x = np.remainder(crooked+pitch*.5, pitch) - pitch*.5
        y = d - .135*x - self.noise(3.2)*.05
        radius = np.sqrt(sq(y) + sq(np.maximum(0, abs(x)-pitch*.265)))
        stitch = sat(.5+(.5*diameter-radius)/w)*gate
        groove = bell(d/(1.33*diameter))*gate
        needle = bell((abs(x)-pitch*.38)/.74)*bell(y/.76)*gate
        self.tint(1 - .41*groove - .29*needle)
        self.color((236, 191, 131), stitch*(.92 + self.noise(1.0)*.043))
        self.raise_mm += stitch*.39 - .23*groove - .22*needle
        self.r = mix(self.r, .71, stitch)

    def hole(self, x, y, r):
        d = np.sqrt(sq(self.x-x)+sq(self.y-y))-r
        edge = bell((d-.4)/.48)
        self.color((205, 132, 83), .7*edge)
        self.color((28, 12, 9), sat(.5-d/max(.22, self.mm)))
        self.raise_mm += .22*edge - 1.1*sat(.5-d/1.1)

    def export(self):
        ny, nx = np.gradient(self.raise_mm)
        nx = -nx / self.mm
        ny = -ny / self.nm
        invnorm = 1/np.sqrt(1+nx*nx+ny*ny)
        normals = np.stack((nx*invnorm,ny*invnorm,invnorm),axis=2)*127.5 + 127.5
        orm = np.stack((np.ones_like(self.r), self.r, self.m),axis=2)*255
        return [np.rint(np.clip(a,0,255)).astype(np.uint8) for a in (self.c, normals, orm)]


def paint(charts, side, gutter, seed, out, tag):
    rng = np.random.default_rng(seed)
    out.mkdir(exist_ok=True, parents=True)
    atlases = [np.zeros((side, side, 3), dtype=np.uint8) for _ in range(3)]
    atlases[1][:] = (128, 128, 255)
    atlases[2][:] = (255, 175, 0)
    for c in charts:
        data = Pigment(c, gutter, rng).export()
        for img, tile in zip(atlases, data):
            img[c.y-gutter:c.y+c.ph+gutter, c.x-gutter:c.x+c.pw+gutter] = tile
    for suffix, img in zip(('base','normal','orm'), atlases):
        write_png(out / (tag+'_'+suffix+'.png'), img)
