// Жизнь марки, часть третья, — «месяц текстом», шестой слой (задача И37г3; docs/design/niti.md, 1.2–1.3, 1.7–1.8 и 10; svyazi.md, 8.1 и 11.4; srez.md, раздел 40):
// шаг нитей раз в декаду — выдержка, одна ступень в месяц на человека, мера шагов на марку; немая карточка четырёх родов — решает сам, решает другой,
// обстоятельство, развязка; сон и пробуждение; написанная карточка-ступень; «Просит» (144) — проситель на столе и что ответ делает с нитью;
// дни, когда люди в сборе, — праздник, свадьба, поминки; слой в часах и в тексте месяца.
import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { BALANCE as B, KNOBS, resetBalance } from "../src/sim/balance";
import { cardById } from "../src/data/deck";
import { u } from "../src/data/conditions";
import { THREAD_DEFS, threadDef } from "../src/data/threads";
import { GOD } from "../src/data/marka/calendar";
import {
  DRUGOY_CHASHI, DRUGOY_ROD, OBSHCHIE_POVODY, POVOD_SLOVA, PRAZDNIKI, PROSBY_ITOG, PROSIT_KARTOCHKA, PROSYPAETSYA, RAZVYAZKI_DOBRYE, RAZVYAZKI_SENESHALYA, RAZVYAZKI_SMERT,
  RAZVYAZKI_UKHODIT, SVADBA_MEZHDU,
} from "../src/data/marka/niti";
import type { ThreadId } from "../src/data/types";
import { Rng } from "../src/sim/rng";
import { startMarka } from "../src/sim/marka/start";
import { chelovek, seat, zhiv, type Marka, type Nit, type PersonId } from "../src/sim/marka/state";
import { zapis, zapisat } from "../src/sim/marka/journal";
import { estCherta } from "../src/sim/marka/people";
import { sprosit } from "../src/sim/marka/ask";
import { ubyl } from "../src/sim/marka/newcomers";
import type { Sobytie } from "../src/sim/marka/events";
import {
  METKA_PROSNULAS, METKA_RAZVYAZKA, METKA_SHAG, METKA_SON, kartochkiStupeni, nitiDizayneru, poslePrositelya, povodProsnutsya, povodStupeni, prosba, razvyazat, reshayushchiy,
  stykDney, stykNitey,
} from "../src/sim/marka/niti";
import { dvorVedyotNit, privyazan } from "../src/sim/marka/dvory";
import { avtomat } from "../src/sim/marka/player";
import { provestiMesyats } from "../src/sim/marka/month";
import { mesyatsTekstom } from "../src/sim/marka/text";
import { nachalo } from "./_marka";

afterEach(() => resetBalance());
const M = B.marka;
const mesyats = (pora: string, posledniy = false): number => (posledniy ? GOD.lastIndexOf(pora as never) : GOD.indexOf(pora as never)) + 1;
const vMesyats = (m: Marka, n: number, god = m.vremya.god): void => { m.vremya = { god, mesyats: n, dekada: 1, otrezok: 1 }; };
const zap = (m: Marka): number => zapisat(m, { chto: { rod: "bez_kartochki", vid: "test" }, reshal: { kto: "nikto" }, vidimost: "na_vidu" });
const stupen = (nit: ThreadId, name: string): number => threadDef(nit).steps.findIndex((s) => s.name === name);
// Чистая марка для шага: чужих нитей нет, жребий шага — наверняка, случая на весах нет, выдержки нет.
function chistaya(semya = "ледоход"): Marka {
  const m = startMarka(semya);
  m.niti = [];
  M.nitShag = 1; M.nitShagPovod = 1; M.nitSluchay = 0; M.nitVyderzhka = 0; M.nitProsnyotsya = 1;
  return m;
}
const dat = (m: Marka, kto: PersonId, nit: ThreadId, st: string, pole: Partial<Nit> = {}): Nit => {
  const n: Nit = { u: kto, nit, stupen: stupen(nit, st), idyot: true, dekad: 0, znayut: [], otkuda: { chto: "stsenariy" }, ...pole };
  assert.ok(n.stupen >= 0, `ступени «${st}» у нити ${nit} нет`);
  m.niti.push(n);
  return n;
};
// Розыгрыш карточки шага — заглушкой: событие запоминается, запись — пустая.
const lovit = (m: Marka, evs: Sobytie[]) => (ev: Sobytie): number => { evs.push(ev); return zap(m); };
const shag = (m: Marka, semya = "шаг", evs: Sobytie[] = []): number[] => stykNitey(m, new Rng(semya), lovit(m, evs));
const metki = (m: Marka, list: number[]): string[] => list.map((n) => zapis(m, n).metki[0]);
const pisar = (m: Marka): PersonId => seat(m, "pisar")!.kto!;
const klyuchnik = (m: Marka): PersonId => seat(m, "klyuchnik")!.kto!;

