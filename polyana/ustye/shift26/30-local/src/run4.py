"""Launch a private offline, one-job GameAsset test. Requires explicit approval of the GPU slot."""
import sys,os,subprocess,time,socket,datetime,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from stage4 import isolated,guard,stage,dest,scripts,CO
from skin import sha,load,save,art,model
from pixal import request,gpu
def graph():
    g={}
    def add(i,t,**kw):g[str(i)]={'class_type':t,'inputs':kw}
    add(1,'UTXLoadMeshV2',mesh_file='F01_static.glb',file_path='',copy_uvs=True,blender_path='')
    add(2,'UTXUnwrapMeshUVV25',mesh=['1',0],atlas_size=2048,uv_mode='keep_existing',padding=4)
    add(3,'LoadImage',image='F01_front.png')
    add(4,'UNETLoader',unet_name='flux-2-klein-base-4b.safetensors',weight_dtype='fp8_e4m3fn')
    add(5,'VAELoader',vae_name='flux2-vae.safetensors')
    add(6,'GameAssetTex4BEmptyConditioning',empty_pos_file='empty_pos_4b.pt')
    add(7,'UTXPrepareTextureV25',mesh=['2',0],reference=['3',0],mask=['3',1],alignment='front',mask_polarity='background',normal_mode='preserve',normal_view_resolution=2048,camera_fit='native_mesh_fit',image_margin_percent=2.,image_padding_pixels=8,reference_zoom=1.)
    add(8,'UTXGenerateTextureViewsV23',source=['7',0],model=['4',0],vae=['5',0],positive=['6',0],lora_name='gameasset_tex_4b_lora_comfy.safetensors',lora_strength=1.,decoder_name='gameasset_tex_4b_decoder.pt',task='albedo',view_resolution=1536,view_count=10,seed=42,steps=20,guidance=4.,denoise=1.,sparse_retention=.2,extra_angle_mode='guided',extra_denoise=.55,extra_steps=6,tiled_decode=True,refine_denoise=0.,refine_steps=4,fast_decode=True)
    add(9,'UTXFastSurfaceTextureBaker',albedo_setup=['8',3],albedo_views=['8',0],texture_size=2048,upscale_mode='Quality',device='auto')
    add(10,'SaveGLB',mesh=['9',0],filename_prefix='F01_4B')
    add(11,'SaveImage',images=['8',2],filename_prefix='views')
    add(12,'SaveImage',images=['9',2],filename_prefix='base')
    add(13,'MaskToImage',mask=['9',5])
    add(14,'SaveImage',images=['13',0],filename_prefix='coverage')
    add(15,'SaveImage',images=['7',3],filename_prefix='reference')
    return g
def run(label,allow):
    guard();isolated()
    if label=='trial02':os.environ['CC']=str(CO/'.venv/Lib/site-packages/triton/runtime/tcc/tcc.exe')
    assert allow and label in ('trial01','trial02')
    hashes=load(stage/'inputs.json')
    assert sha(model)==hashes['animated'] and sha(dest/'input/F01_static.glb')==hashes['static']
    assert sha(art/'01_front.png')==hashes['front']==sha(dest/'input/F01_front.png')
    weights=load(stage/'weights.json')
    assert len(weights)==5
    for row in weights:
        p,=list((dest/'models').rglob(row['name']))
        assert p.stat().st_size==row['size'] and '9b' not in row['name'].lower()
    d=stage/label
    d.mkdir(exist_ok=False)
    for name in ('user','output','temp','previews'):(d/name).mkdir()
    with socket.socket() as test:
        test.bind(('127.0.0.1',0))
        port=test.getsockname()[1]
    g=graph()
    save(d/'graph.json',g)
    before=gpu()
    if before[1]<12300 or before[2]>35:raise RuntimeError(('GPU busy',before))
    started=time.monotonic()
    args=[str(scripts),'-B','-X','utf8',str(dest/'main.py'),'--base-directory',str(dest),'--models-directory',str(dest/'models'),'--input-directory',str(dest/'input'),'--output-directory',str(d/'output'),'--user-directory',str(d/'user'),'--temp-directory',str(d/'temp'),'--previews-directory',str(d/'previews'),'--port',str(port),'--listen','127.0.0.1','--offline','--cache-none','--disable-partner-nodes','--disable-all-custom-nodes','--whitelist-custom-nodes','GameAsset-Tex-4B','UltraTex-ComfyUI-nodes','--disable-auto-launch']
    trace=[]
    with (d/'server.log').open('xb') as log:
        proc=subprocess.Popen(args,cwd=dest,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            print('Local server',proc.pid,port,flush=True)
            for _ in range(90):
                if proc.poll() is not None:raise RuntimeError('Comfy startup, see server.log')
                try:q=request(port,'queue');break
                except (OSError,TimeoutError):time.sleep(1)
            else:raise TimeoutError('No server')
            assert not q['queue_running'] and not q['queue_pending']
            for n in g.values():
                if n['class_type'].startswith(('UTX','GameAsset')):
                    info=request(port,'object_info/'+n['class_type'])[n['class_type']]['input']
                    required=set(info.get('required',{}));all_keys=required|set(info.get('optional',{}))
                    assert required<=set(n['inputs'])<=all_keys,(n['class_type'],required-set(n['inputs']),set(n['inputs'])-all_keys)
            guard()
            with (d/'ticket.txt').open('x') as out:
                pid=request(port,'prompt',{'prompt':g})['prompt_id']
                out.write(pid)
            print('Submitted',flush=True)
            for i in range(1200):
                if proc.poll() is not None:raise RuntimeError('Server exited, see server.log')
                try:guard()
                except RuntimeError:
                    request(port,'interrupt',{'prompt_id':pid})
                    raise
                h=request(port,'history/'+pid).get(pid)
                trace.append([round(time.monotonic()-started,1),*gpu()])
                if h:break
                time.sleep(1)
            else:raise TimeoutError('Missing result')
            s=h['status']
            if s['status_str']!='success' or not s['completed']:raise RuntimeError(str(s)[-1500:])
            a,b=[msg['timestamp'] for event,msg in s['messages'] if event in ('execution_start','execution_success')]
            files={}
            for key,slot in [('10','3d'),('11','images'),('12','images'),('14','images'),('15','images')]:
                item=h['outputs'][key][slot][0]
                p=(d/'output'/item['subfolder']/item['filename']).resolve()
                assert p.is_relative_to(d/'output') and p.stat().st_size>100
                files[key]={'file':str(p.relative_to(d)),'sha256':sha(p),'bytes':p.stat().st_size}
            result=dict(seconds=(b-a)/1000,total=round(time.monotonic()-started,2),files=files,gpu_before=before,gpu_peak_MiB=max(row[1] for row in trace))
            save(d/'result.json',result)
            print(result,flush=True)
        finally:
            if proc.poll() is None:proc.terminate()
            proc.wait(timeout=30)
            save(d/'gpu.json',trace)
if __name__=='__main__':run(sys.argv[1],'--approved-window' in sys.argv)
