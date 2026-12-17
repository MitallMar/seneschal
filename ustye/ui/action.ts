import { etched } from '../sim/keepsake'
import { doors } from '../sim/homes'
import { plots } from '../sim/plots'
import { artNames, dayName } from '../sim/master'
import { methods } from '../sim/crews'
import type { Engraver, Address, Plot, Tactic, State, Site, Good, Order, Origin } from '../sim/types'
import { modes, origins, policies, skills, talents } from '../sim/data'
import { finds } from '../sim/finds'
import { team } from '../sim/core'
import { siteName } from '../sim/maze'
import { places, wares } from '../sim/shops'
import { mail } from '../sim/stories'
import { requests } from '../sim/contracts'
import { words } from './common'
export function actionName(state:State,cmd:string){
  const [op,a,b,c]=cmd.split('.')
  const shop=places[a as Site],title=shop?.n||'',d=state.names[Number(a)]||''
  const group=team(state,Number(a))?.name||''
  switch(op){
  case 'counter':return 'Подъёмные на зиму'
  case 'reference':return 'Рекомендация соседям'
  case 'plot':return 'Разметка · '+plots[a as Plot].title
  case 'deed':return 'Расчёт с артелью'
  case 'build':return 'Открытие · '+title
  case 'refine':return 'Доводка · '+title
  case 'fund':return 'Наставник · '+title
  case 'path':return title+' · '+(state.street[a as Site].path==='none'?shop.branches:shop.mastery)[b==='one'?0:1][0]
  case 'home':return doors[a as Address].name+' · '+state.names[+b]
  case 'pool':return group+' · складчина · '+wares[b as Good].n
  case 'pause':return group+' · '+(state.pools.find(x=>x.team===+a)?.paused?'возобновить':'приостановить')+' общий заказ'
  case 'buy':return wares[a as Good].n+' · заказ → '+(b==='store'?'кладовая':team(state,+b).name)
  case 'equip':{
    const x=state.kit.find(x=>x.id===Number(a))
    return (x?wares[x.good].n:'Оснастка')+' → '+(b==='store'?'кладовая':team(state,Number(b)).name)
  }
  case 'engrave':return d+' · '+etched(b as Engraver,+c)
  case 'armor':return (b==='new'?'Новые доспехи · ':'Починка · ')+d
  case 'day':return artNames[a as Origin]+' · '+dayName(state,a as Origin,+b)
  case 'study':return 'Школа · '+origins[a as Origin].name
  case 'talent':return 'Приём · '+talents.find(x=>x.id===a)?.name
  case 'invite':return 'Гонец за искателем · '+d
  case 'hire':return 'Наём · '+d
  case 'move':return d+' → '+(Number(b)<0?'резерв':team(state,Number(b)).name)
  case 'form':return 'Новый отряд · '+cmd.split('.').slice(1).map(x=>state.names[+x]).join(', ')
  case 'method':return group+' · '+methods[b as Tactic].name
  case 'lead':return group+' · ведёт '+state.names[Number(b)]
  case 'fire':return 'Расторгнуть договор · '+d
  case 'focus':case 'tutor':return d+' · '+(op==='focus'?'учить ':'урок · ')+skills[Number(b)]
  case 'healer':return 'Лекарь · '+d
  case 'vow':return 'Дать слово · '+d
  case 'keep':return 'Поддержка · '+d
  case 'order':case 'offer':return words([group,modes[c as Order].name,!['train','rest'].includes(c)&&siteName(Number(b))])
  case 'via':return group+' · '+(+b<0?'лучший подход':'через '+siteName(+b))
  case 'backup':return group+' · запасной путь'
  case 'sign':return 'Договор · '+group
  case 'signal':{
    const j=team(state,Number(a))?.active
    return group+' · '+(j?.find&&Number(b)>=4?finds[j.find].offers[+b-4].label:['Лист обхода','Новая печать','Вторая верёвка','Чистильщики'][+b])
  }
  case 'rescue':return group+' · '+(b==='1'?'Местный поиск':'Старшие с лекарем')
  case 'survey':return 'Сверка · '+siteName(Number(a))
  case 'weight':return 'Весы · '+policies[a as State['policy']].name
  case 'agree':return 'Подряд · '+requests.find(x=>x.id===a)?.title
  case 'reply':return mail.find(x=>x.id===a)?.list.find(x=>x.id===b)?.label||'Письмо'
  case 'loan':return 'Аванс · '+a
  case 'repay':return 'Возврат аванса'
  default:return 'Распоряжение'
  }
}
