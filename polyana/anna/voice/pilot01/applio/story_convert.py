from pilot import *
import core
for epoch in [5,10]:
 model=next(log.glob(f'Anna01_{epoch}e_*s.pth'))
 source=work/'story/result.wav'
 dst=work/f'story/rvc{epoch}.wav'
 print(core.run_infer_script(pitch=0,index_rate=0.3,volume_envelope=1.0,protect=0.33,f0_method='rmvpe',input_path=str(source),output_path=str(dst),pth_path=str(model),index_path=str(log/'Anna01.index'),f0_autotune=False,f0_autotune_strength=1.0,proposed_pitch=False,proposed_pitch_threshold=155,export_format='WAV',embedder_model='contentvec',inference_engine='torch'))
 assert dst.is_file() and dst.stat().st_size>50000
