"""Original, deterministic tempera-like PBR trim sheets for the two Ustye props.

Colour, tangent-space detail and roughness/metal are packed as PNGs in each
asset. The atlas is in bottom-up Blender UV space. The large painted panels
are reserved for the two faces of the blade and the separately sawn boards.
Small fittings intentionally reuse the metal and hide swatches.
"""
from pathlib import Path
import zlib
import struct
import bpy
import numpy as np


def write_png(path, rgb):
    def chunk(tag, data):
        return struct.pack('>I', len(data))+tag+data+struct.pack('>I', zlib.crc32(tag+data))
    h, w, _ = rgb.shape
    body = np.zeros((h, w*3+1), np.uint8)
    body[:, 0] = 1  # PNG Sub filter
    body[:, 1:4] = rgb[::-1, 0, :]
    body[:, 4:] = (rgb[::-1, 1:, :] - rgb[::-1, :-1, :]).reshape(h, -1)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
                     + chunk(b'IDAT', zlib.compress(body.tobytes(), 5)) + chunk(b'IEND', b''))


def ramp(v, a, b):
    t = np.clip((v-a)/(b-a), 0., 1.)
    return t*t*(3.-2.*t)


class Panel:
    def __init__(self, h, w, seed):
        self.rng = np.random.default_rng(seed)
        self.y, self.x = np.mgrid[0:h, 0:w].astype(np.float32)
        self.x = (self.x+.5)/w
        self.y = (self.y+.5)/h
        self.w = w
        self.h = h

    def noise(self, fx, fy=None, dx=0, dy=0):
        """Bicubic-weighted, piecewise bilinear value noise."""
        if fy is None:
            fy = fx
        n = self.rng.uniform(-1.5, 1.5, (int(fy)+4, int(fx)+4)).astype(np.float32)
        x = np.clip((self.x+dx)*fx+1, 0, n.shape[1]-1.01)
        y = np.clip((self.y+dy)*fy+1, 0, n.shape[0]-1.01)
        i, j = x.astype(np.int32), y.astype(np.int32)
        tx, ty = ramp(x-i, 0, 1), ramp(y-j, 0, 1)
        return (((1-tx)*n[j, i]+tx*n[j, i+1])*(1-ty)
                + ((1-tx)*n[j+1, i]+tx*n[j+1, i+1])*ty).astype(np.float32)

    def scores(self, count, length, thickness, tilt=0):
        """Local streaks with an incised side and a polished lip."""
        h, w = self.h, self.w
        cut = np.zeros((h, w), np.float32)
        r = self.rng.uniform
        for _ in range(count):
            cx, cy = int(r(0, w)), int(r(0, h))
            ang = tilt+r(-.55, .55)
            l = r(.17, 1)*length
            sw = r(.65, 1.25)*thickness
            c, s = np.cos(ang), np.sin(ang)
            x, y = round(abs(c)*l+5*sw+1), round(abs(s)*l+5*sw+1)
            region = np.s_[max(0, cy-y):min(h, cy+y+1), max(0, cx-x):min(w, cx+x+1)]
            a, b = self.x[region]*w-cx, self.y[region]*h-cy
            u, v = (a*c+b*s)/l, (a*s-b*c)/sw
            cut[region] += (1-ramp(np.abs(u), .12, 1))*r(.35, 1)*(
                .8*np.exp(-1.5*(v-1.6)**2) - np.exp(-1.35*v*v))
        return cut

    def wood(self, rear):
        x, y = self.x, self.y
        xx = x*.496-.248
        zz = y*.708-.443
        r = self.rng.uniform
        mid = self.noise(11, 6)
        shift = .014*self.noise(5, 3)+.0023*self.noise(10, 14)
        mark = np.zeros_like(shift)
        for cx, cy, width in ((.21,.48,.015),(.33,.79,.026),(.72,.42,.019),(.37,.35,.017),
                              (.66,.18,.011),(.5,.63,.017),(.83,.88,.015)):
            a = (x-cx-(.040 if rear else 0))/width
            b = (y-cy)/width*1.07
            ring = np.sqrt(a*a+b*b)
            shift -= a*width*np.exp(-.19*ring**2)
            mark += np.exp(-1.35*ring**2)+.18*np.cos(14*ring)*np.exp(-.33*ring**2)
        a = x+shift
        grain = np.sin(420*a+2.7*self.noise(18, 8)+.3*mid)
        fibre = self.noise(260, 14, shift*.48)
        scratch = self.scores(48, 69, 1.25, .48)
        pores = self.noise(565, 77, shift*.2)
        pore = self.noise(790, 1060)
        fleck = self.noise(180, 214)
        streak = self.noise(48, 6, shift)
        value = (12*mid + 10*streak + 7*grain - 13*ramp(grain,.62,1) + 11*fibre+
                 7*pores + 6*pore + 6*fleck - 48*mark + 53*scratch)
        value += 6*self.noise(4, 3) + 3*self.noise(54, 60)
        # Each plank has its own tint. Edge grime and low-sheen areas line the joins.
        tints = np.array([[152,92,42],[125,72,37],[148,83,34],[138,76,30],[141,79,33]], np.float32)
        boundaries = [-.126, -.052, .056, .129]
        col = tints[np.searchsorted(boundaries, xx)]
        for seam in boundaries:
            gap = np.abs(xx-seam)
            value -= (1-ramp(gap, .001, .011))*24 + (1-ramp(gap,.0008,.0028))*33
            value += 22*np.exp(-((gap-.0039)/.0008)**2)
        boss = np.sqrt(xx*xx+zz*zz)
        if not rear:
            value -= 37*(1-ramp(boss, .081, .092))
        value -= 23*(1-ramp(zz,-.401,-.21)) + 25*ramp(np.abs(xx),.17,.219)
        value -= 31*ramp(zz,.208,.226)
        if rear:
            value -= 14
        height = .14*fibre+.08*pores+.06*fleck+.06*pore+.05*grain+.39*scratch-.4*mark
        color = col+value[:,:,None]*np.array([1.,.84,.6], np.float32)
        rough = .60-.055*mid-.025*streak+.04*pore+.032*pores
        return color, rough, 0., height

    def blade(self, rear):
        x, y = self.x, self.y
        px = np.abs(x-.5)*.084
        z = y*.75+.073
        facets = np.interp(z, [.085,.098,.115,.25,.68,.76,.81],
                            [.039,.035,.033,.031,.023,.014,0])
        groove = np.interp(z, [.086,.103,.108,.118,.3,.63,.709,.76,.81],
                            [0,.001,.01,.0145,.013,.0085,.005,.0001,0])
        shift = .001*self.noise(4,7)
        strokes = self.noise(130, 32, shift)
        fine = self.noise(200, 125)
        forging = self.noise(35, 20)
        water = self.noise(8, 7)
        scratch = self.scores(97, 40, .9, 1.49)
        extra = self.scores(31, 25, .76, .25)
        h = .07*strokes + .05*fine + .06*forging + .13*water + .29*scratch + .16*extra
        center = 1-ramp(px, groove-.0016, groove+.00038)
        bright = ramp(px, facets*.72, np.maximum(.00001, facets))
        v = (24*bright + 9*strokes + 8*forging + 4*fine + 8*water +
             34*scratch + 25*extra - 24*(1-ramp(z, .091, .105)))
        col = np.array([196,199,198],np.float32)+v[:,:,None]
        col -= center[:,:,None]*np.array([90,75,61], np.float32)
        rough = .32+.08*center-.08*bright+.023*forging+.018*fine+.013*water
        return col, rough, .84, h

    def trim(self, typ):
        if typ == 'hide':
            rgb, gloss, met, roughen = (194,147,94), .68, 0., 1.12
        elif typ == 'brass':
            rgb, gloss, met, roughen = (203,143,69), .345, .80, .50
        elif typ == 'gold':
            rgb, gloss, met, roughen = (233,178,92), .28, .84, .39
        elif typ == 'boss':
            rgb, gloss, met, roughen = (95,93,94), .36, .81, .70
        elif typ == 'edge':
            rgb, gloss, met, roughen = (172,166,156), .34, .78, .65
        elif typ == 'leather':
            rgb, gloss, met, roughen = (113,52,36), .57, .025, 1.
        elif typ == 'lip':
            rgb, gloss, met, roughen = (150,81,48), .49, .01, .78
        elif typ == 'shadow':
            rgb, gloss, met, roughen = (67,39,28), .74, .005, .75
        elif typ == 'strap':
            rgb, gloss, met, roughen = (103,65,41), .58, .01, .9
        else:
            rgb, gloss, met, roughen = (102,94,87), .47, .73, .8
        maxdim = max(self.w, self.h)
        dy = self.h/self.w
        blot = self.noise(6, max(2, 6*dy))
        bloom = self.noise(21, max(3, 21*dy))
        stroke = self.noise(.17*self.w, .095*self.h, .028*self.y)
        grain = self.noise(.38*self.w,.35*self.h)
        pores = self.noise(.9*self.w,.84*self.h)
        cuts = self.scores(max(8,round(self.w*self.h/1400)), .056*maxdim, .75, .87)
        patina = 8*blot + 6*bloom + 5*stroke + 5*grain + 5*pores + 38*cuts
        h = roughen*(.16*bloom + .15*stroke + .105*grain + .07*pores + .38*cuts)
        if typ in ('leather', 'strap', 'hide', 'lip'):
            wrinkle = self.noise(.07*self.w,.035*self.h)
            crack = (1-ramp(np.abs(wrinkle),.03,.22)) * ramp(bloom,-.4,1)
            patina += 7*wrinkle + 8*pores - 16*crack
            h += .09*wrinkle + .04*pores - .31*crack
        else:
            patina -= 26*ramp(-pores, 1., 1.5)
            h -= .25*ramp(-pores, 1., 1.5)
        v = np.float32(rgb) + patina[:,:,None]*np.float32([1.,.94,.83])
        r = gloss - .029*bloom - .024*blot + .035*pores
        return v, r, met, h