test("данные слоя нитей: развязки и просьбы — из каталога, поводы и чаши — из словарей, ручки на месте", () => {
  for (const tabl of [RAZVYAZKI_SENESHALYA, RAZVYAZKI_DOBRYE, RAZVYAZKI_UKHODIT, RAZVYAZKI_SMERT]) {
    for (const [nit, imena] of Object.entries(tabl)) for (const name of imena) assert.ok(threadDef(nit as ThreadId).endings.some((e) => e.name === name), `развязки «${name}» у нити ${nit} нет`);
  }
  // у каждой нити есть развязка, что случается без Сенешаля; добрая и «только Сенешаль» не совпадают
  for (const t of THREAD_DEFS) {
    assert.ok(t.endings.some((e) => !RAZVYAZKI_SENESHALYA[t.id]?.includes(e.name)), `у нити ${t.id} все развязки — за Сенешалем`);
    for (const name of RAZVYAZKI_DOBRYE[t.id] ?? []) assert.ok(!RAZVYAZKI_UKHODIT[t.id]?.includes(name) && !RAZVYAZKI_SMERT[t.id]?.includes(name), `${t.id}: «${name}» — и добрая, и уход`);
  }
  // таблица просьб 144 и что ответ делает с нитью сходятся в обе стороны; названная развязка есть в каталоге
  const prosby = cardById(PROSIT_KARTOCHKA).prosby!;
  assert.deepEqual(prosby.map((r) => r.nit).sort(), Object.keys(PROSBY_ITOG).sort());
  for (const [nit, x] of Object.entries(PROSBY_ITOG)) for (const itog of [x.dat, x.otkaz]) {
    if (itog.kak === "razvyazka") assert.ok(threadDef(nit as ThreadId).endings.some((e) => e.name === itog.name), `${nit}: развязки «${itog.name}» нет`);
  }
  for (const r of prosby) assert.ok(prosba({ u: "x", nit: r.nit, stupen: threadDef(r.nit).steps.findIndex((s) => s.name.toLowerCase().startsWith(r.step)), idyot: true, dekad: 0, znayut: [], otkuda: { chto: "stsenariy" } }));
  // кто решает за другого — из тех, кого называют ступени; у каждого рода — чаши
  const nazvany = new Set(THREAD_DEFS.flatMap((t) => t.steps.flatMap((s) => s.kto ?? [])));
  for (const [kto, rod] of Object.entries(DRUGOY_ROD)) assert.ok(DRUGOY_CHASHI[rod].vverkh.length && DRUGOY_CHASHI[rod].stop.length && (nazvany.has(kto as never) || ["korchmar", "vozhak", "muzh"].includes(kto)));
  // поводы пробуждения: слова — из строк «Просыпается» каталога; у каждого повода есть слово
  const wakes = THREAD_DEFS.map((t) => t.wakes.toLowerCase()).join(" ");
  for (const x of PROSYPAETSYA) assert.ok(x.slova.some((w) => wakes.includes(w)) && POVOD_SLOVA[x.povod], `повод ${x.povod}`);
  for (const x of OBSHCHIE_POVODY) assert.ok(POVOD_SLOVA[x]);
  assert.ok(PRAZDNIKI.every((p) => GOD.includes(p.pora)));
  for (const id of ["nitShag", "nitShagPovod", "nitVyderzhka", "nitSonDekad", "nitUderzhali", "nitIdutDo", "nitShagovDekada", "nitProsnyotsya", "razvyazkaDobraya", "svadbaTikhaya"]) {
    assert.ok(KNOBS.some((k) => k.path === `marka.${id}`), `ручки ${id} нет`);
  }
});

