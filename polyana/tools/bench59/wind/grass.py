"""Проверка выбросов direct17 и reverse02–04 без смешения с основной выборкой."""

from series import run

run(
    "grass",
    [(1, "H", n) for n in (200, 0, 0, 200, 783, 783, 0, 200)]
    + [(1, "G", 200)]
    + [(0, m, 200) for m in "GLDFDLG"],
)
