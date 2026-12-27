"""E28, Sculta 0.5.1. All profiles in mm, ferrules stay in the E31 grip frame."""
from math import cos, sin, pi
from equipment.axes import Axe
from equipment.hammers import Hammer
from equipment.recipes import tools
from equipment.primitives import circle, loft, rect, shift, spin
from equipment.common import require

DONOR = 'DI-0096@v01'
BASE = dict(slug='skopa', shape='osprey', title='Скопа', code='E28', revision='v01',
            turns=7, reach=105, tip=1500, half=273, hook=323, tier=1)
GROUPS = {'grip': 'E31/ledge · две обмотки', 'pommel': 'E02 · колесо с новым просветом',
          'guard': 'Крылья и боковые кольца', 'ricasso': 'Рикассо и ловители',
          'blade': 'Полотно с долом', 'mark': 'E05 · две зарубки'}


def blade_profile(r):
    # Height, half width, half depth at arris, half width of fuller.
    h, t = r['hook'], r['tip']
    return [(h+18, 30, 5.7, 4), (h+39, 39, 5.5, 9), (h+57, 39.5, 5.45, 12),
            (h+105, 37, 5.28, 12), (h+155, 36, 5.15, 11.6),
            (t-600, 31, 4.5, 9.5), (t-375, 28, 3.9, 7.3), (t-291, 26.5, 3.7, 4.2),
            (t-248, 25.5, 3.65, 1.7), (t-172, 23.2, 3.36, 1.2),
            (t-105, 19.5, 3.0, .9), (t-46, 11.5, 2.48, .55),
            (t-12, 3.85, 1.4, .4), (t, .52, .47, .12)]


