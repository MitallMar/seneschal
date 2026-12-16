probe = "M_Sleeves"
configs = [
    (0, "A", 0, 0),
    (1, "C", 0, 0),
    (3, "D", 0, 0),
    (3, "E", 1, 0),
    (3, "F", 1, 0.5),
    (3, "G", 1, 1),
    (0, "R", 0, 0),
]
count = 0
run = "set4"
exec((w / "series.py").read_text())
