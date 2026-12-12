from soft_stats import *
import subprocess,re
d=base/'phrasing'
old=(base/'softness/Listen.html').read_text(encoding='utf8')
style=old.split('</style>')[0].replace('Мягкость речи','Мягкое начало и паузы')
js=old.split('<script>')[1].split('</script>')[0].replace('list[2]','list[1]')
page=style+"""</style><header>АННА C1 &nbsp; / &nbsp; ПРОБА 06</header>
<h1>Мягкое начало и паузы</h1>
<p>Один дубль, без вклеек дыхания. Сравните, как начинается «А я» и затихает «рублей». Слушать подряд — <a href="onsets.wav">три начала</a> или <a href="ends.wav">три финала</a>.</p>
<section><div id="parts"><button>Весь рассказ</button> <button>Начало</button> <button>Финал</button> &nbsp;<label><input id="loop" type="checkbox"> Повтор</label></div>
<audio id="sound" controls preload="metadata" src="light.wav"></audio><b id="title">1А.1 · Плавнее</b></section>"""
for k,title,note in [('base','1А · Контроль','Версия из предыдущей пробы'),('light','1А.1 · Плавнее','Небольшое смягчение входов и окончаний'),('gentle','1А.2 · Мягче','Более заметное затухание, те же слова и темп')]:
 page+=f'<article><button data-name="{k}" data-last="10.395" data-first="4.49">{title}</button><small>{note}</small><a href="{k}.wav">WAV ↗</a></article>'
page+="""<h2>Что генерирует сам VoxCPM2</h2><p>Это отдельный опыт с другим голосовым образцом. Без RVC, монтажа и дополнительного обучения. У каждой записи собственный плеер.</p>"""
for k,title,note in [('prompt','Живой образец','Смех, вдох и повтор'),('plain','Обычный синтез','Только образец тембра'),('continuation','Продолжение','Образец и его расшифровка'),('repeat','Повтор в тексте','Продолжение с «я… я»'),('long1','Две фразы · продолжение','Повтор и многоточие'),('long2','Две фразы · образец','Тот же текст без режима продолжения'),('long3','Две фразы · описание','Добавлена просьба говорить мягко, с придыханием')]:
 x,s=sf.read(d/(k+'.wav'))
 assert np.isfinite(x).all() and abs(x).max()<1
 page+=f'<article><div>{title}<small style="display:block">{note} · {len(x)/s:.2f} с</small></div><audio controls preload="metadata" src="{k}.wav"></audio><a href="{k}.wav">WAV ↗</a></article>'
page+='<script>'+js+';for(const p of document.querySelectorAll("audio"))p.onplay=()=>{for(const q of document.querySelectorAll("audio"))if(q!==p)q.pause()};</script></html>'
for ref in re.findall(r'(?:src|href)="([^"]+)"',page):assert (d/ref).is_file()
subprocess.run(['node','--check','-'],input=page.split('<script>')[1].split('</script>')[0].encode(),check=True)
(d/'Listen.html').write_text(page,encoding='utf8')
