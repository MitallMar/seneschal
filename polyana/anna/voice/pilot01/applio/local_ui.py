"""Local Applio launcher. Load only verified 40k HiFi-GAN dependencies."""
from pathlib import Path
import os,sys,runpy,json,shutil
if __name__=='__main__':
 root=Path(__file__).resolve().parent
 os.chdir(root)
 os.environ.update(APPLIO_CONFIG_FILE=str(root/'assets/config.json'),APPLIO_LOGS_DIR=str(root/'logs'),GRADIO_ANALYTICS_ENABLED='False',HF_HOME=str(root/'cache'),HF_HUB_OFFLINE='1',PYTHONUTF8='1')
 cfg=root/'assets/config.json'
 if not cfg.exists():
  d=json.loads((root/'assets/config_template.json').read_text(encoding='utf8'))
  d.update(discord_presence=False,precision='bf16')
  cfg.write_text(json.dumps(d,indent=2),encoding='utf8')
 import core
 def verify_local(**kwargs):
  for name in json.loads(Path('anna_weights.json').read_text())['files']:
   if not Path(name).is_file():raise FileNotFoundError(name)
  assert shutil.which('ffmpeg') and shutil.which('ffprobe')
 core.run_prerequisites_script=verify_local
 sys.argv=['app.py','--server-name','127.0.0.1','--port','8198']+(['--open'] if '--open' in sys.argv else [])
 runpy.run_path('app.py',run_name='__main__')
