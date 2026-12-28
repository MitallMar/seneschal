from pathlib import Path
import sys,json,re,statistics
root=Path(sys.argv[1])
for route in ['B','S']:
 p=root/route
 timings=json.loads((p/'bench.json').read_text())[1:]
 rows=[]
 for n in range(1,6):
  txt=(p/f'full{n}.log').read_text('utf8')
  a,b=map(float,re.search('BUILD ([0-9.]+) ([0-9.]+)',txt).groups())
  c=float(re.search('FINISH ([0-9.]+)',txt)[1])
  rows.append([a,b,c,b+c,float((p/f'wall{n}.txt').read_text())])
 print(route)
 for col in list(zip(*timings))+list(zip(*rows)):
  print([round(f(col)*1000,2) for f in (min,statistics.median,max)])