test("шаг — декада (niti.md, 1.3): счёт декад на ступени; выдержка; на человека — одна ступень в месяц; на марку — не больше меры", () => {
  const m = chistaya(), kto = pisar(m);
  const n = dat(m, kto, "obet", "Зарок");
  m.popravki.push({ u: kto, chto: "pravilo", v: 10, prichina: "тест" });
  // выдержка: раньше срока нить не шагает, но декады считает
  M.nitVyderzhka = 2;
  assert.deepEqual([shag(m).length, n.dekad, n.stupen], [0, 1, 0]);
  assert.deepEqual([metki(m, shag(m)), n.stupen, n.dekad], [[METKA_SHAG], 1, 0]);
  assert.deepEqual(n.shag, m.vremya);
  // в том же месяце второй ступени у человека не будет — ни у этой нити, ни у другой
  const vtoraya = dat(m, kto, "son", "Видел сон", { dekad: 5 });
  M.nitVyderzhka = 0;
  assert.deepEqual([shag(m).length, n.stupen, vtoraya.stupen], [0, 1, 0]);
  vMesyats(m, m.vremya.mesyats + 1);
  assert.equal(shag(m).length, 1, "один человек — один шаг за декаду");
  // на марку — не больше меры: шагают те, кому выпало, остальные ждут
  const m2 = chistaya();
  M.nitShagovDekada = 2;
  const lyudi = Object.values(m2.lyudi).filter((p) => zhiv(p) && p.natura && p.id !== m2.seneschal.kto).slice(0, 5);
  for (const p of lyudi) dat(m2, p.id, "obet", "Зарок");
  assert.equal(shag(m2).filter((s) => zapis(m2, s).metki.includes(METKA_SHAG)).length, 2);
  // мёртвый и ушедший не шагают
  const m3 = chistaya(), kto3 = pisar(m3);
  dat(m3, kto3, "obet", "Зарок");
  ubyl(m3, kto3, "ushyol");
  assert.equal(shag(m3).length, 0);
});

test("немая карточка «решает сам»: весы хозяина на чашах ступени — вверх, стоит, вниз; удержки перевесили не раз — нить засыпает", () => {
  const m = chistaya(), kto = pisar(m);
  // «Зарок» у «обета»: тянут вера, правило и чистая совесть; держат вспыльчивость и покой
  const n = dat(m, kto, "obet", "Зарок");
  m.popravki.push({ u: kto, chto: "pokoy", v: 10, prichina: "тест" });
  const s1 = shag(m)[0], z1 = zapis(m, s1);
  assert.deepEqual([z1.chto.rod, z1.vidimost, z1.reshal, z1.vybor?.variant, n.stupen, n.uderzhali], ["nit", "skryto", { kto: "chelovek", id: kto }, "стоит", 0, 1]);
  assert.ok(z1.vybor!.giri.some((g) => g.chto === "держит покой" && g.v < 0));
  assert.match(z1.text!, /нить «обет», «Зарок» — удержался/);
  // второй раз подряд — засыпает (marka.nitUderzhali)
  vMesyats(m, m.vremya.mesyats + 1);
  shag(m);
  assert.deepEqual([n.idyot, n.uderzhali], [false, undefined]);
  // правило тяжелее покоя — решился: ступень вверх, след ступени лёг на запись шага
  const m2 = chistaya(), kto2 = pisar(m2), n2 = dat(m2, kto2, "obet", "Зарок");
  m2.popravki.push({ u: kto2, chto: "pravilo", v: 10, prichina: "тест" });
  const s2 = shag(m2)[0];
  assert.deepEqual([zapis(m2, s2).vybor?.variant, n2.stupen, threadDef("obet").steps[n2.stupen].name], ["вверх", 1, "Держит"]);
  // черта ступени приходит с шагом на неё: «Первая кража» у «денег»; написанные карточки ступени уже были — шаг немой
  const m4 = chistaya(), kto4 = pisar(m4), n4 = dat(m4, kto4, "dengi", "Соблазн");
  for (const c of kartochkiStupeni(m4, n4)) m4.ritm.vypadalo[c.id] = [{ kogda: { ...m4.vremya }, kto: kto4 }];
  m4.popravki.push({ u: kto4, chto: "dengi", v: 10, prichina: "тест" });
  const s4 = shag(m4)[0], cherty = threadDef("dengi").steps[1].traits!.come;
  assert.deepEqual([threadDef("dengi").steps[n4.stupen].name, cherty.length > 0, cherty.every((id) => estCherta(chelovek(m4, kto4), id))], ["Первая кража", true, true]);
  assert.ok(zapis(m4, s4).izmenilos.some((x) => x.stroka === 7 && /черта «/.test(x.text)));
  // шаг назад — где он есть: «Проигрыш» у «азарта»: испугался сильно — назад, на «Кости»
  const m3 = chistaya(), kto3 = pisar(m3), n3 = dat(m3, kto3, "azart", "Проигрыш");
  m3.popravki.push({ u: kto3, chto: "strakh", v: 10, prichina: "тест" });
  M.nitVnizPri = 1;
  shag(m3);
  assert.equal(threadDef("azart").steps[n3.stupen].name, "Кости");
});

