"""Generate all original Action01 effects. Only the standard library is needed."""
import argparse
from array import array
from math import cos, exp, sin, sqrt, tanh, tau
from pathlib import Path
from random import Random
import sys
import wave
import zlib

RATE = 24000
PEAK = 0.30
SEED = 326219
FX = ("click sell downstairs bag scan find aid return "
      "step1 step2 step3 step4 deck1 deck2 cloth pick1 pick2 "
      "drip1 drip2 creak draw arrow slash hit1 hit2 shield spell frost fall").split()


def samples(t):
    return round(RATE * t)


def noise(rng, n, low, high):
    """Difference of two one-pole filters, with approximately equal RMS across bands."""
    hp = 1. - exp(-tau * low / RATE)
    lp = 1. - exp(-tau * high / RATE)
    a = b = color = 0.
    gain = 1. / sqrt(lp)
    rnd = rng.random
    for _ in range(n):
        grain = rnd() * 2. - 1.
        a += lp * (grain - a)
        b += hp * (grain - b)
        color += lp * ((a - b) - color)
        yield gain * color * 1.24


class Take:
    def __init__(self, rng):
        self.rng = rng
        self.x = []

    def layer(self, start, dur, amp, attack, decay, source):
        offset = samples(start)
        count = samples(dur)
        end = offset + count
        self.x.extend([0.] * max(0, end - len(self.x)))
        up = 1. / max(1, samples(attack))
        damping = exp(-1. / (RATE * decay))
        level = amp
        for i, value in enumerate(source):
            self.x[offset + i] += value * level * min(1., i * up, (count - i) / 140.)
            level *= damping

    def wind(self, start, dur, amp, band, attack, decay):
        self.layer(start, dur, amp, attack, decay, noise(self.rng, samples(dur), *band))

    def tone(self, start, dur, amp, freq, decay, glide=0., attack=.002):
        # Linear chirp for the falling heel, a bowstring or a resonant cavity.
        a = tau * freq / RATE
        b = tau * .5 * glide / (RATE * RATE * dur)
        source = (sin((a + b * i) * i) for i in range(samples(dur)))
        self.layer(start, dur, amp, attack, decay, source)

    def alloy(self, time, size, base, tail):
        for partial, level, stretch in [(1., .48, 1.), (1.62, .31, .76), (2.37, .21, .5),
                                        (3.81, .10, .38), (5.02, .08, .27)]:
            if base * partial < RATE * .43:
                self.tone(time, tail, size * level, base * partial, tail * stretch * .23)

    def grit(self, time, dur, level, count):
        for _ in range(count):
            u = self.rng.random()
            center = self.rng.uniform(550., 4400.)
            self.wind(time + u * dur, self.rng.uniform(.012, .038),
                      level * (.3 + (1. - u) * self.rng.random()),
                      (.45 * center, center * 1.55), .0008, .0045)

    def rub(self, t, size=1.):
        self.wind(t, .28, .33 * size, (260, 2600), .043, .075)
        self.wind(t + .068, .33, .3 * size, (680, 4600), .071, .068)
        self.wind(t + .115, .29, .42 * size, (110, 630), .081, .07)

    def knock(self, t, size, base):
        self.wind(t, .105, size, (74, 650), .003, .021)
        self.tone(t, .18, size * .18, base, .038, -base * .23)
        self.tone(t + .006, .12, size * .19, base * 2.53, .028, -base * .17)

    def finish(self):
        # Short irregular room reflections, then a short soft tail.
        src = self.x
        out = src + [0.] * samples(.13)
        for delay, gain in [(.021, .13), (.037, -.086), (.073, .06), (.114, .039)]:
            offset = samples(delay)
            for i, v in enumerate(src):
                out[i + offset] += gain * v
        peak = max(map(abs, out))
        scale = 1.55 / peak
        return [tanh(v * scale) for v in out]


