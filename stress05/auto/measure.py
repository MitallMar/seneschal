import pathlib,sys
sys.path.insert(0,"review/stress05")
from stats import read
a=read('control/main')
def summary(p):
 assert set(p)==set(range(5000))
 for k in (0,1):
    r=[(v[3][k]['jump'],i) for i,v in p.items()]
    print(k,'jump >.20/ >.30/ >.40', *(sum(j>lim for j,i in r) for lim in [.2,.3,.4]),'max',sorted(r,reverse=True)[:5])
    print("close",sum(v[3][k]['minsep']<.72 for v in p.values()),"unsafe",sum(v[3][k]['unsafe_ticks'] for v in p.values()))
    assert not any(v[3][k]['timeout'] or v[3][k]['goal_error']>.01 for v in p.values())
 if p!=a:
    assert all(v[1:3]==a[i][1:3] and v[4:]==a[i][4:] and all(v[3][k][key]==a[i][3][k][key] for k in [0,1] for key in ["seconds","distance"]) for i,v in p.items())
    print('new jumps', [(i,k) for i,v in p.items() for k in (0,1) if v[3][k]['jump']>.2>=a[i][3][k]['jump']][:30])
    print('pair 222',p[222][3][1])
summary(a)
if len(sys.argv)>1: summary(read(sys.argv[1]))
