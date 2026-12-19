"""Assemble the five visual studies with their own artwork into one offline HTML file."""
import base64
from pathlib import Path
import sys

folder=Path(__file__).parent
doc=(folder/'panel.html').read_text('utf-8')
for name in ('shore','portraits','cast','tools','gear','bag','paper'):
    contents=(folder/(name+'.webp')).read_bytes()
    uri='data:image/webp;base64,'+base64.b64encode(contents).decode('ascii')
    doc=doc.replace('"'+name+'.webp"','"'+uri+'"')
assert '.webp"' not in doc
doc=doc.replace("mount.addEventListener('keydown',onKey)", "window.addEventListener('keydown',onKey)")
hdr='<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Две зарубки · Интерфейс</title><style>body{display:grid;place-items:center;min-height:100vh;background:#070a0c;margin:0}#ustye-study{width:min(100vw,177.7777778vh)!important}</style></head><body>'
Path(sys.argv[1]).write_text(hdr+doc+'</body></html>',encoding='utf-8')
