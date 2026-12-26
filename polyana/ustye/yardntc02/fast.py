from pathlib import Path
import sys
src=Path(__file__).parent
chunk=(src/'series.py').read_text('utf8').split('root=Path(sys.argv[1])')[0].replace('exec(compile(s,','s=s.replace("Quarter.exe","Live.exe")\nexec(compile(s,')
exec(compile(chunk,str(src/'series.py'),'exec'))
root=Path(sys.argv[1]);device=init()
try:
    tests=[('n8q','n4q','n8qf'),('n8qf','n8q','n4q'),('n4q','n8qf','n8q')]
    for j,row in enumerate(tests):
        for i,k in enumerate(row):
            dest=f'fast_{j+1}_{i+1}_{k}'
            if (root/'runs'/dest/'os.json').exists():continue
            execute(root,dest,k,240)
finally:NV.nvmlShutdown()