def effect(key):
    rng = Random(SEED + zlib.crc32(key.encode('ascii')))
    s = Take(rng)
    if key.startswith(('step', 'deck')):
        wood = key.startswith('deck')
        pitch = rng.uniform(86., 122.) * (1.65 if wood else 1.)
        # The sole brushes the floor before heel and toe take the weight.
        s.wind(.0, .13, .22, (470, 2400), .024, .031)
        s.wind(.013, .21, 1.15, (51, 238), .012, .038)
        s.tone(.023, .16, .29, pitch, .046, -pitch * .14, .011)
        s.knock(rng.uniform(.057, .093), .27, pitch * .91)
        s.wind(.037, .194, rng.uniform(.17, .27), (260, rng.uniform(950, 1660)), .046, .054)
        s.grit(.027, .166, .078, 4 if wood else 19)
        if wood:
            s.tone(.002, .25, .22, pitch * 1.42, .057)
            s.tone(.054, .16, .1, pitch * 2.88, .024)
        else:
            s.wind(.025, .14, .042, (1650, 5400), .016, .028)
    elif key == 'cloth':
        s.rub(0.)
        s.grit(.015, .18, .04, 8)
    elif key in ('pick1', 'pick2', 'shield', 'draw'):
        pitch = {'pick1': 762, 'pick2': 941, 'shield': 432, 'draw': 1180}[key]
        s.rub(0., .72)
        s.wind(.059, .19, .45, (580, 5650), .028, .038)
        s.knock(.113, .8, 151)
        s.wind(.112, .098, .95, (1300, 7100), .0015, .012)
        s.alloy(.114, .41, pitch, .235)
        s.alloy(.119, .23, pitch * .542, .196)
        if key.startswith('pick'):
            s.grit(.137, .27, .33, 22)
        elif key == 'shield':
            s.knock(.145, .66, 92.)
            s.alloy(.155, .29, 504., .41)
            s.wind(.152, .26, .52, (170, 884), .019, .064)
    elif key == 'arrow':
        s.wind(0., .084, .94, (740, 4100), .001, .011)
        s.tone(.008, .135, .48, 264., .035, -114.)
        s.tone(.011, .125, .17, 537., .021, -196.)
        s.wind(.014, .23, .62, (880, 4800), .023, .039)
        s.wind(.04, .20, .58, (170, 1270), .033, .059)
    elif key == 'slash':
        s.wind(.0, .23, 1., (140, 740), .063, .065)
        s.wind(.025, .24, .61, (550, 2270), .04, .048)
        s.wind(.043, .18, .29, (1800, 5200), .018, .035)
        s.alloy(.08, .082, 1170., .14)
    elif key in ('hit1', 'hit2', 'fall'):
        s.knock(.0, 1.23, rng.uniform(82., 135.))
        s.wind(.0, .092, .91, (290, 3300), .001, .014)
        s.grit(.008, .097, .33, 9)
        s.wind(.02, .23, .58, (160, 1130), .029, .059)
        if key == 'fall':
            s.rub(.068, 1.6)
            s.knock(.154, .85, 84.)
            s.grit(.148, .20, .35, 18)
            s.alloy(.19, .18, 486., .24)
    elif key.startswith('drip'):
        pitch = 963. if key == 'drip1' else 1303.
        s.tone(.0, .084, .35, pitch * .68, .017, pitch * 1.14, .0018)
        s.wind(.001, .066, .31, (610, 3880), .0018, .011)
        s.tone(.038, .085, .098, pitch, .02, pitch * .67)
        s.wind(.025, .183, .122, (460, 2430), .024, .044)
        s.tone(.146, .08, .028, pitch * .72, .024, pitch * .97)
    elif key == 'creak':
        s.wind(.0, .59, .31, (149, 654), .114, .126)
        for i in range(13):
            s.tone(.013 + i * .023, .125, .098, 174. + i * 7., .033, 56., .009)
            s.knock(.035 + i * .022, .13, 135. + i * 4.)
        s.rub(.14)
    elif key in ('scan', 'find', 'spell', 'frost', 'aid'):
        pitch = {'scan': 374., 'find': 849., 'spell': 281., 'frost': 558., 'aid': 426.}[key]
        s.wind(.0, .63, .45, (160, 620), .16, .117)
        s.wind(.05, .61, .083, (850, 3060), .134, .137)
        # Sparse, non-harmonic splinters of ringing glass.
        for _ in range(9 if key not in ('scan', 'aid') else 3):
            freq = rng.uniform(960., 3400.) + .42 * pitch
            s.tone(rng.uniform(.026, .185), rng.uniform(.38, .79), rng.uniform(.007, .019),
                   freq, rng.uniform(.052, .179), rng.uniform(-5., 8.), rng.uniform(.007, .038))
        if key in ('find', 'frost'):
            s.alloy(.115, .132, pitch * 1.513, .71)
        if key == 'find':
            s.tone(.139, .83, .052, 959., .26, -.4, .037)
            s.tone(.158, .89, .038, 963., .29, .3, .027)
        if key == 'frost':
            s.grit(.112, .33, .105, 25)
        if key == 'spell':
            s.knock(.084, .41, 98.)
        if key == 'aid':
            s.rub(.0, .51)
            s.knock(.092, .19, 186.)
            s.tone(.21, .52, .028, 614., .164, -1.6, .042)
    elif key == 'click':
        s.knock(.001, .81, 298.)
        s.wind(.004, .051, .47, (920, 4330), .0007, .009)
        s.knock(.029, .29, 450.)
    elif key == 'sell':
        s.rub(.0)
        for t, pitch in [(.045, 1128.), (.104, 1612.), (.133, 1341.), (.244, 1400.)]:
            s.wind(t, .044, .48, (1900, 6800), .001, .009)
            s.alloy(t, .28, pitch, .19)
            s.knock(t, .32, 422.)
    elif key == 'bag':
        s.rub(.0, .47)
        s.knock(.11, .48, 182.)
        s.alloy(.112, .14, 814., .157)
        s.alloy(.171, .063, 1273., .15)
        s.rub(.213, .33)
    elif key in ('downstairs', 'return'):
        s.wind(.0, 1.23, .38, (82, 530), .27, .31)
        for i, t in enumerate([.033, .082, .291, .43, .49]):
            level = .29 - i * .025
            s.knock(t, level, 118.)
            s.alloy(t, level * .41, rng.uniform(510., 712.), .25)
        if key == 'return':
            s.alloy(.38, .12, 432., .92)
        else:
            s.knock(.69, .65, 77.)
            s.tone(.15, .69, .043, 83., .215, -10., .11)
            s.grit(.67, .33, .12, 14)
    else:
        raise KeyError(key)
    return [s.finish()]


