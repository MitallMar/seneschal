from pathlib import Path
import os
import subprocess
import sys
import webbrowser
from urllib.request import urlopen
from urllib.error import URLError

root = Path(__file__).resolve().parents[1]
url = "http://127.0.0.1:8197/"
try:
    with urlopen(url+"object_info/AnnaVoxCPM2",timeout=3) as r:
        if b"AnnaVoxCPM2" not in r.read():
            raise SystemExit("Порт 8197 занят другим приложением")
except URLError:
    os.environ.update(HF_HUB_OFFLINE="1",HF_HOME=str(root/"cache/hf"),TORCH_HOME=str(root/"cache/torch"),
                      PYTHONUTF8="1",PYTHONNOUSERSITE="1")
    raise SystemExit(subprocess.call([sys.executable, str(root/"ComfyUI/main.py"),"--listen","127.0.0.1",
        "--port","8197","--base-directory",str(root),"--temp-directory",str(root/"cache"),
        "--offline","--cpu","--disable-dynamic-vram",
        "--disable-auto-launch" if "--hidden" in sys.argv else "--auto-launch"],cwd=root))
else:
    if "--hidden" not in sys.argv:
        webbrowser.open(url)
