from html import escape

def render(base,S,A,L,H,R):
    def lot(x):
        l=L[x]
        return (f'<article><small>{l["kind"].upper()} · {l["zone"]}</small><h3>{l["name"]}</h3>'
                f'<p>{l["sign"]}. <b>Можно спутать</b> · {l["false"]}.</p>'
                f'<p>{l["tool"]} · {l["skill"]}. Осмотреть 20 с, добыть {l["work_s"]} с, убрать 20 с.</p>'
                f'<b>{l["count"]} шт. · {l["g"]} г · {l["ml"]} мл · всего {40+l["work_s"]} с</b>'
                f'<p>{l["grade"]}. {l["process"]}. {l["use"]}. <b>Кому</b> · {l["buyer"]}.</p>'
                f'<p>Пополнение · {l["renew_days"]} сут. {l["rival"]}.</p></article>')
    def floor(i,s):
        h=H[s['hazard']]
        a=A.get(s['animal'])
        line=f'<section id="f{i}"><small>{s["band"].upper()}　 /　 ЯРУС {i}</small><h2>{s["name"]}</h2><p>{s["terrain"]}. <b>Тихий участок</b> · {s["quiet"]}. {s["return_note"]}.</p><div>'
        if a:
            line+=f'<aside><h3>{a["name"]}</h3>{a["home"]}. Корм · {a["food"]}. {a["breed"]}. {a["idle"]}.<p><b>След</b> · {a["trace"]}. {a["cue"]}.</p>{a["avoid"]}.</aside>'
        line+=f'<aside><h3>{h["name"]}</h3>{h["trigger"]}. {h["warn"]}.<p><b>Через {h["delay_s"]} с на {h["active_s"]} с</b> · {h["effect"]}.</p>{h["counter"]}.</aside></div>'
        for r in R.values():
            if str(r['floor'])==i:
                line+=f'<b>{r["task"]}</b><p>{r["path"]} · {sum(r["out_m"])} м в одну сторону. С работой и возвратом {r["base_s"]} с, петлёй {r["loop_s"]} с при 1 м/с без задержек и поправки на груз.</p>'
        return line+'<div>'+''.join(map(lot,s['lots']))+'</div></section>'
    book=''
    for p in (base/'FIELDGUIDE.md').read_text(encoding='utf8').splitlines()[2:]:
        if p:
            t='h3' if p.startswith('#') else 'p'
            book+=f'<{t}>{escape(p.lstrip("# "))}</{t}>'
    nav=''.join(f'<a href="#f{i}">{i}</a>' for i in S)
    return (base/'view.in').read_text(encoding='utf8').replace('@NAV@',nav).replace('@BOOK@',book).replace('@CARDS@',''.join(floor(i,s) for i,s in S.items()))