def ambience(key):
    # Stationary, wind-like noise only. The drips and pier creaks are timed at run time.
    rng = Random(SEED + zlib.crc32(key.encode('ascii')))
    cave = key == 'cave'
    count = samples(13. if cave else 17.)
    overlap = samples(1.16)
    n = count + overlap
    rumble = list(noise(rng, n, 58, 112 if cave else 166))
    channels = []
    for _ in range(2):
        breath = noise(rng, n, 115 if cave else 168, 463 if cave else 984)
        air = noise(rng, n, 880, 3850)
        phase = rng.random() * tau
        values = []
        for i, (low, mid, high) in enumerate(zip(rumble, breath, air)):
            t = i / RATE
            gust = .57 + .27 * sin(t * 1.29 + phase) + .19 * sin(t * 2.33)
            base = .94 if cave else .54 + .23 * sin(1.47 * t + .8)
            values.append(base * low + gust * ((.29 if cave else .57) * mid + .059 * high))
        # Fold the extra tail onto the front. Both sample value and gain are continuous.
        for i in range(overlap):
            blend = .5 - .5 * cos(i / overlap * tau * .5)
            values[i] = values[count + i] * (1. - blend) + values[i] * blend
        channels.append(values[:count])
    return channels


def write_wav(path, channels):
    peak = max(max(map(abs, ch)) for ch in channels)
    scale = PEAK * 32767 / peak
    pcm = array('h', (round(x * scale) for frame in zip(*channels) for x in frame))
    if sys.byteorder != 'little':
        pcm.byteswap()
    with wave.open(str(path), 'wb') as out:
        out.setnchannels(len(channels))
        out.setframerate(RATE)
        out.setsampwidth(2)
        out.writeframes(pcm.tobytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('-o', '--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for key in FX + ['cave', 'pier']:
        parts = effect(key) if key in FX else ambience(key)
        write_wav(args.output / (key + '.wav'), parts)
    print(f'FOLEY {len(FX)} effects and 2 stereo beds, {RATE} Hz, 16-bit, peak <= {PEAK:.3f}')


if __name__ == '__main__':
    main()
