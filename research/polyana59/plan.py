from pathlib import Path
import collections as c, re, csv,json,os
root=Path('C:/Polyana')
out=Path(__file__).parent
rows=json.loads((out/'snapshot.json').read_text(encoding='utf8'))
m={p:(s,t) for p,s,t,a in rows}
assert len(m)==len(rows)
old='Unreal/Polyana/'
forest='Unreal/Forest59_1212/'
a='00/03_Codex/Anna_'
base=a+'C1/'
core={'UE59_F6','UE59_HairPhysics','UE59_Lips05'}
extra={'UE59_Nose','UE59_HairFringe','UE59_Portrait6','UE59_Lips04'}
blends=[json.loads(i) for i in (out/'blends.jsonl').read_text(encoding='utf8').splitlines()]
assert len(blends)==sum(p.endswith('.blend') for p in m) and not any('error' in b for b in blends)
def pick(p):
 parts=p.split('/')
 name=parts[-1]
 ext=Path(name).suffix.lower()
 code=ext in {'.py','.ps1','.md','.bat','.cmd','.ini','.csv','.json','.txt','.js','.html','.yaml','.yml','.toml','.mjs','.cpp','.h','.cs'}
 if p.startswith(a+'Voice/env/') or p.startswith(a+'Applio/env/'):return 3,'Среды голоса'
 if p.startswith((a+'Voice/models/',a+'Applio/rvc/models/',a+'Voice/cache/',a+'Voice/experiments/Pilot01/weights/')):return 3,'Загрузки и кэш голоса'
 if p.startswith(('Renders/','Export/_preview/')):return 0,'Кадры и предпросмотры'
 if p.startswith('Export/_video/'):
  if name in ['Polyana_Roll1_final.mp4','Polyana_Roll1_master.mov','GF_Flight_final_1080_45deg.mp4']:return 2,'Финальные видео'
  return 0,'Прочие видео и кадры'
 if p.startswith(('Harness/_repo/','Tools/Seneschal/.venv/','Tools/Seneschal/node_modules/')):return 1,'Средства разработки'
 if set(parts)&{'__pycache__','Intermediate','DerivedDataCache','.ruff_cache','.pytest_cache'} or ext in {'.log','.pyc','.tmp','.blend1','.blend2','.bak'}:return 0,'Автоматические файлы'
 if p.startswith(old):
  if p.startswith(old+'Saved/scripts/') and code:return 1,'Скрипты 5.8 по прежнему пути'
  if p==old+'Polyana.uproject':return 1,'Маркер для сверки старых путей'
  return 0,'Архив 5.8'
 if 'Saved' in parts and 'Scripts' not in parts:return 0,'Служебное UE'
 if p.startswith(forest):return 1,'Лес и Полянка 5.9'
 if p.startswith('Unreal/'):return 0,'Отдельный полигон травы'
 if p.startswith('Export/'):return 1,'Экспорт исходников и аудио'
 if p.startswith(base+'UE'):
  project=parts[3]
  if project in core:return 1,'Анна 3 проекта UE'
  if project in extra:return 2,'Анна 4 контрольных проекта'
  return 0,'Прочие опыты UE Анны'
 if p.startswith(base):
  if p.startswith(base+'cache/'):
   if ext=='.png' and not (name.startswith('T_') or 'mask' in name.lower()):return 0,'Кадры опытов Анны'
   if ext in {'.mp4','.jpg','.exr'} or '/failed_' in p:return 0,'Кадры опытов Анны'
  return 1,'Анна исходники и расчёты'
 if p.startswith(a+'Hair/11/base/') and ext=='.blend':return 2,'Волосы и губы'
 if p.startswith(a+'Hair/'):
  if code or ext in {'.abc','.npz','.npy','.bin','.fbx','.obj'}:return 1,'Волосы и губы'
  if ext=='.blend' and name in {'Anna_Hair_05_F6.blend','Anna_F6_11_Fringe.blend','Anna_F6_07_E.blend'} and len(parts)==5:return 1,'Волосы и губы'
  if ext in {'.png','.jpg'} and ('mask' in name.lower() or name.startswith('T_')):return 1,'Волосы и губы'
  return 0,'Кадры и пробы волос'
 if p.startswith(a+'Lips/'):
  if code or ext in {'.wav','.npy','.npz','.abc','.bin'} or name in {'Anna_K_Gaze.mp4','Anna_Original.mp4','Anna_Voice.mp4','Anna_6s.mp4'}:return 1,'Волосы и губы'
  return 0,'Пробы липсинка'
 if p.startswith(a+'Voice/'):
  if p.startswith((a+'Voice/Pilot01_inputs/',a+'Voice/experiments/')):return 2,'Материалы обучения голоса'
  return 1,'Голос и готовые веса'
 if p.startswith(a+'Applio/'):
  if p.startswith(a+'Applio/logs/') and not (name in {'Anna01.index','Anna01_10e_580s.pth','Anna01_5e_290s.pth'} or code):return 2,'Материалы обучения голоса'
  return 1,'Голос и готовые веса'
 if p.startswith(('00/','Anna_hair_ref/')):return 1,'Оригиналы и материалы Анны'
 if p.startswith(('Blender/star/anim_test/','Blender/star/outputs/')) and ext in {'.png','.jpg','.mp4'}:return 0,'Кадры и предпросмотры'
 if p.startswith('Blender/'):
  if p.startswith(('Blender/_bak/','Blender/star/anim_frames/','Blender/star/jump_frames/')):return 0,'Версии и кадры Blender'
  if p.startswith('Blender/_ref/anna/'):
   if any(x in p for x in ('/astra8k_check/','/upscale_test/','/Anna_8K_closeups/')):return 0,'Пробы текстур'
   return 2,'Библиотека референсов Анны'
  if ext=='.blend' and (re.fullmatch(r'anna_head_max_v(?!9\b|19\b)\d+\.blend',name) or name in {'_work_eyes_cut.blend','frog_v1.blend','frog_v2.blend','frog_v3.blend','frog_v4_test.blend'}):return 0,'Версии и кадры Blender'
  return 1,'Сцены и исходники Blender'
 if p.startswith('_work/'):
  if ('/backup' not in p.lower() and '/Host/' not in p and (ext in {'.abc','.npz','.blend','.py','.ps1','.md','.cpp','.h'} or name=='mesh.npz')):return 1,'Исходники локальных опытов'
  return 0,'Рабочие прогоны'
 if p.startswith('Tools/'):
  if p.startswith(('Tools/_share/','Tools/rustdesk/')) or name in {'sample.obj','second.obj','plan.json','saved-hashes.json'}:return 0,'Разовые утилиты и пробы'
  return 1,'Средства разработки'
 if p.startswith('Harness/'):
  if p.startswith('Harness/_work/') and not code:return 0,'Черновики Harness'
  return 1,'Память и навыки'
 if p=='AGENTS.md' or name.startswith('anna_'):return 1,'Память и навыки'
 return 0,'Прочий архив'
