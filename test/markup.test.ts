// Разметка колоды и каталога нитей под движок (задачи И33 и И33а — ответы автора). Замысел — docs/design/svyazi.md, разделы 8–12.
// Движка событий ещё нет: тест держит связность — всякое условие из словаря поводов, всякий слот со строкой словаря ролей,
// ссылки ведут на существующее, у всякой ступени есть род шага, вариантов без меток и без разметки исхода нет.
import { test } from "node:test";
import assert from "node:assert/strict";
import { SIGNS, BAG } from "../src/data/natura";
import { WANTS, HOLDS, CHANNELS, THREADS, HOLDER_ROLES, LINK_GROUPS, BIASES } from "../src/data/portrait";
import { ORIGINS } from "../src/data/origins";
import {
  DECK as FULL, DEALS, DECK_PLACES, WHERE_ANY, CARD_WHEN, WHEN_KINDS, CROWDS_EXTRA, BRANCH_QUESTIONS, KNOW_KINDS, PERSON_CHANGES, CIRCLES, ROLE_RODS, ROLE_WORDS, C3_POSTS, HOUSE_ROLES, CHANNEL_YASNOST,
  roleWord, cardDecider, traceYasnost, type DeckCard, type CardOutcome,
} from "../src/data/deck";
import { COND_RODS, COND_CHTO, STATE_WORDS, SCALE_FORCE, flatConds, u, naNiti, shkala, type Cond, type CondRod } from "../src/data/conditions";
import { THREAD_DEFS, STEP_RODS, STEP_DECIDERS, CLARITY, threadDef, stepTraceYasnost } from "../src/data/threads";
import { FORCES, NEIGHBORS, SENESCHAL_SECRETS, forceById } from "../src/data/forces";
import { HEALTH_TRAITS } from "../src/data/health";
import { PRAVA, PRAVO_STEPS } from "../src/data/marka/ramka";

// Счёт разметки И33 и И33а — по первым двум пачкам (143 карточки): он записан в koloda.md, раздел 9, и остаётся историей.
// Третья пачка (144–162, И34) написана сразу под разметку и проверяется своими тестами в конце файла; ссылки на карточки ищутся по всей колоде.
const DECK = FULL.filter((c) => c.n <= 143);
const THIRD = FULL.filter((c) => c.n > 143 && c.n <= 162);
const ids = <T extends string>(list: { id: T }[]): string[] => list.map((x) => x.id);
const POLES = SIGNS.flatMap((s) => [`${s.id}+`, `${s.id}-`]);
const PLACES = [...ids(DECK_PLACES), ...Object.keys(WHERE_ANY)];
const slotsOf = (c: DeckCard): string[] => c.who.filter((r) => r.slot).map((r) => r.slot!);
const nums = (list: DeckCard[]): number[] => list.map((c) => c.n);
const stepOf = (nit: string, step: string): boolean => {
  const t = THREAD_DEFS.find((x) => x.id === nit)!;
  return [...t.steps, ...t.endings].some((x) => x.name.toLowerCase().startsWith(step.toLowerCase()));
};
// Проверка одного условия: род и вопрос — из словаря; ссылки — на существующее. slots — слоты карточки, если условие стоит в карточке.
const checkCond = (c: Cond, at: string, slots?: string[]): void => {
  assert.ok(ids(COND_RODS).includes(c.rod), `${at}: род ${c.rod}`);
  assert.ok(c.chto in COND_CHTO[c.rod], `${at}: вопроса «${c.chto}» нет у рода ${c.rod}`);
  if (slots) for (const r of [c.rol, c.k]) if (r) assert.ok(slots.includes(r), `${at}: условие о роли {${r}}, а слота нет`);
  if (c.nit) assert.ok(ids(THREADS).includes(c.nit), `${at}: нить ${c.nit}`);
  if (c.step) assert.ok(c.nit && stepOf(c.nit, c.step), `${at}: ступень «${c.step}»`);
  if (c.trait) assert.ok(BAG.some((t) => t.id === c.trait), `${at}: черта ${c.trait}`);
  if (c.want) assert.ok(ids(WANTS).includes(c.want), `${at}: желание ${c.want}`);
  if (c.hold) assert.ok(ids(HOLDS).includes(c.hold), `${at}: удержка ${c.hold}`);
  if (c.pole) assert.ok(POLES.includes(c.pole), `${at}: полюс ${c.pole}`);
  if (c.bias) assert.ok(ids(BIASES).includes(c.bias), `${at}: пристрастие ${c.bias}`);
  if (c.origin) assert.ok(ORIGINS.some((o) => o.id === c.origin), `${at}: происхождение ${c.origin}`);
  if (c.mesto) assert.ok(PLACES.includes(c.mesto), `${at}: место ${c.mesto}`);
  if (c.sila) assert.ok(FORCES.some((f) => f.id === c.sila), `${at}: сила ${c.sila}`);
  if (c.scale) {
    const scale = forceById(SCALE_FORCE[c.scale]).scales.find((x) => x.id === c.scale)!;
    assert.equal(c.sila, SCALE_FORCE[c.scale], `${at}: шкала ${c.scale} — другой силы`);
    for (const s of c.steps ?? []) assert.ok(scale.steps.some((x) => x.name === s), `${at}: ступени «${s}» нет на шкале ${c.scale}`);
  }
  if (c.hod) assert.ok(c.sila && forceById(c.sila).moves.some((m) => m.n === c.hod), `${at}: ход ${c.hod}`);
  if (c.card) assert.ok(FULL.some((x) => x.id === c.card), `${at}: карточка ${c.card}`);
  if (c.delo) assert.ok(ids(DEALS).includes(c.delo), `${at}: дело ${c.delo}`);
  for (const m of c.mesyatsy ?? []) assert.ok(CARD_WHEN[m] && m !== "lyuboy", `${at}: месяц ${m}`);
  // слова состояния — из описи: слово деревни, хлеб и сено, ступень лиха, условие испытания
  const words: Partial<Record<`${CondRod}.${string}`, readonly string[]>> = {
    "derevnya.slovo": STATE_WORDS.derevnya, "khozyaystvo.khleb": STATE_WORDS.zapas, "khozyaystvo.seno": STATE_WORDS.zapas,
    "likho.stupen": STATE_WORDS.likho, "ispytanie.uslovie": STATE_WORDS.ispytanie,
  };
  const list = words[`${c.rod}.${c.chto}`];
  if (list && c.slovo) assert.ok(list.includes(c.slovo), `${at}: слова «${c.slovo}» нет в описи`);
};
const cardConds = (c: DeckCard): Cond[] => [
  ...flatConds(c.usl), ...(c.vysheUsl ?? []), ...(c.ves ?? []).flatMap((w) => (w.esli ? [w.esli] : [])), ...c.variants.flatMap((v) => (v.outcome.otlozhen ?? []).flatMap((o) => flatConds(o.esli))),
];
const stepConds = (): { at: string; c: Cond }[] => THREAD_DEFS.flatMap((t) => t.steps.flatMap((s) =>
  [...(s.usl?.vverkh ?? []), ...(s.usl?.stop ?? []), ...(s.usl?.vniz ?? [])].map((c) => ({ at: `${t.id}, «${s.name}»`, c }))));

test("словарь поводов: девятнадцать родов, у каждого — закрытый список вопросов; сборка условия", () => {
  assert.equal(COND_RODS.length, 19);
  assert.deepEqual(ids(COND_RODS), Object.keys(COND_CHTO));
  for (const r of COND_RODS) {
    assert.ok(r.name && r.sprashivaet && r.primer, r.id);
    const chto = Object.entries(COND_CHTO[r.id]);
    assert.ok(chto.length >= 1 && chto.every(([k, text]) => /^[a-z_]+$/.test(k) && text), `${r.id}: вопросы`);
  }
  assert.deepEqual(u.nit("na_stupeni", { rol: "писарь", nit: "dengi", step: "соблазн" }), { rod: "nit", chto: "na_stupeni", rol: "писарь", nit: "dengi", step: "соблазн" });
  assert.deepEqual(naNiti("писарь", "dengi", "соблазн"), u.nit("na_stupeni", { rol: "писарь", nit: "dengi", step: "соблазн" }));
  assert.deepEqual(naNiti(undefined, "metka", "смотр"), { rod: "nit", chto: "na_stupeni", nit: "metka", step: "смотр" });
  assert.deepEqual(shkala("napor", "давит"), { rod: "sila", chto: "stupen", sila: "ratsha", scale: "napor", steps: ["давит"] });
  assert.deepEqual(flatConds([u.mir("sluchay"), u.ili(u.dvor("pust"), u.dvor("ushyol"))]).map((c) => c.chto), ["sluchay", "pust", "ushyol"]);
  // слова доверия соседей — те же, что у стороны
  assert.deepEqual([...STATE_WORDS.doverie], NEIGHBORS.doverie.steps);
});

test("всякое условие — из словаря: поводы карточек, «выше», отложенные исходы, строки «вверх, стоп, вниз» у ступеней", () => {
  for (const c of FULL) for (const cond of cardConds(c)) checkCond(cond, `карточка ${c.n}`, slotsOf(c));
  for (const { at, c } of stepConds()) checkCond(c, at);
  const deck = DECK.flatMap(cardConds);
  const steps = stepConds().map((x) => x.c);
  // 344: у 136 «Гать союза» правкой 28.11.2026 прибавились месяцы «и весной» (И34); у 45 — «или ход Ратши 4» (И33б)
  assert.deepEqual([deck.length, steps.length], [344, 242]);
  // каждый род словаря где-то спрошен
  const all = [...FULL.flatMap(cardConds), ...steps];
  assert.deepEqual(ids(COND_RODS).filter((r) => !all.some((c) => c.rod === r)), []);
  // вопросы, которых пока никто не задал, — только названные в самом словаре svyazi.md, 11.1: происхождение и желание роли, гнездо лиха;
  // сорванный жетон спросила третья пачка (144 и 150), ей же понадобились четыре новых вопроса: молва на месте, волна пришлых, запись Сенешаля, след у своего человека
  const used = new Set(all.map((c) => `${c.rod}.${c.chto}`));
  const idle = Object.entries(COND_CHTO).flatMap(([r, m]) => Object.keys(m).filter((k) => !used.has(`${r}.${k}`)).map((k) => `${r}.${k}`));
  // происхождение роли спросила четвёртая пачка (168: отец — старожил)
  assert.deepEqual(idle, ["chelovek.zhelanie", "likho.gnezdo"]);
  const third = new Set(THIRD.flatMap(cardConds).map((c) => `${c.rod}.${c.chto}`));
  for (const q of ["mesto.molva", "dvor.volna", "seneschal.zapis", "seneschal.ushi", "zheton.sorvan"]) assert.ok(third.has(q) && !deck.some((c) => `${c.rod}.${c.chto}` === q), q);
  assert.equal(Object.values(COND_CHTO).reduce((n, m) => n + Object.keys(m).length, 0), 98); // 97-й — «в записях о роли навет» (И37б); 98-й — «есть земля под новый двор» (И37г2)
});

