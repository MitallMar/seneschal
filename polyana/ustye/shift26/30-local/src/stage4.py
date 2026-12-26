"""Isolated local ComfyUI copy. Never install to the shared interpreter."""
from pathlib import Path
import sys,os,shutil,hashlib,subprocess,zipfile,json
sys.path.insert(0,str(Path(__file__).parent))
from weights4 import stage,guard
CO=Path(os.environ['LOCALAPPDATA'])/'Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI'
dest=stage/'ComfyUI'
scripts=stage/'venv/Scripts/python.exe'
lib=stage/'venv/Lib/site-packages'
urls={'studie-tech/GameAsset-Tex-4B':'ef766e81298774e88704bd7ca6ca88f0637b0339','Mstafa-awad/UltraTex-ComfyUI-nodes':'8b3715605fa5f08d4de7f858d3ba8c16f94e7b0c'}
def isolated():
    for k in ('TEMP','TMP','TMPDIR','PYTHONPYCACHEPREFIX','XDG_CACHE_HOME','HF_HOME','PIP_CACHE_DIR','TORCH_HOME','TRITON_CACHE_DIR','CUDA_CACHE_PATH','MPLCONFIGDIR','NUMBA_CACHE_DIR','TORCHINDUCTOR_CACHE_DIR','UV_CACHE_DIR'):
        p=stage/'cache'/k;p.mkdir(parents=True,exist_ok=True)
        os.environ[k]=str(p)
    os.environ.update(PYTHONDONTWRITEBYTECODE='1',PIP_DISABLE_PIP_VERSION_CHECK='1',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TORCH_FORCE_WEIGHTS_ONLY_LOAD='1',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2')
def copy():
    guard();isolated()
    for f in CO.glob('*.py'):
        if not (dest/f.name).exists():shutil.copyfile(f,dest/f.name)
    for name in ['alembic_db','api_server','app','blueprints','comfy','comfy_api','comfy_api_nodes','comfy_config','comfy_execution','comfy_extras','middleware','utils','web']:
        if not (dest/name).exists():
            shutil.copytree(CO/name,dest/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc','.git'))
    for sub in ('custom_nodes','input','output','user','temp','previews'):(dest/sub).mkdir(exist_ok=True)
    if not scripts.exists():
        subprocess.run([sys.executable,'-I','-B','-m','venv','--without-pip',str(stage/'venv')],check=True)
    p=lib/'local_core.pth'
    if not p.exists():p.write_text(str(CO/'.venv/Lib/site-packages')+'\n',encoding='utf-8')
    subprocess.run([str(scripts),'-I','-B','-c',"import sys,pip;print('Isolated prefix',sys.prefix)"],check=True,cwd=stage)
def deps():
    guard();isolated()
    subprocess.run([str(scripts),'-I','-B','-m','pip','--isolated','--disable-pip-version-check','install','--only-binary=:all:','--no-deps','--no-compile','--no-cache-dir','--target',str(lib),'--report',str(stage/'dependency_report.json'),'moderngl>=5.10','glcontext>=3.0','trimesh>=4.0'],check=True,cwd=stage)
def addons():
    guard();isolated()
    records=[]
    for repo,rev in urls.items():
        name=repo.split('/')[-1]
        url=f'https://codeload.github.com/{repo}/zip/{rev}'
        p=stage/(name+'.zip')
        if not p.exists():subprocess.run(['curl.exe','-q','--proto','=https','--proto-redir','=https','-sSLf','--max-time','90','--output',str(p),url],check=True)
        with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
        records.append(dict(name=name,url=url,revision=rev,sha256=h))
        with zipfile.ZipFile(p) as z:
            folder=dest/'custom_nodes'/name
            for item in z.infolist():
                parts=Path(item.filename).parts
                if item.is_dir() or len(parts)<2:continue
                q=folder.joinpath(*parts[1:]).resolve()
                assert q.is_relative_to(folder) and item.file_size<200000000
                q.parent.mkdir(parents=True,exist_ok=True)
                if not q.exists():
                    with q.open('xb') as f:f.write(z.read(item))
        print('Downloaded',name,h,flush=True)
    with (stage/'additions.json').open('x') as out:json.dump(records,out,indent=2)
if __name__=='__main__':
    for action in sys.argv[1:]:{'copy':copy,'deps':deps,'addons':addons}[action]()
