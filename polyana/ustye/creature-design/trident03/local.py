"""Run one local ComfyUI 0.50 graph in-process without starting an HTTP service."""
from pathlib import Path
import sys
import os
import time
import json
import asyncio
import uuid

def run(ui,root,job):
    opts=['--base-directory',str(root/'server'),'--extra-model-paths-config',str(root/'shared.yaml'),
          '--input-directory',str(root/'input'),'--output-directory',str(root/'result'),
          '--temp-directory',str(job),'--cache-none','--disable-partner-nodes','--disable-assets',
          '--disable-all-custom-nodes','--disable-auto-launch']
    os.environ.update(HF_HUB_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',PYTHONDONTWRITEBYTECODE='1')
    os.chdir(ui)
    sys.path.insert(0,str(ui))
    sys.argv=[str(ui/'main.py'),*opts]
    import main
    import folder_paths
    import nodes
    import server
    import execution
    import torch
    loop=asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    assert Path(folder_paths.get_output_directory()).resolve()==(root/'result').resolve()
    assert Path(folder_paths.get_input_directory()).resolve()==(root/'input').resolve()
    folder_paths.set_temp_directory(str(job/'temp'))
    (job/'temp').mkdir(exist_ok=True)
    # Framework event sink only. No listener, routes, browser, queue thread or custom nodes.
    sink=server.PromptServer(loop,main.default_asset_manager())
    loop.run_until_complete(nodes.init_extra_nodes(init_custom_nodes=False,init_api_nodes=False))
    prompt=json.loads((job/'api.json').read_text('utf8'))
    allowed=set('LoadImage ImageCropV2 SaveImageAdvanced RemoveBackground LoadBackgroundRemovalModel ImageCropToMask UNETLoader CFGOverride RescaleCFG CLIPVisionLoader Pixal3DMultiViewConditioning ModelSamplingSD3 EmptyTrellis2LatentStructure KSampler VAELoader VaeDecodeStructureTrellis2 Trellis2ShapeStage Trellis2UpsampleStage VaeDecodeShapeTrellis SaveGLB GetMeshInfo RemeshMesh DecimateMesh MeshSmoothNormals PrimitiveInt UnwrapMesh Trellis2TextureStage VaeDecodeTextureTrellis BakeTextureFromVoxel PreviewImage BakeAmbientOcclusion BakeNormalMapFromMesh ApplyTextureToMesh MeshToFile3D Save3DAdvanced'.split())
    assert all(n['class_type'] in allowed for n in prompt.values())
    ident=str(uuid.uuid4())
    valid,error,targets,bad=loop.run_until_complete(execution.validate_prompt(ident,prompt,None))
    print('VALIDATION',valid,targets,error,bad,flush=True)
    if bad or not valid:
        raise ValueError('incompatible graph')
    engine=execution.PromptExecutor(sink,cache_type=execution.CacheType.NONE,
        cache_args={'lru':0,'ram':0,'ram_inactive':0})
    started=time.perf_counter()
    (job/'start.txt').open('x').write(ident)
    with torch.inference_mode():
        result=loop.run_until_complete(engine.execute_async(prompt,ident,{},targets))
    elapsed=time.perf_counter()-started
    report={'elapsed':elapsed,'success':result.success,'outputs':result.history_result.get('outputs',{})}
    (job/'status.json').write_text(json.dumps(report,indent=2,default=str),encoding='utf8')
    assert result.success
    print('DONE',round(elapsed,2),list(report['outputs']),flush=True)
    loop.close()

if __name__=='__main__':
    ui,root,job=(Path(x).resolve() for x in sys.argv[1:])
    assert job.parent==root and not (job/'start.txt').exists()
    run(ui,root,job)
