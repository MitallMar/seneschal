"""Run a matched Fit01 series without touching the old frames."""

probe = "M_Sleeves"
configs = [(15, "T", 1, 0)]
run = "weave02"
pilot = False
corrections = ["Fitv10"]
assert not (w / run).exists()
assert not list((w / "Copy/Saved/ChinQA").glob(run + "*"))
exec((w / "motion2.py").read_text(encoding="utf-8"))
