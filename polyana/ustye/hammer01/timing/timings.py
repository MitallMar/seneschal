"""Paired trials. Both produce the two GLBs used by each complete design."""
import sys,json,time,subprocess,hashlib,statistics,struct
from pathlib import Path
src=Path(__file__).parent.resolve()
sys.path.insert(0,str(src.parent))
import forge
bl=Path("C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
sc=forge.SC
mcp=sc.with_name('sculta-mcp.exe')
items=Path('C:/Polyana/Dolya/art/Hammer01/items')
keys=['brus','svod2']
def call(args,log=None):
    t=time.perf_counter_ns()
    run=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    end=(time.perf_counter_ns()-t)/1e6
    if log:log.write_bytes(run.stdout)
    if run.returncode:raise ValueError(run.stdout[-480:])
    return end
def sc_pair(root,key):
    root.mkdir(exist_ok=True,parents=True)
    for low in (False,True):
        n=key+('_lod' if low else '')
        raw=root/(n+'.sculta')
        raw.write_text(forge.Hammer(forge.recipe(key),low).build(),encoding='utf-8',newline='\n')
        call([sc,'eval','--strict','--scene','--out',root/(n+'.glb'),raw])
def check(root,key,is_sc):
    for suffix in ('','_lod'):
        ref=items/key/('raw'+suffix+'.glb')
        file=root/(key+suffix+'.glb')
        def info(p):
            d=p.read_bytes()
            return json.loads(d[20:20+struct.unpack_from('<I',d,12)[0]])
        expected=info(ref);actual=info(file)
        def signature(doc):
            return {n['name']:sum(doc['accessors'][p['indices']]['count']//3 for p in doc['meshes'][n['mesh']]['primitives']) for n in doc['nodes']}
        assert signature(expected)==signature(actual),(key,suffix)
        if is_sc:assert ref.read_bytes()==file.read_bytes(),(root,file)
class Server:
    def __init__(self,root):
        self.p=subprocess.Popen([mcp],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,cwd=root)
        self.n=0;self.parts=[]
        self.rpc('initialize',dict(protocolVersion='2025-03-26',capabilities={},clientInfo=dict(name='HammerTiming',version='1')))
        self.rpc('notifications/initialized',{},True)
    def rpc(self,op,params,notify=False):
        self.n+=1;packet=dict(jsonrpc='2.0',method=op,params=params)
        if not notify:packet['id']=self.n
        self.p.stdin.write(json.dumps(packet).encode()+b'\n');self.p.stdin.flush()
        if notify:return
        while True:
            buf=self.p.stdout.readline()
            if not buf:raise ValueError('stopped')
            result=json.loads(buf)
            if result.get('id')==self.n:break
        if result.get('error') or result['result'].get('isError'):raise ValueError(str(result)[:360])
        return result['result']
    def run(self,key):
        for low in (False,True):
            h=forge.Hammer(forge.recipe(key),low)
            name=key+('_lod' if low else '')+'.glb'
            code=''.join('del("'+s+'")\n' for s in self.parts)+h.build()
            self.rpc('tools/call',dict(name='eval',arguments=dict(code=code,strict=True,out=[name],inline=False,scene=True)))
            self.parts=sorted(h.parts)
    def close(self):
        self.p.stdin.close();self.p.wait(8)
def observe(folder,cold,warm):
    folder.mkdir(exist_ok=False,parents=True)
    data=[]
    def record(route,key,values):
        data.append(dict(route=route,key=key,ms=values))
    args=[bl,'-b','-t','2','--factory-startup','--disable-autoexec','--python-exit-code','1','--python',src/'worker.py','--']
    for i in range(cold):
        for key in (keys if i%2==0 else keys[::-1]):
            for backend in (['sc','bl'] if i%2==0 else ['bl','sc']):
                d=folder/('cold-'+backend)
                cmd=[*args,d,'1',key] if backend=='bl' else [sys.executable,'-I','-B','-X','utf8',__file__,'one',d,key]
                elapsed=call(cmd,folder/('cold-'+backend+'.log'))
                check(d,key,backend=='sc');record('cold-'+backend,key,elapsed)
    a=folder/'warm-cli';b=folder/'warm-bl';c=folder/'warm-server'
    c.mkdir();server=Server(c)
    try:
        for i in range(1+warm):
            for key in (keys if i%2==0 else keys[::-1]):
                for route,fn,root in [('warm-cli',lambda:sc_pair(a,key),a),('warm-server',lambda:server.run(key),c)]:
                    t=time.perf_counter_ns();fn()
                    ms=(time.perf_counter_ns()-t)/1e6
                    check(root,key,True)
                    if i:record(route,key,ms)
    finally:server.close()
    call([*args,b,str(warm+1),*keys],folder/'worker.log')
    for key in keys:check(b,key,False)
    for trial in json.loads((b/'times.json').read_text()):
        if trial['index']==0:continue
        record('warm-bl',trial['key'],trial['build']+trial['export'])
        record('build-bl',trial['key'],trial['build'])
    (folder/'results.json').write_text(json.dumps(data,indent=2))
    for k in keys:
        for tag in dict.fromkeys(d['route'] for d in data):
            sample=[d['ms'] for d in data if d['key']==k and d['route']==tag]
            print(k,tag,len(sample),*[round(f(sample),2) for f in (min,statistics.median,max)])
if __name__=='__main__':
    mode,folder,*args=sys.argv[1:]
    if mode=='one':sc_pair(Path(folder),args[0])
    elif mode=='test':observe(Path(folder),1,1)
    elif mode=='bench':observe(Path(folder),7,15)
