# Звук ролика 1 «Полянки» (пролёт v4c, 45,47 с, 30 к/с) — сведение из звуков Pixabay.
# Запуск: python3 mix_roll1.py <папка с wav> <видео> <выход.mp4>
# Времена событий — из gf_flight.py (v4c): T0 18,5 (конец нырка), T_ARRIVE 37,0, T_TURN 40,0,
# моргание 40,62–40,85, бег с 41,6 (шаги 41,90 · 42,30 · 42,67 · 43,03 · 43,40), проём палатки 43,92,
# затемнение 44,17–44,87, чернота до 45,47.
import sys, subprocess, numpy as np
from scipy.signal import butter, sosfiltfilt

SR = 48000
WAV, VIDEO, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
DUR = 45.47
N = int(DUR * SR)
mix = np.zeros((N, 2), np.float32)
_cache = {}
STEMS = {}


def load(name):
    if name not in _cache:
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{WAV}/{name}.wav', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                             capture_output=True, check=True).stdout
        _cache[name] = np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
    return _cache[name]


def db(x):
    return 10 ** (x / 20)


def env(points, t):
    """Огибающая в дБ по точкам (время ролика, дБ) — линейно между ними."""
    if not points:
        return np.ones_like(t)
    ts, vs = zip(*points)
    return db(np.interp(t, ts, vs))