test("повод каждой карточки — условиями словаря; у события без повода — «время, место и роли» и то, что вынуто из завязки", () => {
  for (const c of DECK) assert.ok(Array.isArray(c.usl), `${c.id}: нет условий повода`);
  const bez = DECK.filter((c) => !c.povod);
  assert.deepEqual([bez.length, bez.filter((c) => c.usl.length).length], [67, 52]);
  // пустой список — «время, место и роли»: у пятнадцати карточек без повода и у трёх, где повод называет только это;
  // четыре карточки лиха (41, 43, 44, 49) получили условие «лихо не ниже ступени» (И33а)
  assert.deepEqual(nums(DECK.filter((c) => !c.usl.length)), [1, 3, 4, 15, 18, 21, 26, 28, 33, 36, 38, 52, 53, 65, 66, 96, 118, 140]);
  assert.deepEqual(nums(DECK.filter((c) => !c.usl.length && c.povod)), [96, 118, 140]);
  const card = (id: string) => DECK.find((c) => c.id === id)!;
  // повод словами остаётся рядом
  assert.match(card("skupshchik_nochuet_u").povod!, /^Нить «деньги», ступень «соблазн»/);
  assert.deepEqual(card("skupshchik_nochuet_u").usl[0], naNiti("писарь", "dengi", "соблазн"));
  assert.deepEqual(card("kniga_protiv_dela").usl, [shkala("podozrenie", "присматривается", "подозревает", "шлёт ревизора")]);
  assert.deepEqual(card("tiun_nad_starostami").usl.map((x) => ("ili" in x ? "ili" : `${x.rod}.${x.chto}`)), ["vremya.god", "schyot.raz"]);
  // «или» в поводе — группой: у писаря или у десятника
  assert.deepEqual(card("ukho_snova").usl, [u.ili(naNiti("писарь", "dengi", "первая кража"), naNiti("десятник", "dengi", "первая кража"))]);
  // карточка-ступень спрашивает свою нить и ступень
  for (const c of DECK.filter((x) => x.thread?.step)) {
    const asks = flatConds(c.usl).some((x) => x.rod === "nit" && x.nit === c.thread!.nit && (x.step ?? c.thread!.step) === c.thread!.step);
    assert.ok(asks, `${c.id}: повод не спрашивает нить «${c.thread!.nit}», ступень «${c.thread!.step}»`);
  }
  // ход силы спрашивает ступень шкалы там, где она названа у хода в forces.ts
  for (const c of DECK.filter((x) => x.kind === "khod")) {
    const m = forceById(c.sila!.sila as "svetlost").moves.find((x) => x.n === c.sila!.hod)!;
    if (!m.stupen) continue;
    const cond = flatConds(c.usl).find((x) => x.rod === "sila" && x.chto === "stupen");
    assert.ok(cond && cond.scale === m.stupen.scale, `${c.id}: шкала хода — ${m.stupen.scale}`);
    for (const s of m.stupen.steps) assert.ok(cond!.steps!.includes(s), `${c.id}: ступень «${s}» из forces.ts`);
  }
});

test("«когда» — срок или сезон у каждой карточки с «когда»; у «в любой месяц» пометы нет", () => {
  assert.deepEqual(Object.keys(WHEN_KINDS), ["srok", "sezon"]);
  for (const c of DECK) assert.equal(!!c.kogda, c.when !== "lyuboy", `${c.id}: срок или сезон`);
  assert.deepEqual(["srok", "sezon"].map((k) => DECK.filter((c) => c.kogda === k).length), [45, 50]);
  const kogda = (n: number) => DECK[n - 1].kogda;
  // срок: смотр, торг, жатва, первый лёд, опоры
  assert.deepEqual([29, 103, 101, 23, 119, 121].map(kogda), ["srok", "srok", "srok", "srok", "srok", "srok"]);
  // сезон: повод сильнее. Восемь карточек, на которых стоит бумажный месяц (svyazi.md, 21.2), — все сезоном: скупщик (76) приедет и по ледоходу
  assert.deepEqual([76, 75, 67, 13, 17, 61, 9, 136].map(kogda), Array(8).fill("sezon"));
  assert.deepEqual([7, 96, 127].map(kogda), ["sezon", "sezon", "sezon"]);
  // опоры — всегда срок; карточка-ступень — сезон, кроме привязанных к жатве, подати, смотру и смотру метки
  for (const c of DECK.filter((x) => x.kind === "opora")) assert.equal(c.kogda, "srok", c.id);
  assert.deepEqual(nums(DECK.filter((c) => c.thread && c.kogda === "srok")), [23, 35, 79, 93, 123]);
});

test("словарь ролей: шесть родов, всякий слот колоды — со строкой словаря, пары в двух написаниях — одна строка", () => {
  assert.deepEqual(ids(ROLE_RODS), ["dolzhnost", "sluzhba", "sila", "dvor", "prishlye", "cherta"]);
  const all = ROLE_WORDS.flatMap((r) => r.slots);
  assert.equal(new Set(all).size, all.length, "слот в двух строках словаря");
  const used = new Set(FULL.flatMap(slotsOf));
  for (const s of used) assert.doesNotThrow(() => roleWord(s), `слот {${s}}`);
  assert.throws(() => roleWord("нет такого"), /нет слота/);
  assert.deepEqual(all.filter((s) => !used.has(s)), [], "строка словаря без карточки");
  // 67 слотов карточек, 20, данных разметкой участникам без слота, «старший» (И33а) и шесть слотов третьей пачки (И34); строк — 86
  assert.deepEqual([used.size, ROLE_WORDS.length, ROLE_WORDS.filter((r) => r.novyy).length], [96, 88, 17]); // два слота-приезжих четвёртой пачки (И39): «лесной» и «вернувшийся»
  assert.deepEqual(ids(ROLE_RODS).map((r) => ROLE_WORDS.filter((x) => x.rod === r).flatMap((x) => x.slots).length), [13, 12, 22, 24, 9, 16]);
  // слоты третьей пачки: карточки называют их сами, пометы «слот разметки» у строк нет
  const tretyi = ["соперник", "свой человек", "проситель", "тот, о ком след", "свидетель", "говорун"];
  assert.deepEqual(tretyi.filter((x) => DECK.some((c) => slotsOf(c).includes(x)) || roleWord(x).novyy), []);
  assert.deepEqual(tretyi.map((x) => roleWord(x).rod), ["dolzhnost", "sluzhba", "cherta", "cherta", "cherta", "cherta"]);
  assert.equal(roleWord("проситель").khozyain, true);
  // «старший» — род «должность»: староста деревни или советник сферы
  assert.deepEqual([roleWord("старший").rod, roleWord("старший").ishchem.startsWith("староста деревни или советник сферы")], ["dolzhnost", true]);
  assert.deepEqual(ROLE_WORDS.filter((r) => r.slots.length > 1).map((r) => r.slots), [
    ["староста соседа", "староста_соседа"], ["невеста", "девушка"], ["семья", "двор"], ["пришлый", "пришлые"], ["беглый", "беглые"], ["тулл", "туллья"],
    ["меченый", "меченая"], ["кандидаты", "кандидат"],
  ]);
  for (const r of ROLE_WORDS) {
    const at = r.slots[0];
    assert.ok(r.ishchem, `${at}: условие поиска словами`);
    if (r.post) assert.ok(C3_POSTS[r.post], `${at}: должность`);
    for (const m of r.mesto ?? []) assert.ok(PLACES.includes(m), `${at}: место ${m}`);
    if (r.sila) assert.ok(FORCES.some((f) => f.id === r.sila), `${at}: сила`);
    if (r.rep) assert.ok(r.sila && forceById(r.sila).reps.some((x) => x.id === r.rep), `${at}: представитель ${r.rep}`);
    if (r.holder) assert.ok(ids(HOLDER_ROLES).includes(r.holder), `${at}: роль «кто держит»`);
    if (r.dom) assert.ok(HOUSE_ROLES[r.dom], `${at}: место в доме`);
    for (const o of r.origin ?? []) assert.ok(ORIGINS.some((x) => x.id === o), `${at}: происхождение ${o}`);
    // у рода — своё условие поиска
    if (r.rod === "sluzhba") assert.ok(r.mesto?.length, `${at}: служба — при месте`);
    if (r.rod === "prishlye") assert.ok(r.origin?.length, `${at}: пришлые — по происхождению`);
    if (r.rod === "dvor") assert.ok(r.dom || r.mnogo, `${at}: двор — место в доме`);
    if (r.rod === "sila") assert.ok(r.sila || r.storona || r.holder || r.priezzhiy, `${at}: чей человек`);
  }
  // строки, заведённые разметкой, в карточках стоят только как роли без слота
  const novye = ROLE_WORDS.filter((r) => r.novyy).flatMap((r) => r.slots);
  for (const c of DECK) for (const r of c.who) if (r.slot && novye.includes(r.slot) && r.slot !== "двор") assert.ok(r.novyy, `${c.id}: {${r.slot}} — слот разметки`);
  assert.deepEqual([roleWord("беглые"), roleWord("воевода").rep, roleWord("хозяин нити").khozyain], [roleWord("беглый"), "voevoda", true]);
});

test("участник без слота — одно из трёх: толпа, уточнение к названной роли или роль со слотом разметки", () => {
  const crowds = [...ids(LINK_GROUPS), ...Object.keys(CROWDS_EXTRA)];
  for (const c of DECK) {
    const slots = slotsOf(c);
    assert.equal(new Set(slots).size, slots.length, `${c.id}: слот дважды`);
    for (const r of c.who) {
      assert.equal([!!r.slot, !!r.tolpa, !!r.k].filter(Boolean).length, 1, `${c.id}: «${r.text}» — слот, толпа или уточнение`);
      if (r.tolpa) assert.ok(crowds.includes(r.tolpa) && r.text, `${c.id}: толпа ${r.tolpa}`);
      for (const k of r.k ?? []) assert.ok(slots.includes(k), `${c.id}: уточнение к {${k}}, а слота нет`);
      if (r.novyy) assert.ok(r.slot && r.text, `${c.id}: слот разметки хранит слова карточки`);
      if (r.thread) assert.ok(ids(THREADS).includes(r.thread.nit) && (!r.thread.step || stepOf(r.thread.nit, r.thread.step)), `${c.id}: нить роли`);
    }
  }
  const roles = DECK.flatMap((c) => c.who);
  // сто участников без слота: 27 — толпа, 2 — уточнение, 71 получил слот (у 121 «старосты, писарь» — две роли, поэтому слотов разметки 72);
  // ещё семь — «старший» у карточек, где варианты судьи, а судьи в ролях не было (И33а)
  assert.deepEqual([roles.filter((r) => r.tolpa).length, roles.filter((r) => r.k).length, roles.filter((r) => r.novyy).length], [27, 2, 79]);
  assert.deepEqual(nums(DECK.filter((c) => slotsOf(c).includes("старший"))), [18, 21, 24, 81, 86, 87, 132]);
  assert.equal(roles.filter((r) => r.slot && !r.novyy).length, 266);
  const tolpa = (g: string) => roles.filter((r) => r.tolpa === g).length;
  assert.deepEqual(["derevni", "sosedi", "marka", "rodnya", "palata", "tully", "prishlye", "sovet", "sluzhilye"].map(tolpa), [10, 4, 4, 3, 2, 1, 1, 1, 1]);
  const card = (n: number) => DECK[n - 1];
  assert.deepEqual(card(74).who[0], { text: "двое советников с разным пристрастием доклада", k: ["десятник", "староста"] });
  assert.deepEqual(card(18).who[0], { text: "бабы деревни", tolpa: "derevni" });
  assert.deepEqual(card(82).who[0], { slot: "советник", text: "советник в запое", novyy: true, thread: { nit: "pyanstvo", step: "запой" } });
  assert.deepEqual(card(121).who.map((r) => [r.slot, r.text ?? null]), [["подьячий", null], ["ревизор", "или"], ["староста", "старосты"], ["писарь", "писарь"]]);
});

