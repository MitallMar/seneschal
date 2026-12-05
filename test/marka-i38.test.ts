// Прогоны и мерки (задача И38; docs/design/srez.md, раздел 45): мелкие правки по И37ж — приглашение держит место, слово «нить» до игрока не доходит,
// след карточки 60, ветвь 147.1; манеры Сенешаля-автомата и цели манеры «на испытание»; мерки партии и отчёт.
import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { BALANCE as B, resetBalance } from "../src/sim/balance";
import { DECK, cardById, type CardVariant } from "../src/data/deck";
import { ISKHOD_IGROKU } from "../src/data/marka/iskhody";
import { WORKS } from "../src/data/marka/places";
import { threadDef } from "../src/data/threads";
import { startMarka } from "../src/sim/marka/start";
import { seat, type Marka, type PersonId } from "../src/sim/marka/state";
import { portretOf } from "../src/sim/marka/people";
import { reshitIgrokom } from "../src/sim/marka/resolve";
import { bezNiti, iskhodIgroku, type Sobytie } from "../src/sim/marka/events";
import { provestiMesyats } from "../src/sim/marka/month";
import { mesyatsTekstom } from "../src/sim/marka/text";
import { poFaylu, razobratVybory } from "../src/sim/marka/choices";
import {
  MANERY, avtomat, doverieSosedey, giraSosedey, koshelOstrogu, laditSSosedyami, rabotyAvtomata, sluchaynyy, vekhaOpozdala, zhetonSosedyam, type Igrok,
} from "../src/sim/marka/player";
import { provestiPartiyu } from "../src/sim/marka/merki";
import { razdelByudzhet, razdelIspytanie, razdelOslushaniya, razdelPodat, razdelSetka, type Nabor } from "../src/sim/marka/merki-otchyot";
import { dump, digest } from "./_marka";

afterEach(() => resetBalance());
const NIT = /(?<![а-яёА-ЯЁ])нит(?:ью|ями|ям|ях|ей|ь|и)(?![а-яёА-ЯЁ])(?![^{}]*\})/i;
const sovetnik = (m: Marka, post: Parameters<typeof seat>[1]): PersonId => seat(m, post)!.kto!;
const variant = (card: string, i: number): CardVariant => cardById(card).variants[i];

// ---------- 0. мелкие правки по И37ж ----------
test("слово «нить» до игрока не доходит (И38, 0б): «нить засыпает» — «на том и затихло»; ни один исход колоды не несёт слова движка", () => {
  assert.equal(bezNiti("писарь ищет покупателя и нить засыпает"), "писарь ищет покупателя, на том и затихло");
  assert.equal(bezNiti("нить засыпает, советник помнит, что с ним говорили как с равным"), "на том и затихло, советник помнит, что с ним говорили как с равным");
  assert.equal(bezNiti("клин вернули; нить идёт дальше"), "клин вернули; дело идёт дальше");
  // оборот, что словом не выходит, — кусок о нити режется, остальное остаётся
  assert.equal(bezNiti("подход не действует, нить на «Тянет»"), "подход не действует");
  assert.equal(bezNiti("серебро — трата"), "серебро — трата");
  let stroki = 0;
  const chisto = (key: string, text?: string): void => { if (text && NIT.test(text)) { stroki++; assert.ok(!NIT.test(iskhodIgroku(text)), `${key}: ${iskhodIgroku(text)}`); } };
  for (const c of DECK) c.variants.forEach((v, i) => {
    const vetvi = ISKHOD_IGROKU[`${c.id}.${i + 1}`];
    if (vetvi) for (const t of Object.values(vetvi)) chisto(`${c.n}.${i + 1}`, t as string); else chisto(`${c.n}.${i + 1}`, v.outcome.text);
    for (const d of v.outcome.otlozhen ?? []) { chisto(`${c.n}.${i + 1}`, d.text); for (const b of d.vetvi ?? []) chisto(`${c.n}.${i + 1}`, b.text); }
  });
  assert.ok(stroki > 40, `строк колоды со словом «нить»: ${stroki}`);
});

test("слово «нить» (И38, 0б): в трёх месяцах сверки его нет в тексте игрока; у дизайнера оно остаётся", () => {
  const vybory = razobratVybory(readFileSync("docs/design/sverka/vybory.txt", "utf8"));
  for (const semya of ["ледоход", "герцог", "замок"]) {
    const m = startMarka(semya), khr = provestiMesyats(m, poFaylu(vybory, avtomat(semya)));
    assert.ok(!NIT.test(mesyatsTekstom(m, khr, "igrok")), `${semya}: ${mesyatsTekstom(m, khr, "igrok").split("\n").find((x) => NIT.test(x))}`);
    assert.ok(NIT.test(mesyatsTekstom(m, khr, "dizayner")));
  }
});

