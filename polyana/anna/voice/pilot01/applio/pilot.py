from pathlib import Path
import subprocess as sp,sys,os,json,time
a=Path(__file__).resolve().parent
os.chdir(a)
os.environ.update(APPLIO_CONFIG_DIR=str(a/'settings'),APPLIO_LOGS_DIR=str(a/'logs'),HF_HOME=str(a/'cache'),HF_HUB_OFFLINE='1',GRADIO_ANALYTICS_ENABLED='False',OMP_NUM_THREADS='4',PYTHONUTF8='1',PYTHONUNBUFFERED='1')
name='Anna01'
log=a/'logs'/name
work=a/name
def run(stage,*args):
 print(time.ctime(),stage,flush=True)
 with (work/(stage+'.log')).open('a',encoding='utf8') as out:
  sp.run([sys.executable,'-u',*map(str,args)],stdout=out,stderr=sp.STDOUT,check=True)
if __name__=='__main__':
 import torch
 assert torch.cuda.is_available()
 print(torch.__version__,torch.cuda.get_device_name(),torch.cuda.is_bf16_supported(),flush=True)
 n=len(json.loads((work/'manifest.json').read_text()))
 if len(list((log/'sliced_audios').glob('*.wav')))!=n:
  run('prep','rvc/train/preprocess/preprocess.py',log,work/'data',40000,4,'Skip','False',3,0,'none')
 assert len(list((log/'sliced_audios').glob('*.wav')))==n
 if not (log/'filelist.txt').exists():
  run('extract','rvc/train/extract/extract.py',log,'rmvpe',2,'0',40000,'contentvec','None',2)
 for folder in ['extracted','f0','f0_voiced']:
  assert len(list((log/folder).glob('*.npy')))==n,folder
 print('verified',n)
 if not (log/'Anna01.index').exists():run('index','rvc/train/process/extract_index.py',log,'Faiss')
 assert (log/'Anna01.index').stat().st_size>10000
 if not list(log.glob('Anna01_10e_*s.pth')):
  run('train_local','rvc/train/anna_train.py',name,5,10,'rvc/models/pretraineds/hifi-gan/f0G40k.pth','rvc/models/pretraineds/hifi-gan/f0D40k.pth',0,8,40000,True,True,True,False,'HiFi-GAN',False)
 print(list(log.glob('Anna01*.pth')))
