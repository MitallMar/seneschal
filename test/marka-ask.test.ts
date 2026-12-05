// Вопросы словаря поводов к состоянию нового ядра (задача И36; docs/design/svyazi.md, 11.1): каждый род условия может спросить опись.
import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { BALANCE as B, resetBalance } from "../src/sim/balance";
import { DECK, cardById } from "../src/data/deck";
import { COND_CHTO, COND_RODS, flatConds, naNiti, shkala, u, type Cond, type CondRod, type Usl } from "../src/data/conditions";
import { THREAD_DEFS } from "../src/data/threads";
import { VOICE_TOPICS } from "../src/data/marka/voices";
import { startMarka } from "../src/sim/marka/start";
import { chelovek, seat, type Marka } from "../src/sim/marka/state";
import { lyuboe, povod, sprosit, type AskCtx } from "../src/sim/marka/ask";
import { zapisat } from "../src/sim/marka/journal";
import { postavit } from "../src/sim/marka/cast";
import { Rng } from "../src/sim/rng";
import { nachalo, SEMENA } from "./_marka";

afterEach(() => resetBalance());
const card = (n: number) => DECK.find((c) => c.n === n)!;

// Все условия данных: поводы, «выше», веса и отложенные исходы карточек, строки ступеней нитей, пороги тем собрания.
function vseUsloviya(): Cond[] {
  const out: Cond[] = [], push = (list?: Usl[]) => out.push(...flatConds(list ?? []));
  for (const c of DECK) {
    push(c.usl); push(c.vysheUsl); push((c.ves ?? []).flatMap((x) => (x.esli ? [x.esli] : []))); push((c.povody ?? []).map((x) => x.usl));
    for (const v of c.variants) for (const o of v.outcome.otlozhen ?? []) push(o.esli);
  }
  for (const t of THREAD_DEFS) for (const s of t.steps) { push(s.usl?.vverkh); push(s.usl?.stop); push(s.usl?.vniz); }
  for (const t of VOICE_TOPICS) push(t.porog);
  return out;
}

test("на каждый вопрос каждого рода есть ответ: да или нет, без ошибки", () => {
  const m = nachalo("ледоход");
  let voprosov = 0;
  for (const rod of COND_RODS) for (const chto of Object.keys(COND_CHTO[rod.id])) {
    assert.equal(typeof sprosit(m, { rod: rod.id, chto } as Cond), "boolean", `${rod.id}.${chto}`);
    voprosov++;
  }
  assert.equal(COND_RODS.length, 19);
  assert.equal(voprosov, 98); // 97-й — «в записях о роли навет» (И37б); 98-й — «есть земля под новый двор» (И37г2)
});

test("все условия колоды, нитей и тем собрания вычисляются на старте; «нет» переворачивает ответ", () => {
  const all = vseUsloviya();
  assert.ok(all.length > 650);
  for (const semya of SEMENA.slice(0, 3)) {
    const m = nachalo(semya);
    for (const c of all) {
      const da = sprosit(m, c);
      assert.equal(typeof da, "boolean", `${semya}: ${c.rod}.${c.chto}`);
      assert.equal(sprosit(m, { ...c, net: c.net ? undefined : true } as Cond), !da, `${semya}: ${c.rod}.${c.chto} с «нет»`);
    }
  }
  // вопросы опись не меняют и людей не разворачивают
  const m = startMarka("брод"), bylo = JSON.stringify(m.vremya) + Object.values(m.lyudi).filter((p) => p.natura).length + m.zhurnal.length;
  for (const c of all) sprosit(m, c);
  assert.equal(JSON.stringify(m.vremya) + Object.values(m.lyudi).filter((p) => p.natura).length + m.zhurnal.length, bylo);
});

