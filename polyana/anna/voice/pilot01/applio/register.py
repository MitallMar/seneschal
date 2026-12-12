from pilot import *
import core,numpy as np,random,torch,soundfile as sf
from scipy.ndimage import gaussian_filter1d,median_filter
from rvc.infer.pipeline import Pipeline
s=work/'story'
out=work/'register'
out.mkdir(exist_ok=True)
original=Pipeline.get_f0
def curve(self,*args,**kwargs):
 coarse,raw=original(self,*args,**kwargs)
 t=np.arange(len(raw))*.01-self.x_pad
 mask=raw>0
 f=np.interp(t,t[mask],np.log2(raw[mask]))
 ref=np.load(s/'actual.npy')
 valid=np.isfinite(ref)&(ref>150)&(ref<540)
 tt=np.arange(len(ref))*.01
 smooth=gaussian_filter1d(median_filter(np.interp(tt,tt[valid],np.log2(ref[valid])),size=5),3.5)
 mapped=np.interp(t,[0,1.3,2.4,4.52,6.32,8.29,10.36,11.56,12.28,12.67,13.07,13.68],[0,1.04,1.74,3.48,5.25,7.65,9.52,10.8,11.55,11.73,12.15,13.12])
 target=np.interp(mapped,tt,smooth)
 base=gaussian_filter1d(median_filter(f,size=3),1.25)
 if namecase=='baseline':return coarse,raw
 mix=base*(1-strength)+target*strength
 mix-=shift*np.interp(t,[0,10.8,12.65,14],[1,1,0,0])/12
 hz=np.clip(2**mix,105,490)
 hz[~mask]=0
 np.savez(out/(namecase+'.npz'),t=t,source=raw,target=2**target,output=hz)
 mel=1127*np.log(1+hz/700)
 ids=np.rint(np.clip((mel-self.f0_mel_min)*254/(self.f0_mel_max-self.f0_mel_min)+1,1,255)).astype(int)
 return ids,hz.astype('float32')
Pipeline.get_f0=curve
model=next(log.glob('Anna01_5e_*s.pth'))
for namecase,strength,rate,shift in [('control',.96,.30,0),('lower',.96,.30,1.5),('deep',.96,.30,2.5)]:
 dst=out/(namecase+'.wav')
 random.seed(421);np.random.seed(421);torch.manual_seed(421)
 core.run_infer_script(pitch=0,index_rate=rate,volume_envelope=1.0,protect=0.33,f0_method='rmvpe',input_path=str(s/'result.wav'),output_path=str(dst),pth_path=str(model),index_path=str(log/'Anna01.index'),f0_autotune=False,f0_autotune_strength=1.0,proposed_pitch=False,proposed_pitch_threshold=155,export_format='WAV',embedder_model='contentvec',inference_engine='torch')
 print(namecase,sf.info(dst).duration,flush=True)
