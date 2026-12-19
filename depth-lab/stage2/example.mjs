// Fast integration fixture. No world writes, files, service calls or career batch.
import assert from "node:assert/strict";
import * as B from "./body.mjs";
import * as P from "./plans.mjs";
import * as R from "./rescue.mjs";
import * as V1 from "../depth.mjs";

const {D,H}=B;
const old=V1.forecast(V1.create(),V1.month()).state;
const migrated=B.migrate(JSON.stringify(old));
assert.deepEqual(B.ready(migrated),{possibleS:556131,clearS:901731});
const dock=P.gart({history:24});
const packed=JSON.stringify(dock);
const start=B.provision(B.home(B.restore(packed),6*D),{wardS:14*D});
const route=P.route();
const visible=P.brief(start,{plan:route});
const forecast=P.forecast(start,route);
const chosen=P.blind(visible);
const go=P.captain(dock,{days:6,choice:chosen,delayS:D});
const risk=P.captain(dock,{days:6,choice:"risk",delayS:D,escort:false});
assert.equal(chosen,"short");
assert.ok(go.actual.returned && !risk.actual.returned);
assert.equal(JSON.stringify(dock),packed);
assert.ok(!forecast.ok && B.inspect(start).possible);
const world={person:go.original,remaining:go.actual.remaining,elapsed_s:go.actual.elapsedS};
assert.deepEqual(B.restore(JSON.stringify(world.person)),go.actual.state);

const event=R.request;
const decision={event_id:event.event_id,choice:"help",decided_at_s:111600,arrived_at_s:198000};
const initial=R.scene(event);
const rescue=R.rescue(event,decision,{},JSON.parse(JSON.stringify(initial)));
const late=R.rescue(event,{...decision,arrived_at_s:decision.decided_at_s+96*H},{},initial);
assert.deepEqual(rescue.forecast,late.forecast);
assert.equal(rescue.result.outcome,"evacuated");
assert.equal(late.result.outcome,"blocked");
assert.deepEqual(R.information(rescue,decision.decided_at_s),R.information(late,decision.decided_at_s));
assert.equal(R.information(late,500*H).outcome,undefined);
assert.equal(late.participants.gart.day90,null);
const observer={words:visible.words,signs:visible.signs,target:visible.target,short:visible.short,
  atDecision:R.information(rescue,decision.decided_at_s),afterReport:R.information(rescue,500*H)};
const internal={person_id:world.person.id,choice:chosen,returned:go.actual.returned,
  elapsed_s:world.elapsed_s,afterRisk:B.inspect(risk.actual.state).level,decision,
  realized:rescue.result,late:late.result,lastKnown:late.participants.dara.end.level};
console.log(JSON.stringify({observer,internal},null,2));
