"""Launch a separate window off screen. Route input to this viewport only."""
from exhibit import *

def smoke(work,d,tag,width=1440,height=840):
    sync(d)
    source=HERE/'check_ui.gd'
    shutil.copyfile(source,d/'stage/check_ui.gd')
    target=d/tag
    target.mkdir(exist_ok=False)
    args=['--windowed','--single-window','--position','-4600,-3000','--resolution',f'{width}x{height}',
          '--disable-vsync','--script','res://check_ui.gd','--',target.as_posix()]
    engine(exe(work),d,tag,args,'INPUT OK')
    log=(d/(tag+'.out')).read_text(encoding='utf8')
    print(log.strip().splitlines()[-3:])
    assert 'ERROR:' not in log

if __name__=='__main__':
    smoke(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],*map(int,sys.argv[4:]))