test("кто решает: у личного, должностного и пересечения — слоты или помета; у стола — Сенешаль", () => {
  for (const c of DECK) {
    if (!c.variants.length) { assert.equal(c.reshaet, undefined, `${c.id}: решать нечего`); continue; }
    const d = cardDecider(c);
    if (c.level !== "stol") assert.ok(c.reshaet, `${c.id}: кто решает`);
    if (d.kto === "roli") {
      assert.ok(d.slots.length >= 1 && d.slots.every((s) => slotsOf(c).includes(s)), `${c.id}: решает слот карточки`);
      // решающий — человек, а не толпа: должность, служба, двор, пришлый
      for (const s of d.slots) assert.ok(!roleWord(s).mnogo || s === "семья", `${c.id}: решает {${s}}`);
    }
  }
  const by = (k: string) => nums(DECK.filter((c) => c.reshaet?.kto === k));
  // «тот, до кого дошло»; где варианты судьи, а судьи в ролях не было, решает слот «старший» (И33а; koloda.md, раздел 9, ответ 2)
  assert.deepEqual(by("doshlo"), [13, 28, 39]);
  assert.deepEqual(nums(DECK.filter((c) => c.reshaet?.kto === "roli" && c.reshaet.slots.join() === "старший")), [18, 21, 24, 81, 86, 87, 132]);
  assert.deepEqual(by("za_glavnogo"), [75]);
  // варианты Сенешаля у карточки, которая ещё не поднялась на стол
  assert.deepEqual(by("seneschal"), [78, 93, 94, 138]);
  assert.equal(by("roli").length, 56);
  // стол без пометы — Сенешаль; единственный стол со слотом — 116 «Сманить двор»: открытый для деревни
  assert.deepEqual(DECK.filter((c) => c.level === "stol" && c.reshaet).map((c) => [c.n, cardDecider(c)]), [[116, { kto: "roli", slots: ["староста"] }]]);
  assert.deepEqual(cardDecider(DECK[1]), { kto: "seneschal" });
  assert.deepEqual([cardDecider(DECK[0]), cardDecider(DECK[75])], [{ kto: "roli", slots: ["староста", "староста соседа"] }, { kto: "roli", slots: ["писарь", "ключник", "староста"] }]);
});

test("«держит»: совесть — у вариантов «по душе лукавым», кроме семи без обмана; страх и верность — разметкой; «правило» в карточку не пишется", () => {
  // лукавые варианты, где обмана нет: розыск, проволочка, торг (И33а; koloda.md, раздел 9, ответ 3); у 46.2 «проверить вестью» совесть осталась
  const BEZ_OBMANA = ["10.3", "92.4", "100.2", "118.4", "136.4", "141.2", "141.4"];
  const V = DECK.flatMap((c) => c.variants.map((v, i) => ({ id: `${c.n}.${i + 1}`, v })));
  for (const { id, v } of V) {
    for (const h of v.derzhit ?? []) assert.ok(["sovest", "strakh", "vernost"].includes(h), `${id}: удержка ${h}`);
    if (v.words.includes("лукавство")) assert.equal(!!v.derzhit?.includes("sovest"), !BEZ_OBMANA.includes(id), `${id}: лукавый вариант и совесть`);
    if (v.derzhit) assert.equal(new Set(v.derzhit).size, v.derzhit.length, `${id}: удержка дважды`);
  }
  const s = (h: string) => V.filter((x) => x.v.derzhit?.includes(h as never)).map((x) => x.id);
  const lukavykh = V.filter((x) => x.v.words.includes("лукавство")).length;
  assert.deepEqual([lukavykh, s("sovest").length, s("strakh").length, s("vernost").length, V.filter((x) => x.v.derzhit).length], [32, 29, 23, 11, 41]);
  assert.ok(DECK[45].variants[1].derzhit!.includes("sovest"), "46.2: ложная весть — ложь");
  // у 141.4 страх остался: «Ратша узнает — напор вверх»
  assert.deepEqual(DECK[140].variants[3].derzhit, ["strakh"]);
  // совесть сверх лукавых — ложь в книге и отчёте, отступное
  assert.deepEqual(V.filter((x) => x.v.derzhit?.includes("sovest") && !x.v.words.includes("лукавство")).map((x) => x.id), ["97.2", "102.2", "118.2", "129.3"]);
  assert.deepEqual(s("vernost"), ["19.2", "26.2", "26.3", "43.2", "62.4", "76.1", "82.1", "82.4", "124.3", "126.2", "128.3"]);
  // страх — по словам исхода: «если узнают», «тайна», «найдёт — пеня», «спросят»
  for (const id of s("strakh")) {
    const v = V.find((x) => x.id === id)!.v;
    assert.match(v.outcome.text, /узна|найд|пойма|вскро|всплыв|тайн|пен[яюи]|опал|спрос|поймёт|донос|вербует/, `${id}: слова страха в исходе`);
  }
  // сговор писаря (76): согласиться — против совести и верности
  assert.deepEqual(DECK[75].variants.map((v) => v.derzhit), [["sovest", "vernost"], undefined, undefined, undefined]);
});

test("«разговор» — вариант, где Сенешаль говорит с человеком: слот собеседника объявлен", () => {
  const V = DECK.flatMap((c) => c.variants.map((v, i) => ({ id: `${c.n}.${i + 1}`, v, c })));
  for (const { id, v, c } of V.filter((x) => x.v.razgovor)) {
    assert.ok(slotsOf(c).includes(v.razgovor!), `${id}: собеседник {${v.razgovor}}`);
    // вариант может достаться Сенешалю: карточка стола, поднимается на стол или отдана ему разметкой
    assert.ok(c.level === "stol" || c.rises === "stol" || cardDecider(c).kto !== "roli", `${id}: разговор у варианта, который Сенешалю не достанется`);
  }
  assert.equal(V.filter((x) => x.v.razgovor).length, 35);
  const razgovor = (n: number) => DECK[n - 1].variants.map((v) => v.razgovor ?? null);
  // «поговорить с глазу на глаз», «помирить», «наедине, по её вере» (svyazi.md, 9.4)
  assert.deepEqual([razgovor(67), razgovor(63), razgovor(73)], [["ключник", null, null, null], [null, null, null, "десятник"], [null, null, "староста", null]]);
});

test("исходы: у каждого варианта — поле, отложенный исход или фактура; вопросов не осталось; новые поля и отложенный исход — из словарей", () => {
  const V = DECK.flatMap((c) => c.variants.map((v, i) => ({ id: `${c.n}.${i + 1}`, o: v.outcome, c })));
  const fields = (o: CardOutcome) => Object.keys(o).filter((k) => k !== "text");
  assert.equal(V.length, 473);   // 472 по разметке И33 и 54.5 «Отказать скупщику» (И37г1г)
  for (const { id, o, c } of V) {
    assert.ok(fields(o).length >= 1, `${id}: исход не размечен`);
    // фактура — только когда больше ничего нет: строка летописи, состояния не меняет
    if (o.faktura) assert.deepEqual(fields(o), ["faktura"], `${id}: фактура рядом с полем`);
    assert.ok(!("vopros" in o), `${id}: помета «вопрос» снята (И33а)`);
    if (o.mesto) assert.ok(ids(DECK_PLACES).includes(o.mesto.mesto) && [1, -1].includes(o.mesto.v), `${id}: ступень места`);
    if (o.ukrytie) assert.ok([...PLACES].includes(o.ukrytie.derevnya) && [1, -1].includes(o.ukrytie.v), `${id}: укрытие`);
    if (o.ruki) assert.ok(o.ruki.kto, `${id}: чьи руки заняты`);
    if (o.rabota) assert.ok(o.rabota.chto && ["da", "net", "napolovinu"].includes(o.rabota.sdelana), `${id}: работа`);
    if (o.nit?.kak) assert.ok(["spit", "stoit", "vniz"].includes(o.nit.kak), `${id}: что с нитью`);
    for (const d of o.otlozhen ?? []) {
      // слова — из исхода варианта или из строки «Шкалы» карточки
      const nachalo = d.text.split(";")[0].split(" — ")[0].slice(0, 12);
      assert.ok(d.text && [o.text, ...(c.shkaly ?? [])].some((x) => x.includes(nachalo)), `${id}: отложенный исход — словами карточки`);
      assert.ok(d.esli.length >= 1 || d.srok || d.card || d.budet, `${id}: у отложенного исхода нет ни условия, ни срока`);
      if (d.card) assert.ok(DECK.some((x) => x.id === d.card) && d.card !== c.id, `${id}: отложенный исход ведёт на ${d.card}`);
      if (d.budet) assert.ok(!DECK.some((x) => x.name === d.budet), `${id}: «${d.budet}» уже есть в колоде`);
      if (d.pole?.nit) assert.ok(ids(THREADS).includes(d.pole.nit.nit) && (!d.pole.nit.step || stepOf(d.pole.nit.nit, d.pole.nit.step)), `${id}: нить в отложенном исходе`);
      for (const s of d.pole?.shkala ?? []) assert.equal(SCALE_FORCE[s.scale], s.sila, `${id}: шкала в отложенном исходе`);
    }
  }
  const n = (f: (o: CardOutcome) => unknown) => V.filter((x) => f(x.o)).length;
  // 194 варианта были без полей (svyazi.md, 10.2); теперь размечен каждый
  assert.deepEqual([n((o) => o.otlozhen), V.reduce((s, x) => s + (x.o.otlozhen?.length ?? 0), 0), n((o) => o.faktura)], [105, 105, 42]);
  // 31 вариант, где были вопросы автору, — тремя полями: знание, слава марки, человек (И33а)
  assert.deepEqual([n((o) => o.znanie), n((o) => o.slava), n((o) => o.chelovek)], [17, 9, 5]);
  // три новых поля рода «переводится в поля»: ступень места и укрытие деревни; руки заняты до срока; работа сделана или нет
  assert.deepEqual([n((o) => o.mesto), n((o) => o.ukrytie), n((o) => o.ruki), n((o) => o.rabota)], [4, 14, 24, 10]);
  const out = (n1: number, v: number) => DECK[n1 - 1].variants[v - 1].outcome;
  // «тын в покос» (59): работа сделана, не сделана, наполовину
  assert.deepEqual([1, 2, 3, 4].map((v) => out(59, v).rabota?.sdelana), ["da", "net", "napolovinu", "da"]);
  assert.deepEqual(out(59, 2).ukrytie, { derevnya: "verkhnyaya", v: -1 });
  assert.deepEqual(out(136, 1).ruki, { kto: "мужики на гати", do: "две недели" });
  // отложенный исход: условие и срок (10.2) — «через сезон видно, чей он», «если он лихой — гнездо», «если узнают — недоимка»
  assert.deepEqual(out(47, 3).otlozhen, [{ esli: [], srok: "через сезон", text: "видно, [пришлый:чей он|чья она]" }]);
  assert.deepEqual(out(47, 1).otlozhen, [{ esli: [naNiti("пришлый", "proshloe", undefined, "лихой")], text: "гнездо лиха" }]);
  assert.deepEqual(out(103, 2).otlozhen![0].esli, [u.bylo("uznali")]);
  assert.equal(out(103, 2).otlozhen![0].pole!.zhetonHod!.chto, "sorvan");
  // «закрыт» у жетона (И33а): долг отдан мёдом — слово сдержано
  // 54.3 — мёд заимодавцу в рост: вклад в жетон роста полем «мёд на торгу», а не слово «закрыт» (И37г1б)
  assert.deepEqual([out(54, 3).zhetonHod, out(54, 3).myod], [undefined, "rost"]);
  // развилка «по случаю» и «по натуре» — тоже записью с условием
  assert.deepEqual(out(13, 2).otlozhen![0].esli, [u.mir("sluchay")]);
  assert.deepEqual(out(78, 3).otlozhen![0].esli, [u.chelovek("priznak", { rol: "хозяин нити", text: "по натуре" })]);
});

