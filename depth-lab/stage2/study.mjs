import {writeFileSync,mkdirSync,readFileSync} from "node:fs";
import {resolve,join} from "node:path";
import assert from "node:assert/strict";
import * as C from "./career.mjs";
import * as T from "./trials.mjs";
import * as P from "./plans.mjs";
import * as R from "./rescue.mjs";
import * as B from "./body.mjs";
const folder=resolve(process.argv[2]??"../../../out/stage2");
mkdirSync(folder,{recursive:true});
const verify=process.argv.includes("--verify");
function save(name,data){
  const filename=join(folder,name+".json");
  const bytes=JSON.stringify(data,null,2)+"\n";
  if(verify)assert.equal(readFileSync(filename,"utf8")===bytes,true,name);
  else writeFileSync(filename,bytes);
}
const rows=T.careerSeries();
save("careers",rows);
const measures=T.measures(rows);
save("measures",measures);
save("paradox",T.lifeCourse(false));
save("training",T.lifeCourse(true));
save("consequences",B.variants.flatMap(mode=>[16,22].map(d=>T.extreme(mode,d))));
save("rescue-cases",T.rescueCases());
const events=[];
const c=C.career("retired",3417,"memory",50,events);
save("life-3417",{events,checkpoint:c});
const dock=P.gart();
save("depth-03",{version:"depth.exchange.2",checkpoint:dock,example:R.rescue(),
  variants:[24,48,96].map(h=>R.rescue(R.request,R.order(R.request,"help",h)).result)});
save("depth-07",{request:R.request,
  timeline:[86400,108000,111600,500000,1278000].map(at_s=>({at_s,visible:R.information(R.rescue(),at_s)})),
  gart:P.brief(B.provision(B.home(dock,6*B.D),{wardS:14*B.D})),
  replies:["help","ignore","decline"].map(c=>{const r=R.rescue(R.request,R.order(R.request,c));
    return {decision:r.decision,result:r.result};})});
console.log(verify?"VERIFIED":"SAVED",rows.length,"horizon records",events.length,"offers",JSON.stringify(measures.blind));