// Проверка рода: условие даёт ответ до перемены состояния и другой — после.
type Proba = [rod: CondRod, cond: (m: Marka) => Cond, do_: boolean, peremena: (m: Marka) => void, ctx?: (m: Marka) => AskCtx];
const kogda = (m: Marka) => ({ ...m.vremya });
const PROBY: Proba[] = [
  ["vremya", () => u.vremya("mesyatsy", { mesyatsy: ["torg", "sanny_put"] }), false, (m) => { m.vremya.mesyats = 7; }],
  ["vremya", () => u.vremya("strada"), false, (m) => { m.vremya.mesyats = 3; }],
  ["vremya", () => u.vremya("god", { n: 2, ot: true }), false, (m) => { m.vremya.god = 3; }],
  ["mesto", () => u.mesto("stupen", { mesto: "chasovnya", slovo: "запущено" }), true, (m) => { m.mesta.chasovnya.stupen = "ispravno"; }],
  ["mesto", () => u.mesto("rabota", { mesto: "kromka" }), false, (m) => { m.mesta.kromka.raboty.push({ id: "yamy_na_tropakh", velel: 1, sdelano: 0, nado: 8 }); }],
  ["mesto", () => u.mesto("prismotr", { mesto: "korchma" }), false, (m) => { m.mesta.korchma.osveshchenoDo = { god: 1, mesyats: 2, dekada: 1, otrezok: 1 }; }],
  ["dolzhnost", () => u.dolzhnost("zanyata", { slovo: "жрец" }), false, (m) => { m.sovet.push({ post: "zhrets", kto: m.sosedi.lyudi.snovid, pomoshchniki: [null, null] }); }],
  ["dolzhnost", () => u.dolzhnost("pomoshchnik", { rol: "писарь" }), true, (m) => { seat(m, "pisar")!.pomoshchniki[1] = m.ushi[0].kto; }],
  ["chelovek", () => u.chelovek("cherta", { trait: "pishet_v_palatu" }), true, (m) => { m.lyudi[m.sily.svetlost.agenty[0]].natura!.traits.pop(); }, (m) => ({ kto: m.sily.svetlost.agenty[0] })],
  ["chelovek", () => u.chelovek("metka", { rol: "ключник" }), false, (m) => { chelovek(m, seat(m, "klyuchnik")!.kto!).metka = true; }],
  ["nit", () => naNiti("писарь", "dengi", "Привычка"), false, (m) => { m.niti.find((n) => n.u === seat(m, "pisar")!.kto && n.nit === "dengi")!.stupen = 2; }],
  ["nit", () => u.nit("idyot", { rol: "писарь", nit: "dengi" }), false, (m) => { m.niti.find((n) => n.u === seat(m, "pisar")!.kto && n.nit === "dengi")!.idyot = true; }],
  ["otnosheniya", () => u.otnosheniya("obida", { rol: "староста", k: "десятник" }), false, (m) => {
    m.pamyat.push({ u: seat(m, "starosta", "nizhnyaya")!.kto!, kto: seat(m, "desyatnik")!.kto!, chto: "хотел забрать мерина", znak: "obida", ves: 2, s: 1, kogda: kogda(m) });
  }],
  ["otnosheniya", () => u.otnosheniya("vernost", { rol: "ключник" }), false, (m) => { chelovek(m, seat(m, "klyuchnik")!.kto!).vernost = 9; }],
  ["bylo", () => u.bylo("kartochka", { card: card(17).id }), false, (m) => { zapisat(m, { chto: { rod: "kartochka", card: card(17).id, n: 17 }, reshal: { kto: "igrok" }, vidimost: "na_vidu" }); }],
  ["bylo", () => u.bylo("postupok", { rol: "ловчий", text: "ловчий без десятника взял людей" }), false, (m) => {
    const kto = seat(m, "lovchiy")!.kto!;
    zapisat(m, { chto: { rod: "bez_kartochki", vid: "rabota" }, kto: { "ловчий": [kto] }, reshal: { kto: "chelovek", id: kto }, vidimost: "skryto", metki: ["ловчий без десятника взял людей"] });
  }],
  ["schyot", () => u.schyot("raz", { n: 3, slovo: "за год" }), false, (m) => {
    for (let i = 0; i < 2; i++) zapisat(m, { chto: { rod: "kartochka", card: card(72).id, n: 72 }, reshal: { kto: "igrok" }, vidimost: "na_stole" });
  }, () => ({ card: card(72).id })],
  ["dvor", () => u.dvor("sobiraetsya_uyti"), true, (m) => { for (const d of m.dvory) d.slovo = "derzhitsya"; }],
  ["dvor", () => u.dvor("pust", { n: 2 }), false, (m) => { m.dvory[5].pust = true; m.dvory[6].slovo = "ushyol"; }],
  // земля под новый двор (И37г2): пока жилых дворов меньше, чем кормит земля двух деревень
  ["dvor", () => u.dvor("zemlya"), true, (m) => { B.marka.dvoryZemli = m.dvory.length; }],
  ["derevnya", () => u.derevnya("slovo", { slovo: "ворчат" }), false, (m) => { for (const d of m.dvory.slice(0, 12)) d.slovo = "vorchit"; }, () => ({ derevnya: "nizhnyaya" })],
  ["khozyaystvo", () => u.khozyaystvo("khleb", { slovo: "хватит" }), false, (m) => { m.khozyaystvo.khleb *= 2; }],
  ["khozyaystvo", () => u.khozyaystvo("ruki", { slovo: "конные" }), false, (m) => { Object.values(m.lyudi).filter((p) => p.sluzhba === "служилый")[1].kon = true; }],
  ["zheton", () => u.zheton("sorvan", { zheton: "люди к смотру" }), false, (m) => { m.zhetony[0].sostoyanie = "sorvan"; }],
  ["zheton", () => u.zheton("srok_blizko", { zheton: "подать" }), false, (m) => { m.vremya.mesyats = 6; }],
  ["kromka", () => u.kromka("natisk", { slovo: "зверь у сёл", ot: true }), false, (m) => { m.kromka.natisk = 3; }],
  ["kromka", () => u.kromka("ukrytie", { mesto: "verkhnyaya" }), false, (m) => { m.kromka.ukrytie.verkhnyaya = "tyn"; }],
  ["likho", () => u.likho("stupen", { slovo: "шалят", ot: true }), false, (m) => { m.likho.stupen = 2; }],
  ["likho", () => u.likho("litso", { rol: "заимодавец" }), false, (m) => { m.likho.stupen = 1; }],
  ["sila", () => shkala("podozrenie", "подозревает", "шлёт ревизора"), false, (m) => { m.sily.svetlost.shkaly.podozrenie = "подозревает"; }],
  ["sila", () => u.sila("khod", { sila: "ratsha", hod: 4 }), false, (m) => { m.sily.ratsha.khody.push({ n: 4, kogda: kogda(m), s: 1 }); }],
  ["sosed", () => u.sosed("sezd"), false, (m) => { m.sosedi.dela.push({ chto: "sezd" }); }],
  ["sosed", () => u.sosed("pustye_khutora", { rol: "сосед" }), true, (m) => { m.sosedi.dela = []; }],
  ["seneschal", () => u.seneschal("za_glavnogo", { rol: "ключник" }), false, (m) => { m.seneschal.gde = "stavka"; }],
  ["seneschal", () => u.seneschal("gde", { mesto: "zamok" }), true, (m) => { m.seneschal.gde = "korchma"; m.seneschal.mesta = ["korchma"]; }],
  ["ispytanie", () => u.ispytanie("uslovie", { slovo: "дворы" }), false, () => { B.marka.dvoryTsel = 44; }],
  ["mir", () => u.mir("pogoda", { text: "первый лёд" }), false, (m) => { m.mir.pogoda.push({ text: "первый лёд", kogda: kogda(m) }); }],
  ["mir", () => u.mir("beda"), false, (m) => { m.mir.bedy.push({ kogda: kogda(m) }); }],
];