test("знание, слава марки, человек: три поля исхода из ответов автора (И33а)", () => {
  const V = DECK.flatMap((c) => c.variants.map((v, i) => ({ id: `${c.n}.${i + 1}`, o: v.outcome, c })));
  const pick = (f: (o: CardOutcome) => unknown) => V.filter((x) => f(x.o)).map((x) => x.id);
  assert.deepEqual(pick((o) => o.znanie), ["9.3", "10.3", "16.1", "36.1", "45.4", "46.2", "47.4", "48.4", "58.1", "58.3", "80.2", "84.4", "90.4", "94.2", "100.2", "116.2", "118.4"]);
  assert.deepEqual(pick((o) => o.slava), ["8.3", "9.1", "9.2", "43.3", "47.2", "56.1", "92.1", "92.2", "135.4"]);
  assert.deepEqual(pick((o) => o.chelovek), ["82.1", "94.1", "94.3", "125.3", "130.1"]);
  const person = (id: string, at: string, c: DeckCard, p: NonNullable<CardOutcome["chelovek"]>) => {
    assert.ok(PERSON_CHANGES[p.chto], `${id}: что с человеком`);
    assert.ok(p.kto === "Сенешаль" || slotsOf(c).includes(p.kto) || at === "ветвь", `${id}: человек {${p.kto}} — не слот карточки`);
    // поправка весов — желание или удержка и сторона; переход — в круг; уход — без довесков
    if (p.chto === "vesy") assert.ok((p.want ? ids(WANTS).includes(p.want) : ids(HOLDS).includes(p.hold!)) && [1, -1].includes(p.v!), `${id}: поправка весов`);
    if (p.chto === "krug") assert.ok(CIRCLES[p.kuda!], `${id}: круг`);
    // черта — из мешка; поправка весов рядом с ней — только при условии: «место» вверх — у честолюбивого (И33б)
    if (p.chto === "cherta") assert.ok(BAG.some((t) => t.id === p.trait) && (!p.want || (p.esli && POLES.includes(p.esli) && p.v)), `${id}: черта человеку`);
    if (p.chto === "krug" || p.chto === "ukhod") assert.ok(!p.want && !p.hold && p.v === undefined && !p.trait, `${id}: лишнее у ухода или перехода`);
    assert.equal(!!p.kuda, p.chto === "krug", `${id}: «куда» — только у перехода`);
  };
  const know = (id: string, c: DeckCard, z: NonNullable<CardOutcome["znanie"]>) => {
    assert.ok(KNOW_KINDS[z.kak] && z.chto, `${id}: знание`);
    if (z.o) assert.ok(slotsOf(c).includes(z.o), `${id}: знание о {${z.o}}, а слота нет`);
    if (z.kanal) assert.ok(ids(CHANNELS).includes(z.kanal), `${id}: канал знания`);
  };
  for (const { id, o, c } of V) {
    if (o.znanie) know(id, c, o.znanie);
    if (o.slava) assert.ok([1, -1].includes(o.slava.v) && (o.slava.slovo === undefined || o.slava.slovo.startsWith("здесь ")), `${id}: слава марки`);
    if (o.chelovek) person(id, "исход", c, o.chelovek);
    for (const b of (o.otlozhen ?? []).flatMap((d) => d.vetvi ?? [])) {
      if (b.pole?.znanie) know(id, c, b.pole.znanie);
      if (b.pole?.chelovek) person(id, "ветвь", c, b.pole.chelovek);
    }
  }
  const out = (n1: number, v: number) => DECK[n1 - 1].variants[v - 1].outcome;
  // раскрытие — где карточка говорит о всей цепочке: «почему уходит», «кто пустил слух», «правда может выйти наружу»
  assert.deepEqual(pick((o) => o.znanie?.kak === "raskrytie"), ["9.3", "10.3", "16.1", "36.1", "116.2"]);
  assert.deepEqual(out(9, 3).znanie, { kak: "raskrytie", o: "поселенец", chto: "почему уходит; может открыться нить", mozhet: true });
  // цепочка уходит наружу — к Ратше, к лицу лиха: эта ссылка открывается догадкой (svyazi.md, 16.2)
  assert.deepEqual(pick((o) => o.znanie?.naruzhu), ["10.3", "45.4", "48.4", "84.4"]);
  assert.deepEqual(pick((o) => o.znanie?.kanal === "ushi"), ["10.3", "58.3", "80.2", "90.4", "100.2"]);
  // слава марки: вверх — «отпустить с коровой», гостиный двор, «здесь не выдают»; вниз — остальные шесть
  assert.deepEqual(pick((o) => o.slava?.v === 1), ["9.2", "56.1", "92.1"]);
  assert.deepEqual([out(9, 1).slava, out(92, 1).slava, out(43, 3).slava], [{ v: -1, slovo: "здесь строго" }, { v: 1, slovo: "здесь не выдают" }, { v: -1, slovo: "здесь выдают" }]);
  // человек: поправка весов, переход круга, уход
  assert.deepEqual(out(94, 1).chelovek, { kto: "Сенешаль", chto: "vesy", want: "novoe", v: 1 });
  assert.deepEqual(out(94, 3).chelovek, { kto: "пришлый", chto: "krug", kuda: "blizhnie" });
  assert.deepEqual([out(125, 3).chelovek, out(130, 1).chelovek], [{ kto: "служилый", chto: "ukhod" }, { kto: "меченый", chto: "ukhod" }]);
  // прежние поля у этих вариантов целы
  assert.deepEqual([out(45, 4).delo, out(58, 1).tyagota, out(56, 1).mesto, out(82, 1).rabota?.sdelana], ["v_stavku", true, { mesto: "korchma", v: 1 }, "napolovinu"]);
});

test("развилки отложенных исходов: у каждой ветви «по случаю» и «по натуре» — свои поля, «ничего», карточка или вопрос автору (И33а)", () => {
  const D = DECK.flatMap((c) => c.variants.flatMap((v, i) => (v.outcome.otlozhen ?? []).map((d) => ({ id: `${c.n}.${i + 1}`, d, c, o: v.outcome }))));
  const rodOf = (d: (typeof D)[number]["d"]) => {
    const list = flatConds(d.esli);
    return list.some((x) => x.rod === "mir" && x.chto === "sluchay") ? "sluchay" : list.some((x) => x.rod === "chelovek" && x.chto === "priznak") ? "natura" : null;
  };
  const LIKES = [...POLES, ...ids(WANTS), ...ids(HOLDS), "osnova"];
  for (const { id, d, c } of D) {
    assert.equal(!!d.vetvi, !!rodOf(d), `${id}: ветви — у развилки и только у неё`);
    if (!d.vetvi) continue;
    assert.ok(d.vetvi.length >= 1 && !d.pole, `${id}: поля развилки — у ветвей`);
    assert.equal(new Set(d.vetvi.map((b) => b.text)).size, d.vetvi.length, `${id}: ветвь дважды`);
    for (const b of d.vetvi) {
      const at = `${id}, «${b.text}»`;
      assert.ok(b.text, at);
      // одно из: поля, ничего, карточка; вопрос — сам или рядом с полем
      assert.equal([(!!b.pole && !b.card) || !!b.vopros, !!b.nichego, !!b.card].filter(Boolean).length, 1, `${at}: поля, «ничего», карточка или вопрос`);
      if (b.pole) assert.ok(Object.keys(b.pole).length >= 1, `${at}: пустые поля`);
      if (b.vopros) assert.ok(BRANCH_QUESTIONS[b.vopros], `${at}: вопрос`);
      if (b.card) assert.ok(DECK.some((x) => x.id === b.card) && b.card === d.card, `${at}: карточка ветви — та же, что у отложенного исхода`);
      for (const k of b.po ?? []) assert.ok(LIKES.includes(k), `${at}: метка ${k}`);
      // «по натуре» выбирают веса человека: метки у каждой ветви; «по случаю» — без меток
      assert.equal(!!b.po?.length, rodOf(d) === "natura", `${at}: «кому по душе» — у ветви по натуре`);
      const p = b.pole ?? {};
      if (p.nit) assert.ok(ids(THREADS).includes(p.nit.nit) && (!p.nit.step || stepOf(p.nit.nit, p.nit.step)), `${at}: нить`);
      for (const s of p.shkala ?? []) assert.equal(SCALE_FORCE[s.scale], s.sila, `${at}: шкала`);
      if (p.mesto) assert.ok(ids(DECK_PLACES).includes(p.mesto.mesto), `${at}: место`);
      for (const r of p.otnosheniya ?? []) assert.ok(r.kto && [1, -1].includes(r.v), `${at}: отношения`);
      if (p.zhetonHod) assert.ok(c.variants.length && p.zhetonHod.zheton, `${at}: жетон`);
    }
    // ветви расходятся: двух одинаковых исходов у развилки нет
    assert.equal(new Set(d.vetvi.map((b) => JSON.stringify({ ...b, text: "", po: [] }))).size, d.vetvi.length, `${id}: ветви с одним исходом`);
  }
  const F = D.filter((x) => x.d.vetvi);
  const B = F.flatMap((x) => x.d.vetvi!.map((b) => ({ id: x.id, b })));
  // 52 развилки: 24 — по случаю, 28 — по натуре; ветвей 104
  assert.deepEqual([F.length, F.filter((x) => rodOf(x.d) === "sluchay").length, F.filter((x) => rodOf(x.d) === "natura").length, B.length], [52, 24, 28, 104]);
  const k = (f: (b: (typeof B)[number]["b"]) => unknown) => B.filter((x) => f(x.b)).length;
  assert.deepEqual([k((b) => b.pole), k((b) => b.nichego), k((b) => b.card), k((b) => b.vopros)], [67, 34, 3, 0]);
  // одна ветвь — только у 65.3: «староста решит по-своему»; три — у 78.3: покается, затаится или сбежит
  assert.deepEqual(F.filter((x) => x.d.vetvi!.length !== 2).map((x) => [x.id, x.d.vetvi!.length]), [["65.3", 1], ["78.3", 3]]);
  // ветви, которые не легли в поля, — вопросами автору (koloda.md, раздел 9)
  const q = (v: string) => B.filter((x) => x.b.vopros === v).map((x) => x.id);
  // десять ветвей были вопросами автору; по его ответам (И33б) все легли в поля — вопросов не осталось
  assert.deepEqual(Object.keys(BRANCH_QUESTIONS).flatMap((v) => q(v)), []);
  const pole = (n: number, v: number, i: number) => DECK[n - 1].variants[v - 1].outcome.otlozhen![0].vetvi![i].pole!;
  // здоровье: роженица или ребёнок, человек порван, плот перевернулся
  assert.deepEqual(pole(34, 2, 1).zdorovye, { kto: "роженица", ili: "ребёнок", chto: "slyog", izredka: "pogib" });
  assert.deepEqual(pole(34, 1, 1), { otnosheniya: [{ kto: "туллы", v: -1 }], zdorovye: { kto: "роженица", ili: "ребёнок", chto: "slyog", izredka: "pogib" } });
  assert.deepEqual(pole(55, 2, 1).zdorovye, { kto: "тот, кто бежал за конём", chto: "ranen", trait: "staraya_rana", izredka: "pogib" });
  assert.equal(pole(57, 3, 1).zdorovye!.chto, "slyog");
  // скот и кони — достатком двора на ступень вниз; причина «зверь» — на весах главы; конь служилого — он пеший до покупки
  assert.deepEqual([pole(17, 2, 1).dostatok, pole(55, 1, 1).dostatok], [{ kto: "один-два двора деревни", v: -1, prichina: "zver" }, { kto: "хозяин коня", v: -1, peshiy: true }]);
  // земля — доля места: мельница пополам с соседями; кромка — зверь у деревни до конца сезона; сведение палаты о дворах — правда
  assert.deepEqual(pole(4, 2, 1), { dolya: { mesto: "melnitsa", chto: "popolam" } });
  assert.deepEqual(pole(65, 1, 1), { nabeg: { derevnya: "derevnya", do: "до конца сезона" } });
  assert.deepEqual(pole(95, 1, 0), { svedenie: { sila: "svetlost", o: "дворы", pravda: true, zheton: "подать" } });
  // лесные услышали — доверие стороны вверх; потеряли человека — у родни нить «пропавший»; помощник вырос — черта «Набил руку»
  assert.deepEqual(pole(18, 2, 1), { otnosheniya: [{ kto: "лесные", v: 1 }] });
  assert.deepEqual(pole(70, 1, 0).chelovek, { kto: "помощник", chto: "cherta", trait: "nabil_ruku", want: "mesto", v: 1, esli: "chestolyubie+" });
  const vetvi = (n: number, v: number) => DECK[n - 1].variants[v - 1].outcome.otlozhen![0].vetvi!;
  assert.deepEqual(vetvi(13, 2), [
    { text: "нашли лёжку", pole: { znanie: { kak: "sled", chto: "лёжка зверя" } } }, { text: "потеряли человека", pole: { nit: { nit: "propavshiy", u: "родня пропавшего" } } },
  ]);
  assert.deepEqual(vetvi(78, 3).map((b) => [b.text, b.po]), [["покается", ["sovest"]], ["затаится", ["smelost-"]], ["сбежит", ["strakh"]]]);
  assert.deepEqual(vetvi(66, 4), [{ text: "жернов выдержал", nichego: true }, { text: "жернов треснул", pole: { mesto: { mesto: "melnitsa", v: -1 } } }]);
  assert.deepEqual(vetvi(137, 4)[1], { text: "раненые", card: "vykhodila_ranenogo" });
  // недоимка на смотре (71.2): жетон сорван — в ветви «воевода не принял»
  assert.equal(vetvi(71, 2)[1].pole!.zhetonHod!.chto, "sorvan");
  // поле у отложенного исхода без развилки осталось на месте: «если узнают — недоимка»
  assert.equal(D.filter((x) => x.d.pole).length, 8);
});

