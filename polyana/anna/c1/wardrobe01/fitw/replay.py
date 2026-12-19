probe="M_Sleeves"
configs=[(12,"T",1,0)]
corrections=["Fitv10"]
run="baked"
pilot=False
assert not (w/run).exists()
s=(w/"motion2.py").read_text()
s=s[:s.index('        for mesh in (coat,):')]+s[s.index('        yield from wait(85)'):]
exec(s)