def place(name, at, src=0.0, dur=None, level=-30.0, norm='rms', fade_in=0.05, fade_out=0.1, shape=None, pan=None,
          lowpass=None, loop=False):
    """Положить кусок звука name[src:src+dur] на время at ролика.
    level — уровень куска: RMS (norm='rms') или пик (norm='peak'), дБ FS.
    shape — точки огибающей (время ролика, дБ поправки). pan — точки (время, −1…+1), звук сводится в моно."""
    a = load(name)
    s0 = int(src * SR)
    n = int((dur if dur else len(a) / SR - src) * SR)
    if loop and s0 + n > len(a):
        a = np.concatenate([a] * (1 + (s0 + n) // len(a)))
    seg = a[s0:s0 + n].copy()
    n = len(seg)
    if norm == 'rms':
        r = np.sqrt(np.mean(seg ** 2) + 1e-12)
    else:
        r = np.abs(seg).max() + 1e-9
    seg *= db(level) / r
    if norm == 'rms':                      # треск костра и т. п.: пики куска не выше −12 дБ FS (мягкое ограничение)
        cap = db(-12.0)
        seg = (cap * np.tanh(seg / cap)).astype(np.float32)
    if lowpass:
        seg = sosfiltfilt(butter(2, lowpass, fs=SR, output='sos'), seg, axis=0).astype(np.float32)
    k = np.ones(n, np.float32)
    fi, fo = int(fade_in * SR), int(fade_out * SR)
    if fi: k[:fi] *= np.linspace(0, 1, fi)
    if fo: k[-fo:] *= np.linspace(1, 0, fo)
    t = at + np.arange(n) / SR
    k *= env(shape, t) if shape else 1.0
    seg *= k[:, None]
    if pan:
        m = seg.mean(1)
        p = np.interp(t, *zip(*pan))
        ang = (p + 1) * np.pi / 4
        seg = np.stack([m * np.cos(ang) * 1.41, m * np.sin(ang) * 1.41], 1)
    i0 = int(at * SR)
    i1 = min(N, i0 + n)
    if i1 > i0:
        mix[i0:i1] += seg[:i1 - i0]
        e = STEMS.setdefault(name, np.zeros(int(DUR * 2) + 1))
        for j in range(i0 // (SR // 2), (i1 - 1) // (SR // 2) + 1):
            a_, b_ = max(i0, j * SR // 2), min(i1, (j + 1) * SR // 2)
            e[j] = max(e[j], 20 * np.log10(np.abs(seg[a_ - i0:b_ - i0]).max() + 1e-9) + 100)


# ---------------- фон ----------------
# Ветер на высоте: над лесом (0–10,5), нарастает в нырке, в «колодце» под пологом стихает
# (20:16) ветер тише на ~20 % (−2 дБ) и гаснет с 14 с, а не после 16
place('amb_wind_trees_evening_1m58', 0.0, src=20.0, dur=19.5, level=-32, fade_in=0.6, fade_out=1.5,
      shape=[(0, -1), (6, 1), (10.5, 0), (14.0, 0), (16.0, -8), (18.0, -14), (19.5, -20)])
place('amb_wind_trees_2m27', 17.0, src=40.0, dur=28.5, level=-40, fade_in=1.5, fade_out=0.4,
      shape=[(17, 0), (30, 0), (37, -3), (41.5, -3), (44.2, -12)])
# Вечерний лес, редкие птицы — весь ролик
place('amb_forest_evening_conifer_2m33', 0.0, src=30.0, dur=45.47, level=-38, fade_in=1.0, fade_out=0.6,
      shape=[(0, -2), (10, -2), (18.5, 0), (30, 1), (39.7, 1), (40.0, -4), (44.2, -6), (44.9, -30)])
# Журавли: клин слева направо 0–10,3 с, ближе всего на 7–9 с, на 210→115 м
place('bird_cranes_flying_22s', 0.0, src=5.0, dur=13.5, level=-29, fade_in=1.2, fade_out=2.5,
      shape=[(0, -8), (4, -3), (7.5, 1), (9.5, 0), (13.5, -10)],
      pan=[(0, -0.7), (5, -0.2), (9, 0.4), (13.5, 0.8)])
place('bird_cranes3_43s', 2.5, src=9.5, dur=9.0, level=-36, fade_in=1.5, fade_out=2.0,
      pan=[(2.5, -0.4), (11.5, 0.6)])
# Болото: лягушки и насекомые; слышно с нырка, главное — над водой, обрывается перед звуком сзади
SWAMP_CUT = 39.72
place('amb_swamp_marsh_5m34', 12.5, src=60.0, dur=SWAMP_CUT - 12.5, level=-27, fade_in=2.5, fade_out=0.03,
      shape=[(12.5, -16), (16, -9), (18.5, 0), (30.5, 0), (33, -6), (37, -9), (SWAMP_CUT, -9)])
place('amb_swamp_1m07', 16.0, src=5.0, dur=SWAMP_CUT - 16.0, level=-36, fade_in=2.0, fade_out=0.03,
      shape=[(16, -6), (19, 0), (30.5, 0), (34, -8), (SWAMP_CUT, -10)])
# Сверчки у стоянки
place('amb_insects_evening', 28.0, src=40.0, dur=17.4, level=-40, fade_in=3.0, fade_out=0.6,
      shape=[(28, -4), (34, 0), (39.7, 0), (40.0, -8), (44.2, -8), (44.9, -30)])
# Костёр: слышно с подхода к стоянке, рядом у котелка, за спиной при развороте, мимо на бегу
place('amb_campfire_2m59', 29.0, src=20.0, dur=16.4, level=-16, norm='peak', fade_in=2.0, fade_out=0.5,
      shape=[(29, -18), (33, -12), (35.5, -4), (37, 0), (39.6, 0), (39.75, -9), (40.3, -9), (40.6, -6), (41.6, -5),
             (42.1, 2), (42.6, 1), (43.5, -7), (44.2, -13), (44.9, -40)])
# Штандарт и ткань у палатки на ветру
place('fx_flag_flapping_30s', 29.5, src=3.0, dur=15.0, level=-40, fade_in=1.5, fade_out=0.6,
      shape=[(29.5, -4), (33, 0), (37, -3), (41.6, -2), (43.0, 4), (43.9, 0), (44.6, -20)])

# ---------------- события ----------------
# Нырок: ветер (гаснет с 14 с), болото снизу, пара шорохов куста
# (20:16) киношные свисты убраны: синтетический тон 314 Гц и гул 74–81 Гц звучали «техногенно»
# (20:25) шорох веток кроны fx_bush_branches убран — по прослушке пользователя дребезжал «как пластиковая цепь»
place('fx_bush_rustle', 15.5, src=0.0, dur=1.39, level=-20, norm='peak', fade_out=0.3, pan=[(15.5, -0.3), (16.9, 0.3)])
place('fx_bush_rustle', 16.6, src=0.0, dur=1.39, level=-23, norm='peak', fade_out=0.3, pan=[(16.6, 0.5), (18, 0.6)])
# Над водой: сухостой поскрипывает, мимо пролетает комар
place('fx_tree_creak_wind_45s', 19.2, src=11.0, dur=2.2, level=-21, norm='peak', fade_in=0.1, fade_out=0.6, pan=[(19.2, -0.6), (21.4, -0.6)])
place('fx_tree_creak_wind_45s', 25.6, src=21.6, dur=2.2, level=-25, norm='peak', fade_in=0.1, fade_out=0.6, pan=[(25.6, 0.5), (27.8, 0.5)])
place('fx_mosquito_single', 22.0, src=4.0, dur=2.2, level=-34, fade_in=0.7, fade_out=0.9, pan=[(22, -0.8), (24.2, 0.8)])
place('fx_mosquito_single', 28.3, src=12.0, dur=1.6, level=-38, fade_in=0.5, fade_out=0.8, pan=[(28.3, 0.7), (29.9, -0.2)])
# Выход на берег через траву и папоротник
place('fx_grass_rustled', 26.4, src=3.5, dur=3.4, level=-32, fade_in=0.4, fade_out=0.9)
# У котелка: цепь звякает, спокойное дыхание
place('fx_chain_rattling_13s', 37.5, src=1.5, dur=0.6, level=-26, norm='peak', fade_in=0.01, fade_out=0.25, pan=[(37, 0.1), (39, 0.1)])
place('fx_chain_rattling_13s', 38.95, src=3.0, dur=0.5, level=-29, norm='peak', fade_in=0.01, fade_out=0.25, pan=[(38, 0.1), (40, 0.1)])
place('body_breath_calm_deep_10s', 36.9, src=0.8, dur=2.9, level=-38, fade_in=0.4, fade_out=0.5)
# Звук сзади: близкое кваканье, пик на ~39,77 (болото замолкает на 39,72)
# (20:35) только первое кваканье: второе (40,07) накрывало испуганный вдох
place('fx_frog_1s', 39.62, src=0.0, dur=0.62, level=-5, norm='peak', fade_in=0.005, fade_out=0.25, pan=[(39, -0.25), (41, -0.25)])
# Разворот через левое плечо: резкий вдох и шорох одежды
# Испуганный вдох «набрать воздуха, чтобы закричать»: пик вдоха на ~40,05 (через 0,28 с после кваканья)
import os
GASP = os.environ.get('GASP', 'gasp_sfx:0.1:0.74:0.25')     # (20:49) выбран пользователем — вариант 8     # имя:начало:длина:момент пика в куске
_g = GASP.split(':')
place(_g[0], 40.05 - float(_g[3]), src=float(_g[1]), dur=float(_g[2]), level=-7, norm='peak', fade_in=0.01, fade_out=0.15)
place('foley_jacket_rustle_23s', 40.0, src=2.0, dur=0.6, level=-20, norm='peak', fade_in=0.02, fade_out=0.25)
# Тишина: сердце (2–3 удара), затем разворот обратно и вдох перед рывком
place('body_heartbeat_21s', 40.55, src=0.3, dur=1.6, level=-16, norm='peak', fade_in=0.05, fade_out=0.5, lowpass=500)
place('foley_jacket_rustle_23s', 41.4, src=4.1, dur=0.55, level=-22, norm='peak', fade_in=0.02, fade_out=0.2)
place('body_inhale_3s', 41.05, src=0.6, dur=0.9, level=-19, norm='peak', fade_in=0.05, fade_out=0.2)
# Бег: удары стоп по подстилке — по фазе качания камеры
STEPS = [(41.90, -17), (42.30, -13), (42.67, -13), (43.03, -14), (43.40, -14), (43.87, -16)]   # (20:30) +2 дБ
STEP_SRC = [2.1, 2.5, 2.9, 3.3, 3.6, 4.0]
for (ts, lv), s in zip(STEPS, STEP_SRC):
    place('steps_run_forest_path_1m04', ts - 0.04, src=s - 0.04, dur=0.32, level=lv, norm='peak', fade_in=0.005, fade_out=0.12)
# (20:30) частое дыхание позже и тише: герой только поднялся — запыхаться не успел
place('body_breath_fast_11s', 42.6, src=0.3, dur=1.9, level=-20, norm='peak', fade_in=0.8, fade_out=0.5)
# Проём палатки: плечом по пологу; внутри — мягкие шаги, уже в затемнении
place('fx_canvas_tent_1s', 43.70, src=0.0, dur=1.38, level=-15, norm='peak', fade_in=0.01, fade_out=0.4)
place('steps_carpet_37s', 44.37 - 0.04, src=5.15 - 0.04, dur=0.35, level=-24, norm='peak', fade_in=0.005, fade_out=0.15)
place('steps_carpet_37s', 44.90 - 0.04, src=7.0 - 0.04, dur=0.35, level=-30, norm='peak', fade_in=0.005, fade_out=0.15)

# ---------------- общие приёмы ----------------
t = np.arange(N) / SR
# Моргание 40,62–40,85 и палатка (снаружи глушится тканью с 43,9) — фильтр низких частот
lp = sosfiltfilt(butter(2, 800, fs=SR, output='sos'), mix, axis=0).astype(np.float32)
w = np.interp(t, [40.55, 40.66, 40.82, 40.95, 43.80, 44.15], [0, 1, 1, 0, 0, 1])
mix = mix * (1 - w[:, None]) + lp * w[:, None]
# Затемнение: всё уходит в тишину к 45,0
mix *= np.interp(t, [0, 44.17, 44.95, DUR], [1, 1, 0, 0]).astype(np.float32)[:, None]
# Мягкий вход в первые 0,3 с
mix *= np.interp(t, [0, 0.3, DUR], [0, 1, 1]).astype(np.float32)[:, None]

# Ограничитель на сумме: порог −3 дБ FS, атака 5 мс (с упреждением), отпускание 150 мс
def limiter(x, thr_db=-3.0, att=0.005, rel=0.15):
    thr = db(thr_db)
    pk = np.abs(x).max(1)
    g = np.minimum(1.0, thr / (pk + 1e-9))
    la = int(att * SR)
    from scipy.ndimage import minimum_filter1d
    g = minimum_filter1d(g, 2 * la + 1)                    # упреждение
    out = np.empty_like(g); cur = 1.0; kr = np.exp(-1 / (rel * SR))
    for i in range(len(g)):                                # мгновенная атака (упреждение уже в g), плавное отпускание
        cur = g[i] if g[i] < cur else g[i] + (cur - g[i]) * kr
        out[i] = cur
    from scipy.ndimage import uniform_filter1d
    out = np.minimum(out, uniform_filter1d(out, la))       # сгладить щелчки атаки, не поднимая усиление
    return x * out[:, None].astype(np.float32)

def lufs(x):
    m = subprocess.run(['ffmpeg', '-hide_banner', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'ebur128',
                        '-f', 'null', '-'], input=x.astype(np.float32).tobytes(), capture_output=True).stderr.decode()
    return float(m[m.rindex('I:'):].split()[1])

# Громкость: около −16 LUFS, ограничитель −1,5 дБ
# (20:16) усиление зафиксировано на значении первой версии (+7,8 дБ): иначе после правки ветра
# нормировка подняла бы всё обратно и ветер стал бы тише лишь на словах
GAIN_DB = 7.8
mix = limiter(mix * db(GAIN_DB), thr_db=-1.5)
mix = limiter(mix, thr_db=-1.5)
import os
if os.environ.get('STEMS'):
    for k, e in STEMS.items():
        print('%-34s' % k, ' '.join('%5.1f:%d' % (j / 2, v - 100) for j, v in enumerate(e) if v > 0))
print('LUFS', round(lufs(mix), 1), 'peak', round(20 * np.log10(np.abs(mix).max()), 2))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s24le',
                'mix_final.wav'], input=mix.astype(np.float32).tobytes(), check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', VIDEO, '-i', 'mix_final.wav', '-map', '0:v', '-map', '1:a',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-shortest', OUT], check=True)
print('out', OUT)
