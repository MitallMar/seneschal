"""Replay the comparison on the imported mesh, with the three packed maps."""
from pathlib import Path
import sys,json,shutil
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'loop01'))
import readback,distance

def check(exe,folder,art,task):
    if task=='start':
        readback.ingest(exe,folder)
    if task in ('start','read'):
        script=folder/'stage/readback.gd'
        code=(readback.HERE/'readback.gd').read_text('utf8')
        tag='"normal":mtl.normal_texture!=null'
        assert tag in code
        script.write_text(code.replace(tag,tag+',"orm":mtl.roughness_texture!=null and mtl.ao_texture!=null'),'utf8')
        readback.read(exe,folder)
    if task in ('start','read','check'):
        readback.compare(folder,vertex_colors=False)
        assert json.loads((folder/'imported.json').read_text())['orm']
    if task in ('start','read','check','capture'):
        distance.shoot(exe,folder,art)
if __name__=='__main__':check(*[Path(p).resolve() for p in sys.argv[1:4]],sys.argv[4])
