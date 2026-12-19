// Standalone visual contact sheets. Local files only, no server or project access.
const fs=require('node:fs'),path=require('node:path')
const root=path.resolve(process.argv[2]),run=process.argv[3]||'ueD'
const {chromium}=require('node:module').createRequire(path.join(root,'src','package.json'))('playwright-core')
const plate=(title,kicker,note,files,foot,grid=3,height=390)=>`<!doctype html><html lang="ru"><meta charset="UTF-8"><title>${title}</title>
<style>
*{box-sizing:border-box} body{margin:0;background:#141819;color:#f5f2ea;font-family:"Segoe UI",sans-serif}main{width:1520px;margin:auto;padding:42px}
header{display:flex;justify-content:space-between;font-size:18px;letter-spacing:2px;color:#edbf7d;font-weight:600}
h1{font-size:48px;line-height:1.15;font-weight:600;margin:22px 0 10px;letter-spacing:-1px}
p{font-size:24px;color:#bdc6c7;margin:0 0 32px;line-height:1.35}
section{display:grid;grid-template-columns:repeat(${grid},1fr);gap:22px 13px}figure{margin:0;min-width:0;background:#222728;border-radius:6px;overflow:hidden}
img{display:block;width:100%;height:${height}px;object-fit:cover;background:#000}figcaption{font-size:22px;padding:12px 16px 15px;display:flex;gap:12px;align-items:baseline}b{color:#d8aa6d;font-weight:600;font-size:17px}
footer{padding-top:27px;font-size:20px;line-height:1.45;color:#cdd4d5}a{text-decoration:none;color:inherit}</style>
<main><header><span>СЕНЕШАЛЬ &nbsp; / &nbsp; HUMANOIT 01</span><span>${kicker}</span></header>
<h1>${title}</h1><p>${note}</p><section>
${files.map(([f,text,fit],i)=>`<figure><a href="${f}"><img style="object-fit:${fit||'cover'}" src="${f}"></a><figcaption><b>${String(i+1).padStart(2,'0')}</b>${text}</figcaption></figure>`).join('')}
</section><footer>${foot}</footer></main></html>`
async function main(){
 const b=await chromium.launch({executablePath:process.env.CHROME_EXE||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true})
 try{
 const p=await b.newPage({viewport:{width:1520,height:800}})
 const board=async(id,html)=>{
    const file=path.join(root,id+'.html')
    fs.writeFileSync(file,html)
    await p.goto(require('node:url').pathToFileURL(file).href)
    await p.evaluate(async()=>{await Promise.all([...document.images].map(x=>x.decode()));await document.fonts.ready})
    await p.screenshot({path:path.join(root,id+'.png'),fullPage:true})
    await p.setViewportSize({width:1520,height:800})
 }
 const ue=f=>'evidence/'+run+'/'+f+'.png'
 const shots=JSON.parse(fs.readFileSync(path.join(root,'evidence',run,'frames.json'),'utf8'))
 if(shots.length!==17||shots.filter(s=>s.name.startsWith('f')&&!s.groom.endsWith('CinderFit.CinderFit')).length)throw Error('wrong capture')
 const stages=[['ueD','CinderFit'],['ueI','CinderV2'],['ueJ','CinderV3']]
 for(const [id,groom] of stages){
   const list=JSON.parse(fs.readFileSync(path.join(root,'evidence',id,'frames.json'),'utf8'))
   if(list.length!==17||list.some((s,i)=>s.name!==shots[i].name||s.lod!==0||s.camera.some((v,j)=>Math.abs(v-shots[i].camera[j])>.01)||s.head.some((v,j)=>Math.abs(v-shots[i].head[j])>.001)||i>=2&&(!s.visible||!s.groom.endsWith(groom+'.'+groom))))throw Error('wrong pose '+id)
 }
 const fit=JSON.parse(fs.readFileSync(path.join(root,'logs','CinderV3.json'),'utf8'))
 if(fit.fibers.before.ears.curves!==1768||fit.fibers.after.all.curves||fit.guides.after.all.curves)throw Error('F6 measurements')
 const profiles=['После привязки корней','Широкий просвет','Итоговая укладка']
 await board('Fit',plate('Как пряди огибают уши Анны','UNREAL ENGINE 5.9  /  PLAY','Три укладки одного каре на голове Анны W. В каждом ряду совпадают поза, камера и свет.',
 ['side90','f02'].flatMap(f=>stages.map(([id],j)=>['evidence/'+id+'/'+f+'.png',profiles[j]])),
 'У первой версии 1 768 волосков пересекали поверхность в области ушей. Во второй и третьей таких пересечений на неподвижной голове не нашли. Справа над ухом меньше видна кожа. Физика прядей выключена.',3,410))
 const last=f=>'evidence/ueJ/'+f+'.png'
 await board('AnnaV3',plate('Анна W · каре с учётом формы ушей','UNREAL ENGINE 5.9  /  PLAY','12 000 волосков и 480 направляющих. Верхний ряд показывает смену причёски на одной и той же голове.',
 [['baseline','Исходная причёска'],['off','Контроль без волос'],['f00','Каре после укладки'],['f02','Поворот на 36°'],['f04','Поворот в другую сторону'],['side90','Профиль']].map(([f,t])=>[last(f),t]),
 'Временная примерка в копии проекта. Материал MI_Chestnut. В профиль остаётся тёмный просвет за ухом. Основная карта сохранена с исходной причёской Анны.',3,434))
 await board('MotionV3',plate('Поворот и наклон головы','АННА W  /  CINDERV3','Кадры в игре с остановкой в каждой позе. Ракурсы со спины и сбоку сняты второй серией.',
 [['f00','Прямо'],['f07','Наклон на 13°'],['f08','Обратный наклон на 10°'],['side-90','Второй профиль'],['side45','Три четверти'],['side160','Со спины']].map(([f,t])=>[last(f),t]),
 'Укладка для формы ушей F6, уровень детализации головы LOD0. Проверка не охватывает движение отдельных волосков или переключение уровней детализации.',3,434))
 await board('Anna',plate('Анна W · примерка каре','UNREAL ENGINE 5.9  /  PLAY','12 000 волосков и 480 направляющих. Один и тот же персонаж, свет и камера в первых трёх кадрах.',
 [['baseline','Исходная причёска Анны'],['off','Контроль без волос'],['f00','Каре из Humanoit'],['f02','Поворот на 36°'],['f04','Поворот на 36° в другую сторону'],['side90','Профиль']].map(([f,t])=>[ue(f),t]),
 'Отдельная копия Анны W. Использованы привязка Groom к голове и материал MI_Chestnut. Физика прядей отключена.<br>Для проверки стыков нажмите на кадр в HTML. Оригиналы сохранены в папке evidence/'+run+'.',3,434))
 await board('Motion',plate('Поворот и наклон головы','АННА W  /  ПРОВЕРКА ПРИВЯЗКИ','Кадры из игры после остановки в каждой позе. Ракурсы со спины и сбоку сняты второй серией.',
 [['f00','Исходное положение'],['f07','Наклон на 13°'],['f08','Обратный наклон на 10°'],['side-90','Второй профиль'],['side45','Три четверти'],['side160','Вид со спины']].map(([f,t])=>[ue(f),t]),'Проверяем расположение прядей на висках, у основания ушей, по линии щёк и вдоль шеи. Статические кадры не показывают инерцию волос.',3,434))
 const file='evidence/'
 await board('Studio',plate('От выкройки до драпировки','HUMANOIT 1.1  /  NeDO','Плиссированная юбка на стандартном манекене. Синий цвет показывает сжатие, тёплые оттенки — растяжение.',
 [['07-baked','После расчёта'],['skirt-strain-front','Ткань спереди'],['skirt-strain-back','Ткань сзади']].map(([f,t])=>[file+f+'.png',t,'contain']),
 'Расчёт на RTX 5070 Ti и CPU занял 4,27 с. Среднее смещение ткани составило 10,2 мм.<br>Максимальное растяжение спереди составляет 2,7%, сзади — около 30%. Карта указывает, где стоит проверить выкройку.',3,538))
 }finally{await b.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