test("немая карточка «обстоятельство»: условие «вверх» сошлось — шаг; без повода не шагает; «стоп» — стоит без записи или засыпает", () => {
  const m = chistaya(), kto = pisar(m);
  // «Тесно» у «уйти»: причина не уходит — долго на ступени
  const n = dat(m, kto, "uyti", "Тесно");
  assert.equal(dvorVedyotNit(m, n), false, "писарь — не глава обычного двора: его нить ведёт шаг нитей");
  assert.equal(povodStupeni(m, n), false);
  assert.deepEqual([shag(m).length, n.stupen, n.bezPovoda], [0, 0, 1]);
  n.dekad = M.nitDolgoDekad;
  const s = shag(m)[0];
  assert.deepEqual([zapis(m, s).reshal, zapis(m, s).vybor, n.stupen, n.bezPovoda], [{ kto: "nikto" }, undefined, 1, undefined]);
  assert.match(zapis(m, s).text!, /«Тесно» — причина не уходит/);
  // «стоп — нить засыпает»: у «ребёнка на стороне» мать вышла замуж — у хозяина нити семья
  const m2 = chistaya(), zhenatyy = Object.values(m2.lyudi).find((p) => zhiv(p) && !!p.suprug && p.natura && p.id !== m2.seneschal.kto)!;
  const n2 = dat(m2, zhenatyy.id, "krov", "Мать просит");
  const out = shag(m2);
  assert.deepEqual([metki(m2, out), n2.idyot], [[METKA_SON], false]);
  // пока «стоп» стоит, нить не просыпается — какой бы повод ни был
  vMesyats(m2, mesyats("ledokhod"), 2);
  assert.equal(shag(m2).length, 0);
});

test("немая карточка «решает другой»: держатель на весах — давит или ждёт; нет человека — решают условия ступени", () => {
  const m = chistaya(), kto = pisar(m), derzhit = klyuchnik(m);
  // «За решение» у «посулов»: держит дающий
  const n = dat(m, kto, "posuly", "За решение", { derzhit, znayut: [derzhit] });
  assert.deepEqual(reshayushchiy(m, n), { kto: derzhit, rod: "derzhatel" });
  m.popravki.push({ u: derzhit, chto: "dengi", v: 10, prichina: "тест" });
  const z = zapis(m, shag(m)[0]);
  assert.deepEqual([z.reshal, z.kto["решает"], z.vybor?.variant, threadDef("posuly").steps[n.stupen].name], [{ kto: "chelovek", id: derzhit }, [derzhit], "вверх", "Торг"]);
  assert.match(z.text!, /держатель давит/);
  // держателя нет — «решает другой» шагает по условиям: держателя у нити нет, повода нет — стоит без записи
  const m2 = chistaya(), n2 = dat(m2, pisar(m2), "posuly", "За решение");
  assert.equal(reshayushchiy(m2, n2), undefined);
  assert.deepEqual([shag(m2).length, n2.stupen], [0, stupen("posuly", "За решение")]);
  // держатель умер — нить со ступени, где есть «держит», засыпает
  const m3 = chistaya(), d3 = klyuchnik(m3), n3 = dat(m3, pisar(m3), "dengi", "Соблазн", { derzhit: d3 });
  ubyl(m3, d3, "umer");
  assert.deepEqual([metki(m3, shag(m3)), n3.idyot], [[METKA_SON], false]);
});

