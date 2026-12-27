"""Assemble the independent review package from the frozen build."""
import sys,shutil
from pack import *
from exhibit import *

def publish(work,base,folder):
    for key in ('K01','F03'):
        root=base/key
        for rev in ('B','E','G'):
            maps=root/('trial2' if rev=='B' else 'final')/rev
            dst=folder/key/(key+rev+'.glb')
            pack(work,root,maps if rev=='B' else maps/'2k',dst)
        shutil.copyfile(source(work,key,'feet'),folder/key/'feet.json')
        if key=='F03':shutil.copyfile(source(work,key,'grip'),folder/key/'grip.json')
        meta=schedule(folder/key/(key+'G.glb'),key)
        write(folder/key/'motion.json',dict(units='m',rate_hz=30,route='local before parent scale',
              parent_scale=SCALE[key],clips=meta['clips'],axes='Godot +Y up, +Z anterior, -X right',
              translation='x = dx*u, Brake x = dx*(1.5*u - 0.5*u^3)'))
    from PIL import Image
    im=Image.open(base/'K01/final/G/chip.png')
    im.resize((2048,2048),Image.Resampling.BOX).save(folder/'K01/chip.png')

def versions(folder):
    return {k+v:folder/k/(k+v+'.glb') for k in ('K01','F03') for v in ('B','E','G')}

def viewer(work,folder,dst,area):
    stage(work,dst,versions(folder),folder/'K01/chip.png',area)
    engine(exe(work),dst,'startup',['--headless','--quit-after','4'],'VIEW OK')

if __name__=='__main__':
    command=sys.argv[1]
    work,base,folder=map(Path,sys.argv[2:5])
    if command=='build':publish(work,base,folder)
    if command=='bench':
        bench(work,Path(sys.argv[5]),{label:(label[:3],f) for label,f in versions(folder).items()})
    if command=='view':
        viewer(work,folder,Path(sys.argv[5]),Path(sys.argv[6]))
