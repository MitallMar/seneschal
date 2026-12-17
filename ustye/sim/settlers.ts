import type { Person, Site, State, Tale } from './types'
import { pocket } from './wallets'
import { book, lit, mood, onBooks, party, remember, rep } from './core'
import { places } from './shops'
import { work } from './town'

interface PromiseOfHome {
  name:string
  site:Site
  goal:string
  need:number
  value:(s:State,p:Person,tales:Tale[])=>number
  line:string
}
const different=(t:Tale[])=>new Set(t.map(v=>v.route)).size
const target=(name:string,site:Site,goal:string,need:number,fn:PromiseOfHome['value'],line:string):PromiseOfHome=>
  ({name,site,goal,need,value:fn,line})
// Each aim refers to actual entries in the chronicle, not to an arbitrary dice roll.
export const wishes:Record<number,PromiseOfHome>={
  0:target('Один пойдёт за двоих','yard','Вести три удачных выхода',3,
    (_,p,x)=>x.filter(v=>v.lead===p.id).length,
    '«Прежде я думал, кто из них выдержит. Теперь думаю, кому первому доверить вести». У колодца появился учебный подъём.'),
  1:target('Вписать своё имя в свод','office','Вернуться с трёх разных участков',3,(_,__,x)=>different(x),
    'Между страницами отцовского свода вшили тетрадь. У всех новых чертежей одна подпись.'),
  2:target('Второй огонь','clinic','Два удачных выхода после болезни',2,(_,__,x)=>x.length,
    'Милен принёс лекарю второй фонарь. Отдал с условием, что сам пойдёт с ним, если кого-нибудь придётся искать.'),
  3:target('Крючья для левшей','forge','Два раза выйти с крючьями',2,(_,__,x)=>x.filter(v=>v.tools.includes('rope')).length,
    'Брегда долго смотрела, как Тахра вяжет узел левой рукой. К вечеру у горна лежал новый образец.'),
  4:target('Дойти с запада','lab','Увидеть Белую дверь',1,(_,__,x)=>Number(x.some(v=>v.route===7)),
    'Дирр принёс склянку озёрной воды с другого берега. Лотис ещё не знал, что она поднимается по стеклу.'),
  5:target('Четыре саженца','homes','Заработать и отложить 90 монет',90,(_,p)=>p.money,
    'На снегу четыре темнеющие лунки. {имя} говорит, что это не столбы под навес, а будущие яблони.'),
  10:target('Баня на сваях','bath','Дважды вернуться с мокрых ходов',2,
    (_,__,x)=>x.filter(t=>['rise','lost','dew'].includes(t.result.climate)).length,
    '{имя} пригнал к пристани старую лодку. Вымыл её дочиста и отвёл под купель.'),
  11:target('Первый выпуск','clinic','Вернуться из похода вместе с Миленом',1,
    (_,__,x)=>Number(x.some(t=>t.people.includes(2))),
    'Первый урок прошёл на крыльце. Мелита раздала тряпки. «Перевязывать тёмной ночью будете. Глаза закройте».'),
  12:target('Шлем впору','forge','Получить личное снаряжение III',3,(_,p)=>p.craft,
    'Старый котёл всё-таки пригодился. В него Ормак поставил срезанные у заставы ветки с рябиной.'),
  13:target('Новая тропа','loom','Побывать в двух разведках',2,(_,__,x)=>x.filter(t=>t.order==='seek').length,
    '{имя} показала Тилле, как завязывать цветные нити вместо узлов. Читать такую карту можно и на ощупь.'),
  14:target('Кладка без долга','inn','Заработать свободу тремя выплатами',3,(_,p)=>3-p.debt,
    'Первый камень в своей печи Хардек уложил без помощников. Второй понесли вместе.'),
  16:target('Четыре кольца','homes','Два успеха не менее чем вчетвером с IV или глубже',2,
    (_,__,x)=>x.filter(t=>t.route>=4&&t.people.length>=4).length,
    'Хелва сняла с пояса четыре кольца. Теперь на них по ключу от комнаты у восточного окна.'),
  17:target('Подслушать ход','office','Два успеха на разных ярусах с IV и глубже',2,
    (_,__,x)=>new Set(x.filter(t=>t.route>=4).map(t=>[4,5,5,6][t.route-4])).size,
    'В архиве появился лист без единой буквы. {имя} стучит ногтем по прорезям и слушает.'),
  18:target('К зиме снять латы','yard','Принести товар трижды вместе с отрядом',3,
    (_,__,x)=>x.filter(t=>t.gross>0).length,
    'Бертил прибил к стене учебного двора щит. «С весны я занимать у вас постель не стану. А днём ещё увидимся».'),
  19:target('Медный орех','lab','Взять образец в Саду или на V–VI',1,
    (_,__,x)=>Number(x.some(t=>t.route===2||t.route>=5)),
    'Под лампой {имя} расколола орех. Одну половинку отложила себе. Вторую доверила Лотису.'),
  24:target('Подвесные мостки','loom','Побывать на Сводах и у Белой двери',2,
    (_,__,x)=>different(x.filter(t=>t.route===4||t.route===7)),
    '{имя} протянула над воротами первый сигнальный шнур и ходит теперь, задрав голову.'),
  25:target('Лёгкая сталь','forge','Два успешных выхода на IV или глубже',2,
    (_,__,x)=>x.filter(t=>t.route>=4).length,
    '{имя} отдал Брегде на пробу одну пластину. За ночь стало слышно, как у проклятой калитки зазвенели новые петли.'),
  26:target('Тихий припев','lab','Успешно сходить с настоем тишины',1,
    (_,__,x)=>Number(x.some(t=>t.tools.includes('tea'))),
    '{имя} вычеркнул из песни два лишних куплета. Лотис сразу понял, каких трав больше не надо сушить.'),
  27:target('Уцелевшие строки','office','Вернуться с разведки на IV или глубже',1,
    (_,__,x)=>Number(x.some(t=>t.route>=4&&t.order==='seek')),
    'На древней табличке значилось, кто сколько должен. {имя} уверена, что разгадала название одного города.'),
  28:target('Сруб с воды','homes','Два возвращения с товаром',2,(_,__,x)=>x.length,
    'Плот разобрали. Морозным утром {имя} водит ладонью по первой стене.'),
  29:target('Новая купель','bath','Успешный выход у воды',1,
    (_,__,x)=>Number(x.some(t=>['rise','lost','dew'].includes(t.result.climate))),
    '{имя} вбил в берег два кола. Потом минут десять спорил с лодочником, где кончается баня и начинается река.'),
  30:target('Бирюза в ракушке','clinic','Принести товар с III или глубже',1,
    (_,__,x)=>Number(x.some(t=>t.route>=2)),
    '{имя} разложила в ракушки порошки и записала для лекарей меру каждого.')
}
export const capital=12
export const contribution=4
export const resident=(p:Person)=>!!p.stake&&['hired','camp','retired'].includes(p.status)
export const residents=(s:State)=>s.folks.filter(resident)
export const founders=(s:State,id:Site)=>s.folks.filter(p=>p.stake?.site===id)
export function aim(s:State,p:Person){
  const wanted=wishes[p.id]
  const x=s.tales.filter(t=>t.people.includes(p.id)&&(t.result.kind==='safe'||t.result.kind==='touch'))
  const n=p.stake?wanted.need:Math.min(wanted.need,wanted.value(s,p,x))
  const ready=n>=wanted.need
  const site=wanted.site
  const atHome=lit(s,site)>0
  const problem=!ready?wanted.goal:!atHome?'Нужно открыть · '+places[site].n:
    p.money<capital+3?'Нужно накопить '+(capital+3)+' мон.':p.injured?'После выписки':'Готово к расчёту'
  return {wanted,n,ready,site,atHome,problem}
}
export function settleIn(s:State){
  for(const p of onBooks(s)){
    const g=party(s,p.id)
    if(p.stake||p.injured||p.money<capital+3||g?.active||g?.missing)continue
    const a=aim(s,p)
    if(!a.ready||!a.atHome)continue
    p.stake={site:a.site,turn:s.t,amount:capital}
    pocket(s,p,-capital,'stake')
    p.wait=Math.max(0,p.wait-1)
    mood(p,6)
    rep(s,'locals',2)
    const capped=lit(s,a.site)>=5
    work(s,a.site,contribution,capital)
    const line=places[a.site].n+' · личный вклад '+capital+' мон.'+(capped?'':' Опыт +'+contribution+'.')+
      ' Вклад помогает удержать человека в стане.'
    remember(s,p,homeStory(s,p.id)+' '+line)
    book(s,'people','story',s.names[p.id]+' · '+a.wanted.name,homeStory(s,p.id)+' '+line,'hero.'+p.id)
  }
}
export const homeStory=(s:State,id:number)=>wishes[id].line.replaceAll('{имя}',s.names[id])
