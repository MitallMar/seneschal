import {grade,hasMagic} from "./heroes.mjs"
import {indexArts} from "./arts.mjs"
// Общий словарь с 04.1. Запрос описывает намерение. Проверку попадания и обработку событий делает принимающая сторона.
export const intentMap={
 "classes.look":{req:"visible reachable",verb:"inspect_local"},
 "classes.call":{req:"channel",verb:"notify_receivers"},
 "classes.withdraw":{req:"known_route",verb:"withdraw"},
 "classes.extract":{req:"inspected reachable tool stock room",verb:"work"},
 "classes.carry":{req:"casualty reachable second_carrier return_ok",verb:"evacuate"},
 "classes.cover":{skill:"G",req:"shield near_ally sector",verb:"cover_sector"},
 "classes.brace":{skill:"G",req:"spear sector footing",verb:"brace_sector"},
 "classes.inspect":{skill:"R",req:"visible reachable evidence",verb:"read_clue"},
 "classes.rally":{skill:"R",req:"known_route channel",verb:"signal_and_return"},
 "classes.light":{skill:"V",req:"visible focus can_cast",spend:1,verb:"light_patch"},
 "classes.screen":{skill:"V",req:"sector focus can_cast",spend:2,verb:"sustain_screen"}
}
export function legacyDispatch(action,h,facts,opts={}){
 const fail=reason=>({intent:null,spend:0,reason})
 const card=intentMap[action]
 if(!card?.verb)return fail("unknown")
 if(!facts.active)return fail("inactive")
 if(facts.busy)return fail("busy")
 if(opts.automatic&&(!opts.allowed||!opts.received))return fail("order")
 if(card.skill&&!grade(h,card.skill))return fail("skill")
 for(const k of card.req.split(" "))if(!facts[k]||(k==="can_cast"&&!hasMagic(h)))return fail(k)
 if((opts.free??0)<(card.spend||0))return fail("reserve")
 return {intent:card.verb,spend:card.spend||0,reason:"ready"}
}
export function mapToKit(row){
 const card=intentMap[row.source]
 return {job:row.job,actor_id:row.hero,ability:indexArts[row.code]?.id||null,action:card?row.source:null,
   intent:card?.verb||row.source,requires_review:true,source_version:card?"classes.kit.v1":"classes.outcome.2"}
}
