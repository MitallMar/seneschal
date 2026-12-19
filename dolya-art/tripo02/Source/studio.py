"""One local, non-agent MCP client. OAuth handled solely by the existing Codex connection."""
import subprocess,shutil,queue,threading,json,sys,time,atexit,re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
state=Path(sys.argv[1])
state.mkdir(exist_ok=True,parents=True)
p=subprocess.Popen([shutil.which("codex"),"app-server","--listen","stdio://"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,encoding="utf-8",creationflags=subprocess.CREATE_NO_WINDOW)
def close():
    p.stdin.close()
    try:p.wait(timeout=4)
    except subprocess.TimeoutExpired:p.terminate()
atexit.register(close)
messages=queue.Queue()
def read():
    for line in p.stdout:
        try:messages.put(json.loads(line))
        except ValueError:pass
    messages.put(None)
threading.Thread(target=read,daemon=True).start()
seq=0
def rpc(method,params,notify=False):
    global seq
    seq+=1
    msg=dict(jsonrpc="2.0",method=method,params=params)
    if not notify:msg['id']=seq
    p.stdin.write(json.dumps(msg)+'\n');p.stdin.flush()
    if notify:return
    while True:
        r=messages.get(timeout=100)
        if r is None:raise RuntimeError('server ended')
        if r.get('id')==seq:
            if "error" in r:raise RuntimeError(clean(str(r["error"]))[:400])
            return r["result"]
def clean(s):return re.sub(r'https?://[^\s"\']+', '<url>',s)
rpc("initialize",dict(clientInfo=dict(name="dolya_studio",title="Dolya Studio",version="1.0"),capabilities=dict(experimentalApi=True)))
rpc("initialized",{},True)
if sys.argv[2]=='schema':
    data=rpc("mcpServerStatus/list",{"limit":100})
    entry=next(x for x in data['data'] if x['name']=='tripo')
    print(entry['authStatus'],len(entry['tools']))
    (state/'schema.json').write_text(json.dumps(entry['tools'],ensure_ascii=False),encoding='utf8')
    sys.exit()
tid=rpc('thread/start',dict(ephemeral=True))['thread']['id']
def tool(operation,**args):
    res=rpc('mcpServer/tool/call',dict(threadId=tid,server="tripo",tool="tripo_"+operation,arguments=args))
    obj=res.get('structuredContent')
    if not obj:
        t=res['content'][0]['text']
        try:obj=json.loads(t)
        except ValueError:raise RuntimeError(clean(t)[:650])
    if res.get('isError') or obj.get("error"):raise RuntimeError(clean(str(obj))[:900])
    return obj
if sys.argv[2]=="read":
    assert sys.argv[3].startswith(('get_','list_'))
    print(clean(json.dumps(tool(sys.argv[3],**json.loads(sys.argv[4]))))[:1200])
    sys.exit()
import urllib.request as http,urllib.error,hashlib,uuid
class NoRedirect(http.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None
net=http.build_opener(NoRedirect())
def send(path):
    b=path.read_bytes()
    result=tool('create_image_upload_grant',content_type="image/png",size_bytes=len(b))
    grant=result.get('upload_grant')
    if not grant:raise ValueError(('grant fields',list(result)))
    assert grant['upload_url'].startswith('https://')
    headers={'Content-Type':'image/png',**grant['required_headers']}
    try:
        req=http.Request(grant['upload_url'],data=b,method='PUT',headers=headers)
        with net.open(req,timeout=60) as r:assert 200<=r.status<300
    except Exception as e:raise RuntimeError(('upload',type(e).__name__,getattr(e,'code',None))) from None
    print('sent',path.name,len(b),flush=True)
    return grant['object_key']
def submit(name,action,options,folder=None):
    f=state/(name+'.json')
    if f.exists():
        rec=json.loads(f.read_text('utf8'))
        assert rec['action']==action and rec['options']==options
        if 'id' in rec:return rec['id']
        res=tool('get_model_task_by_idempotency_key',creation_tool='tripo_'+action,idempotency_key=rec['key'])
        if not res.get('found') or res.get('admission_unconfirmed'):raise RuntimeError(('unconfirmed',res.get('found')))
    else:
        inputs={}
        hashes={}
        if folder:
            for label,file in zip(('front','left','back','right'),('01_front','02_nose_left','03_back','04_nose_right')):
                path=folder/(file+'.png')
                hashes[label]=hashlib.sha256(path.read_bytes()).hexdigest()
                inputs[label]=send(path)
        if action=='texture_model' and inputs:inputs={'images':inputs}
        rec=dict(name=name,key=str(uuid.uuid4()),action=action,options=options,hashes=hashes)
        with f.open('x') as out:json.dump(rec,out)
        res=tool(action,idempotency_key=rec['key'],**options,**inputs)
    task=res.get('task',res)
    if not task.get('task_id'):raise RuntimeError(('field names',list(res),list(task)))
    rec['id']=task['task_id']
    print(name,rec['id'],task.get('status'),flush=True)
    f.write_text(json.dumps(rec))
    return rec['id']
def wait(name,task_id):
    path=state/(name+'.json')
    rec=json.loads(path.read_text())
    if rec.get('done'):return rec['done']
    last=None
    for _ in range(75):
        res=tool('get_model_task',task_id=task_id)
        task=res.get('task',res)
        status=task.get('status')
        if not status:raise RuntimeError(list(res))
        if last!=status:print(name,status,flush=True)
        last=status
        if status=='success':
            rec['done']={k:task[k] for k in ['model_ids','export_id'] if task.get(k)}
            path.write_text(json.dumps(rec))
            return rec['done']
        if status in ('fail','expire','cancel'):raise RuntimeError(clean(str(task))[:360])
        time.sleep(8)
    raise RuntimeError('wait expired')
def fetch(name,model,fmt='glb'):
    opts=dict(source_model_id=model,format=fmt,name=name)
    if fmt=='fbx':opts.update(fbx_preset='blender',texture_packaging='embedded')
    label=name+'_'+fmt
    dest=root/'Models'/(name+'.'+fmt)
    if dest.exists():return
    task=submit(label,'export_model',opts)
    result=wait(label,task)
    res=tool('get_model_export',export_id=result['export_id'])
    meta=res.get('export',res)
    url=meta.get('download_url')
    if not url:raise RuntimeError(('export fields',list(res),list(meta)))
    assert url.startswith('https://')
    cmd="""$ErrorActionPreference='Stop'
$u=[Console]::ReadLine()
$hh=[System.Net.Http.HttpClientHandler]::new()
$hh.AllowAutoRedirect=$false
$http=[System.Net.Http.HttpClient]::new($hh)
$http.Timeout=[TimeSpan]::FromSeconds(240)
$req=[System.Net.Http.HttpRequestMessage]::new([System.Net.Http.HttpMethod]::Get,$u)
$req.Version=[Version]'2.0'
$req.VersionPolicy=[System.Net.Http.HttpVersionPolicy]::RequestVersionExact
$req.Headers.UserAgent.ParseAdd('curl/8.23.0')
try{
  $res=$http.SendAsync($req).GetAwaiter().GetResult()
  if(!$res.IsSuccessStatusCode){exit ([int]$res.StatusCode)}
  $res.Content.CopyToAsync([Console]::OpenStandardOutput()).GetAwaiter().GetResult() | Out-Null
} catch {exit 99}"""
    download=subprocess.run(['pwsh','-NoProfile','-NonInteractive','-Command',cmd],input=(url+'\n').encode(),stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    if download.returncode:raise RuntimeError(('HTTP2 download',download.returncode))
    data=download.stdout
    if fmt=='glb':assert data[:4]==b'glTF' and int.from_bytes(data[8:12],'little')==len(data)
    if fmt=='fbx':assert data.startswith(b'Kaydara FBX')
    dest.write_bytes(data)
    print('saved',dest.name,len(data),flush=True)
def generate(name,folder,options):
    task=submit(name,'multiview_to_model',options,folder)
    ids=wait(name,task)['model_ids']
    print('models',len(ids),flush=True)
    for i,model in enumerate(ids):
        asset=tool('get_model_asset',model_id=model)
        obj=asset.get('model',asset)
        print('asset',list(obj),obj.get('parts_known'),str(obj.get('part_names'))[:800],flush=True)
        fetch(name if len(ids)==1 else name+'_'+str(i),model,'fbx' if options['family']=='smart_mesh' else 'glb')
mode=sys.argv[2]
if mode in ('hd','smart'):
    for subject in sys.argv[3:]:
        assert subject in {a+'_'+b for a in ('saive','orc','human','tull') for b in ('m','f')}
        folder=root.parent/'Tripo01'/'PNG'/subject
        opts=dict(family='hd',model_version='v3.5-20261108',texture=False,geometry_quality='detailed') if mode=='hd' else dict(family='smart_mesh',model_version='Nexus-v2.0-20260801',texture=False,quad=True,symmetry=True,face_limit=25000)
        generate(subject+'_'+mode,folder,opts)
def model_id(name):
    return json.loads((state/(name+'.json')).read_text())['done']['model_ids'][0]
if mode in ('ret','low'):
    for subject in sys.argv[3:]:
        source=model_id(subject+'_hd')
        label=subject+'_'+mode
        options=dict(source_model_id=source,face_limit=25000,quad=True)
        if mode=='low':options.update(model_version='P-v4.0-20261209',do_bake=False,smart_uv=False)
        task=submit(label,'remesh_model' if mode=='ret' else 'smart_low_poly_model',options)
        model=wait(label,task)['model_ids'][0]
        fetch(label,model,'fbx')
if mode=='study':
    for name in sys.argv[3:]:
        assert name in ('coat','jacket','pack')
        options=dict(family='hd',model_version='v3.5-20261108',texture=False,geometry_quality='detailed')
        if name=='coat':options.update(generate_parts=True,segmentation_granularity='balanced')
        if name=='pack':options.update(texture=True,texture_quality='detailed',texture_mode='traditional',pbr=True,delight=True)
        generate(name+'_hd',root/'References'/name,options)
def process(label,source,action,options,views=None,fmt='glb'):
    assert label.replace('_','').isalnum() and source.replace('_','').isalnum()
    task=submit(label,action,dict(source_model_id=model_id(source),**options),views)
    ids=wait(label,task)['model_ids']
    assert len(ids)==1
    fetch(label,ids[0],fmt)
if mode=='complete':
    name=sys.argv[3]
    process(name+'_complete',name,'complete_model',{})
if mode=='surface':
    source,refs=sys.argv[3:5]
    assert refs in ('jacket','coat','pack')
    process(source+'_tex',source,'texture_model',dict(texture_quality='detailed',texture_mode='traditional',texture_alignment='geometry',delight=True,texture_seed=451),root/'References'/refs)
if mode=='pbr':
    name=sys.argv[3]
    process(name+'_pbr',name,'generate_pbr',{})
if mode=='uv':
    name=sys.argv[3]
    process(name+'_uv',name,'uv_unwrap',{})
if mode=='opt':
    name=sys.argv[3]
    process(name+'_opt',name,'smart_low_poly_model',dict(quad=True,model_version='P-v4.0-20261209',do_bake=False,face_limit=25000,smart_uv=True),fmt='fbx')
if mode=='glb':
    name=sys.argv[3]
    fetch(name,model_id(name))
if mode=='direct':
    name=sys.argv[3]
    assert name in ('jacket','pack','coat')
    generate(name+'_direct',root/'References'/name,dict(family='smart_mesh',model_version='Nexus-v2.0-20260801',texture=True,quad=True,symmetry=True,face_limit=25000,texture_quality='detailed',pbr=True,delight=True))
if mode=='full':
    name=sys.argv[3]
    assert name in ('jacket','coat')
    generate(name+'_full',root/'References'/name,dict(family='hd',model_version='v3.5-20261108',texture=True,geometry_quality='detailed',texture_quality='detailed',texture_mode='traditional',pbr=True,delight=True))
if mode=='bake':
    name=sys.argv[3]
    assert name in ('jacket_full','pack_hd')
    process(name+'_baked',name,'smart_low_poly_model',dict(quad=True,model_version='P-v4.0-20261209',do_bake=True,face_limit=25000,smart_uv=True))
    fetch(name+'_baked',model_id(name+'_baked'),'fbx')
