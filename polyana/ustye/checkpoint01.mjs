// Срез 19.12.2026. Читаем доверенные локальные копии и архив без записи и без запуска игры.
// node checkpoint01.mjs <каталог с u19-*>
// node checkpoint01.mjs <каталог с u19-*> --dara   (без архива походов)
import {strict as assert} from 'node:assert'
import {readFileSync, readdirSync} from 'node:fs'
import {resolve, join} from 'node:path'
import {pathToFileURL} from 'node:url'

if (!process.argv[2]) throw Error('Укажите родительскую папку лабораторий u19-*')
const root = resolve(process.argv[2])
const source = (lab, file) => join(root, 'u19-' + lab, 'src', file)
const moduleOf = (lab, file) => import(pathToFileURL(source(lab, file)))
const json = file => JSON.parse(readFileSync(file, 'utf8').replace(/^\uFEFF/, ''))
const W = await moduleOf('world', 'expedition-lab/society/dara.mjs')
const C = await moduleOf('classes', 'dolya/classes-lab/stage2/world.mjs')
const {parseDara} = await moduleOf('classes', 'dolya/classes-lab/stage2/cases.mjs')
const D = await moduleOf('depth', 'depth-lab/stage2/rescue.mjs')
const {lab: M} = await moduleOf('charts', 'chart-lab/stage2/lib.mjs')
const life = 'dolya/prologue-lab/life/'
const {default: story} = await moduleOf('prologue', life + 'signal.cjs')
const request = json(source('prologue', life + 'message.json'))
const hour = 3600
const check = f => {
  try {
    f()
    return 'принято'
  }
  catch (e) { return 'отклонено · ' + e.message }
}

for (const other of [W.request, C.dararequest, D.request, M.REQUEST]) assert.deepEqual(other, request)
const info = parseDara(request)
console.log('Совпали все 5 просьб. Давность и просрочка в секундах', info.age, info.late)
const here = request.delivered_at_place
const key = request.event_id
const promise = story.decide(request, 'help', 31 * hour, here)
const decline = story.decide(request, 'decline', 31 * hour, here)
for (const decision of [promise, story.arrival(promise, key, promise.decided_at_s)]) {
  console.log('07 · прибытие', decision.arrived_at_s,
    '03', check(() => W.timeline(request, W.incident, decision)),
    '05', check(() => D.checkEvent(request, decision)))
}

// Сверка трёх исходов для доставленной просьбы, контроля на границе и гонки с патрулём.
const text = readFileSync(source('prologue', life + 'game.cjs'), 'utf8')
const dictionary = text.match(/const reports\s*=\s*\{([^}]+)\}/)
assert(dictionary, 'Проверьте новую структуру рассказа')
const keys = [...dictionary[1].matchAll(/^\s*(\w+):/gm)].map(m => m[1])
console.log('Ключи текстов 07', keys)
const worldCases = [[36], [38], [43], [43, 1], [48], [48, 0, true], [39, 0, true]]
console.table(worldCases.map(([h, extra = 0, patrol = false]) => {
  const decision = story.arrival(promise, key, h * hour + extra)
  const {result, learned_at_s: news} = W.timeline(request, {...W.incident, patrol}, decision)
  const view = t => story.known(request, decision, result, news, t, here)
  assert(!view(news - 1).news)
  assert.equal(view(news).news.outcome, result.outcome)
  return {arrival: decision.arrived_at_s, patrol, fact: result.resolved_at_s, news,
    outcome: result.outcome, text07: keys.includes(result.outcome),
    self05: D.rescue(request, decision, {self: true}).encounter,
    wait05: D.rescue(request, decision).encounter}
}))
const early = story.arrival(promise, key, 36 * hour)
const saved = W.timeline(request, W.incident, early)
console.log('Отказ и личное спасение в 07', check(() =>
  story.verifyResponse(request, decline, saved.result, saved.learned_at_s)))

// Одно решение карты передаётся обеим моделям. Их сроки не складываются.
console.table([false, true].map(scout => {
  let state = M.newLab({scenario: 'dara', world: 'A', window: 6 * hour})
  const step = (...args) => { state = M.command(state, 'dara', ...args) }
  step('help')
  if (scout) {
    step('scout', 'short')
    step('receive')
  }
  step('travel', 'relay')
  step('travel', 'relay')
  const {choice, resolution, deadline, now} = state.dara
  const w = W.timeline(request, W.incident, choice)
  const d = D.rescue(request, choice)
  return {scout, arrival: choice.arrived_at_s, world03: w.result.outcome,
    post06: resolution.resolved_at_s, margin06: deadline - now,
    route06: resolution.outcome, surface05: d.result.resolved_at_s, status05: d.result.outcome}
}))

if (!process.argv.includes('--dara')) comparePatrols()

function comparePatrols() {
  const directory = join(root, 'u19-combat', 'out', 'stage2', 'field-final')
  const files = readdirSync(directory).filter(name => /^trip-\d+-\d+-\d+-live\.json$/.test(name))
  const rows = files.map(name => json(join(directory, name)).summary)
  const seeds = [...new Set(rows.map(r => r.seed))].sort((a, b) => a - b)
  assert.equal(seeds.length, 24)
  assert.equal(rows.length, 24 * 3 * 4)
  assert(rows.every(r => r.mode === 'live' && r.same_field === 3417 && !r.stalled && !r.expiry))
  for (const r of rows) {
    if (r.returned) assert.equal(r.delivered + r.dropped, r.dug)
    else {
      assert.equal(r.delivered, 0)
      console.log('Без возврата', r.case, r.result, 'добыто г', r.dug)
    }
  }
  const mean = xs => xs.reduce((a, b) => a + b, 0) / xs.length
  const sites = ['Сухая ниша', 'Развилка', 'У кладки']
  const plans = ['6', '5+1', '4+2', '3+2+1']
  for (const [site, name] of sites.entries()) {
    const groups = plans.map((_, plan) => rows.filter(r => r.site === site && r.plan === plan)
      .sort((a, b) => a.seed - b.seed))
    for (const group of groups) assert.deepEqual(group.map(r => r.seed), seeds)
    console.table(groups.map((group, i) => ({
      site: name, plan: plans[i], kg: (mean(group.map(r => r.delivered)) / 1000).toFixed(3),
      wounds: mean(group.map(r => r.wounds)).toFixed(3), returned: group.filter(r => r.returned).length,
      beatSix: group.filter((r, k) => r.delivered > groups[0][k].delivered).length
    })))
    const delta = groups[2].map((r, k) => (r.delivered - groups[1][k].delivered) / 1000)
    const omit = seeds.map((_, i) => mean(delta.filter((_, j) => i !== j)))
    console.log(name, 'два поста против одного, кг', mean(delta).toFixed(3),
      'диапазон при исключении по одной паре', Math.min(...omit).toFixed(3), Math.max(...omit).toFixed(3))
  }
}