class Atlas:
    def __init__(self, name):
        self.name = name
        self.size = 1024 if name == 'E02' else 2048
        self.panels = {}
        if name == 'E02':
            self.add('front',0,0,256,1024)
            self.add('back',256,0,256,1024)
            self.add('iron',512,0,256,256)
            self.add('edge',768,0,256,256)
            self.add('leather',512,256,512,384)
            self.add('lip',512,640,256,192)
            self.add('shadow',768,640,256,192)
            self.add('brass',512,832,256,192)
            self.add('gold',768,832,256,192)
        else:
            self.add('front',0,0,1024,1440)
            self.add('back',1024,0,1024,1440)
            self.add('hide',0,1440,820,608)
            self.add('boss',820,1440,512,608)
            self.add('iron',1332,1440,360,360)
            self.add('edge',1692,1440,356,360)
            self.add('brass',1332,1800,188,124)
            self.add('gold',1332,1924,188,124)
            self.add('strap',1520,1800,272,248)
            self.add('leather',1792,1800,256,128)
            self.add('lip',1792,1928,128,120)
            self.add('shadow',1920,1928,128,120)

    def add(self, name, x,y,w,h):
        self.panels[name]=(x,y,w,h)

    def uv(self, name, u, v):
        x,y,w,h = self.panels[name]
        border = 0 if name in ('front','back') else 7
        return ((x+border+u*(w-2*border))/self.size, (y+border+v*(h-2*border))/self.size)

    def create(self, root):
        maps = {s: np.zeros((self.size,self.size,3), np.uint8) for s in ('Base','Normal','RM')}
        for index,(key,(x,y,w,h)) in enumerate(self.panels.items()):
            panel = Panel(h,w, 2601+index)
            if key in ('front', 'back'):
                painter = panel.blade if self.name == 'E02' else panel.wood
                color, rough, metal, height = painter(key=='back')
            else:
                color, rough, metal, height = panel.trim(key)
            iy, ix = np.s_[y:y+h], np.s_[x:x+w]
            maps['Base'][iy,ix] = np.clip(color, 2, 253).astype(np.uint8)
            maps['RM'][iy,ix,0] = 255
            maps['RM'][iy,ix,1] = np.clip(rough*255, 25, 254).astype(np.uint8)
            maps['RM'][iy,ix,2] = int(metal*255)
            gy, gx = np.gradient(height)
            den = np.sqrt(1+gx*gx+gy*gy)
            maps['Normal'][iy,ix] = np.rint(127.5*np.stack((1-gx/den,1-gy/den,1+1/den),axis=2))
        for kind, pixels in maps.items():
            # Bake oversampled brushstrokes at 512/1024 px for close inspection
            # and 256/512 px for the party camera. Keep the two UV layouts equal.
            for suffix,k in (('',2),('_lod',4)):
                smaller=pixels.reshape(self.size//k,k,self.size//k,k,3).mean(axis=(1,3))
                if kind=='Normal':
                    n=smaller-127.5
                    smaller=127.5+127.5*n/np.maximum(np.linalg.norm(n,axis=2,keepdims=True),.001)
                write_png(Path(root)/f'{self.name}{suffix}_{kind}.png', np.rint(smaller).astype(np.uint8))

    def material(self, root, low):
        prefix = self.name+('_lod' if low else '')
        m = bpy.data.materials.new(prefix+' · Foundry')
        m.use_nodes = True
        m.use_backface_culling = True
        nodes, links = m.node_tree.nodes, m.node_tree.links
        p = next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
        p.location = (40, 350)
        for i,k in enumerate(('Base','RM','Normal')):
            tex = nodes.new('ShaderNodeTexImage')
            im = bpy.data.images.load(str(Path(root)/f'{prefix}_{k}.png'))
            if k != 'Base':
                im.colorspace_settings.name = 'Non-Color'
            im.pack()
            im.filepath = '//maps/'+im.name
            tex.image = im
            tex.location = (-600, 510-330*i)
            if k=='Base':
                links.new(tex.outputs['Color'], p.inputs['Base Color'])
            if k=='RM':
                split = nodes.new('ShaderNodeSeparateColor')
                split.location = (-275, 165)
                links.new(tex.outputs['Color'], split.inputs[0])
                links.new(split.outputs[1], p.inputs['Roughness'])
                links.new(split.outputs[2], p.inputs['Metallic'])
            if k=='Normal':
                n = nodes.new('ShaderNodeNormalMap')
                n.location = (-255, -124)
                links.new(tex.outputs['Color'], n.inputs['Color'])
                links.new(n.outputs['Normal'], p.inputs['Normal'])
        return m
