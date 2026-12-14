"""Check the four local ComfyUI nodes offline without submitting a job."""
from pathlib import Path
import socket,subprocess,os,time,urllib.request,json
root=Path('C:/Polyana/00/03_Codex/Anna_Voice')
audit=Path(__file__).resolve().parent
assert root.resolve()==root and audit==Path('C:/Polyana/_audit')
work=audit/'after/comfy'
work.mkdir(exist_ok=False)
for d in ['user','output','input']:(work/d).mkdir()
with socket.socket() as sock:
    sock.bind(('127.0.0.1',0))
    port=str(sock.getsockname()[1])
cmd=[root/'env/Scripts/python.exe','-B',root/'ComfyUI/main.py','--listen','127.0.0.1','--port',port,
     '--base-directory',root,'--temp-directory',work,'--user-directory',work/'user','--input-directory',work/'input',
     '--output-directory',work/'output','--offline','--cpu','--disable-dynamic-vram','--disable-auto-launch']
env=dict(os.environ,HF_HUB_OFFLINE='1',HF_HOME=str(root/'cache/hf'),TORCH_HOME=str(root/'cache/torch'),PYTHONUTF8='1',PYTHONNOUSERSITE='1')
with (work/'startup.log').open('xb') as f:
    proc=subprocess.Popen(cmd,cwd=root,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        api=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        for _ in range(65):
            if proc.poll() is not None:raise RuntimeError('Server exited')
            try:
                with api.open('http://127.0.0.1:'+port+'/object_info/AnnaVoxCPM2',timeout=1) as r:
                    if 'AnnaVoxCPM2' in json.load(r):break
            except OSError:pass
            time.sleep(1)
        else:raise RuntimeError('Startup failed')
        found=[]
        for node in ['AnnaVoxCPM2','AnnaSeed44','AnnaSeedV2','AnnaWAV']:
            with api.open('http://127.0.0.1:'+port+'/object_info/'+node,timeout=5) as r:
                if node not in json.load(r):raise RuntimeError(node)
                found.append(node)
        print('OK',found)
        (work/'nodes.json').write_text(json.dumps(found))
    finally:
        if proc.poll() is None:proc.terminate()
        proc.wait(timeout=15)
