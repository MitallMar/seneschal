// Сохранения для самостоятельного повтора опытов. Сначала готовим команды обычными действиями.
import {sessionFor,simulate,openSession,serialize} from "./session.mjs"
import {firstParty} from "./cases.mjs"
import {makeTemplate,rescueParty,schoolParty} from "./variants.mjs"
import {settle} from "./field.mjs"
import {passYears} from "./heroes.mjs"

export function checkpoints(){
 const mixed=sessionFor(firstParty(),"dara","На одном фланге")
 mixed.team.roster[3].line="right"
 mixed.selected=mixed.team.roster[3].id
 const {t,kind,rules}=schoolParty("handover")
 const relay=sessionFor(t,kind,"Смена на восьмом")
 Object.assign(relay.config,rules)
 relay.selected=t.roster[2].id
 const call=sessionFor(rescueParty(),"dara","Перед выходом за Дарой")
 call.config.policy="save"
 const back=openSession(serialize(call))
 settle(back.team,simulate(back),{confirmed:true,rescued:true})
 back.title="После подтверждённого спасения"
 const surface=sessionFor(makeTemplate("caravan").s,"caravan","На меже")
 const school=sessionFor(makeTemplate("prologue").s,"scout","Поручения до капитанства")
 const start=makeTemplate("vets").s
 // Срез новой четверти века с разными приоритетами и неравномерной текущей сноровкой.
 start.roster.forEach((h,i)=>h.plan=["cycle","pair","range","focus","pair","range"][i])
 passYears(start,25,{joint:true,deep:true})
 const experienced=sessionFor(start,"rescue","Ещё двадцать пять лет службы")
 return {"01-flank":mixed,"02-handover":relay,"03-request":call,"04-return":back,"05-caravan":surface,
  "06-service":school,"07-career":experienced}
}
