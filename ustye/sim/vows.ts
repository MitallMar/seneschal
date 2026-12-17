import type { Axis, Good, Journey, State, Tale, Vow, VowKind } from './types'
import { activeFolk, book, idle, meeting, meetLeft, merit, mood, party, person,
  practice, remember, rep, requireThat, shortDate } from './core'
import { turns } from './data'
import { atlas, siteName } from './maze'

// A conversation grows from a real expedition. Its witness and the proposed
// second leader are pinned when the master shakes hands, even if the team splits.
type Voice=[VowKind,string,string]
export const voices:Record<number,Voice>={
  0:['guide','Я отвернусь, а за мной всё равно сворачивают. Пусть в следующий раз кто-нибудь другой берёт первый конец.',
    'Всю дорогу молчал. На обратном пути даже задремать успел. Есть кому доверить верёвку.'],
  1:['scout','На отцовском листе три ступени. У меня сапоги промокли по колено на второй. Дайте мне день на обмеры.',
    'Вот она, третья. Теперь её красными чернилами видно с другого конца стола.'],
  2:['seal','Отцу я написал, что всё прошло. А на спуске опять слышу, как он идёт за мной по лестнице. Достанете смолу?',
    'Впервые слышал только свои шаги. Утром сам пойду на почту.'],
  3:['rope','Ладонью чувствую, где жила надорвана. На третьем ярусе за двоих держать. Выдайте трос с крючьями.',
    'Смотрите. Всего одна зарубка на крюке. А здесь могла быть моя рука.'],
  4:['deep','Однажды я пришёл к горе с востока. К западу тянуло дымом. Пустите снова ниже Сводов.',
    'Там на стене мой знак. Теперь я знаю, с какой стороны искать дверь.'],
  5:['silver','Матери везут саженцы. Пока купец ждёт расчёта, корни перемёрзнут. Дадите серебром прямо у весов?',
    'Высадили целый ряд. У матери теперь руки в земле по локоть.'],
  10:['silver','За медь из устья дают хорошее дерево. А дощечки с гильдейской печатью лесопильщик жечь устал.',
    'Первая балка уже у воды. Сестра на ней вырезала наши имена.'],
  11:['seal','У меня кончились печати. Обещайте, что дальше Колеса я смогу дышать вместе со всеми.',
    'Сегодня хватило и замыкающему. Он вчера даже к еде не притронулся, а сейчас за троих уплетает.'],
  12:['blade','Большой шлем мне здесь ещё долго будут мерить. Возьмите лучше длинный клинок. Я смогу прикрыть проход один.',
    'Плечом дал в щит, клинок под локоть. И впятером бы там не прошли.'],
  13:['scout','У меня есть тропа для пустых рук. Дадите людей пройти по ней с углём и бумагой?',
    'Вот лист. На обороте есть ещё один ход. Его попрошу пока при себе оставить.'],
  14:['silver','Я хочу сам видеть, как с каждой доли снимают мою зарубку. Платите при людях, у весов.',
    'Мне всегда казалось, что деньги через пальцы утекают. А сегодня я каждую монету пересчитал.'],
  16:['light','Слишком много колец на моём ремне. Дайте раз сходить к Сводам налегке, пока новички привыкают к воде.',
    'Вернулись засветло. Старый ремень опять застегнулся на ту же дырку.'],
  17:['scout','Шум да грохот. По такому своду я слеп. Дайте выйти в разведку на третий, записать течение.',
    'Снизу ровно через семь ударов приходит отзвук. Могу вести в темноте.'],
  18:['light','Я бы ещё разок дошёл до Сводов. Если идти порожняком, по дороге успею показать, как ставить щит.',
    'Хелва смотрит, как я без её помощи на крыльцо взбежал. Придётся показывать второй раз.'],
  19:['garden','Мох из Мшистого сада поднимается дыбом возле ореха. Мне нужен живой образец. Отправьте меня к нему.',
    'Всю ночь шуршал у окошка. Под утро на мху выступила роса. Дома он тоже живёт.'],
  24:['rope','На мачте у меня всегда был второй конец. Будет ли на третьем ярусе трос с крючьями?',
    'Запас протянули на обратном пути. Парень шёл по нему и пел на весь ход.'],
  25:['blade','Мне хватит одного хорошего клинка караула. У третьего яруса проверим, чего стоит ваша сталь.',
    'Щербинку я кузнецу показал. Он чуть про обед не забыл. Ещё бы вернуться сюда через год.'],
  26:['tea','Ученики выпивают настой ещё у котла. Дайте флягу в дорогу. Посмотрим, споют ли на третьем ярусе.',
    'Пели ужасно. Слова помнят все до единого. Запишите рецепт.'],
  27:['scout','У покойников плохой почерк. Выдайте подорожную на разведку, вернусь с образцом моего собственного.',
    'Берегите эту копию. Подлинник завтра повезут в уезд доказывать, что я ещё хожу по земле.'],
  28:['silver','Доски от плота сырые. Плотник берётся высушить за неделю. Пойдёт за серебро на месте.',
    'Плотник оставил одну доску над порогом. По ней нам всё время мерещится бегущая вода.'],
  29:['silver','Вы серебро у весов дадите? Хочу узнать, как кругляш выглядит, пока илом не зарос.',
    'Одну монету утопил у сваи. На случай, если зимой опять потянет в реку.'],
  30:['garden','Ищу на берегу мох из старых ходов. Возьмите меня в Мшистый сад, я хоть узнаю, какого он цвета.',
    'Он у нас прямо под мостками. Когда на него глядишь сверху, всегда кажется чёрным.']
}
export const requestsByKind:Record<VowKind,{name:string;axis:Axis;goal:string;good?:Good}>={
  guide:{name:'Первый конец',axis:2,goal:'Вместе пройти II ярус или глубже. Ведёт '},
  scout:{name:'Точная копия',axis:0,goal:'Успешная разведка на III ярусе или глубже.'},
  seal:{name:'Тишина под смолой',axis:1,goal:'Вернуться с III яруса или глубже со смоляной печатью в снаряжении отряда.',good:'seal'},
  rope:{name:'Вторая верёвка',axis:2,goal:'Сходить на III ярус или глубже с крючьями и тросом.',good:'rope'},
  blade:{name:'Держать проход',axis:1,goal:'Сходить на III ярус или глубже с клинком караула.',good:'iron'},
  tea:{name:'Песня в дорогу',axis:1,goal:'Взять в поход на III ярус или глубже настой тишины.',good:'tea'},
  garden:{name:'Живой мох',axis:1,goal:'Вернуться с добычей из Мшистого сада на III ярусе.'},
  deep:{name:'С той стороны',axis:0,goal:'Вернуться с V или VI яруса. Выход занимает две декады.'},
  silver:{name:'Серебро в ладони',axis:2,goal:'В день возврата с любого яруса платить у весов сразу серебром.'},
  light:{name:'Без лишнего веса',axis:2,goal:'Сходить на IV ярус или глубже в режиме «Налегке».'}
}
export const vowTitle=(v:Vow)=>requestsByKind[v.kind].name
export const vowTask=(s:State,v:Vow)=>requestsByKind[v.kind].goal+(v.kind==='guide'?s.names[v.other]+'.':'')
export const vowAt=(s:State,id:number)=>s.vows.find(x=>x.who===id)
export const openWord=(s:State)=>s.vows.find(x=>!x.result)
export function offerWord(s:State,who:number):Vow|undefined{
  const p=person(s,who),g=party(s,who)
  if(s.end||s.t===0||s.t>=turns-1||!p||!g||!idle(g)||p.status!=='hired'||p.injured||!p.tours||vowAt(s,who))return
  let origin=s.tales.length-1
  while(origin>=0&&(!s.tales[origin].people.includes(who)||s.tales[origin].result.kind==='lost'))origin--
  if(origin<0)return
  const [kind]=voices[who]
  let other=-1
  if(kind==='guide'){
    const junior=activeFolk(s,g).filter(x=>x.id!==who&&x.level<=p.level)
      .sort((a,b)=>a.level-b.level||a.xp-b.xp||a.id-b.id)[0]
    if(g.type!=='house'||!junior)return
    other=junior.id
  }
  if(kind==='deep'&&!s.routes.some(x=>x.reveal&&atlas[x.id].tier>=5))return
  if(kind==='light'&&!s.routes[4].reveal)return
  if(kind==='garden'&&!s.routes[2].reveal)return
  if(kind!=='silver'&&kind!=='guide'&&!s.routes.some(x=>x.reveal&&atlas[x.id].tier>=3))return
  return {who,kind,other,origin,start:s.t,due:s.t+1,result:''}
}
export function requestsForWord(s:State){
  return s.folks.map(p=>offerWord(s,p.id)).filter((v):v is Vow=>!!v)
}
export function wordStop(s:State){
  if(openWord(s))return 'Сначала исполните данное слово.'
  if(s.vows.some(x=>Math.floor(x.start/3)===Math.floor(s.t/3)))return 'Одно обещание в месяц.'
  if(meetLeft(s)<1)return 'На эту декаду нет свободной встречи.'
  return ''
}
export function vow(s:State,id:number){
  const v=offerWord(s,id)
  requireThat(v,'Для разговора нужен вернувшийся искатель, подходящая дорога и две декады до ледостава.')
  const reason=wordStop(s)
  requireThat(!reason,reason)
  meeting(s)
  s.vows.push(v)
  const text=vowTask(s,v)+' Срок до '+shortDate(v.due)+' включительно.'
  remember(s,person(s,id),'Старшина даёт слово. '+text)
  book(s,'people','story',s.names[id]+' · '+vowTitle(v),text,'vow.'+id)
}

