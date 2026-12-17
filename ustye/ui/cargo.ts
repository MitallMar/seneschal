import type { Influence, PriceNote, Tale } from '../sim/types'
import { numberWord, plus } from '../sim/core'
import { more, note, pct, split, tally } from './common'

const line=(label:string,value:number)=>value?split(label,tally(value),'fact'):''
const total=(label:string,value:number)=>split('<b>'+label+'</b>','<b>'+value+'</b>','total')
function onRoad(t:Tale){
  const v=t.result
  const rescued=v.salvage+v.extraLoad+(v.recovery||0)+(v.wagons||0)
  const carried=v.harvest-rescued
  const start=t.quote.claim+v.danger.loot+v.gain
  const saved=({safe:'Поправка',empty:'Пустая жила',lost:'Нет связи',wound:'Оставили ради раненых',
    loss:'Потеряли при отходе',touch:'Не смогли унести'})[v.kind]
  return line(v.danger.name,v.danger.loot)+line('Сухие чехлы',v.gain)+
    line(carried<start?saved:'Минимум при расчёте груза',carried-start)+
    line('Брошенные тюки',v.salvage)+line('Вторая ходка',v.extraLoad)+
    line('Находка в пути',v.recovery||0)+line('Подводы с вышки',v.wagons||0)+
    total('У входа',v.harvest)+line('Недобор',-t.missed)+line('Доводка',t.extra)+
    total('Приняли к расчёту',t.gross)+
    note('Искателям '+t.kept+' · владетелю '+t.gross/5+' · в план '+t.receipt+' · двору '+t.gross*6/100+
      '. Премии, дорожный запас, торговые сборы и работа мастера идут по отдельным статьям.')
}
export function cargo(q:PriceNote,t?:Tale){
  const factor=(label:string,n:number)=>n===1?'':split(label,'× '+pct(n*100),'fact')
  const crowds=q.others?'На жиле ещё '+numberWord(q.others,'отряд','отряда','отрядов'):''
  const extra=q.scout+q.bonus+q.ore+q.mooring
  const text=split('Цена на полном участке',''+q.starting,'fact')+
    factor('Осталось в жиле',q.richness)+
    (q.others?split(crowds,'÷ '+(1+.44*q.others).toFixed(2).replace('.',','),'fact'):'')+
    factor('Размер отряда',q.size)+factor('Темп',q.tempo/100)+factor('Купцы закупились',q.demand)+
    split('После округления до 50',''+q.basic,'fact')+
    line('Разведка и сбор',q.scout)+line('Купеческий заказ',q.bonus)+line('Дорогое железо',q.ore)+line('Пристань',q.mooring)+
    line('Минимум за партию',q.claim-q.basic-extra)+total('До встречи',q.claim)+
    (q.alone!==q.claim?note('Будь здесь один отряд, ему досталось бы товара на '+q.alone+' до встречи.'): '')+
    (t?onRoad(t):note('Дальше цену меняют встреча и то, сколько удастся донести. Возможные исходы показаны до весов.'))
  return more(t?'От жилы до весов · '+t.gross:'Цена до встречи · '+q.claim,text,'cargo')
}
export const other=(z:Influence)=>z.factor==='Спор за жилу'?'Без соперников':
  z.factor==='Истощённый участок'?'На полной жиле':z.factor==='Купцы насытились'?'При полном спросе':
  z.factor==='Смена хода'?'При старом ходе':'Без этого'
export function keyChange(t:Tale){
  const z=t.reasons[0]
  if(!z)return ''
  const assist=z.factor.endsWith(' · помощь')
  const txt=assist?z.factor.split(' · ')[0]+' '+['показывает путь','прикрывает товарищей','помогает с выносом'][z.add.findIndex(n=>n>0)]:z.factor
  const alt=assist?'без этой помощи':other(z).toLowerCase()
  if(z.kind===t.result.kind)return txt+' · '+alt+' товар на '+z.amount+' вместо '+t.result.harvest+'.'
  const what={safe:'донесли бы всё',touch:'спасли бы только часть груза',loss:'пришлось бы отступить',
    lost:'пропали бы внизу',wound:'была бы травма',empty:'вернулись бы пустыми'}[z.kind]
  return txt+' · '+alt+' '+what+(z.amount!==t.result.harvest?' ('+plus(z.amount-t.result.harvest)+' к грузу)':'')+'.'
}