test("принятое приглашение держит место (И38, 0а): Сенешаль зван посажённым отцом и приехал — «Чаша за союз» приходит в окно первой («ледоход»)", () => {
  const m = startMarka("ледоход"), khr = provestiMesyats(m, poFaylu(razobratVybory(readFileSync("docs/design/sverka/vybory.txt", "utf8")), avtomat("ледоход")));
  const otrezki = khr.dekady.flatMap((d) => d.otrezki), sChashey = otrezki.find((o) => o.razygrano.some((r) => r.ev.card.id === "chasha_za_soyuz"));
  assert.ok(sChashey, "«Чаша за союз» вышла");
  const chasha = sChashey.razygrano.find((r) => r.ev.card.id === "chasha_za_soyuz")!;
  assert.ok(chasha.vOkne, "в окне дела");
  assert.ok(sChashey.gde.includes(chasha.ev.gde!), "там, где Сенешаль");
  assert.match(chasha.ev.ves.pochemu.join("; "), /приглашение держит место|зван/);
});

test("след карточки 60 (И38, 0в): «головное сено ловчего в замковый стог не легло, а в книге у ключника сена „впритык“»", () => {
  const sledy = cardById("seno_za_golovy").traces.map((t) => t.text);
  assert.ok(sledy.includes("головное сено ловчего в замковый стог не легло, а в книге у ключника сена «впритык»"), sledy.join(" | "));
  assert.ok(!sledy.some((t) => /^у ключника в книге/.test(t)));
});

test("147.1 (И38, 0г): подход, который не действует, ведёт нить «тихий саботаж» на «Тянет»; верный подход — нить засыпает", () => {
  const stupeni = threadDef("sabotazh").steps.map((s) => s.name), prodavili = stupeni.indexOf("Продавили"), tyanet = stupeni.indexOf("Тянет");
  assert.deepEqual([prodavili, tyanet, variant("vecherom_posle_soveta", 0).outcome.nit], [0, 1, { nit: "sabotazh", kak: "spit", neTot: "тянет" }]);
  const razgovor = (kak: "da" | "net") => {
    const m = startMarka("ледоход"), desyatnik = sovetnik(m, "desyatnik"), podkhody = portretOf(m, desyatnik).approach;
    m.niti = m.niti.filter((n) => !(n.u === desyatnik && n.nit === "sabotazh"));
    m.niti.push({ u: desyatnik, nit: "sabotazh", stupen: prodavili, idyot: true, dekad: 0, znayut: [], otkuda: { chto: "sobytie" } });
    const ev: Sobytie = { n: 1, card: cardById("vecherom_posle_soveta"), gde: "zamok", roli: { "советник": [desyatnik] }, glavnyy: desyatnik, reshayut: [], stol: false, neZhdyot: false, izZa: [], ves: { v: 1, pochemu: [] } };
    const igrok: Igrok = { name: "тест", zametki: [], plan: () => ({ dela: [] }), epizod: () => 0, variant: () => ({ i: 0, podkhod: podkhody[kak][0] }), proverit: () => [] };
    reshitIgrokom(m, ev, igrok, { nMesyatsa: 1, ...m.vremya }, true);
    const nit = m.niti.find((n) => n.u === desyatnik && n.nit === "sabotazh")!;
    return { stupen: nit.stupen, idyot: nit.idyot };
  };
  assert.deepEqual(razgovor("net"), { stupen: tyanet, idyot: true });
  assert.deepEqual(razgovor("da"), { stupen: prodavili, idyot: false });
});

// ---------- манеры автомата ----------
test("манеры Сенешаля-автомата (И38): три — на испытание, по натуре, случайно; одно семя и одна манера — одна партия; манеры ведут партию по-разному", () => {
  assert.deepEqual(MANERY.map((x) => x.id), ["ispytanie", "natura", "sluchay"]);
  assert.deepEqual([avtomat("а").name, avtomat("а", "natura").name, avtomat("а", "sluchay").name], ["Сенешаль-автомат", "Сенешаль-автомат, по натуре", sluchaynyy("а").name]);
  const otpechatok = (manera: (typeof MANERY)[number]["id"]): string => { const m = startMarka("манера"), ig = avtomat("манера", manera); provestiMesyats(m, ig); provestiMesyats(m, ig); return digest(dump(m)); };
  const raz = MANERY.map((x) => otpechatok(x.id)), dva = MANERY.map((x) => otpechatok(x.id));
  assert.deepEqual(raz, dva);
  assert.equal(new Set(raz).size, 3, "три манеры — три разные партии");
});

