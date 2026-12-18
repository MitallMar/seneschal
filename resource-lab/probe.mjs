// Run from the separate test directory under Node's permission model.
import { readFileSync } from 'node:fs';
import { strict as check } from 'node:assert';
import { run } from './sim.mjs';
import { test } from './test.mjs';
const source = readFileSync(new URL('./layer.json', import.meta.url), 'utf8');
const map = () => JSON.parse(source);
check.equal(map().map_id, '4dbb4b8c95a71d69');
const tests = test(map());
check.ok(Array.isArray(tests) && tests.every(t => typeof t === 'string' && t.trim()) &&
  new Set(tests).size >= 8, 'expected at least eight named checks');
function validate(r) {
  check.equal(r.map_id, map().map_id);
  check.ok(Number.isSafeInteger(r.histories) && r.histories > 0);
  check.ok(Number.isSafeInteger(r.trips) && r.trips >= r.histories);
  check.ok(Array.isArray(r.rows) && r.rows.length);
  const keys = Object.keys(r.rows[0]).sort();
  for (const row of r.rows) {
    check.deepEqual(Object.keys(row).sort(), keys);
    for (const k of ['density','regen','rivals','strategy','relocation','rate','empty','samples'])
      check.ok(Object.hasOwn(row,k), 'missing '+k);
    check.ok(Object.values(row).every(v => typeof v === 'string' || typeof v === 'boolean' || Number.isFinite(v)));
    check.ok(Number.isFinite(row.rate) && row.rate >= 0);
    check.ok(Number.isFinite(row.empty) && row.empty >= 0 && row.empty <= 1);
    check.ok(Number.isSafeInteger(row.samples) && row.samples > 0);
  }
  return r;
}
const a = validate(run(map(),'quick',1847));
check.deepEqual(a.rows,validate(run(map(),'quick',1847)).rows,'same seed must reproduce results');
check.notDeepEqual(a.rows,validate(run(map(),'quick',1848)).rows,'different seed must change results');
const r = validate(run(map(),'full',1847));
check.ok(r.histories >= 20000, 'at least 20000 histories');
for (const [k,min] of Object.entries({density:3,regen:3,rivals:3,strategy:3,relocation:2}))
  check.ok(new Set(r.rows.map(x=>x[k])).size >= min, 'insufficient variation of '+k);
for (const k of ['summary','chart']) check.ok(typeof r[k] === 'string' && r[k].trim(),k);
check.ok(r.summary.length+r.chart.length<=5000,'shorten summary or chart');
const output=JSON.stringify({tests,result:r});
check.ok(Buffer.byteLength(output)<=8000000,'result exceeds 8 MB');
process.stdout.write(output);
