probe="M_Sleeves"
configs=[(12,"T",1,0)]
corrections=["Fitv10"]+([cut] if cut else [])
assert not (w/run).exists()
assert not list((w/"Copy/Saved/ChinQA").glob(run+"*"))
exec((w/"motion2.py").read_text(encoding="utf-8"))