test("манера «на испытание» ладит с соседями (И38, 4): гиря за вариант, что растит их доверие, и против того, что роняет; жрец есть — гири нет", () => {
  const m = startMarka("ледоход");
  assert.ok(laditSSosedyami(m) && m.storony.sosedi !== "ladyat", "жреца нет, соседи не ладят");
  const vverkh = DECK.flatMap((c) => c.variants).filter((v) => doverieSosedey(v) > 0 && !zhetonSosedyam(v)), vniz = DECK.flatMap((c) => c.variants).filter((v) => doverieSosedey(v) < 0 && !zhetonSosedyam(v));
  assert.ok(vverkh.length >= 10 && vniz.length >= 10, `рычагов вверх ${vverkh.length}, вниз ${vniz.length}`);
  assert.deepEqual([giraSosedey(m, vverkh[0]), giraSosedey(m, vniz[0]), giraSosedey(m, variant("znamenie", 2))], [B.marka.avtomatSosedi, -B.marka.avtomatSosedi, 0]);
  // жетон соседям — закрытое слово растит доверие: за него, пока он по силам
  const sZhetonom = DECK.flatMap((c) => c.variants).filter((v) => !!zhetonSosedyam(v));
  assert.ok(sZhetonom.length >= 2 && sZhetonom.every((v) => Math.abs(giraSosedey(m, v)) === B.marka.avtomatSosedi));
  // ручка в ноль — гири нет; жрец союза ездит — цель достигнута, гири нет
  B.marka.avtomatSosedi = 0;
  assert.equal(giraSosedey(m, vverkh[0]), 0);
  resetBalance();
  m.sosedi.zhretsEzdit = { s: 1 };
  assert.deepEqual([laditSSosedyami(m), giraSosedey(m, vverkh[0])], [false, 0]);
});

test("кошель на две вехи и опоздавшая веха (И38, 4): острогу — сметы стены, что не покроет казна; после срока испытания веха — обычное устройство", () => {
  const m = startMarka("ледоход"), ostrog = WORKS.filter((w) => w.mesto === "zamok" && w.dayot.stupen)[0];
  assert.ok(koshelOstrogu(m) > 0, "острог не стоит — кошель ему нужен");
  m.mesta.zamok.stupen = "krepko";
  assert.equal(koshelOstrogu(m), 0);
  assert.equal(vekhaOpozdala(m, ostrog), false);
  m.vremya = { ...m.vremya, god: B.marka.ispytanieLet + 1 };
  assert.equal(vekhaOpozdala(m, ostrog), true);
  // «по натуре» кошель на вехи не тратит: из своего не доплачивает ни разу
  const m2 = startMarka("ледоход");
  m2.koshel = 500;
  assert.ok(rabotyAvtomata(m2, undefined, "natura").every((r) => !r.izSvoego), "по натуре — без кошеля");
});

// ---------- мерки партии и отчёт ----------
test("мерки партии (И38): три месяца одной партии — числа месяца, года и сетки; одно семя — одни мерки; отчёт собирается из наборов", () => {
  const p = provestiPartiyu("мерка-1", "ispytanie", 3), p2 = provestiPartiyu("мерка-1", "ispytanie", 3);
  assert.deepEqual(p, p2);
  assert.deepEqual([p.mesyatsy.map((x) => x.mesyats), p.mesyatsy.map((x) => x.pora), p.gody.length, p.dvorovBylo], [[1, 2, 3], ["ledokhod", "sev", "mezhen"], 1, B.marka.dvoryNizhnyaya + B.marka.dvoryVerkhnyaya]);
  for (const x of p.mesyatsy) {
    assert.ok(x.byudzhet.vybrano <= x.byudzhet.epizodov && x.okno.length === x.byudzhet.epizodov && x.tikhikh <= x.otrezkov && x.glavnykh >= 0);
    assert.ok(x.avtoritet >= 0 && x.avtoritet <= B.marka.avtoritetPotolok && x.dvorov > 0 && x.posleSleda <= x.udarov);
  }
  assert.ok(Object.values(p.setka).reduce((a, b) => a + b, 0) > 0 && Object.keys(p.setka).every((k) => k.split("|").length === 3));
  assert.ok(p.gody[0].zhetonov > 0 && p.gody[0].podat.nado > 0);
  const nabor: Nabor = { name: "на испытание", partii: [p] }, sluchay: Nabor = { name: "случайно", partii: [provestiPartiyu("мерка-1", "sluchay", 3)] };
  const text = [...razdelByudzhet([nabor, sluchay]), ...razdelSetka(nabor), ...razdelPodat([nabor]), ...razdelOslushaniya([nabor], [{ porog: 1, nabor }]), ...razdelIspytanie([nabor])].join("\n");
  for (const slovo of ["Бюджет месяца", "ориентир:", "ледоход", "Сетка покрытия", "пустых клеток", "Подать", "порог 1", "соседи"]) assert.ok(text.includes(slovo), slovo);
  assert.ok(!/undefined|NaN/.test(text), text.split("\n").find((x) => /undefined|NaN/.test(x)) ?? "");
  assert.notDeepEqual(sluchay.partii[0].mesyatsy.map((x) => x.okno), p.mesyatsy.map((x) => x.okno));
});