test("сон и пробуждение (niti.md, 1.3): без повода засыпает через срок; просыпается по своему поводу; под крючком не просыпается; у человека идёт не больше меры", () => {
  const m = chistaya(), kto = pisar(m);
  M.nitSonDekad = 2; M.nitDolgoDekad = 10;
  vMesyats(m, mesyats("mezhen"));
  const n = dat(m, kto, "uyti", "Тесно");
  assert.equal(shag(m).length, 0);
  const s = shag(m);
  assert.deepEqual([metki(m, s), n.idyot, zapis(m, s[0]).vidimost], [[METKA_SON], false, "skryto"]);
  assert.match(zapis(m, s[0]).text!, /уснула на «Тесно» — повода давно нет/);
  // межень — не повод для «уйти»; весна — повод
  assert.equal(povodProsnutsya(m, n), null);
  assert.equal(shag(m).length, 0);
  vMesyats(m, mesyats("ledokhod"), 2);
  assert.equal(povodProsnutsya(m, n), "vesna");
  const p = shag(m);
  assert.deepEqual([metki(m, p), n.idyot, n.dekad], [[METKA_PROSNULAS], true, 0]);
  assert.match(zapis(m, p[0]).text!, /проснулась на «Тесно» — весна/);
  // крючок Сенешаля держит нить во сне
  n.idyot = false; n.kryuchok = true;
  assert.equal(shag(m).length, 0);
  // идущих у человека — не больше marka.nitIdutDo
  delete n.kryuchok;
  M.nitIdutDo = 1;
  dat(m, kto, "obet", "Исполняет");
  shag(m);
  assert.equal(n.idyot, false, "вторая нить не просыпается, пока идёт первая");
  // общий повод — нужда: бедный двор в недород
  const m2 = chistaya("брод"), glava = m2.dvory.find((d) => d.glava && !privyazan(m2, d))!;
  const n2 = dat(m2, glava.glava!, "dengi", "Соблазн", { idyot: false });
  vMesyats(m2, mesyats("mezhen"));
  glava.dostatok = "bednyy"; m2.mir.urozhay = "khudoy";
  assert.equal(povodProsnutsya(m2, n2), "nuzhda");
});

test("развязка (niti.md, 1.8): нить закрывается; черты приходят и уходят; переход открывает нить; уход — человек уходит; без Сенешаля его развязки не берутся", () => {
  const m = chistaya(), kto = pisar(m);
  // последняя ступень — в развязку на первом же стыке; запись на виду
  const n = dat(m, kto, "azart", "Отыграться", { dekad: 1 });
  const s = shag(m)[0], z = zapis(m, s);
  assert.deepEqual([z.metki[0], z.vidimost, m.niti.includes(n), z.kto["хозяин"]], [METKA_RAZVYAZKA, "na_vidu", false, [kto]]);
  assert.ok(threadDef("azart").endings.some((e) => e.name === z.metki[2]));
  // названная развязка: «В долги» открывает «долг» у того же человека — с первой ступени, откуда — нить
  const m2 = chistaya(), kto2 = pisar(m2), n2 = dat(m2, kto2, "azart", "Отыграться");
  const s2 = razvyazat(m2, n2, new Rng("р"), "В долги");
  const dolg = m2.niti.find((x) => x.u === kto2 && x.nit === "dolg")!;
  assert.deepEqual([dolg.stupen, dolg.idyot, dolg.otkuda, dolg.shag], [0, true, { chto: "nit", id: "azart", s: s2 }, undefined]);
  // «Завязал»: приходят «Обжёгся» и «Остепенился», уходит «Играет в кости»
  const m3 = chistaya(), kto3 = pisar(m3), n3 = dat(m3, kto3, "azart", "Отыграться");
  razvyazat(m3, n3, new Rng("р"), "Завязал");
  for (const id of threadDef("azart").endings.find((e) => e.name === "Завязал")!.come ?? []) assert.ok(estCherta(chelovek(m3, kto3), id), `черта ${id} не пришла`);
  // уход: у «уйти» без Сенешаля — только «Ушёл» и «Ушёл до весны»: человек уходит из марки, место за ним пустеет
  const m4 = chistaya(), kto4 = pisar(m4), n4 = dat(m4, kto4, "uyti", "Уходит", { dekad: 1 });
  const z4 = zapis(m4, shag(m4)[0]);
  assert.ok(["Ушёл", "Ушёл до весны"].includes(z4.metki[2]));
  assert.deepEqual([chelovek(m4, kto4).net?.chto, m4.niti.includes(n4), seat(m4, "pisar")!.kto === kto4], ["ushyol", false, false]);
  // развязки, что без Сенешаля не случаются, жребий не берёт
  for (let i = 0; i < 20; i++) {
    const mm = chistaya(), k = pisar(mm), nn = dat(mm, k, "dolg", "Край");
    const name = zapis(mm, razvyazat(mm, nn, new Rng(`р${i}`))).metki[2];
    assert.notEqual(name, "Сенешаль выкупил");
  }
  // добрый конец вернее у того, кому дороги совесть и правило
  const dobrykh = (v: number): number => {
    let n = 0;
    for (let i = 0; i < 40; i++) {
      const mm = chistaya(), k = pisar(mm), nn = dat(mm, k, "dolg", "Край");
      mm.popravki.push({ u: k, chto: "sovest", v, prichina: "тест" });
      if (RAZVYAZKI_DOBRYE.dolg!.includes(zapis(mm, razvyazat(mm, nn, new Rng(`д${i}`))).metki[2])) n++;
    }
    return n;
  };
  assert.ok(dobrykh(10) > dobrykh(-10));
});