test("карточки лиха 41–50: условие «лихо не ниже ступени» и вес выше на ступенях над ней (И33а; likho.md, раздел 2)", () => {
  const STEPS: readonly string[] = STATE_WORDS.likho;
  const low = (c: DeckCard) => flatConds(c.usl).find((x) => x.rod === "likho" && x.chto === "stupen" && x.ot);
  const L = DECK.filter((c) => c.n >= 41 && c.n <= 50);
  assert.ok(L.every((c) => c.tags?.includes("likho")));
  for (const c of L) {
    const cond = low(c);
    assert.ok(cond && STEPS.includes(cond.slovo!), `${c.n}: нижняя ступень лиха`);
    // вес — на ступени сразу над нижней и выше
    assert.deepEqual(c.ves, [{ esli: u.likho("stupen", { slovo: STEPS[STEPS.indexOf(cond!.slovo!) + 1], ot: true }), v: 1 }], `${c.n}: вес над нижней ступенью`);
  }
  assert.deepEqual(L.map((c) => low(c)!.slovo), ["воруют", "шалят", "тихо", "шалят", "шалят", "воруют", "шалят", "воруют", "шалят", "тихо"]);
  // веса у остальной колоды нет; у 91 и 104 условие лиха прежнее
  assert.deepEqual(nums(DECK.filter((c) => c.ves)), [41, 42, 43, 44, 45, 46, 47, 48, 49, 50]);
  assert.deepEqual([low(DECK[90])!.slovo, flatConds(DECK[103].usl)[0].slovo], ["воруют", "лихие люди"]);
  // прежние условия карточек на месте
  assert.deepEqual(DECK[49].usl.map((x) => ("ili" in x ? "ili" : `${x.rod}.${x.chto}`)), ["vremya.god", "ispytanie.uslovie", "likho.stupen"]);
});

test("«выше» — условиями словаря; «дальше» — ссылкой или заметкой: строк только словами не осталось", () => {
  for (const c of DECK) {
    assert.equal(!!c.vyshe, !!c.vysheUsl?.length, `${c.id}: «выше» условиями`);
    for (const d of c.dalshe) {
      assert.equal([!!d.card || !!d.nit || !!d.budet, !!d.zametka].filter(Boolean).length, 1, `${c.id}: «${d.text}» — ссылка или заметка`);
      if (d.card) assert.ok(DECK.some((x) => x.id === d.card), `${c.id}: «дальше» на ${d.card}`);
      if (d.step) assert.ok(d.nit && stepOf(d.nit, d.step), `${c.id}: ступень «${d.step}»`);
    }
  }
  assert.equal(DECK.filter((c) => c.vysheUsl).length, 30);
  // поднимается, а строки «выше» нет — дело идёт на стол, если участники не сошлись (10.3)
  assert.deepEqual(nums(DECK.filter((c) => c.rises && c.rises !== "molva" && !c.vyshe)), [5, 14, 45, 81, 93, 94, 125, 126, 127, 128, 131, 132, 133, 138]);
  const D = DECK.flatMap((c) => c.dalshe);
  // 59 строк были словами: 16 — на карточки, которых ещё нет, 3 стали ссылками на нить, 40 остались заметками
  const skolko = (f: (d: (typeof D)[number]) => unknown) => D.filter(f).length;
  assert.deepEqual([D.length, skolko((d) => d.card), skolko((d) => d.nit), skolko((d) => d.budet), skolko((d) => d.zametka)], [211, 80, 76, 16, 40]);
  assert.deepEqual(DECK[0].vysheUsl, [u.bylo("ne_soshlis"), u.sila("na_roli", { sila: "ratsha", text: "сосед — Ратша" })]);
  assert.deepEqual(DECK[76].dalshe[0], { text: "обошлось — у взявшего черта «Нечист на руку» (скрытая), нить на «привычке»", nit: "dengi", step: "привычка" });
});

test("следы: ясность по умолчанию — по каналу; след без канала — на виду, с каналом по тексту или оговорка", () => {
  assert.deepEqual(Object.keys(CHANNEL_YASNOST).sort(), ids(CHANNELS).sort());
  assert.deepEqual([CHANNEL_YASNOST.ushi, CHANNEL_YASNOST.molva, CHANNEL_YASNOST.vid, CHANNEL_YASNOST.doklad, CHANNEL_YASNOST.vedomost, CHANNEL_YASNOST.mesto],
    ["smutno", "smutno", "zametno", "zametno", "yasno", "yasno"]);
  const T = DECK.flatMap((c) => c.traces.map((t) => ({ n: c.n, t })));
  for (const { n, t } of T) {
    assert.ok(CLARITY[traceYasnost(t)], `${n}: ясность`);
    if (t.poTekstu) assert.ok(t.gde.length === 1, `${n}: канал по тексту — один`);
    if (t.zametka) assert.ok(!t.gde.length, `${n}: оговорка — не след`);
  }
  // 13 следов без канала: четырём канал дан по тексту строки, два — оговорки («почти никаких»), семь — дело само на виду
  assert.deepEqual([nums2(T, (t) => !!t.poTekstu), nums2(T, (t) => !!t.zametka)], [[48, 106, 107, 109], [109, 111]]);
  assert.deepEqual(nums2(T, (t) => !t.gde.length && !t.zametka), [92, 95, 96, 101, 108, 119, 122]);
  const tr = (n: number, i: number) => DECK[n - 1].traces[i];
  // карточка называет ясность — берётся она; не называет — по каналу; на виду — «громко»
  const yas = (n: number, i: number) => traceYasnost(tr(n, i));
  assert.deepEqual([yas(92, 0), yas(96, 0), yas(1, 0), yas(1, 1), yas(2, 1)], ["yasno", "gromko", "zametno", "smutno", "yasno"]);
  assert.deepEqual(tr(106, 1), { gde: ["mesto"], text: "деревни ворчат", poTekstu: true });
  // два канала у следа — у каждого своя ясность
  assert.deepEqual([traceYasnost(tr(13, 0), "ushi"), traceYasnost(tr(13, 0), "prisutstvie")], ["smutno", "zametno"]);
});
function nums2<T>(list: { n: number; t: T }[], f: (t: T) => boolean): number[] { return list.filter((x) => f(x.t)).map((x) => x.n); }

test("ступени нитей: у каждой из 120 — род шага; последняя ступень нити — развязка; двойной ступени — оба рода", () => {
  assert.deepEqual(ids(STEP_RODS), ["sam", "drugoy", "obstoyatelstvo", "razvyazka"]);
  const S = THREAD_DEFS.flatMap((t) => t.steps.map((s, i) => ({ id: `${t.id}.${i + 1}`, s, last: i === t.steps.length - 1 })));
  assert.equal(S.length, 120);
  for (const { id, s, last } of S) {
    assert.ok(s.rod.length >= 1 && s.rod.length <= 2 && s.rod.every((r) => ids(STEP_RODS).includes(r)) && new Set(s.rod).size === s.rod.length, `${id}: род шага`);
    assert.equal(s.rod.includes("razvyazka"), last, `${id}: развязка — последняя ступень и только она`);
    if (last) assert.deepEqual(s.rod, ["razvyazka"], `${id}: у развязки один род`);
  }
  const main = (r: string) => S.filter((x) => x.s.rod[0] === r).map((x) => x.id);
  // свой счёт по главному условию строки «вверх»; прикидка чата в svyazi.md, 11.4 — 17, 21, 52, 30
  assert.deepEqual(["sam", "drugoy", "obstoyatelstvo", "razvyazka"].map((r) => main(r).length), [18, 26, 46, 30]);
  // семнадцать ступеней «решает сам» из таблицы svyazi.md, 11.4, и «Срок» у «долга»: там «человек решает по весам»
  assert.deepEqual(main("sam"), ["dengi.1", "dolg.2", "azart.3", "posuly.1", "draka.1", "soglyadatay.1", "mest.1", "mest.3", "sabotazh.1", "khvor.1", "vina.1", "metka.1",
    "podsidet.3", "son.1", "propavshiy.3", "obet.1", "obet.2", "dobroe_imya.2"]);
  assert.deepEqual(S.filter((x) => x.s.rod.length === 2).map((x) => [x.id, ...x.s.rod]), [
    ["dengi.3", "obstoyatelstvo", "drugoy"], ["draka.3", "obstoyatelstvo", "drugoy"], ["lyubov.3", "drugoy", "obstoyatelstvo"], ["krov.2", "drugoy", "obstoyatelstvo"],
    ["rodnya.1", "drugoy", "obstoyatelstvo"], ["svoy_dvor.1", "drugoy", "obstoyatelstvo"],
  ]);
  // добрые нити шагают от обстоятельств и чужих решений: «сам» среди них только обет и «Слушают» у доброго имени
  const dobrye = THREAD_DEFS.filter((t) => t.sign === "dobraya").map((t) => t.id);
  assert.deepEqual(main("sam").filter((id) => dobrye.includes(id.split(".")[0] as never)), ["obet.1", "obet.2", "dobroe_imya.2"]);
});

