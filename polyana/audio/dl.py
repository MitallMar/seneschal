# Скачивание звуков Pixabay (лицензия Pixabay, без указания автора) в эту папку. 09.12.2026.
import json, os, urllib.request, time
d = os.path.dirname(os.path.abspath(__file__))
urls = json.load(open(os.path.join(d, 'urls.json'), encoding='utf-8'))
log = open(os.path.join(d, '_dl.log'), 'w', encoding='utf-8')
for name, u in urls.items():
    dst = os.path.join(d, name + '.mp3')
    if os.path.exists(dst) and os.path.getsize(dst) > 1000:
        log.write('skip %s\n' % name); continue
    try:
        req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0', 'Referer': 'https://pixabay.com/'})
        data = urllib.request.urlopen(req, timeout=60).read()
        open(dst, 'wb').write(data)
        log.write('ok %s %d\n' % (name, len(data)))
    except Exception as e:
        log.write('ERR %s %s\n' % (name, e))
    log.flush(); time.sleep(0.3)
log.write('ALL DONE\n'); log.close()