test("«Просит» (144): проситель кладёт карточку на стол; дать, отказать, дать с условием, отложить; не дождался ответа — это отказ", () => {
  const m = chistaya(), kto = pisar(m), evs: Sobytie[] = [];
  const n = dat(m, kto, "uyti", "Просит");
  assert.ok(prosba(n));
  // стык декады: 144 с просителем — на розыгрыш; нить ждёт ответа и сама не шагает
  shag(m, "просит", evs);
  assert.deepEqual([evs.map((e) => e.card.id), evs[0]?.roli["проситель"], n.prosil, n.stupen], [[PROSIT_KARTOCHKA], [kto], 1, stupen("uyti", "Просит")]);
  // в тот же месяц второй раз не идёт
  assert.equal(shag(m, "просит-2", evs).length, 0);
  // ответы: 0 — дать, 1 — дать с условием, 2 — отложить, 3 — отказать, 4 — спросить
  const otvet = (variant: number, nit: ThreadId = "uyti", st = "Просит") => {
    const mm = chistaya(), k = pisar(mm), nn = dat(mm, k, nit, st), s = zap(mm);
    poslePrositelya(mm, { card: cardById(PROSIT_KARTOCHKA), roli: { "проситель": [k] } }, variant, s, new Rng("ответ"));
    return { mm, k, nn, z: zapis(mm, s) };
  };
  // «уйти»: дать — развязка «Удержали», приходит «Прикипел к месту»; отказать — на «Уходит»; с условием — засыпает; отложить — стоит; спросить — не трогает
  const dal = otvet(0);
  assert.deepEqual([dal.mm.niti.includes(dal.nn), estCherta(chelovek(dal.mm, dal.k), "prikipel")], [false, true]);
  assert.ok(dal.mm.zhurnal.some((z) => z.metki[0] === METKA_RAZVYAZKA && z.metki[2] === "Удержали"));
  const otkaz = otvet(3);
  assert.equal(threadDef("uyti").steps[otkaz.nn.stupen].name, "Уходит");
  const uslovie = otvet(1);
  assert.deepEqual([uslovie.nn.idyot, uslovie.mm.niti.includes(uslovie.nn)], [false, true]);
  const otlozhil = otvet(2), sprosil = otvet(4);
  assert.deepEqual([otlozhil.nn.stupen, otlozhil.nn.idyot, sprosil.z.izmenilos.length], [stupen("uyti", "Просит"), true, 0]);
  // «своё дело»: дать — трата из казны и шаг на «Ставит»; отказать — нить засыпает
  const delo = otvet(0, "svoe_delo", "Просит");
  assert.equal(threadDef("svoe_delo").steps[delo.nn.stupen].name, "Ставит");
  assert.ok(delo.z.izmenilos.some((x) => /серебро: трата/.test(x.text)));
  assert.equal(otvet(3, "svoe_delo", "Просит").nn.idyot, false);
  // ответа нет дольше срока — отказ: «отказ или безразличие»
  const m2 = chistaya(), k2 = pisar(m2), n2 = dat(m2, k2, "uyti", "Просит", { dekad: M.nitDolgoDekad, prosil: 2 });
  const s2 = shag(m2)[0];
  assert.match(zapis(m2, s2).text!, /ответа не дождался/);
  assert.equal(threadDef("uyti").steps[n2.stupen].name, "Уходит");
});

test("написанная ступень: карточка колоды с хозяином нити в главной роли — шаг нити; эпизоды дел шаг не кладёт", () => {
  const m = chistaya(), kto = pisar(m), evs: Sobytie[] = [];
  const n = dat(m, kto, "dengi", "Соблазн");
  const karty = kartochkiStupeni(m, n);
  assert.ok(karty.some((c) => c.n === 76), "76 «Скупщик ночует у…» — ступень «Соблазн» у «денег»");
  assert.ok(karty.every((c) => c.thread?.nit === "dengi" && c.kind !== "epizod" && !c.outside));
  const out = shag(m, "карточка", evs);
  assert.equal(out.length, 1);
  // карточка легла — хозяин нити в главной роли; не легла — шаг немой
  if (evs.length) assert.deepEqual([evs[0].card.thread?.nit, evs[0].glavnyy, n.shag], ["dengi", kto, m.vremya]);
  else assert.equal(zapis(m, out[0]).metki[0], METKA_SHAG);
  // в карточке, где хозяин уже был, второй раз шаг не ищет
  m.ritm.vypadalo["skupshchik_nochuet_u"] = [{ kogda: { ...m.vremya }, kto }];
  assert.ok(!kartochkiStupeni(m, n).some((c) => c.n === 76));
});