test("каждый род условия словаря поводов может спросить состояние: ответ меняется вместе с описью", () => {
  for (const [rod, cond, do_, peremena, ctx] of PROBY) {
    B.marka.agentPalaty = 1; // проба черты идёт на агенте палаты: он нужен наверняка
    const m = startMarka("ледоход"), c = cond(m), o = ctx?.(m) ?? {};
    assert.equal(c.rod, rod);
    assert.equal(sprosit(m, c, o), do_, `${rod}.${c.chto}: до перемены`);
    peremena(m);
    assert.equal(sprosit(m, c, o), !do_, `${rod}.${c.chto}: после перемены`);
    resetBalance();
  }
  assert.deepEqual([...new Set(PROBY.map((p) => p[0]))].sort(), COND_RODS.map((r) => r.id).sort(), "проба есть у каждого из девятнадцати родов");
});

test("слова повода — ключ: факт с другими словами не подходит, случай даёт сборщик", () => {
  const m = startMarka("ледоход");
  m.mir.pogoda.push({ text: "мороз", kogda: kogda(m) });
  assert.equal(sprosit(m, u.mir("pogoda", { text: "первый лёд" })), false);
  assert.equal(sprosit(m, u.mir("pogoda", { text: "мороз" })), true);
  assert.deepEqual([sprosit(m, u.mir("sluchay")), sprosit(m, u.mir("sluchay"), { sluchay: true })], [false, true]);
  // запись журнала находится по словам условия, только если несёт их метой
  zapisat(m, { chto: { rod: "bez_kartochki", vid: "oblava" }, reshal: { kto: "igrok" }, vidimost: "na_vidu", metki: ["облава"] });
  assert.equal(sprosit(m, u.seneschal("reshenie", { text: "облава" })), true);
  assert.equal(sprosit(m, u.seneschal("reshenie", { text: "Сенешаль велел взять в корчме игроков и скупщика" })), false);
  // «не сошлись» — о записи, от которой идёт вопрос
  const n = zapisat(m, { chto: { rod: "kartochka", card: card(63).id, n: 63 }, reshal: { kto: "nikto" }, vidimost: "skryto", vybor: { variant: "спор", giri: [], neSoshlis: true } });
  assert.deepEqual([sprosit(m, u.bylo("ne_soshlis"), { zapis: n }), sprosit(m, u.bylo("ne_soshlis"), { zapis: 1 }), sprosit(m, u.bylo("ne_soshlis"), { card: card(63).id })], [true, false, true]);
});