test("ступени нитей: кто решает у «решает другой», метки чаш — из словарей, обстоятельство — условием словаря", () => {
  const CHASHI = [...POLES, ...ids(WANTS), ...ids(HOLDS), "obida", "dobro"];
  const DECIDERS = [...ids(HOLDER_ROLES), ...Object.keys(STEP_DECIDERS)];
  const S = THREAD_DEFS.flatMap((t) => t.steps.map((s, i) => ({ id: `${t.id}.${i + 1}`, s, t })));
  for (const { id, s, t } of S) {
    assert.equal(s.rod.includes("drugoy"), !!s.kto?.length, `${id}: «кто» — у «решает другой» и только у него`);
    for (const k of s.kto ?? []) assert.ok(DECIDERS.includes(k), `${id}: решает ${k}`);
    // держатель, названный решающим, — из держателей самой нити
    for (const k of s.kto ?? []) if (ids(HOLDER_ROLES).includes(k)) assert.ok(t.holders.includes(k as never), `${id}: ${k} не держит эту нить`);
    for (const k of [...(s.chashi?.vverkh ?? []), ...(s.chashi?.stop ?? [])]) assert.ok(CHASHI.includes(k), `${id}: метка чаши ${k}`);
    if (s.chashi) assert.ok((s.chashi.vverkh?.length ?? 0) + (s.chashi.stop?.length ?? 0) >= 1, `${id}: пустые чаши`);
    // условие «вверх» или «стоп» есть везде, где каталог даёт строку про обстоятельство
    if (s.rod[0] === "obstoyatelstvo") assert.ok((s.usl?.vverkh?.length ?? 0) + (s.usl?.stop?.length ?? 0) >= 1, `${id}: обстоятельство без условия`);
    if (s.usl?.vniz) assert.ok(s.down?.est, `${id}: условие «вниз», а шага назад у ступени нет`);
    if (s.down?.est) assert.ok(s.usl?.vniz?.length, `${id}: шаг назад без условия`);
  }
  // чаши есть у каждой ступени «решает сам»: шести, где каталог их не называл, — по таблице автора, с его заметкой (И33а; niti.md, раздел 10)
  assert.deepEqual(S.filter((x) => x.s.rod.includes("sam") && !x.s.chashi).map((x) => x.id), []);
  assert.deepEqual(S.filter((x) => x.s.chashi?.zametka).map((x) => x.id), ["dolg.2", "podsidet.3", "son.1", "propavshiy.3", "obet.1", "dobroe_imya.2"]);
  assert.equal(S.filter((x) => x.s.chashi).length, 24);
  const chashi = (nit: string, i: number) => { const c = threadDef(nit as never).steps[i - 1].chashi!; return [c.vverkh, c.stop]; };
  assert.deepEqual(chashi("dolg", 2), [["dengi", "gordost+"], ["pravilo", "strakh", "sovest"]]);
  assert.deepEqual(chashi("podsidet", 3), [["mesto", "chestolyubie+"], ["vernost", "sovest"]]);
  assert.deepEqual(chashi("son", 1), [["obshchitelnost+", "vera+"], ["obshchitelnost-", "strakh", "vera-"]]);
  assert.deepEqual(chashi("propavshiy", 3), [["blizkie", "smelost+"], ["pokoy", "smelost-"]]);
  assert.deepEqual(chashi("obet", 1), [["vera+", "pravilo", "chistaya_sovest"], ["terpenie-", "pokoy"]]);
  assert.deepEqual(chashi("dobroe_imya", 2), [["chistaya_sovest", "pochet", "obshchitelnost+"], ["pokoy", "gordost-"]]);
  assert.match(threadDef("podsidet").steps[2].chashi!.zametka!, /«копает» — лукавство и жёсткость/);
  assert.deepEqual(S.filter((x) => x.s.rod[0] === "drugoy" && x.s.chashi).map((x) => x.id), ["posuly.2", "draka.2", "soglyadatay.3", "son.3"]);
  const step = (nit: string, i: number) => threadDef(nit as never).steps[i - 1];
  // деньги, «Соблазн»: тянут нужда и слабый надзор, держат удержки — слова каталога
  assert.deepEqual(step("dengi", 1).chashi, { vverkh: ["dengi"], stop: ["sovest", "strakh", "vernost", "pravilo"] });
  assert.deepEqual(step("dengi", 1).usl!.vverkh!.map((c) => `${c.rod}.${c.chto}`), ["chelovek.dostatok", "mesto.prismotr"]);
  // страх тянет вверх, а не держит: метка, скрытая вина, хворь (svyazi.md, 11.4)
  for (const [nit, i] of [["metka", 1], ["vina", 1], ["khvor", 1]] as const) assert.ok(step(nit, i).chashi!.vverkh!.includes("strakh"), `${nit}: страх на чаше «вверх»`);
  // память обиды на чаше: драка и месть
  assert.ok(step("mest", 1).chashi!.vverkh!.includes("obida") && step("draka", 1).chashi!.vverkh!.includes("obida"));
  // где решает Сенешаль — «Просит» у «уйти», «надела», «своего дела», «Просит за своего», лес для «своего двора», приём «вернувшегося»
  for (const [nit, i] of [["uyti", 3], ["nadel", 3], ["svoe_delo", 2], ["rodnya", 1], ["svoy_dvor", 1], ["vernulsya", 3]] as const) {
    assert.ok(step(nit, i).kto!.includes("seneschal"), `${nit}: решает Сенешаль`);
  }
  assert.deepEqual(step("dolg", 3).kto, ["zaimodavets"]);
});

test("следы ступеней: 28 следов без канала — канал по тексту строки, оговорка или дело на виду; ясность — по ступени", () => {
  const T = THREAD_DEFS.flatMap((t) => t.steps.flatMap((s, i) => s.traces.map((x) => ({ t, i, x }))));
  assert.equal(T.length, 181);
  assert.deepEqual([T.filter((y) => y.x.poTekstu).length, T.filter((y) => y.x.zametka).length, T.filter((y) => !y.x.gde && !y.x.zametka).length], [11, 1, 16]);
  for (const { t, i, x } of T) {
    assert.ok(CLARITY[stepTraceYasnost(t, i, x)], `${t.id}: ясность следа`);
    if (x.gde) assert.ok(ids(CHANNELS).includes(x.gde), `${t.id}: канал`);
    if (x.poTekstu) assert.ok(x.gde, `${t.id}: канал по тексту`);
    if (x.zametka) assert.ok(!x.gde, `${t.id}: оговорка — не след`);
  }
  const dengi = threadDef("dengi");
  // каталог называет ясность — берётся она; иначе первая ступень — смутно, средние — по каналу, последняя — ясно, без канала — громко
  const sy = (t: typeof dengi, step: number, i: number) => stepTraceYasnost(t, step, t.steps[step].traces[i]);
  assert.deepEqual([sy(dengi, 0, 0), sy(dengi, 2, 1), sy(dengi, 2, 2), sy(dengi, 3, 1)], ["smutno", "zametno", "smutno", "yasno"]);
  assert.equal(sy(threadDef("pyanstvo"), 2, 0), "gromko");
  assert.deepEqual(threadDef("uyti").steps[3].traces[0], { gde: "mesto", text: "пустой двор с заколоченной дверью", poTekstu: true });
});

// ---------- третья пачка (И34): карточки 144–162 написаны сразу под разметку ----------
test("третья пачка: срок или сезон назван у каждой карточки, и у «любого месяца»; повод — условиями словаря, «или» — группой", () => {
  assert.equal(THIRD.length, 19);
  for (const c of THIRD) {
    assert.ok(c.kogda && WHEN_KINDS[c.kogda] && c.whenNote, `${c.id}: срок или сезон и слова «когда»`);
    assert.ok(c.usl.length >= 1 && c.povod, `${c.id}: повод словами и условиями`);
    // «зима — ледоход», «от ледохода до торга»: остальные месяцы — условием «выпадает и в эти месяцы»
    const m = flatConds(c.usl).filter((x) => x.rod === "vremya" && x.chto === "mesyatsy");
    assert.ok(m.length <= 1 && m.every((x) => x.mesyatsy!.length >= 1 && !x.mesyatsy!.includes(c.when)), `${c.id}: месяцы`);
    if (c.when === "lyuboy") assert.ok(c.kogda === "sezon" && !m.length, `${c.id}: любой месяц — сезон`);
  }
  assert.deepEqual(nums(THIRD.filter((c) => c.kogda === "srok")), [150, 155, 156, 157, 161]);
  assert.deepEqual(nums(THIRD.filter((c) => c.when === "lyuboy")), [144, 145, 146, 147, 148, 149]);
  // срез «Один месяц» стоит на ледоходе: в него попадают все тринадцать карточек 150–162
  const vLedokhod = (c: DeckCard) => c.when === "ledokhod" || flatConds(c.usl).some((x) => x.chto === "mesyatsy" && x.mesyatsy!.includes("ledokhod"));
  assert.deepEqual(nums(THIRD.filter((c) => c.n >= 150 && !vLedokhod(c))), []);
  assert.deepEqual([THIRD.reduce((s, c) => s + c.usl.length, 0), THIRD.reduce((s, c) => s + flatConds(c.usl).length, 0), THIRD.flatMap(cardConds).length], [46, 66, 88]); // 85-е — вес у 158 «Знамение»: реже, когда колокол стянут обручем (173); 86-е — «или земля» у 161 «У околицы» (И37г2);
  // И37е: у 154 «Ряд на подпись» повод — скупщик побывал (одно условие вместо двух); у 151 «Ямы до смотра» — «зверь у кромки» и группа «или» о следах у села; у 158 — колокол в группе «или»
  const card = (n: number) => FULL[n - 1];
  // 144 «Просит»: семь нитей на ступени просьбы — группой «или», и Сенешаль там, куда проситель дойдёт
  assert.deepEqual(card(144).usl.map((x) => ("ili" in x ? x.ili.map((y) => `${y.nit} «${y.step}»`) : `${x.rod}.${x.chto}`)), [
    ["uyti «просит»", "nadel «просит»", "svoe_delo «просит»", "svoy_dvor «лес»", "vernulsya «пришёл»", "rodnya «просит за своего»", "dolg «на крючке»"], "seneschal.gde",
  ]);
  // условия повода и таблица просьб 144 называют одни и те же нити и ступени
  assert.deepEqual(flatConds(card(144).usl).filter((x) => x.nit).map((x) => [x.nit, x.step]), card(144).prosby!.map((p) => [p.nit, p.step]));
  assert.deepEqual(card(145).usl, [u.seneschal("zapis", { rol: "тот, о ком след", text: "Сенешаль вынес на стол догадку или ясный след из своих записей (svyazi.md, 14 и 16.3)" })]);
  // 151 (И37е, ответ автора 2): повод опущен до «зверь у кромки» при свежих следах у села — у деревни нет укрытия; при «зверь у сёл» следы есть и так
  assert.deepEqual(card(151).usl.slice(1), [
    u.kromka("natisk", { slovo: "зверь у кромки", ot: true }),
    u.ili(u.kromka("natisk", { slovo: "зверь у сёл", ot: true }), u.kromka("ukrytie", { net: true, text: "свежие следы у села: укрытие деревни — «нет»" })),
    u.zheton("lezhit", { zheton: "люди к смотру" }),
  ]);
  assert.deepEqual(card(152).usl[1], u.ili(u.khozyaystvo("khleb", { slovo: "впритык" }), u.khozyaystvo("khleb", { slovo: "не хватит" })));
  // 147 — ступень «Продавили» у того, кто идёт сам: прямой, гордый или вспыльчивый
  assert.deepEqual(flatConds(card(147).usl).filter((x) => x.pole).map((x) => x.pole), ["chestnost+", "gordost+", "terpenie-"]);
});