test("дни, когда люди в сборе: праздник по календарю, праздник храма при жреце, свадьба без карточки, поминки; условие находит день по своим словам", () => {
  const m = startMarka("ледоход");
  M.svadbaTikhaya = 0;
  // гулянье по первому санному пути — каждый год; во второй месяц поры праздника нет
  vMesyats(m, mesyats("sanny_put"));
  const stroki = stykDney(m, new Rng("дни"));
  assert.deepEqual([m.mir.dni.map((d) => d.chto), stroki.length], [["prazdnik"], 1]);
  assert.match(stroki[0].text, /^Люди в сборе: гулянье по первому санному пути\.$/);
  assert.equal(sprosit(m, u.vremya("prazdnik")), true);
  assert.equal(sprosit(m, u.vremya("prazdnik", { text: "праздник" })), true);
  assert.equal(sprosit(m, u.vremya("prazdnik", { text: "свадьба" })), false, "праздник — не свадьба");
  assert.equal(sprosit(m, u.vremya("prazdnik", { text: SVADBA_MEZHDU })), false);
  vMesyats(m, mesyats("sanny_put", true));
  assert.deepEqual([stykDney(m, new Rng("дни")), m.mir.dni], [[], []]);
  // праздник храма — на торгу, когда в марке есть жрец
  vMesyats(m, mesyats("torg"));
  stykDney(m, new Rng("дни"));
  assert.equal(m.mir.dni.some((d) => d.chto === "prazdnik"), false);
  m.sosedi.zhretsEzdit = { s: 1 };
  stykDney(m, new Rng("дни"));
  assert.equal(m.mir.dni.filter((d) => d.chto === "prazdnik").length, 1);
  // свадьба без карточки: невеста переходит во двор жениха, оба в браке; день свадьбы — в описи; сход мира остаётся
  M.svadbaTikhaya = 1;
  const m2 = startMarka("ледоход");
  vMesyats(m2, mesyats("torg"));
  m2.mir.dni.push({ chto: "skhod", kogda: { ...m2.vremya } });
  const s2 = stykDney(m2, new Rng("свадьбы"));
  const svadby = m2.zhurnal.filter((z) => z.chto.rod === "bez_kartochki" && z.chto.vid === "svadba");
  assert.ok(svadby.length >= 1 && /свадьба: /.test(s2[0].text));
  for (const z of svadby) {
    const zh = chelovek(m2, z.kto["жених"][0]), nev = chelovek(m2, z.kto["невеста"][0]);
    assert.deepEqual([zh.suprug, nev.suprug, nev.dvor, nev.gde, z.vidimost], [nev.id, zh.id, zh.dvor, zh.gde, "na_vidu"]);
    assert.ok(m2.dvory.find((d) => d.id === zh.dvor)!.lyudi.includes(nev.id) && m2.dvory.filter((d) => d.lyudi.includes(nev.id)).length === 1);
  }
  assert.ok(m2.mir.dni.some((d) => d.chto === "skhod") && m2.mir.dni.filter((d) => d.chto === "svadba").length === svadby.length);
  assert.equal(sprosit(m2, u.vremya("prazdnik", { text: "свадьба" })), true);
  assert.equal(sprosit(m2, u.vremya("prazdnik", { text: SVADBA_MEZHDU })), m2.mir.dni.some((d) => d.text === SVADBA_MEZHDU));
  // вне свадебной поры свадеб без карточки нет
  const m3 = startMarka("ледоход");
  vMesyats(m3, mesyats("sev"));
  assert.deepEqual(stykDney(m3, new Rng("свадьбы")), []);
  // поминки — по умершему в прошлом месяце; условие «свадьба, поминки» их находит, «свадьба» — нет
  const kto = pisar(m3);
  ubyl(m3, kto, "umer");
  vMesyats(m3, mesyats("mezhen"));
  const s3 = stykDney(m3, new Rng("поминки"));
  assert.match(s3[0].text, /поминки — /);
  assert.deepEqual(m3.mir.dni.map((d) => [d.chto, d.gde]), [["pominki", "zamok"]]);
  assert.equal(sprosit(m3, u.vremya("prazdnik", { text: "свадьба, поминки" })), true);
  assert.equal(sprosit(m3, u.vremya("prazdnik", { text: "свадьба" })), false);
  // нить «свадьба» на «Сговоре» в свадебную пору — день свадьбы; её условие «вверх» сходится
  const m4 = chistaya();
  M.svadbaTikhaya = 0;
  const otets = m4.dvory.find((d) => d.glava && d.derevnya === "nizhnyaya")!.glava!, n4 = dat(m4, otets, "svadba", "Сговор");
  vMesyats(m4, mesyats("torg"));
  assert.equal(povodStupeni(m4, n4), false);
  stykDney(m4, new Rng("сговор"));
  assert.deepEqual([m4.mir.dni.filter((d) => d.chto === "svadba").map((d) => d.gde), povodStupeni(m4, n4)], [["nizhnyaya"], true]);
});

