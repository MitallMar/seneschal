// Standalone per-person exchange example for #03. No world or inventory writes.
import {create,month,DAY,status,signs,run,injure,decision,workWindow,
        restore,rest,equip,recovery} from "./depth.mjs";
import {pathToFileURL} from "node:url";
export function example() {
  const plan=month();
  return [
    {id:"depth-guide",skill:50,injuryS:0},
    {id:"depth-apprentice",skill:0,injuryS:0},
    {id:"depth-scout",skill:50,injuryS:20*DAY}
  ].map(({id,skill,injuryS})=>{
    const start=create({skill});
    const route=[...plan.down,plan.work];
    const site=injure(run(start,route).state,injuryS);
    const remaining={...plan,down:[],work:{...plan.work,seconds:0}};
    const saved=JSON.stringify({id,site,remaining});
    const packet=JSON.parse(saved);
    const person=restore(packet.site);
    const assessment=decision(person,packet.remaining);
    const alternative=workWindow(person,packet.remaining,48);
    // Simulate an escorted withdrawal even if the autonomous policy stopped.
    const dock=run(person,packet.remaining.back,{land:true}).state;
    const schedule=recovery(dock,plan,{wardS:start.wardS});
    const candidate=equip(rest(dock,7*DAY),start.wardS);
    return {
      id,checkpoint:packet,observation:signs(person),choice:assessment.action,
      alternative,reason:assessment.reason,
      direct:assessment.now.normal.peak.load, delayed:assessment.now.delayed.peak.load,
      atHome:status(dock),schedule,
      repeatAfter7Days:status(candidate).possible && decision(candidate,plan).now.ok
    };
  });
}
if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href)
  console.log(JSON.stringify(example(),null,2));