test("третья пачка: роли — слот словаря или толпа; кто решает; «держит» и «разговор» — как названо в карточке", () => {
  const crowds = [...ids(LINK_GROUPS), ...Object.keys(CROWDS_EXTRA)];
  for (const c of THIRD) {
    const slots = slotsOf(c);
    assert.equal(new Set(slots).size, slots.length, `${c.id}: слот дважды`);
    for (const r of c.who) {
      assert.equal([!!r.slot, !!r.tolpa, !!r.k].filter(Boolean).length, 1, `${c.id}: «${r.text}» — слот, толпа или уточнение`);
      if (r.slot) assert.doesNotThrow(() => roleWord(r.slot!), `${c.id}: {${r.slot}}`);
      if (r.tolpa) assert.ok(crowds.includes(r.tolpa) && r.text, `${c.id}: толпа ${r.tolpa}`);
      // слот карточка называет сама: пометы «слот разметки» нет
      assert.ok(!r.novyy, `${c.id}: {${r.slot}} — слот назван в карточке`);
    }
    const d = cardDecider(c);
    assert.equal(c.level === "stol", d.kto === "seneschal", `${c.id}: стол — Сенешаль, остальное — слоты`);
    if (d.kto === "roli") assert.ok(d.slots.every((s) => slots.includes(s) && !roleWord(s).mnogo), `${c.id}: решает слот карточки`);
  }
  assert.deepEqual(THIRD.filter((c) => c.reshaet).map((c) => [c.n, ...(c.reshaet!.kto === "roli" ? c.reshaet!.slots : [])]),
    [[150, "десятник", "староста"], [151, "ловчий", "десятник"], [152, "ключник"], [153, "ключник"], [158, "староста"], [162, "ловчий"]]);
  assert.deepEqual(THIRD.flatMap((c) => c.who.filter((r) => r.tolpa).map((r) => [c.n, r.tolpa])), [[148, "derevni"], [149, "kuptsy"], [152, "chelyad"], [160, "derevni"]]);
  const V = THIRD.flatMap((c) => c.variants.map((v, i) => ({ id: `${c.n}.${i + 1}`, v, c })));
  assert.equal(V.length, 72);
  for (const { id, v, c } of V) {
    for (const h of v.derzhit ?? []) assert.ok(["sovest", "strakh", "vernost"].includes(h), `${id}: удержка ${h}`);
    if (v.words.includes("лукавство")) assert.ok(v.derzhit?.includes("sovest"), `${id}: лукавый вариант держит совесть`);
    if (v.razgovor) {
      assert.ok(slotsOf(c).includes(v.razgovor), `${id}: собеседник {${v.razgovor}}`);
      assert.ok(c.level === "stol", `${id}: разговор — у варианта Сенешаля`);
    }
  }
  const s = (h: string) => V.filter((x) => x.v.derzhit?.includes(h as never)).map((x) => x.id);
  // «держит» — пять вариантов: знать и молчать; ехать с одним конным; отсыпать тайком и продать на сторону; обещать за хозяина
  assert.deepEqual([s("sovest"), s("strakh"), s("vernost")], [["145.3", "153.4"], ["150.4", "153.4"], ["153.1", "158.1"]]);
  assert.deepEqual(V.filter((x) => x.v.razgovor).map((x) => [x.id, x.v.razgovor]),
    [["144.5", "проситель"], ["145.1", "тот, о ком след"], ["146.4", "свой человек"], ["147.1", "советник"], ["148.3", "говорун"], ["154.4", "писарь"]]);
  // «исполнение» — у 146: присматривает свой человек по натуре
  assert.deepEqual(nums(THIRD.filter((c) => c.ispolnenie)), [146]);
});

test("третья пачка: исходы полями, отложенные исходы и развилки с ветвями; «выше» условиями, «дальше» ссылкой или заметкой; следы", () => {
  const V = THIRD.flatMap((c) => c.variants.map((v, i) => ({ id: `${c.n}.${i + 1}`, o: v.outcome, c })));
  const fields = (o: CardOutcome) => Object.keys(o).filter((k) => k !== "text");
  const LIKES = [...POLES, ...ids(WANTS), ...ids(HOLDS), "osnova"];
  const fork = (esli: Cond[]) => (esli.some((x) => x.rod === "mir" && x.chto === "sluchay") ? "sluchay" : esli.some((x) => x.rod === "chelovek" && x.chto === "priznak") ? "natura" : null);
  const checkFields = (at: string, c: DeckCard, p: Omit<CardOutcome, "text">) => {
    if (p.nit) assert.ok(ids(THREADS).includes(p.nit.nit) && (!p.nit.step || stepOf(p.nit.nit, p.nit.step)), `${at}: нить`);
    if (p.delo) assert.ok(ids(DEALS).includes(p.delo), `${at}: дело`);
    if (p.zhetonHod) assert.ok(["sorvan", "sdvinut", "ugroza", "tsel", "zakryt"].includes(p.zhetonHod.chto) && p.zhetonHod.zheton, `${at}: жетон`);
    if (p.rabota) assert.ok(p.rabota.chto && ["da", "net", "napolovinu"].includes(p.rabota.sdelana), `${at}: работа`);
    if (p.ruki) assert.ok(p.ruki.kto, `${at}: руки`);
    for (const r of p.otnosheniya ?? []) assert.ok(r.kto && [1, -1].includes(r.v), `${at}: отношения`);
    if (p.znanie) assert.ok(KNOW_KINDS[p.znanie.kak] && p.znanie.chto && (!p.znanie.o || slotsOf(c).includes(p.znanie.o)) && (!p.znanie.kanal || ids(CHANNELS).includes(p.znanie.kanal)), `${at}: знание`);
    if (p.slava) assert.ok([1, -1].includes(p.slava.v) && p.slava.slovo?.startsWith("здесь "), `${at}: слава марки`);
    if (p.chelovek) assert.ok(PERSON_CHANGES[p.chelovek.chto] && slotsOf(c).includes(p.chelovek.kto), `${at}: человек`);
  };
  for (const { id, o, c } of V) {
    assert.ok(fields(o).length >= 1 && o.text, `${id}: исход не размечен`);
    if (o.faktura) assert.deepEqual(fields(o), ["faktura"], `${id}: фактура рядом с полем`);
    checkFields(id, c, o);
    for (const d of o.otlozhen ?? []) {
      assert.ok(o.text.includes(d.text.slice(0, 12)), `${id}: отложенный исход — словами карточки`);
      assert.ok(d.esli.length >= 1 || d.srok || d.card, `${id}: у отложенного исхода нет ни условия, ни срока`);
      if (d.card) assert.ok(FULL.some((x) => x.id === d.card) && d.card !== c.id, `${id}: отложенный исход ведёт на ${d.card}`);
      if (d.pole) checkFields(id, c, d.pole);
      const rod = fork(flatConds(d.esli));
      assert.equal(!!d.vetvi, !!rod, `${id}: ветви — у развилки и только у неё`);
      for (const b of d.vetvi ?? []) {
        assert.equal([(!!b.pole && !b.card) || !!b.vopros, !!b.nichego, !!b.card].filter(Boolean).length, 1, `${id}, «${b.text}»: поля, «ничего», карточка или вопрос`);
        assert.equal(!!b.po?.length, rod === "natura", `${id}, «${b.text}»: «кому по душе» — у ветви по натуре`);
        for (const k of b.po ?? []) assert.ok(LIKES.includes(k), `${id}: метка ${k}`);
        if (b.vopros) assert.ok(BRANCH_QUESTIONS[b.vopros], `${id}: вопрос`);
        if (b.card) assert.equal(b.card, d.card, `${id}: карточка ветви`);
        if (b.pole) checkFields(id, c, b.pole);
      }
    }
  }
  const pick = (f: (o: CardOutcome) => unknown) => V.filter((x) => f(x.o)).map((x) => x.id);
  const D = V.flatMap((x) => (x.o.otlozhen ?? []).map((d) => ({ id: x.id, d })));
  // фактура — четыре: «ничего не доходит», «считают слабой», «трещина остаётся трещиной», «ничего не меняется»; «корова порвана» — достатком двора (И33б)
  assert.deepEqual(pick((o) => o.faktura), ["149.4", "157.2", "158.3", "160.3"]);
  assert.deepEqual([pick((o) => o.otlozhen).length, D.length], [19, 20]);
  assert.deepEqual(D.filter((x) => x.d.vetvi).map((x) => x.id), ["150.4", "151.2", "155.1", "155.2", "156.1", "156.2", "162.1", "162.2"]);
  // ветви, не лёгшие в поля: конь пал, ловчий ранен, голодного зверя огонь позовёт
  assert.deepEqual(D.flatMap((x) => (x.d.vetvi ?? []).filter((b) => b.vopros).map((b) => [x.id, b.vopros])), []);
  // знание — у общих карточек: просьба, след, свои уши, молва, обоз; у 153 и 158 — «сказать Сенешалю»
  assert.deepEqual(pick((o) => o.znanie), ["144.5", "145.1", "145.2", "146.1", "146.2", "148.1", "148.2", "148.3", "149.1", "149.2", "153.2", "156.1", "158.4"]);
  assert.deepEqual(pick((o) => o.znanie?.kak === "raskrytie"), ["144.5", "145.1"]);
  assert.deepEqual([pick((o) => o.slava), pick((o) => o.chelovek), pick((o) => o.tyagota)], [["161.4"], ["145.3", "146.4"], ["145.3"]]);
  const out = (n1: number, v: number) => FULL[n1 - 1].variants[v - 1].outcome;
  // три ветви и 162.4 по ответам автора (И33б): достаток двора и здоровье; пал занятый конь — жетон «конь соседу»
  assert.deepEqual(out(162, 4).dostatok, { kto: "двор, чья корова", v: -1, prichina: "zver" });
  assert.deepEqual(out(162, 1).otlozhen![0].vetvi![1].pole, { zdorovye: { kto: "ловчий", chto: "ranen", trait: "staraya_rana" } });
  assert.deepEqual(out(162, 2).otlozhen![0].vetvi![1].pole, { dostatok: { kto: "двор у тына", v: -1, prichina: "zver" } });
  assert.deepEqual(out(155, 1).otlozhen![0].vetvi!.map((b) => Object.keys(b.pole ?? {})), [[], ["dostatok"], ["zheton", "zhetonHod", "kon"]]);
  assert.deepEqual(out(161, 4).slava, { v: -1, slovo: "здесь не принимают" });
  // жетоны: условие просителю закрывается, когда он его сдержал; люди к смотру — под угрозой и сорван
  assert.deepEqual(pick((o) => o.zheton), ["144.2", "150.2", "152.4", "157.3"]);
  assert.deepEqual(out(144, 2).otlozhen!.map((d) => [d.text, d.pole?.zhetonHod?.chto ?? null]), [["сдержит — добро вдвойне", "zakryt"], ["сорвёт — нить назад", null]]);
  assert.deepEqual([out(151, 1).zhetonHod, out(156, 3).zhetonHod], [{ zheton: "люди к смотру", chto: "ugroza" }, { zheton: "люди к смотру", chto: "sorvan" }]);
  assert.deepEqual([1, 2, 3, 4].map((v) => out(151, v).rabota?.sdelana), ["da", "net", "da", "da"]);
  // «выше» и «дальше»
  for (const c of THIRD) {
    assert.equal(!!c.vyshe, !!c.vysheUsl?.length, `${c.id}: «выше» условиями`);
    for (const d of c.dalshe) {
      assert.equal([!!d.card || !!d.nit, !!d.zametka].filter(Boolean).length, 1, `${c.id}: «${d.text}» — ссылка или заметка`);
      if (d.card) assert.ok(FULL.some((x) => x.id === d.card), `${c.id}: «дальше» на ${d.card}`);
      if (d.nit) assert.ok(ids(THREADS).includes(d.nit) && (!d.step || stepOf(d.nit, d.step)), `${c.id}: нить «дальше»`);
    }
    for (const t of c.traces) {
      assert.ok(CLARITY[traceYasnost(t)] && t.gde.every((g) => ids(CHANNELS).includes(g)), `${c.id}: след`);
      assert.equal(!t.gde.length, !!t.zametka, `${c.id}: без канала — только оговорка «следов нет»`);
    }
  }
  assert.deepEqual(nums(THIRD.filter((c) => c.vyshe)), [150, 151, 152, 161, 162]);
  const Dl = THIRD.flatMap((c) => c.dalshe);
  assert.deepEqual([Dl.length, Dl.filter((d) => d.card).length, Dl.filter((d) => d.nit).length, Dl.filter((d) => d.zametka).length], [33, 18, 8, 7]);
  // третья пачка ссылается внутрь себя: 145 «По следу», 153, 155, 160, 162
  assert.deepEqual([...new Set(Dl.filter((d) => d.card && FULL.find((x) => x.id === d.card)!.n > 143).map((d) => d.card))], ["po_sledu", "kon_zakhromal", "noch_ottepeli", "chyornyy_den", "chasha_za_soyuz"]);
  assert.deepEqual(nums(THIRD.filter((c) => c.traces.some((t) => t.zametka))), [146, 149]);
});

