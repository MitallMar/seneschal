import type { State } from './types'
import { levels } from './data'
import { crews, has, onBooks, opened, person, signed, team } from './core'
import { atlas } from './maze'
import { roadClaims } from './city'
import { completed } from './forecast'
import { places } from './shops'

export function legacy(s:State){
  const {keys,proof}=roadClaims(s)
  const pair=keys===2?{a:proof[0].x,b:proof[1].x}:null
  const won=s.end==='won'
  const alive=onBooks(s)
  const best=opened(s).sort((a,b)=>b.level-a.level||b.jobs-a.jobs)[0]
  const x=person(s,2),former=person(s,14)
  const seasoned=alive.filter(p=>p.highest>=4)
  const working=crews(s).filter(a=>a.members.length>=2)
  const reliable=signed(s)
  const deep=s.tales.filter(x=>x.route===7&&completed(x.result))
  const hero=alive.sort((a,b)=>b.highest-a.highest||b.tours-a.tours||b.level-a.level)[0]
  const road=pair?
    '«'+team(s,pair.a.team).name+'» и «'+team(s,pair.b.team).name+'» принесли товар из одного места — '+atlas[pair.a.route].name+
      '. У них разные люди и один проверенный путь. Утром у печи повесят две связки ключей.':
    keys?'Дорогу вниз помнят. Но один и тот же промысел на IV ярусе или глубже ещё не освоили два независимых отряда. Смены к зиме нет.':
      'Ближние жилы кормят стан. Нынешние постояльцы пока не умеют регулярно возвращаться с IV яруса или глубже.'
  const hearth=won?
    pair?'Мать выкладывает на стол два новых ключа. «Большой оставь себе. Остальные раздай тем, кому завтра открывать».':
      'Откупщик велит заложить сани. Мать забирает со стола тяжёлый ключ и вешает обратно на гвоздь у печи.':
    pair?'Писарь откупщика пересчитывает подсвечники. За дверью ждут двое старших. Они предлагают вам долю в собственном обозе.':
      'На ларях легли чужие печати. Мать отдала ключи и забрала из сеней мерную доску с зарубками вашего роста.'
  const future=won?'Двор и дорога остаются у семьи. Сезон принят в счёт первого года. Впереди десять лет грамоты и семь годовых отметок до постоянного права на землю.':
    'Дом и сухая дорога переходят откупщику. На этом ваше поручительство закрыто.'
  const portraits:{id:number;text:string}[]=[]
  if(x.status==='dead')portraits.push({id:2,text:'Отец Милена забрал его мешок. Книга осталась лежать там, где он её оставил.'})
  else if(x.status==='left')portraits.push({id:2,text:'Милен уехал. На крыльце осталось кольцо для его печати.'})
  else portraits.push({id:2,text:(has(s,'milen')==='home'&&s.t>=4?'Лист, который Милен спас у печи, положили в начало свода. ':
    has(s,'milen')==='school'?'Милен сам пишет отцу о столичной школе. ':'Милен держит первую страницу новой книги.')+
    ' Выходов за осень · '+x.tours+'. Ступень '+levels[x.level]+'.'})
  if(hero&&hero.id!==2&&hero.tours)portraits.push({id:hero.id,text:s.names[hero.id]+' · '+hero.tours+' вых. за осень. '+
    (hero.highest?'На полях карты лежит отметка «'+levels[hero.highest]+'».':'Большого промысла пока не вышло.')+
    (hero.wait?' Зимовка ещё под вопросом.':'')})
  if(former.status==='hired'&&!former.debt)portraits.push({id:14,text:'Хардек разорвал расписку. В эту зиму он остаётся здесь по своей воле.'})
  if(person(s,18).status==='retired')portraits.push({id:18,text:has(s,'bert')==='teach'?
    'Латы Бертила висят у двери учебного двора. Он всё ещё встаёт до света. Теперь ему к первому ученику.':
    'У шахты дежурит Бертил. Хелва вернула ему щит и велела пристроить у колодца вместо колокола.'})
  else if(has(s,'bert')==='winter'&&person(s,18).status==='hired')portraits.push({id:18,text:'Бертил вышел из последнего строя. «Хелва, ты помнишь наш уговор? С весны найдёшь другого». На этот раз она кивнула.'})
  const craft=places[best.id].n+' · '+levels[best.level]+'. Работ за сезон · '+best.jobs+'. '+
    (best.level>=4?'Хозяева сами берут учеников.':best.level>=2?'В следующий раз о вашем дворе спросят у мастеров.':'Ученикам ещё есть чему учиться.')
  return {won,keys,hearth,future,road,portraits,craft,elite:seasoned.length,working:working.length,reliable:reliable.length,
    teams:working.map(g=>g.name),visits:deep.length,top:best.id}
}