test("нити в месяце: слой стоит в часах; шаги скрыты от игрока, развязки на виду; опись цела; одно семя — один текст", () => {
  for (const semya of ["ледоход", "брод"]) {
    const m = startMarka(semya), igrok = avtomat(semya), teksty: string[] = [];
    let shagov = 0;
    for (let i = 0; i < 12; i++) {
      const k = provestiMesyats(m, igrok), tI = mesyatsTekstom(m, k, "igrok"), tD = mesyatsTekstom(m, k, "dizayner");
      teksty.push(tI);
      const zapisi = m.zhurnal.filter((z) => z.chto.rod === "nit" && z.kogda.god === k.god && z.kogda.mesyats === k.mesyats);
      shagov += zapisi.filter((z) => z.metki.includes(METKA_SHAG)).length;
      // скрытые записи нитей игроку не печатаются; развязка — на виду и в тексте
      for (const z of zapisi) {
        if (z.vidimost === "skryto") assert.equal(tI.includes(z.text!), false, `${semya}, месяц ${k.mesyats}: игрок видит скрытый шаг — ${z.text}`);
        else assert.ok(z.metki.includes(METKA_RAZVYAZKA) && tI.includes(z.text!), `${semya}, месяц ${k.mesyats}: развязки нет в тексте`);
      }
      assert.match(tD, /\nНИТИ\n {2}нитей — \d+, идёт \d+/);
      // опись: ступень в границах каталога; хозяин идущей нити жив; идущих у человека — не больше меры, не считая нити двора; счётчики не отрицательны
      for (const n of m.niti) {
        assert.ok(n.stupen >= 0 && n.stupen < threadDef(n.nit).steps.length && n.dekad >= 0, `${semya}: ступень нити ${n.nit}`);
        if (n.idyot) assert.ok(zhiv(chelovek(m, n.u)), `${semya}: идёт нить ушедшего`);
      }
      assert.equal(new Set(m.niti.map((n) => `${n.u}|${n.nit}`)).size, m.niti.length, `${semya}: нить у человека повторилась`);
      // дни сбора — только этого месяца
      assert.ok(m.mir.dni.every((d) => d.kogda.god === k.god && d.kogda.mesyats === k.mesyats));
      for (const p of Object.values(m.lyudi)) if (p.suprug && zhiv(p)) assert.equal(chelovek(m, p.suprug).suprug, p.id, `${semya}: брак ${p.imya} не взаимен`);
    }
    assert.ok(shagov > 0, `${semya}: за год ни одного шага нити`);
    const m2 = startMarka(semya), igrok2 = avtomat(semya);
    assert.equal(mesyatsTekstom(m2, provestiMesyats(m2, igrok2), "igrok"), teksty[0]);
  }
});

test("чтение не меняет опись: повод ступени, повод пробуждения, кто решает, карточки ступени и сводка для дизайнера", () => {
  const m = nachalo("лес"), snimok = () => JSON.stringify([m.niti, m.zhurnal.length, m.sledy.length, m.mir.dni, Object.values(m.lyudi).filter((p) => p.natura).length, m.ritm]);
  const bylo = snimok();
  for (const n of m.niti) { povodStupeni(m, n); povodProsnutsya(m, n); reshayushchiy(m, n); kartochkiStupeni(m, n); prosba(n); dvorVedyotNit(m, n); }
  nitiDizayneru(m, m.vremya.god, m.vremya.mesyats);
  assert.equal(snimok(), bylo);
});
