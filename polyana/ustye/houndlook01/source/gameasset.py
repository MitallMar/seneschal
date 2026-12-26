"""One isolated GameAsset-Tex experiment, original UV only. Save textures, never export a mesh."""
from pathlib import Path
import json,time,sys,urllib.request as web,urllib.error,shutil
root=Path(__file__).parent.parent
work=Path(sys.argv[1]).resolve();test=sys.argv[2];port=8198
def api(url,body=None):
    req=web.Request(f'http://127.0.0.1:{port}/'+url,headers={'Content-Type':'application/json'},data=None if body is None else json.dumps(body).encode())
    try:
        with web.build_opener(web.ProxyHandler({})).open(req,timeout=30) as fp:return json.load(fp)
    except urllib.error.HTTPError as ex:raise RuntimeError(ex.read().decode()[:1400])
graph={}
def node(op,**kw):
    ident=str(len(graph)+1)
    graph[ident]={'class_type':op,'inputs':kw}
    return [ident,0]
def output(node,index):return [node[0],index]
def save(node_,name):return node('SaveImage',images=node_,filename_prefix=test+'_'+name)
mesh=node('UTXLoadMeshV2',mesh_file='(enter a custom path)',file_path=(work/'server/input/source.glb').as_posix(),copy_uvs=True)
ref=node('LoadImage',image='reference.png')
setup=node('UTXPrepareTextureV25',mesh=mesh,reference=ref,mask=output(ref,1),alignment='center',mask_polarity='background',normal_mode='preserve',normal_view_resolution=2048,camera_fit='native_mesh_fit',image_margin_percent=2.,image_padding_pixels=8,reference_zoom=1.)
if test.startswith('probe'):
    save(output(setup,2),'normals');save(output(setup,3),'aligned')
else:
    unet=node('UNETLoader',unet_name='flux-2-klein-base-4b.safetensors',weight_dtype='fp8_e4m3fn')
    vae=node('VAELoader',vae_name='flux2-vae.safetensors')
    pos=node('GameAssetTex4BEmptyConditioning',empty_pos_file='empty_pos_4b.pt')
    views=node('UTXGenerateTextureViewsV23',source=setup,model=unet,vae=vae,positive=pos,
        lora_name='gameasset_tex_4b_lora_comfy.safetensors',lora_strength=1.,decoder_name='gameasset_tex_4b_decoder.pt',
        task='albedo',view_resolution=1536,view_count=10,seed=42,steps=20,guidance=4.,denoise=1.,sparse_retention=.2,
        extra_angle_mode='guided',extra_denoise=.55,extra_steps=6,tiled_decode=True,refine_denoise=0.,refine_steps=4)
    paint=node('UTXFastSurfaceTextureBaker',albedo_setup=output(views,3),albedo_views=views,texture_size=2048,upscale_mode='Quality',device='auto')
    save(output(views,1),'views')
    save(output(paint,2),'base')
    save(node('MaskToImage',mask=output(paint,5)),'seen')
log=root/'review'/(test+'-graph.json')
assert not log.exists()
log.write_text(json.dumps(graph,indent=2))
start=time.monotonic()
key=api('prompt',{'prompt':graph})['prompt_id']
print(test,key,flush=True)
while time.monotonic()-start<1800:
    job=api('history/'+key).get(key)
    if not job:time.sleep(2);continue
    (root/'review'/(test+'-history.json')).write_text(json.dumps(job,indent=2))
    if not job['status']['completed'] or job['status']['status_str']!='success':
        for name,value in job['status']['messages']:
            if name=='execution_error':
                print(value['node_type'],value['exception_message'][:700])
        raise RuntimeError('No valid generation')
    for v in job['outputs'].values():
        for item in v.get('images',[]):
            assert item['type']=='output' and item['filename'].startswith(test)
            shutil.copyfile(work/'server/output'/item['subfolder']/item['filename'],root/'samples'/item['filename'])
    print('PASS',test,round(time.monotonic()-start,1));break
else:raise TimeoutError(key)
