"""Use Yard40's Windows PDH and NVML counters. Sample more frequently on the shorter paths."""
from pathlib import Path
import sys
src=Path(__file__).parent
meter=src.parent/'yard40/meter.py'
s=meter.read_text(encoding='utf8').split("if __name__=='__main__':")[0]
s=s.replace('time.sleep(.28)','time.sleep(.117)').replace('monotonic()+120','monotonic()+300').replace('assert len(samples)>10','assert len(samples)>=6')
exec(compile(s,str(meter),'exec'))
root=Path(sys.argv[1])
orders=[['bc','n8','hq','n4','n8f'],['n8f','n4','hq','n8','bc'],['hq','bc','n8f','n8','n4']]
device=init()
try:
    for block,profiles in enumerate(orders,1):
        for i,k in enumerate(profiles,1):
            tag=f'final_{block}_{i}_{k}'
            if (root/'runs'/tag/'os.json').exists():
                info=json.loads((root/'runs'/tag/'info.json').read_text('utf8'))
                assert info['profile']==k and info['n']==240
                continue
            execute(root,tag,k,240)
finally:NV.nvmlShutdown()