test("повод целиком: нужны все условия, группа «или» — любое; «выше» — хватает любого", () => {
  const m = nachalo("ледоход");
  const da = u.khozyaystvo("khleb", { slovo: "впритык" }), net = u.likho("stupen", { slovo: "воруют", ot: true });
  assert.deepEqual([povod(m, []), povod(m, [da]), povod(m, [da, net]), povod(m, [da, u.ili(net, da)]), lyuboe(m, [net, da]), lyuboe(m, [net])], [true, true, false, true, true, false]);
});

test("поводы старта (И37е, ответ автора 2): колокол треснул в мороз — повод «Знамению»; «Ямы до смотра» — при «зверь у кромки» и селе без укрытия; «Ночь оттепели» — только при «зверь у сёл»", () => {
  for (const semya of SEMENA) {
    const m = nachalo(semya), starosta = seat(m, "starosta", "verkhnyaya")!.kto!;
    // зима до начала партии — вторая запись журнала: событие всей марки, годится, о ком бы ни спрашивали
    const z = m.zhurnal[1], kolokol = u.bylo("sobytie", { text: "колокол треснул в мороз" });
    assert.deepEqual([z.chto.rod === "bez_kartochki" && z.chto.vid, z.gde, z.metki.includes("колокол треснул в мороз"), Object.keys(z.kto).length], ["zimoy", "chasovnya", true, 0], semya);
    assert.deepEqual([sprosit(m, kolokol), sprosit(m, kolokol, { kto: starosta }), sprosit(m, u.bylo("sobytie", { text: "колокол перелили" }))], [true, true, false], semya);
    const usl = (id: string) => cardById(id).usl, c = (id: string) => ({ card: id });
    assert.equal(povod(m, usl("znamenie").filter((x) => "ili" in x || !x.rol), c("znamenie")), true, `${semya}: Знамение`);
    assert.equal(povod(m, usl("yamy_do_smotra"), c("yamy_do_smotra")), true, `${semya}: Ямы до смотра`);
    assert.equal(povod(m, usl("noch_ottepeli"), c("noch_ottepeli")), false, `${semya}: Ночь оттепели ждёт «зверь у сёл»`);
    // у обеих деревень тын — следов у села нет: при «зверь у кромки» повода ямам нет, при «зверь у сёл» — есть
    m.kromka.ukrytie.verkhnyaya = "tyn";
    assert.equal(povod(m, usl("yamy_do_smotra"), c("yamy_do_smotra")), false, semya);
    m.kromka.natisk = 2;
    assert.equal(povod(m, usl("yamy_do_smotra"), c("yamy_do_smotra")), true, semya);
    // у «Знамения» есть кому решать: староста — роль карточки, а не запасной слот
    assert.ok(!("net" in postavit(nachalo(semya), cardById("znamenie"), new Rng("знамение"), 1)), `${semya}: Знамение ставится`);
  }
});

test("темы собрания на старте — как в бумажном месяце: хлеб, сено, конь к смотру, зверь, двор уходит, срок жетона, знамение — колокол треснул в мороз", () => {
  for (const semya of SEMENA) {
    const m = nachalo(semya);
    assert.deepEqual(VOICE_TOPICS.filter((t) => povod(m, t.porog)).map((t) => t.id), ["khleb_vprityk", "seno_konchaetsya", "konnykh_menshe", "zver_u_syol", "dvor_ukhodit", "srok_zhetona", "znamenie"], semya);
  }
  // 150 «Конь к смотру» созрела: жетон лежит, конных меньше нужного; 63 ждёт обиды — её ещё не было
  const m = nachalo("ледоход");
  assert.equal(povod(m, card(150).usl), true);
  assert.equal(povod(m, card(63).usl), false);
});