choices={p:pick(p) for p in m}
mapping={p.casefold():p for p in m}
external=[]
for b in blends:
 level=choices[b['file']][0]
 if not level:continue
 for x in b['paths']:
  path=Path(x)
  if path.is_relative_to(root):
   q=mapping.get(path.relative_to(root).as_posix().casefold())
   if q and (not choices[q][0] or choices[q][0]>level):choices[q]=(level,'Зависимости Blender')
  else:q=None
  external.append([b['file'],x,'список' if q else 'вне папки' if path.is_file() else 'проверить'])
for level in range(4):
 z=c.Counter();n=0
 for p,(i,k) in choices.items():
  if i==level:z[k]+=m[p][0];n+=1
 print(level,n,round(sum(z.values())/2**30,3),[(k,round(v/2**30,3)) for k,v in z.most_common() if v>1e6])
for level in range(1,4):
 sel=[p for p,(i,k) in choices.items() if 0<i<=level]
 print('ABC'[level-1],len(sel),round(sum(m[p][0] for p in sel)/2**30,3),sum(p.endswith('.blend') for p in sel))
print('blender',len(external),c.Counter(x[2] for x in external))

def csvfile(name,header,rows):
 with (out/name).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(header);w.writerows(rows)
groups=c.defaultdict(list)
for p,(level,k) in choices.items():groups[level,k].append(p)
csvfile('groups.csv',['С какого варианта','Назначение','Файлов','ГиБ'],[('–ABC'[i],k,len(paths),round(sum(m[p][0] for p in paths)/2**30,4)) for (i,k),paths in sorted(groups.items())])
csvfile('blender-paths.csv',['Сцена','Ссылка из Blender','Состояние'],external)
for i in [1,2,3]:
 paths=[p for p,(lvl,k) in choices.items() if 0<lvl<=i]
 assert not any('/Intermediate/' in p or '/DerivedDataCache/' in p or p.startswith(('Renders/','Export/_preview/','Unreal/Polyana/Content/')) for p in paths)
 assert all(p in paths for p in [old+'Saved/scripts/gf_tick.py',old+'Saved/scripts/gf_sw_bucket.py',old+'Saved/scripts/gf_sw_bottom.py',forest+'Saved/Scripts/gf_pcg_cover.py',forest+'Plugins/ForestFire/Binaries/Win64/UnrealEditor-ForestFire.dll',a+'Hair/05/Anna_Hair_05_F6.blend',a+'Hair/11/Anna_F6_11_Fringe.blend',a+'Applio/Anna01/softness/both.wav',base+'UE59_Lips05/Content/Anna/Lips/Gaze_Anim.uasset','_work/Bucket59_1312/bake01/GC_BucketImpact.abc'])
 assert len([p for p in paths if p.startswith(forest+'Content/__ExternalActors__/')])==1726
 assert len([p for p in paths if p.startswith(forest+'Content/') and p.endswith('.umap')])==7
 assert len([p for p in paths if p.startswith('Tools/Seneschal/lab/Plugins/PCGExtendedToolkit/Binaries/Win64/') and p.endswith('.dll')])==40
 assert len(paths)==len(set(p.lower() for p in paths))
 csvfile('ABC'[i-1]+'.csv',['Относительный путь','Байт','Время Unix','Назначение'],((p,*m[p],choices[p][1]) for p in sorted(paths)))
refs=[]
for p in m:
 if choices[p][0] not in (1,2) or not p.endswith(('.py','.ps1','.cpp','.ini','.cmd','.bat')) or any(x in p for x in ('/.git/','/.venv/','/env/','/node_modules/','/_repo/','/PCGExtendedToolkit/')) or m[p][0]>2e6:continue
 txt=(root/p).read_text(encoding="utf-8-sig",errors='ignore').replace('\\','/')
 for i,line in enumerate(txt.splitlines(),1):
  for dest in re.findall(r'(?i)C:/+Polyana/+((?:Unreal/Polyana|Unreal/Forest59_1212|00/03_Codex/Anna_[\w]+|Export/_preview|_work|Renders|Export|Blender|Tools|Harness)(?:/[\w.-]+){0,2})',line):
   refs.append((p,i,dest))
csvfile('script-paths.csv',['Скрипт или настройка','Строка','Начало пути от Polyana'],refs)
print('absolute references',len(refs),len(set(k[0] for k in refs)))
print('scripts',len([p for p in m if p.startswith(old+'Saved/scripts/') and choices[p][0] and p.endswith('.py')]))
