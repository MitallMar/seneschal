# Поправка высоты земли под шатром (см) для генераторов каркаса и пола.
# Файл высот задаёт переменная окружения TENT_GROUND — JSON от tent_ground_gf.py:
#   dz_cm[строка = локальная Y][столбец = локальная X], от -half_cm до +half_cm с шагом step_cm,
#   высоты относительно base_z_cm (на ней стоит актор шатра). Без переменной gz() = 0 — шатёр на ровном полу.
import json, os
_G = None


def _load():
    global _G
    p = os.environ.get('TENT_GROUND')
    _G = json.load(open(p)) if p else {}
    return _G


def gz(x, y):
    """Высота земли (см) в локальной точке шатра (x — к входу), относительно уровня площадки."""
    G = _G if _G is not None else _load()
    if not G:
        return 0.0
    st, h, d = G['step_cm'], G['half_cm'], G['dz_cm']
    n = len(d)
    fx, fy = (x + h)/st, (y + h)/st
    i = max(0, min(n - 2, int(fx))); j = max(0, min(n - 2, int(fy)))
    tx = min(1.0, max(0.0, fx - i)); ty = min(1.0, max(0.0, fy - j))
    return (d[j][i]*(1 - tx)*(1 - ty) + d[j][i + 1]*tx*(1 - ty)
            + d[j + 1][i]*(1 - tx)*ty + d[j + 1][i + 1]*tx*ty)
