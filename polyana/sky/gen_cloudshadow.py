# Тайлящаяся маска теней облаков (кучевые, «хорошая погода») для light function солнца.
import numpy as np
from PIL import Image
N = 1024
rng = np.random.default_rng(912)
def field(beta, kmin, seed):
    r = np.random.default_rng(seed)
    w = r.standard_normal((N, N))
    F = np.fft.fft2(w)
    kx = np.fft.fftfreq(N) * N; ky = kx[:, None]
    k = np.sqrt(kx[None, :] ** 2 + ky ** 2)
    k[0, 0] = 1
    amp = 1.0 / (k ** (beta / 2)) * (1 - np.exp(-(k / kmin) ** 2))  # подавить самые крупные масштабы
    f = np.real(np.fft.ifft2(F * amp))
    return (f - f.mean()) / f.std()
# основа: облака ~1/8 тайла; плюс мелкие «клочья» по краям
base = field(4.2, 6.0, 1)
detail = field(3.0, 24.0, 2)
n = base + 0.25 * detail
# в 0..1 по рангам (равномерное распределение) — тогда порог Coverage = доля неба без облаков
r = n.argsort(axis=None).argsort().reshape(n.shape) / (N * N - 1)
img = (r * 65535).astype(np.uint16)
Image.fromarray(img).save('/mnt/user-data/outputs/T_GF_CloudShadow.png')
# превью: облака при покрытии 35%
m = np.clip((r - 0.65) / 0.06 + 0.5, 0, 1)
Image.fromarray((255 * (1 - 0.7 * m)).astype(np.uint8)).resize((512, 512)).save('/home/claude/cs_prev.png')
print(img.shape, img.dtype)