// The same test drives the hint before dispatch and the actual ledger after it.
// A long journey can still be paid on its day of return.
export function vowBarrier(s:State,v:Vow,j:Journey|Tale){
  const leaving='members' in j
  const ids=leaving?j.members:j.people
  if(!ids.includes(v.who))return 'В составе выхода нет того, кому дали слово.'
  const date=leaving?j.due:j.turn,begin=leaving?j.turn:j.begun
  if(begin<v.start)return 'Уговор заключён позже отправления.'
  if(date>v.due)return 'Вернутся позже срока.'
  const depth=atlas[j.route].tier
  if(v.kind==='guide'){
    if(j.lead!==v.other||!ids.includes(v.other))return 'Назначьте ведущим · '+s.names[v.other]+'.'
    if(depth<2)return 'Нужен как минимум II ярус.'
  }else if(v.kind==='silver'){
    if(date===s.t&&s.policy!=='now')return 'Смените расчёт у весов на «Сразу серебром».'
  }else{
    if(depth<3)return 'Нужен хотя бы III ярус.'
    if(v.kind==='scout'&&j.order!=='seek')return 'Нужна разведка.'
    if(v.kind==='deep'&&depth<5)return 'Пока слишком близко к входу.'
    if(v.kind==='light'&&(j.order!=='light'||depth<4))return 'Нужен выход налегке, начиная со Сводов.'
    if(v.kind==='garden'&&j.route!==2)return 'Цель в Мшистом саду.'
    const good=requestsByKind[v.kind].good
    if(good&&!(leaving?j.supply:j.tools).includes(good))return 'Нужный предмет не выдан отряду.'
  }
  if(!leaving&&(!['safe','touch'].includes(j.result.kind)||!j.gross))return 'Не удалось вернуться с добычей и выполнить цель.'
  return ''
}
export function weighWords(s:State,after=false){
  const v=openWord(s)
  if(!v)return
  const p=person(s,v.who)
  const proof=s.tales.findIndex(t=>t.turn===s.t&&!vowBarrier(s,v,t))
  const gone=['dead','left','retired'].includes(p.status)
  const name=s.names[v.who]
  if(proof>=0){
    v.proof=proof
    v.result='kept'
    v.answer=voices[v.who][2]
    mood(p,10)
    if(v.kind==='guide')practice(s,[v.who,v.other],2)
    merit(s,3,'letters')
    rep(s,'free',3)
    book(s,'people','up',name+' · слово сдержано',siteName(s.tales[proof].route)+'. «'+v.answer+'»','vow.'+v.who)
  }else if(p.status==='dead'||p.status==='retired'||(after&&s.end)){
    v.result='void'
    v.answer=p.status==='dead'?'В книге осталась закладка на этой странице.':p.status==='retired'?'Уговор снят при уходе на покой.':'Срок грамоты кончился раньше срока обещания.'
    book(s,'people','note',name+' · уговор снят',v.answer,'vow.'+v.who)
  }else if(gone||s.t>=v.due){
    v.result='broken'
    v.answer=gone?'Разошлись до исполнения уговора.':(s.tales.filter(t=>t.begun>=v.start&&t.people.includes(v.who)).length?
      'В срок ни один выход не подошёл под уговор.':'Так и не случилось выйти и вернуться в срок.')
    mood(p,-20)
    rep(s,'free',-5)
    book(s,'people','down',name+' · слово нарушено',v.answer+' Настроение −20. Доверие искателей −5.','vow.'+v.who)
  }else return
  v.decided=s.t
  remember(s,p,v.result==='kept'?'Старшина держит слово. '+v.answer:v.result==='broken'?'На это слово больше не положусь. '+v.answer:v.answer)
}
export function refusing(s:State,j:Journey){
  const v=j.order==='press'&&s.vows.find(x=>x.result==='broken'&&j.members.includes(x.who))
  return v?s.names[v.who]+' помнит нарушенное слово. «До отказа» больше не пойдёт.':''
}
export function rewarded(s:State,ids:number[]){
  const result:{who:number;axis:Axis}[]=[]
  for(const v of s.vows)if(v.result==='kept'&&ids.includes(v.who)){
    const axis=requestsByKind[v.kind].axis
    if(!result.some(x=>x.axis===axis))result.push({who:v.who,axis})
  }
  return result
}
