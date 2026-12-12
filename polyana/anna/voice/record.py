"""Manual recording only. Probe mode lists Q45 without starting capture."""
import datetime
from pathlib import Path
import re
import subprocess
import sys
import time

root = Path(__file__).resolve().parents[1]
devices = subprocess.run(["ffmpeg","-hide_banner","-list_devices","true","-f","dshow","-i","dummy"],
                         capture_output=True).stderr.decode("utf-8",errors="replace")
names = re.findall(r'"([^"]*Q45[^"]*)"\s+\(audio\)',devices,re.IGNORECASE)
if len(names) != 1:
    raise SystemExit("Подключите один микрофон Q45 и повторите запуск")
print(names[0])
if "--probe" in sys.argv:
    raise SystemExit(0)

print("Дубль 12 секунд. Оставьте короткую паузу в начале и конце.")
print("Подожди… Ты правда веришь, что я всё забыла? Посмотри на меня. Я помню.")
input("Enter — начать отсчёт. Ctrl+C — отменить. ")
for i in [3,2,1]:
    print(i,flush=True)
    time.sleep(1)
target=root/"input"/datetime.datetime.now().strftime("Q45_%Y%m%d_%H%M%S.wav")
print("Запись…",flush=True)
subprocess.run(["ffmpeg","-hide_banner","-n","-f","dshow","-i","audio="+names[0],"-t","12",
                "-ar","16000","-ac","1","-c:a","pcm_s16le",str(target)],check=True)
print("Сохранено", target)
print("Обновите список в ComfyUI клавишей R и выберите этот файл в верхнем блоке схемы 03 или 04.")
