from soft_stats import *
import re,subprocess
d=base/'phrasing'
p=d/'Listen.html'
html=p.read_text(encoding='utf8')
start=html.split('<h2>Темп')[0]
extra='<h2>Темп до RVC</h2><p>«Подожди… Ты правда веришь, что я всё забыла? Посмотри на меня. Я помню». Три образца и два значения seed. В первом быстром дубле окончание скомкано, поэтому длительность не даёт точного измерения скорости речи.</p>'
for k,title in [('chat','Быстрая речь'),('slow','Размеренная речь'),('laugh','Речь со смехом')]:
 for seed in ['8325','8326']:
  file=k+seed+'.wav';w,s=sf.read(d/file)
  assert np.isfinite(w).all() and abs(w).max()<1
  extra+=f'<article><div>{title}<small style="display:block">Seed {seed} · {len(w)/s:.2f} с</small></div><audio controls preload="metadata" src="{file}"></audio><a href="{file}">WAV ↗</a></article>'
html=start.split('<h2>Что генерирует')[0]+extra+'<h2>Что генерирует'+html.split('<h2>Что генерирует')[1]
for link in re.findall(r'(?:src|href)="([^"]+)"',html):assert (d/link).is_file()
subprocess.run(['node','--check','-'],input=html.split('<script>')[1].split('</script>')[0].encode(),check=True)
p.write_text(html,encoding='utf8')
print(html.count('<audio'))
