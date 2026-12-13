// Запуск вне рабочей папки игры. Загрузка только выбранной копии ядра.
import assert from 'node:assert/strict';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {tsImport} from 'tsx/esm/api';
import fc from 'fast-check';

const [root, mode='check', arg='12', path] = process.argv.slice(2);
if (!root) throw Error('Укажите корень игры с src/sim/marka');
const load = name => tsImport(pathToFileURL(resolve(root, 'src/sim/marka', name+'.ts')).href, import.meta.url);
const {provestiPartiyu} = await load('merki');
const {MANERY} = await load('player');
const styles = MANERY.map(x=>x.id);
function run(seed, style, months) {
  const result = provestiPartiyu('lab-'+seed, style, months);
  assert.equal(result.mesyatsy.length, months);
  result.mesyatsy.forEach((m,i)=>{
    assert.equal(m.n,i+1);
    assert.ok(Number.isInteger(m.dvorov) && m.dvorov >= 0);
    assert.ok(Number.isFinite(m.serebro));
  });
  return result;
}
if (mode === 'check') {
  const count = Number(arg);
  assert.ok(Number.isSafeInteger(count) && count>0 && count<=1000);
  fc.assert(fc.property(fc.integer({min:0,max:9999}),fc.constantFrom(...styles),
    fc.integer({min:1,max:4}), (seed,style,n)=>{
      const first=run(seed,style,n);
      assert.deepStrictEqual(first, run(seed,style,n));
    }),{numRuns:count, seed:13122026, path:path ?? ''});
  console.log('OK', count, 'paired games', styles);
} else if (mode === 'sample') {
  const seed=Number(arg);
  assert.ok(Number.isInteger(seed) && seed>=0 && seed<=9999);
  console.log(JSON.stringify(styles.map(style=>{
    const m=run(seed,style,3).mesyatsy.at(-1);
    return {style, households:m.dvorov, silver:m.serebro};
  })));
} else throw Error('check | sample');