// ---------- ответы автора на вопросы И33а и И34 (И33б): новые поля исхода по всей колоде ----------
test("И33б: здоровье, достаток, спрятанное, тайна и рамка — из словарей; тема «знание и следы»; у 45 — «или ход Ратши»", () => {
  const V = FULL.flatMap((c) => c.variants.flatMap((v, i) => {
    const id = `${c.n}.${i + 1}`;
    const vetvi = (v.outcome.otlozhen ?? []).flatMap((d) => [...(d.pole ? [d.pole] : []), ...(d.vetvi ?? []).flatMap((b) => (b.pole ? [b.pole] : []))]);
    return [{ id, c, o: v.outcome as Omit<CardOutcome, "text">, gde: "исход" }, ...vetvi.map((o) => ({ id, c, o, gde: "ветвь" }))];
  }));
  const pick = (f: (o: Omit<CardOutcome, "text">) => unknown) => [...new Set(V.filter((x) => f(x.o)).map((x) => x.id))];
  for (const { id, c, o, gde } of V) {
    if (o.zdorovye) {
      assert.ok(["ranen", "slyog", "pogib"].includes(o.zdorovye.chto) && o.zdorovye.kto, `${id}: здоровье`);
      // ранен — с чертой здоровья, нажитой раной
      if (o.zdorovye.trait) assert.ok(o.zdorovye.chto === "ranen" && HEALTH_TRAITS.some((t) => t.id === o.zdorovye!.trait && t.cause === "wound"), `${id}: черта здоровья`);
    }
    // достаток двора — на ступень вниз; вверх — только в добрых карточках четвёртой пачки (И39)
    if (o.dostatok) assert.ok(o.dostatok.kto && (o.dostatok.v === -1 || (o.dostatok.v === 1 && Number(id.split(".")[0]) > 163)), `${id}: достаток двора`);
    if (o.dolya) assert.ok(ids(DECK_PLACES).includes(o.dolya.mesto) && ["svoyo", "popolam"].includes(o.dolya.chto), `${id}: доля места`);
    if (o.svedenie) assert.ok(FORCES.some((f) => f.id === o.svedenie!.sila) && o.svedenie.o, `${id}: сведение силы`);
    if (o.spryatannoe) assert.ok(o.spryatannoe.kto && ["rastyot", "otkryto", "v_payok", "nedostacha", "spisano"].includes(o.spryatannoe.chto), `${id}: спрятанное`);
    if (o.tayna) {
      assert.ok(SENESCHAL_SECRETS.some((t) => t.id === o.tayna!.id), `${id}: тайна из словаря`);
      for (const k of o.tayna.znaet ?? []) assert.ok(slotsOf(c).includes(k), `${id}: тайну знает {${k}}`);
    }
    if (o.ramka) {
      if (o.ramka.pravo) assert.ok(ids(PRAVA).includes(o.ramka.pravo), `${id}: право из словаря`);
      if (o.ramka.stupen) assert.ok(ids(PRAVO_STEPS).includes(o.ramka.stupen), `${id}: ступень права`);
      // человек рамки — слот карточки; надзирающий бывает и не ролью: должность совета словом («под присмотром десятника», 56.2)
      for (const k of [o.ramka.komu, o.ramka.nadzor?.za, o.ramka.milost]) if (k) assert.ok(slotsOf(c).includes(k), `${id}: рамка — {${k}}`);
      if (o.ramka.nadzor) assert.ok(slotsOf(c).includes(o.ramka.nadzor.kto) || Object.values(C3_POSTS).includes(o.ramka.nadzor.kto), `${id}: кто смотрит`);
      // милость — «позвать к своему столу» (svyazi.md, 25.4): поле четвёртой пачки (И39)
      assert.ok(o.ramka.nadzor || o.ramka.milost || (o.ramka.stupen && (o.ramka.pravo || o.ramka.poDelu)), `${id}: рамка — право и ступень, надзор или милость`);
    }
    // в четвёртой пачке (И39) исход называет, у кого из людей карточки нить, — слотом
    if (o.nit?.u) assert.ok((gde === "ветвь" && o.nit.nit === "propavshiy") || (c.n > 163 && slotsOf(c).includes(o.nit.u)), `${id}: нить не у человека на роли`);
  }
  assert.deepEqual(pick((o) => o.zdorovye), ["34.1", "34.2", "55.2", "57.3", "162.1"]);
  // достаток вверх — 164.2 и 172.1; вниз отложенным исходом — 167.1, 172.4, 176.1 (четвёртая пачка, И39)
  assert.deepEqual(pick((o) => o.dostatok), ["17.2", "55.1", "155.1", "162.2", "162.4", "164.2", "167.1", "172.1", "172.4", "176.1"]);
  assert.deepEqual([pick((o) => o.dolya), pick((o) => o.nabeg), pick((o) => o.svedenie)], [["4.2"], ["65.1"], ["95.1"]]);
  // спрятанное: «Чёрный день» — четыре хода запаса; списанная недостача — 16.3, 61.4, 77.1
  assert.deepEqual(pick((o) => o.spryatannoe), ["16.3", "61.4", "77.1", "153.1", "153.2", "153.3", "153.4"]);
  assert.deepEqual(FULL[152].variants.map((v) => v.outcome.spryatannoe!.chto), ["rastyot", "otkryto", "v_payok", "nedostacha"]);
  assert.deepEqual(pick((o) => o.spryatannoe?.chto === "spisano"), ["16.3", "61.4", "77.1"]);
  // тайна Сенешаля: род из словаря тайн
  const tayny = V.filter((x) => x.o.tayna).map((x) => [x.id, x.o.tayna!.id]);
  assert.deepEqual(tayny, [
    ["48.1", "dolya_u_likha"], ["50.1", "lozh_v_otpiske"], ["95.2", "lozh_v_otpiske"], ["97.3", "lozh_v_otpiske"], ["100.3", "kormil_lozhyu"], ["102.2", "lozh_v_otpiske"],
    ["105.4", "posul_predstavitelyu"], ["129.3", "lozh_v_otpiske"], ["134.3", "lozh_v_otpiske"], ["145.3", "kryuchok"],
  ]);
  // тайна — у вариантов против души Сенешаля (тягота); 50.1 «Приписать» тяготы не несёт: писарь предлагает, решение — в книге
  // и 134.3 «договориться с жрецом об укрытых» (И33в): Сенешаль сам укрывает меченых от книги, знает жрец
  assert.deepEqual(pick((o) => o.tayna && !o.tyagota), ["50.1", "134.3"]);
  assert.deepEqual(FULL[133].variants[2].outcome.tayna, { id: "lozh_v_otpiske", znaet: ["жрец"] });
  // знающие нити (И33в): чужая тайна — нить человека на роли; исход прибавляет знающего, слотом карточки
  for (const { id, c, o } of V) if (o.znayut) {
    assert.ok(ids(THREADS).includes(o.znayut.nit) && [1, -1].includes(o.znayut.v) && slotsOf(c).includes(o.znayut.kto), `${id}: знающие нити`);
    // нить — та, на ступени которой стоит карточка, или нить роли
    assert.ok(c.thread?.nit === o.znayut.nit || c.n === 134, `${id}: чья нить`);
  }
  assert.deepEqual(V.filter((x) => x.o.znayut).map((x) => [x.id, x.o.znayut!.nit, x.o.znayut!.kto, !!x.o.znayut!.derzhit]), [
    ["86.2", "lyubov", "старший", false], ["124.3", "metka", "староста", false], ["126.2", "metka", "доносчица", true], ["134.3", "metka", "жрец", false],
  ]);
  // 92.3 «тайне конец»: выход заплачен — нить «прошлое» к развязке «Откупить»; 124.3 — нить стоит
  assert.deepEqual([FULL[91].variants[2].outcome.nit, FULL[123].variants[2].outcome.nit], [{ nit: "proshloe", step: "откупить" }, { nit: "metka", kak: "stoit" }]);
  // рамка: право и ступень — 67.2 и 147.2; надзор — 56.2 и 100.1
  assert.deepEqual(V.filter((x) => x.o.ramka).map((x) => [x.id, x.o.ramka]), [
    ["56.2", { nadzor: { kto: "десятник", za: "корчмарь" } }], ["67.2", { komu: "ключник", pravo: "vydacha", stupen: "sam" }],
    ["100.1", { nadzor: { kto: "подьячий", za: "писарь" } }], ["147.2", { komu: "советник", stupen: "sam", poDelu: true }],
    ["165.1", { milost: "мужик" }], // милость — «к своему столу» (И39)
  ]);
  // черта «Набил руку» помощнику — 82.1 и ветвь 70.1; гибель — не уход: ухода «потеряли человека» больше нет
  assert.deepEqual(pick((o) => o.chelovek?.chto === "cherta"), ["70.1", "82.1"]);
  assert.deepEqual(pick((o) => o.chelovek?.chto === "ukhod"), ["33.3", "78.3", "125.3", "130.1", "130.4", "143.3"]);
  // одиннадцатая тема «знание и следы»: четыре общие карточки и 163
  assert.deepEqual(nums(FULL.filter((c) => c.theme === "znanie")), [145, 146, 148, 149, 163]);
  // 45: лихо не ниже «шалят» — или открытое лицо хода Ратши 4 «Скупить долги»
  assert.deepEqual(FULL[44].usl[1], u.ili(u.likho("stupen", { slovo: "шалят", ot: true }), u.sila("khod", { sila: "ratsha", hod: 4 })));
  assert.equal(forceById("ratsha").moves.find((m) => m.n === 4)!.name, "Скупить долги");
});

