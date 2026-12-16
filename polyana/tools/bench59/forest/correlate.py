import json,csv,statistics as st,re
from pathlib import Path
w=Path(__file__).resolve().parent
def read(n):return json.loads((w/n).read_text())
sensors=[list(map(float,r)) for r in csv.reader((w/"telemetry.csv").open())]
times={key:float(t) for key,t in re.findall(r"BF_(\w+_repeat\d\d) \[([\d.]+),",(w/"forest.log").read_text(errors="replace"))}
data={}
for k in sorted([s[6:] for s in times if s.startswith("START_")]):
    if "END_"+k not in times:continue
    values=[row for row in sensors if times["START_"+k]<=row[0]<=times["END_"+k]]
    assert len(values)>=4
    x=[round(st.median(col),2) for col in list(zip(*values))[1:]]
    print(k,len(values),x,min(r[2] for r in values),max(r[2] for r in values))
    data[k]=x
if len(data)==9:(w/"sensors.json").write_text(json.dumps(data))
