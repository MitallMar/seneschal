"""Reuse the frozen first viewer's WebGL mesh renderer, projection and mouse controls."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import line,json
src=Path(__file__).resolve().parent
def read(n):
    return (src/n).read_text(encoding='utf-8-sig')
def combine(info):
    lib=read('studio.js')
    render=lib[:lib.index('function pose(')]+lib[lib.index('function model('):lib.index('function drawTrack(')]
    render+=read('line.js')+'\n'+lib[lib.index("$('shot').onclick="):]
    for prev,nxt in [
        ("['weights','finish'].includes(mode)?DATA.wide","st.soft?DATA.wide"),
        ("i?titles[mode]:control==='wrist'?'Только пясть':'Исходное движение'","titleFor(i?st.goal:st.old)"),
        ("narrow&&!i&&control==='control'?'Исходная поза':title","title"),
        ("Лапа.mp4","Запястье.mp4")]:
        assert render.count(prev)==1
        render=render.replace(prev,nxt)
    css=read('viewer.html').split('<style>')[1].split('</style>')[0]
    page=read('line.html').replace('/*COMMON*/',css).replace('/*STUDIO*/',render)
    return page.replace('/*POSES*/',json.dumps(info,ensure_ascii=False,allow_nan=False,separators=(',',':')))
if __name__=='__main__':
    out=src.parent/'line.html'
    out.write_text(combine(line.build()),encoding='utf8')
    print(out.name,out.stat().st_size)
