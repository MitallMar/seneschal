"""Invoke the hidden constructor controls on a fresh isolated sample. No DI writes."""
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec,spec_from_loader
from pathlib import Path
import sys,time,hashlib
source=Path(sys.argv[1])
work=Path(sys.argv[2])
work.mkdir(parents=True,exist_ok=False)
loader=SourceFileLoader('pane',str(source/'source'/'constructor.pyw'))
spec=spec_from_loader('pane',loader)
p=module_from_spec(spec);loader.exec_module(p)
p.work=work
root=p.tk.Tk();root.withdraw();ui=p.Window(root)
ui.choose(next(i for i,s in enumerate(p.choices) if s['slug']=='svod2'))
ui.values['span'].set(120)
ui.values['reach'].set(450)
ui.render()
ui.make()
start=time.monotonic()
while ui.busy and time.monotonic()-start<180:
    root.update();time.sleep(.03)
assert not ui.busy and ui.result,ui.status['text']
recipe=p.read(ui.result/'items'/'recipe.json')
assert recipe['span']==120 and recipe['reach']==450
manifest=p.read(ui.result/'draft.json')
assert manifest['parent']==ui.item['di']+'@'+ui.item['rev']
for name,digest in manifest['files'].items():assert hashlib.sha256((ui.result/'items'/name).read_bytes()).hexdigest()==digest
print('BUILD UI OK',manifest['parent'],len(manifest['files']),recipe['span'],recipe['reach'],ui.result)
root.destroy()
