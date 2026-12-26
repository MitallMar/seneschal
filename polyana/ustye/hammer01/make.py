"""One recipe -> two complete Sculta assemblies -> two Blender finishes -> studio.
Only builds in an unused directory. Never writes to the DI catalogue.
"""
import argparse,json,os,subprocess,sys,time
from pathlib import Path
src=Path(__file__).parent.resolve()
sys.path.insert(0,str(src))
import forge
BLENDER=Path('C:/Program Files/Blender Foundation/Blender 5.2/blender.exe')
def run_blender(script,args,log,exe=BLENDER,required=None):
    cmd=[str(exe),'-b','-t','2','--factory-startup','--disable-autoexec','--python-exit-code','1','--python',str(src/script),'--',*map(str,args)]
    start=time.perf_counter()
    with log.open('wb') as f:
        p=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    content=log.read_text(encoding='utf-8',errors='replace')
    if p.returncode or (required and required not in content):raise ValueError(content[-650:]+'\n'+str(log))
    return round(time.perf_counter()-start,3)
def build(r,out,work,bl=BLENDER,sc=forge.SC):
    work.mkdir(parents=True,exist_ok=True)
    t0=time.perf_counter()
    forge.generate(r,out,sc)
    stats=dict(sculta=round(time.perf_counter()-t0,4))
    k=r['slug']
    stats['mesh_test']=run_blender('audit_mesh.py',[work/(k+'.checks.json'),out],work/(k+'.check.txt'),bl,'AUDIT')
    # Different paths keep the approved raw GLBs immutable during import.
    stage=work/(k+'_finish')
    if stage.exists():raise FileExistsError(stage)
    stats['blender']=run_blender('finish/finish.py',[out,stage],work/(k+'.finish.txt'),bl,'HAMMER_FINISH')
    for f in ['edit.blend','steel.glb','special.glb','steel_lod.glb','special_lod.glb']:
        import shutil
        shutil.copyfile(stage/f,out/f)
        assert forge.sha(stage/f)==forge.sha(out/f)
    stats['studio']=run_blender('icons.py',[out],work/(k+'.studio.txt'),bl,'ICON_PAIR_OK')
    stats['elapsed']=round(time.perf_counter()-t0,3)
    (work/(k+'.time.json')).write_text(json.dumps(stats,indent=2),encoding='utf-8')
    print('READY',k,stats,flush=True)
    return stats
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('slug');a.add_argument('out',type=Path)
    a.add_argument('--work',type=Path);a.add_argument('--set',dest='params',action='append',default=[])
    a.add_argument('--blender',type=Path,default=BLENDER);a.add_argument('--sculta',type=Path,default=forge.SC)
    opt=a.parse_args()
    build(forge.recipe(opt.slug,opt.params),opt.out,opt.work or opt.out.parent/(opt.out.name+'-audit'),opt.blender,opt.sculta)