class Sword(Axe):
    def __init__(self, r, low=False):
        super().__init__(r, low)
        require(252 <= r['half'] <= 295 and 1420 <= r['tip'] <= 1590, 'E28 span or tip')
        require(299 <= r['hook'] <= 350, 'E28 ricasso')
        self.groups = {}
        self.anchors.update(rear=[0, 0, -216], ricasso=[0, 0, (self.z+r['hook'])/2],
                            hook=[0, 0, r['hook']], pommel=[0, 0, -333], tip=[0, 0, r['tip']])

    def grip(self):
        # Reuse the donor formulas exactly. Shift the second by twelve seam pitches.
        src = next(recipe for ref, _, recipe, _ in tools() if ref == DONOR)
        h = Hammer(src, self.low)
        h.shaft()
        keys = ['Hide_grip', 'Bronze_ferruleup', 'Bronze_ferruledown']
        if not self.low:
            keys.append('Wrap_seam')
        for k in keys:
            self.parts[k] = h.parts[k]
            self.put(k+'Rear', h.parts[k].removesuffix(' | flat()') + shift(z=-216))
        self.parts['Iron_gripstop'] = h.parts['Iron_gripstop']
        self.collar('Wood_haft', [(-303, 14.5, 12), (98, 14.5, 12)])
        self.collar('Hide_waist', [(-147, 18.5, 15.4), (-108, 16, 13.5), (-69, 18.5, 15.4)])
        self.collar('Iron_stop', [(-123, 17.7, 15), (-114, 22, 19), (-102, 22, 19), (-93, 17.7, 15)])
        self.collar('Bronze_cord', [(-112, 22.7, 19.7), (-104, 22.7, 19.7)])
        self.collar('Iron_end', [(-309, 25, 16), (-295, 22, 18), (-285, 19, 16)])

    def pommel(self):
        # E02 wheel stations in the Y axis. Pierce both faces, lip and centre together.
        n = 12 if self.low else 28
        def disc(rows):
            return loft([(k, circle(r, r, n)) for k, r in rows])
        hole = disc([(-25, 13), (25, 13)])
        def wheel(rows):
            return disc(rows)+' | cut('+hole+')'+spin(x=-90)+shift(z=-333)
        rings = [(-14, 38.8), (14, 38.8)] if self.low else [
            (-14.8, 33.9), (-14.4, 35.8), (-10.8, 38.75), (10.8, 38.75),
            (14.4, 35.8), (14.8, 33.9)]
        self.put('Iron_wheel', wheel(rings))
        for s, tag in [(-1, 'a'), (1, 'b')]:
            self.put('Bronze_eye'+tag, wheel(sorted([(s*12, 23), (s*16, 23), (s*18, 19)])))
        if not self.low:
            for i in range(8):
                a = (i+.5)*pi/4
                self.rivet('pin'+str(i), 28*cos(a), 14.6, -333+28*sin(a), 2.25, 1.6, 'Edge')

    def guard(self):
        from equipment.leather import sweep
        z = self.z
        f = self.r['half']/273
        self.collar('Iron_guard', [(z-18, 32, 20), (z-9, 40, 23), (z+11, 40, 23),
                                   (z+26, 29, 17)], 8 if self.low else 12)
        # Each wing forks and rejoins. The swept-back tip is a separate, faceted shoe.
        for s, tag in [(-1, 'L'), (1, 'R')]:
            def bar(name, rows):
                self.xloft(name+tag, [(s*x*f, d, h, min(d,h)*.24, c) for x,d,h,c in rows])
            bar('Iron_quillon', [(8, 34, 32, 0), (40, 31, 29, 1), (76, 25, 21, 4),
                                 (112, 20, 17, 7), (139, 18, 16, 7), (175, 16, 14, 5),
                                 (205, 17, 15, 7), (224, 18, 17, 15), (244, 22, 22, 33)])
            bar('Steel_guard', [(125, 14, 11, 9), (149, 15, 14, 20), (179, 14, 13, 30),
                                (207, 15, 12, 34), (231, 15, 14, 31), (243, 17, 16, 31)])
            bar('Bronze_cuff', [(105, 23, 21, 6), (112, 25, 24, 7), (121, 21, 21, 7)])
            bar('Bronze_joint', [(232, 21, 22, 26), (240, 26, 27, 30), (248, 24, 25, 34)])
            bar('Iron_beak', [(244, 21, 23, 33), (257, 25, 33, 39), (269, 21, 30, 54),
                              (273, 15, 13, 63)])
            bar('Edge_tip', [(229, 2, 2, 82), (248, 12, 15, 74),
                             (260, 15, 24, 66), (271, 16, 15, 62)])
            if not self.low:
                bar('Bronze_inlay', [(29, 31, 2, 1), (48, 30.2, 5, 2), (78, 25.8, 3.6, 4), (106, 22, 1, 6)])
                self.rivet('lock'+tag, s*257*f, 12, z+41, 5, 2.2)
        for s, tag in [(-1, 'A'), (1, 'B')]:
            n = 8 if self.low else 22
            line = [(f*92*cos(i*pi/n), s*(4+66*sin(i*pi/n)), z+4+23*sin(i*pi/n))
                    for i in range(n+1)]
            self.put('Iron_guardRing'+tag, sweep(line, 6.7, 6 if self.low else 10))
            self.put('Bronze_ringBand'+tag, sweep([(x*f, s*(70-.0039*x*x), z+27)
                                                  for x in (-16, 0, 16)], 7.9, 6 if self.low else 10))

    def mark_plate(self):
        self.side('Bronze_badge', [(-19,-11), (0,-23), (19,-11), (19,10), (0,29), (-19,10)], 22, 5, .12)
        self.mark(0, 25, 2)

    def ricasso(self):
        h = self.r['hook']
        self.put('Steel_ricasso', loft([(z, rect(w,d,c)) for z,w,d,c in [
            (115, 49, 18, 4), (150, 43, 15, 3), (h-38, 42, 15, 3), (h, 52, 18, 4),
            (h+12, 49, 14, 4), (h+21, 33, 7, 2.5), (h+30, 23, 4, 1.5)]]))
        self.put('Hide_sleeve', loft([(z, rect(w,d,6)) for z,w,d in [
            (139, 49, 23), (180, 46, 22), (h-49, 46, 22), (h-25, 50, 23)]]))
        for i,z in enumerate([140, h-26]):
            self.put('Iron_cuff'+str(i), loft([(z-10,rect(52,26,6)), (z+10, rect(52,26,6))]))
            self.put('Bronze_binding'+str(i), loft([(z-3,rect(54,28,6)), (z+3,rect(54,28,6))]))
        for s,tag in [(-1,'L'), (1,'R')]:
            def horn(name, rows):
                self.xloft(name+tag, [(s*x, d, w, min(d,w)*.27, h+dz-self.z) for x,d,w,dz in rows])
            horn('Steel_hook', [(12, 19, 37, 3), (30, 20, 32, 4), (49, 16, 24, 7),
                                (68, 13, 17, 15), (84, 11, 13, 28), (96, 7, 10, 44),
                                (102, 2, 3, 60)])
            if not self.low:
                horn('Bronze_vein', [(19,21,5,0), (36,20,5,2), (51,16,3,7), (68,13.4,1,16)])
        self.side('Iron_diamond', [(-18,h-self.z+5), (0,h-self.z-19), (18,h-self.z+5),
                                   (0,h-self.z+45)], 9.2, 3.4, .12)
        self.rivet('stud', 0, 10.4, h+5, 7.4, 3)

    def blade(self):
        rings = []
        for z,w,d,g in blade_profile(self.r):
            a = min(1., max(0., (self.r['tip']-z-220)/135))
            quarter = [(0, d*(1-.38*a)), (.7*g, d*(1-.31*a)), (g, d),
                       (.47*w,.98*d), (.84*w,.44*d), (w,.088*d)]
            if self.low:
                quarter = [quarter[i] for i in (0,2,4,5)]
            front = [(-x,-y) for x,y in reversed(quarter[1:])] + [(x,-y) for x,y in quarter]
            rings.append((z, front+[(x,-y) for x,y in reversed(front)]))
        self.put('Steel_blade', loft(rings))

    def scene(self):
        for name, make in zip(GROUPS, (self.grip, self.pommel, self.guard, self.ricasso, self.blade, self.mark_plate)):
            make()
            for k in self.parts:
                self.groups.setdefault(k, name+'@1')
        return 'units("m")\n'+''.join(k+' = '+v+'\n' for k,v in self.parts.items())
