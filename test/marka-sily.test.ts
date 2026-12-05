// Силы и молва о решениях — «месяц текстом», седьмой слой (задача И37г4; docs/design/sily.md, разделы 3, 6, 7, 9, 14 и 15; svyazi.md, 18; srez.md, раздел 41):
// счёт поводов под ступенью шкалы; ход месяца — пять шагов, выбор и декада; открытый ход — событием, скрытый — немой ход по весам исполнителя; указ — жетон;
// сведения и письмо Ратши; опоры — приговор года, досрочный приговор, главный ход, трёхлетье воеводы; молва о решениях Сенешаля — память деревни и сведения сил;
// недоимка в книге — повод ходу силы; слой в часах и в тексте месяца.
import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { BALANCE as B, KNOBS, resetBalance } from "../src/sim/balance";
import { DECK, cardById } from "../src/data/deck";
import { otlozhit, proveritOtlozhennoe } from "../src/sim/marka/outcome";
import { FORCES } from "../src/data/forces";
import { GOD } from "../src/data/marka/calendar";
import {
  FAKTY, GDE_KHOD, GLAVNYY_KHOD, KALENDARNYE, NEMYE, OPORY, PRIGOVOR, SCHYOT_DVOROV, TRYOKHLETYE, UKAZY, VINY, ZNANIE_KHODA,
} from "../src/data/marka/sily";
import { Rng } from "../src/sim/rng";
import { startMarka } from "../src/sim/marka/start";
import { OTREZKOV, chelovek, seat, zhiv, type Marka, type PersonId } from "../src/sim/marka/state";
import { zapis, zapisat } from "../src/sim/marka/journal";
import { shkalaSily } from "../src/sim/marka/storony";
import { sorvatZheton } from "../src/sim/marka/zhetony";
import { tyagaUyti } from "../src/sim/marka/dvory";
import { molvaNa } from "../src/sim/marka/sledy";
import {
  METKA_KHOD, METKA_PRIGOVOR, VID_SVEDENIE, VID_VYBOR, estDelo, faktyMarki, ispytanieKoncheno, khodSmotra, khodySil, molvaOReshenii, nemyeKhody, otvetNaKhod, posleKhoda, povodMarki,
  silyVZapisyakh, stykSil, stykSilDekady, uznala, voevodaPrimet, znakResheniya,
} from "../src/sim/marka/sily";
import { avtomat } from "../src/sim/marka/player";
import { provestiMesyats } from "../src/sim/marka/month";
import { mesyatsTekstom } from "../src/sim/marka/text";

afterEach(() => resetBalance());
const M = B.marka;
const mesyats = (pora: string): number => GOD.indexOf(pora as never) + 1;
const vMesyats = (m: Marka, n: number, god = m.vremya.god, dekada = 1): void => { m.vremya = { god, mesyats: n, dekada, otrezok: 1 }; };
const zap = (m: Marka): number => zapisat(m, { chto: { rod: "bez_kartochki", vid: "test" }, reshal: { kto: "nikto" }, vidimost: "na_vidu" });
const khod = (sila: "svetlost" | "ratsha", id: string): number => FORCES.find((f) => f.id === sila)!.moves.find((x) => x.id === id)!.n;
// Назначить силе ход на эту декаду и сыграть его.
const sygrat = (m: Marka, sila: "svetlost" | "ratsha", id: string, semya = "ход") => {
  m.sily[sila].khod = { n: khod(sila, id), dekada: m.vremya.dekada };
  return khodySil(m, new Rng(semya), { n: 0 });
};
const stupen = (m: Marka, sila: "svetlost" | "ratsha", scale: string): string => m.sily[sila].shkaly[scale];

// ---------- данные ----------
test("данные слоя: у каждого скрытого хода — весы и дело, у каждого хода — место; указы, опоры и слова приговора сходятся с колодой и силами", () => {
  const khody = FORCES.flatMap((f) => f.moves);
  assert.equal(khody.length, 24);
  for (const mv of khody) { assert.ok(cardById(mv.id).kind === "khod", mv.id); assert.ok(GDE_KHOD[mv.id], `${mv.id}: где ход случается`); }
  assert.equal(nemyeKhody().length, 12);
  for (const id of nemyeKhody()) assert.ok(estDelo(id), `${id}: немой ход без строки «что делает»`);
  assert.deepEqual(Object.keys(NEMYE).sort(), nemyeKhody().sort());
  for (const [id, uk] of Object.entries(UKAZY)) {
    const card = cardById(id);
    assert.equal(uk.varianty.length, card.variants.length, `${id}: варианты указа`);
    assert.ok(FORCES.flatMap((f) => f.moves).find((x) => x.id === id)!.vid.includes("trebovanie"), `${id}: указ — ход «требование»`);
  }
  for (const o of OPORY) assert.equal(cardById(o.card).kind, "opora", o.card);
  assert.equal(OPORY.length, DECK.filter((c) => c.kind === "opora").length);
  const iskhody = (id: string): string[] => cardById(id).opora!.ishody.map((x) => x.name);
  for (const slovo of [PRIGOVOR.dovolen, PRIGOVOR.naZametke, PRIGOVOR.poslednee, PRIGOVOR.vladetel, PRIGOVOR.prositelyu]) assert.ok(iskhody("prigovor_goda").includes(slovo), slovo);
  assert.deepEqual(Object.values(GLAVNYY_KHOD), iskhody("glavnyy_khod_ratshi"));
  assert.deepEqual(Object.values(SCHYOT_DVOROV), iskhody("schyot_dvorov_na_meste"));
  assert.deepEqual(Object.values(TRYOKHLETYE), iskhody("novoe_tryokhletye_voevody"));
  for (const id of [...KALENDARNYE, ...Object.keys(ZNANIE_KHODA)]) assert.ok(khody.some((x) => x.id === id), id);
  for (const rody of Object.values(ZNANIE_KHODA)) for (const rod of rody) assert.ok(rod === "tayna" || rod === "reshenie" || FAKTY.some((f) => f.id === rod), rod);
  // слот {вина} у 106 — словом повода
  assert.deepEqual(cardById("penya_i_vygovor").vstavki, ["вина"]);
  assert.match(cardById("penya_i_vygovor").intro!, /пеня за \{вина\}/);
  assert.ok(VINY.nedoimka && VINY.izlishek);
  // ручки слоя — в разделе marka
  for (const id of ["silaPovodov", "silaTikhiy", "silaAgentovDo", "ratshaDolgMesyatsev", "pamyatDerevniMesyatsev", "dvorPamyatDerevni"]) assert.ok(KNOBS.some((q) => q.path === `marka.${id}`), id);
});

// ---------- шкалы ----------
test("шкала силы (3.2): под словом — счёт поводов; сразу — сорванный жетон и слово приговора; у края счёт не копится", () => {
  const m = startMarka("ледоход");
  assert.deepEqual([stupen(m, "svetlost", "podozrenie"), stupen(m, "ratsha", "napor")], ["присматривается", "копает"]);
  for (let i = 0; i < M.silaPovodov - 1; i++) assert.match(shkalaSily(m, "svetlost", "podozrenie", 1), /повод \d+ из \d+ до «подозревает»/);
  assert.equal(stupen(m, "svetlost", "podozrenie"), "присматривается");
  assert.match(shkalaSily(m, "svetlost", "podozrenie", 1), /подозрение вверх: «подозревает»/);
  // повод в другую сторону гасит счёт, а не ступень
  shkalaSily(m, "svetlost", "podozrenie", 1);
  assert.match(shkalaSily(m, "svetlost", "podozrenie", -1), M.silaPovodov === 2 ? /счёт поводов сошёл на нет/ : /повод/);
  assert.equal(stupen(m, "svetlost", "podozrenie"), "подозревает");
  // расположение: «вверх» — к «довольна»; сразу — на ступень; названная ступень — как названа
  shkalaSily(m, "svetlost", "raspolozhenie", -1, { srazu: true });
  assert.equal(stupen(m, "svetlost", "raspolozhenie"), "недовольна");
  shkalaSily(m, "svetlost", "raspolozhenie", 1, { do_: "довольна" });
  assert.equal(stupen(m, "svetlost", "raspolozhenie"), "довольна");
  for (let i = 0; i < M.silaPovodov * 2; i++) shkalaSily(m, "svetlost", "raspolozhenie", 1);
  assert.deepEqual([stupen(m, "svetlost", "raspolozhenie"), m.sily.svetlost.schyot!.raspolozhenie], ["довольна", 0]);
  // сорван жетон палаты — расположение вниз сразу, подозрение — повод, вес Ратши в палате — повод
  const smotr = m.zhetony.find((z) => z.vid === "lyudi_k_smotru")!, ves = m.sily.ratsha.schyot?.ves ?? 0;
  sorvatZheton(m, smotr, zap(m));
  assert.equal(stupen(m, "svetlost", "raspolozhenie"), "ждёт");
  assert.equal(m.sily.ratsha.schyot!.ves, ves + 1);
});

// ---------- ход месяца ----------
test("ход месяца (6.1): сила выбирает ход и декаду скрытой записью; тихий месяц; вскрывшееся и недоимка — ответ; срок повтора; опора — вместо хода", () => {
  const m = startMarka("ледоход");
  M.silaTikhiy = 0;
  const zapisi = stykSil(m, new Rng("стык"));
  const vybory = zapisi.map((n) => zapis(m, n)).filter((z) => z.chto.rod === "bez_kartochki" && z.chto.vid === VID_VYBOR);
  assert.equal(vybory.length, 2);
  for (const z of vybory) { assert.equal(z.vidimost, "skryto"); assert.ok(z.metki.includes(METKA_KHOD)); assert.match(z.text!, /ход месяца — «/); }
  for (const f of FORCES) {
    const kh = m.sily[f.id].khod!, mv = f.moves.find((x) => x.n === kh.n)!;
    assert.ok(kh.dekada >= 1 && kh.dekada <= 3 && !KALENDARNYE.includes(mv.id));
    // ход — из тех, что в эту пору и на этой ступени возможны
    assert.ok(mv.when.includes("lyuboy") || mv.when.includes("ledokhod"), mv.id);
    assert.ok(povodMarki(m, cardById(mv.id)), mv.id);
  }
  // по ледоходу служилые в ставке — запись календаря: повод «Поить служилых»
  assert.ok(m.zhurnal.some((z) => z.chto.rod === "bez_kartochki" && z.chto.vid === "sluzhilye_v_stavke" && z.kto["служилый"].length > 0));
  // тихий месяц: отвечать не на что — сила ждёт
  const t = startMarka("ледоход");
  M.silaTikhiy = 1;
  stykSil(t, new Rng("тихо"));
  assert.ok(FORCES.every((f) => !t.sily[f.id].khod));
  assert.ok(t.zhurnal.filter((z) => z.metki.includes(METKA_KHOD)).every((z) => /ждёт/.test(z.text!)));
  // вскрылось — пеня первым делом, и тихим месяц не бывает; сорванная подать — недоимка, за которую взыщут
  const v = startMarka("ледоход");
  vMesyats(v, mesyats("mezhen"));
  v.sily.svetlost.dolgi.push({ chto: "недоимка: подать", monet: 60, sryv: true });
  const [, vybor] = [stykSil(v, new Rng("ответ")), v.zhurnal.filter((z) => z.metki.includes("svetlost") && z.metki.includes(METKA_KHOD)).at(-1)!];
  assert.deepEqual(v.sily.svetlost.vskrylos.map((x) => x.vina), ["nedoimka"]);
  assert.match(vybor.izmenilos.at(-1)!.text, /«Пеня и выговор» ×[\d,]+ \([^)]*ответ/);
  assert.ok(v.sily.svetlost.khod, "на вскрывшееся сила отвечает и в тихий месяц");
  // малая недоимка в книге — не пеня: палата присматривается
  const k = startMarka("ледоход");
  vMesyats(k, mesyats("mezhen"));
  k.sily.svetlost.dolgi.push({ chto: "недоимка в книгу: подать", monet: 20 });
  stykSil(k, new Rng("книга"));
  assert.equal(k.sily.svetlost.vskrylos.length, 0);
  assert.match(k.zhurnal.filter((z) => z.metki.includes("svetlost")).at(-1)!.izmenilos.at(-1)!.text, /«Подьячий в помощь» ×[\d,]+ \([^)]*ответ/);
  // тот же открытый ход раньше срока повтора не возвращается
  const p = startMarka("ледоход");
  M.silaTikhiy = 0;
  vMesyats(p, mesyats("mezhen"));
  p.sily.svetlost.khody.push({ n: khod("svetlost", "podyachiy_v_pomoshch"), kogda: { ...p.vremya }, s: 1 });
  vMesyats(p, mesyats("mezhen") + 1);
  stykSil(p, new Rng("повтор"));
  assert.doesNotMatch(p.zhurnal.filter((z) => z.metki.includes("svetlost")).at(-1)!.izmenilos.at(-1)!.text, /Подьячий в помощь/);
  // в месяц опоры сила другого хода не делает
  const o = startMarka("ледоход");
  vMesyats(o, mesyats("sanny_put"));
  stykSil(o, new Rng("опора"));
  assert.ok(!o.sily.svetlost.khod);
  assert.match(o.zhurnal.filter((z) => z.metki.includes("svetlost")).at(-1)!.text!, /опора — «Приговор года»/);
});

// ---------- открытый ход ----------
test("открытый ход (6.3): событие с карточкой — туда, где его встретят; указ кладёт жетон, ответ его закрывает или срывает; пеня называет вину", () => {
  const m = startMarka("ледоход");
  vMesyats(m, mesyats("zima"));
  const r = sygrat(m, "svetlost", "podvody_sena_ostrozhku");
  assert.equal(r.sobytiya.length, 1);
  const ev = r.sobytiya[0], z = zapis(m, r.skryto[0]);
  assert.deepEqual([ev.card.id, ev.gde, ev.stol, z.chto.rod, z.vidimost], ["podvody_sena_ostrozhku", "zamok", true, "khod", "skryto"]);
  assert.deepEqual(ev.izZa, [z.n]);
  assert.ok(!m.sily.svetlost.khod && m.sily.svetlost.khody.at(-1)!.s === z.n);
  // указ — жетон на дорожке: пока не исполнен — под угрозой словом карточки
  const zheton = m.zhetony.find((x) => x.vid === "ukaz")!;
  assert.deepEqual([zheton.chto, zheton.polozhil, zheton.poKartochke, zheton.sostoyanie], ["подводы сена острожку", "sila", "ugroza", "lezhit"]);
  // исполнен — закрыт: авторитет вверх, воевода помнит добро
  const avt = m.avtoritet, s = zapisat(m, { chto: { rod: "kartochka", card: ev.card.id, n: ev.card.n }, kto: ev.roli, reshal: { kto: "igrok" }, vidimost: "na_vidu" });
  assert.equal(otvetNaKhod(m, ev.card, 0), 1);
  posleKhoda(m, ev, 0, { kto: "igrok" }, s);
  assert.equal(zheton.sostoyanie, "zakryt");
  assert.equal(m.avtoritet, Math.min(M.avtoritetPotolok, avt + M.avtSlovoMaloe));
  assert.ok(m.pamyat.some((x) => x.u === m.sily.svetlost.lyudi.voevoda && x.kto === m.seneschal.kto && x.znak === "dobro"));
  // указ пришёл с гонцом: вестей о палате с ним нет — слово её шкал прежнее
  assert.equal(m.zapisi.sily.raspolozhenie.otkuda, undefined);
  // отказ — жетон сорван: цену у силы назвала карточка, жетон платит авторитетом
  const l = startMarka("ледоход");
  l.likho.stupen = 3;
  vMesyats(l, mesyats("mezhen"));
  const dor = sygrat(l, "svetlost", "sluzhilykh_na_dorogu").sobytiya[0], zh = l.zhetony.find((x) => x.vid === "ukaz")!, a = l.avtoritet;
  assert.equal(otvetNaKhod(l, dor.card, 2), -1);
  posleKhoda(l, dor, 2, { kto: "igrok" }, zapisat(l, { chto: { rod: "kartochka", card: dor.card.id, n: dor.card.n }, kto: dor.roli, reshal: { kto: "igrok" }, vidimost: "na_vidu" }));
  assert.deepEqual([zh.sostoyanie, l.avtoritet], ["sorvan", a - M.avtSryvMaloe]);
  // пеня: {вина} — словом повода; после ответа вскрывшееся закрыто
  const p = startMarka("ледоход");
  p.sily.svetlost.vskrylos.push({ chto: "недоимка", vina: "nedoimka" });
  const penya = sygrat(p, "svetlost", "penya_i_vygovor").sobytiya[0];
  assert.deepEqual(penya.slova, { "вина": "недоимку" });
  posleKhoda(p, penya, 0, { kto: "igrok" }, zapisat(p, { chto: { rod: "kartochka", card: penya.card.id, n: penya.card.n }, kto: penya.roli, reshal: { kto: "igrok" }, vidimost: "na_vidu" }));
  assert.equal(p.sily.svetlost.vskrylos.length, 0);
  // ход, которому не нашлось людей или повода, не складывается: запись скрыта, события нет
  const n = startMarka("ледоход");
  const pusto = sygrat(n, "ratsha", "smanit_dvor");
  assert.equal(pusto.sobytiya.length, n.dvory.some((d) => d.derevnya === "verkhnyaya" && d.slovo === "sobiraetsya") && stupen(n, "ratsha", "napor") === "давит" ? 1 : 0);
});

// ---------- немой ход ----------
test("немой ход: весы человека из «Исполнения» решают, как лёг скрытый ход; сведения, вербовка, слух, письмо в палату и его дорога", () => {
  // «Поить служилых»: служилый болтает — Ратша выносит факты своего окна; молчит — ничего
  const m = startMarka("ледоход");
  stykSil(m, new Rng("стык"));
  const r = sygrat(m, "ratsha", "poit_sluzhilykh"), z = zapis(m, r.skryto.at(-1)!);
  assert.deepEqual([r.sobytiya.length, z.chto.rod, z.vidimost, z.reshal.kto], [0, "khod", "skryto", "chelovek"]);
  const novye = m.sily.ratsha.svedeniya.filter((s) => s.s === z.n);
  assert.equal(novye.length > 0, z.vybor!.variant === NEMYE.poit_sluzhilykh.da && faktyMarki(m, NEMYE.poit_sluzhilykh.okno!).length > 0);
  assert.ok(novye.length <= M.silaFaktovDo && novye.every((s) => !!s.rod && s.otkuda === "pyanyy_yazyk" && s.uchteno));
  // «Письмо в палату»: сведение против Сенешаля идёт в палату месяцами; дошло — подозрение растёт, из ставки идёт слух
  const p = startMarka("ледоход");
  assert.ok(uznala(p, "ratsha", { fakt: "ямы на тропах недорыты", rod: "yamy", yasnost: "yasno", otkuda: "pyanyy_yazyk", s: zap(p) }));
  assert.equal(uznala(p, "ratsha", { fakt: "ямы на тропах недорыты", rod: "yamy", yasnost: "yasno", otkuda: "pyanyy_yazyk" }), undefined, "то же свежее сведение второй раз не ложится");
  sygrat(p, "ratsha", "pismo_v_palatu");
  const pismo = p.sily.svetlost.svedeniya.find((s) => s.otKogo === "ratsha")!;
  assert.ok(p.sily.ratsha.svedeniya.some((s) => s.doneseno) && pismo.vPuti && pismo.kogda!.mesyats > p.vremya.mesyats);
  assert.deepEqual(stykSilDekady(p), [], "пока письмо в пути, палата его не знает");
  p.vremya = { ...pismo.kogda! };
  delete pismo.vPuti;
  const schyot = p.sily.svetlost.schyot?.podozrenie ?? 0, bylo = stupen(p, "svetlost", "podozrenie");
  const doshlo = stykSilDekady(p).map((n) => zapis(p, n));
  assert.ok(doshlo.some((x) => x.chto.rod === "bez_kartochki" && x.chto.vid === VID_SVEDENIE && x.vidimost === "skryto"));
  assert.ok((p.sily.svetlost.schyot?.podozrenie ?? 0) !== schyot || stupen(p, "svetlost", "podozrenie") !== bylo, "донос двигает подозрение");
  assert.ok(p.sledy.some((s) => s.istochnik === "sila" && /Ратша был в палате/.test(s.text) && s.nositel.mesto === "stavka"));
  assert.deepEqual(stykSilDekady(p), [], "взвешенное сведение второй раз на шкалу не ложится");
  // «Пустить слух»: слава «слово держит» — вниз; карточка 10 ждёт своего повода
  const s = startMarka("ледоход"), slava = s.slava.slovo;
  sygrat(s, "ratsha", "pustit_slukh");
  assert.equal(s.slava.slovo, slava - 1);
  assert.ok(s.ritm.zhdut.some((x) => x.card === "pustye_marki_prodayut_grafam"));
  // «Найти обиженного»: согласился — нить «месть» и агент; отказал — ни того ни другого; не человек марки — не годится
  const v = startMarka("ледоход"), glava = v.dvory.find((d) => !!d.glava && d.derevnya === "verkhnyaya" && !seat(v, "starosta", "verkhnyaya")?.kto?.includes(d.glava))!.glava!;
  v.pamyat.push({ u: glava, kto: v.seneschal.kto, chto: "отказал", znak: "obida", ves: 1, s: zap(v), kogda: { ...v.vremya } });
  v.pamyat.push({ u: v.sily.ratsha.lyudi.zaimodavets, kto: v.seneschal.kto, chto: "не тот", znak: "obida", ves: 1, s: 1, kogda: { ...v.vremya } });
  const verb = zapis(v, sygrat(v, "ratsha", "nayti_obizhennogo").skryto.at(-1)!), soglasilsya = verb.vybor!.variant === NEMYE.nayti_obizhennogo.da;
  assert.deepEqual(verb.kto["обиженный"], [glava]);
  assert.equal(v.sily.ratsha.agenty.includes(glava), soglasilsya);
  assert.equal(v.niti.some((n) => n.u === glava && n.nit === "mest" && n.otkuda.chto === "sila"), soglasilsya);
  // агентов — не больше меры
  M.silaAgentovDo = 0;
  const bez = startMarka("ледоход");
  bez.pamyat.push({ u: glava, kto: bez.seneschal.kto, chto: "отказал", znak: "obida", ves: 1, s: 1, kogda: { ...bez.vremya } });
  sygrat(bez, "ratsha", "nayti_obizhennogo");
  assert.equal(bez.sily.ratsha.agenty.length, 0);
});

// ---------- опоры ----------
test("опоры (раздел 9): приговор года — слово палаты по вехам и шкалам; досрочный — при «на исходе»; главный ход Ратши; трёхлетье воеводы; после конца испытания — тишина", () => {
  const m = startMarka("ледоход");
  vMesyats(m, mesyats("sanny_put"), 1, 3);
  const ves = stupen(m, "ratsha", "ves"), r = khodySil(m, new Rng("приговор"), { n: 0 }), z = zapis(m, r.naVidu[0]);
  assert.ok(z.metki.includes(METKA_PRIGOVOR) && z.vidimost === "na_vidu");
  assert.deepEqual(m.prigovory!.map((p) => [p.god, p.slovo]), [[1, PRIGOVOR.dovolen]]);
  assert.match(z.text!, /приговор года читают у храма: палата — «доволен»/);
  // «доволен» — вес Ратши в палате падает; слово обеих шкал палаты Сенешаль теперь знает
  assert.notEqual(stupen(m, "ratsha", "ves"), ves);
  assert.equal(m.zapisi.sily.podozrenie.otkuda, "приговор года");
  assert.deepEqual(khodySil(m, new Rng("приговор"), { n: 0 }).naVidu, [], "в году — один приговор");
  // худое: сорванная подать и терпение на исходе — «последнее слово»
  const kh = startMarka("ледоход");
  kh.zhetony.find((x) => x.vid === "podat")!.sostoyanie = "sorvan";
  kh.sily.svetlost.shkaly.raspolozhenie = "на исходе";
  vMesyats(kh, mesyats("sanny_put"), 1, 3);
  khodySil(kh, new Rng("худо"), { n: 0 });
  assert.equal(kh.prigovory![0].slovo, PRIGOVOR.poslednee);
  assert.ok(kh.pamyatDereven!.some((x) => x.znak === -1), "дворы ворчат: марку могут отдать Ратше");
  // последний год: вехи не все — марку отдают просителю; испытание кончено — опор больше нет
  vMesyats(kh, mesyats("sanny_put"), M.ispytanieLet, 3);
  khodySil(kh, new Rng("последний"), { n: 0 });
  assert.equal(kh.prigovory!.at(-1)!.slovo, PRIGOVOR.prositelyu);
  assert.ok(ispytanieKoncheno(kh));
  // досрочный приговор: расположение «на исходе», и сорван ещё один жетон палаты
  const d = startMarka("ледоход");
  d.sily.svetlost.shkaly.raspolozhenie = "на исходе";
  sorvatZheton(d, d.zhetony.find((x) => x.vid === "lyudi_k_smotru")!, zap(d));
  assert.ok(d.sily.svetlost.dosrochno);
  const dos = stykSilDekady(d).map((n) => zapis(d, n));
  assert.ok(dos.some((x) => x.metki.includes(PRIGOVOR.dosrochno) && x.vidimost === "na_vidu"));
  assert.ok(ispytanieKoncheno(d) && !d.sily.svetlost.dosrochno);
  // главный ход Ратши — второй год, торг: ясно знает тайну — донос с уликой; нет — ничего не готово
  const g = startMarka("ледоход");
  uznala(g, "ratsha", { fakt: "умолчанный излишек — рычаг", rod: "tayna", tayna: "izlishek", yasnost: "yasno", otkuda: "pyanyy_yazyk", s: zap(g), kogda: { god: 2, mesyats: mesyats("torg"), dekada: 1, otrezok: 1 } });
  vMesyats(g, mesyats("torg"), 2, 1);
  const gl = zapis(g, khodySil(g, new Rng("главный"), { n: 0 }).naVidu[0]);
  assert.ok(gl.metki.includes(GLAVNYY_KHOD.donos) && gl.vidimost === "na_vidu");
  assert.deepEqual([stupen(g, "svetlost", "podozrenie"), g.sily.svetlost.vskrylos.map((x) => x.vina)], ["шлёт ревизора", ["izlishek"]]);
  const n = startMarka("ледоход");
  vMesyats(n, mesyats("torg"), 2, 1);
  const nich = zapis(n, khodySil(n, new Rng("главный"), { n: 0 }).naVidu[0]);
  assert.ok(nich.metki.includes(GLAVNYY_KHOD.nichego) && nich.vidimost === "skryto");
  // трёхлетье воеводы — весна последнего года: остался — тот же; новый — без памяти о Сенешале
  for (const ostalsya of [1, 0]) {
    M.voevodaOstalsya = ostalsya;
    const t = startMarka("ледоход"), prezhniy = t.sily.svetlost.lyudi.voevoda;
    vMesyats(t, mesyats("ledokhod"), M.ispytanieLet, 1);
    const tr = zapis(t, khodySil(t, new Rng("воевода"), { n: 0 }).naVidu[0]), nyne = t.sily.svetlost.lyudi.voevoda;
    assert.equal(nyne === prezhniy, ostalsya === 1);
    assert.ok(tr.metki.includes(ostalsya ? TRYOKHLETYE.ostalsya : TRYOKHLETYE.novyy) && zhiv(chelovek(t, nyne)) && chelovek(t, nyne).rep === "voevoda");
    if (!ostalsya) assert.ok(!zhiv(chelovek(t, prezhniy)) && !t.pamyat.some((x) => x.u === nyne));
  }
});

// ---------- смотр и ревизор ----------
test("смотр и ревизор: воевода принимает недостающего конного на слово честного управителя; ревизор находит спрятанное или роняет подозрение", () => {
  const m = startMarka("ледоход"), smotr = m.zhetony.find((z) => z.vid === "lyudi_k_smotru")!;
  vMesyats(m, 1, 1, smotr.srok.dekada ?? 3);
  smotr.sostoyanie = "ugroza";
  // смотр — в момент смотра: последний отрезок декады срока (ответ автора по сверке И37д, 3); в первый отрезок воевода ещё не спрашивает
  assert.deepEqual(khodSmotra(m, new Rng("смотр"), { n: 0 }).sobytiya, []);
  m.vremya.otrezok = OTREZKOV;
  const ev = khodSmotra(m, new Rng("смотр"), { n: 0 }).sobytiya.find((x) => x.card.id === "smotr_po_ledokhodu")!;
  assert.deepEqual([ev.gde, voevodaPrimet(m), otvetNaKhod(m, ev.card, 0)], ["stavka", true, 1]);
  const s = zapisat(m, { chto: { rod: "kartochka", card: ev.card.id, n: ev.card.n }, kto: ev.roli, reshal: { kto: "igrok" }, vidimost: "na_vidu" });
  posleKhoda(m, ev, 0, { kto: "igrok" }, s);
  assert.deepEqual([smotr.poKartochke, smotr.sostoyanie], ["tsel", "lezhit"]);
  assert.match(zapis(m, s).izmenilos.map((x) => x.text).join(" "), /воевода принял недостающего конного на слово/);
  // Сенешаль сам говорил с воеводой — слово расположения палаты свежее
  assert.equal(m.zapisi.sily.raspolozhenie.otkuda, "воевода");
  // палата недовольна — на слово не примут
  m.sily.svetlost.shkaly.raspolozhenie = "недовольна";
  assert.deepEqual([voevodaPrimet(m), otvetNaKhod(m, ev.card, 0)], [false, 0]);
  // у одного смотра — один исход. Жребий «на смотре решит воевода» ждёт момента смотра: стык декад его не тянет
  const sZhrebiem = (naSmotre: boolean) => {
    const x = startMarka("ледоход"), zh = x.zhetony.find((z) => z.vid === "lyudi_k_smotru")!, kon = cardById("kon_zakhromal"), sluzhilyy = x.sovet.find((q) => q.post === "desyatnik")!.kto!;
    x.vremya = { god: 1, mesyats: 1, dekada: zh.srok.dekada ?? 3, otrezok: 1 };
    if (naSmotre) x.seneschal.delo = "smotr_po_ledokhodu";
    const n = zapisat(x, { chto: { rod: "kartochka", card: kon.id, n: kon.n }, kto: { "служилый": [sluzhilyy] }, reshal: { kto: "igrok" }, vidimost: "na_vidu" });
    otlozhit(x, kon, 1, { card: kon, roli: { "служилый": [sluzhilyy] }, reshal: { kto: "igrok" }, rng: new Rng("отложить") }, n);
    assert.deepEqual([x.otlozheno.length, proveritOtlozhennoe(x, new Rng("стык"), () => undefined)], [1, []], "на стыке жребий не тянется");
    zh.sostoyanie = "ugroza"; zh.poKartochke = "ugroza";
    x.vremya.otrezok = OTREZKOV;
    return { x, zh, r: khodSmotra(x, new Rng("смотр"), { n: 0 }) };
  };
  // Сенешаля на смотре нет — жребий воеводы: спроса карточкой нет, жетон подведён сразу
  const bez = sZhrebiem(false), slova = [...bez.r.naVidu, ...bez.r.skryto].map((n) => zapis(bez.x, n).text ?? "").join(" | ");
  assert.deepEqual([bez.r.sobytiya.length, bez.x.otlozheno.length, bez.zh.sostoyanie === "zakryt" || bez.zh.sostoyanie === "sorvan"], [0, 0, true], slova);
  assert.match(slova, /на смотре решит воевода — (воевода принял пешего|записал недоимку)/);
  assert.match(slova, /смотр прошёл: жетон «люди к смотру» (закрыт|сорван)/);
  // Сенешаль на смотре — жребий не тянется: воевода спрашивает его, и жетон ждёт ответа
  const pri = sZhrebiem(true);
  assert.deepEqual([pri.r.sobytiya.map((e) => e.card.id), pri.x.otlozheno.length, pri.zh.sostoyanie], [["smotr_po_ledokhodu"], 0, "ugroza"]);
  assert.ok(pri.r.skryto.some((n) => /Сенешаль на смотре сам: воевода спросит его/.test(zapis(pri.x, n).text ?? "")));
  // жетон цел — спрашивать не о чем: смотр прошёл, жетон закрыт в тот же отрезок, и что случится после, его не тронет
  const tsel = startMarka("ледоход"), zt = tsel.zhetony.find((z) => z.vid === "lyudi_k_smotru")!;
  tsel.vremya = { god: 1, mesyats: 1, dekada: zt.srok.dekada ?? 3, otrezok: OTREZKOV }; zt.poKartochke = "tsel"; zt.sostoyanie = "lezhit";
  const rt = khodSmotra(tsel, new Rng("смотр"), { n: 0 });
  assert.deepEqual([rt.sobytiya.length, zt.sostoyanie, zapis(tsel, rt.naVidu[0]).text], [0, "zakryt", "смотр прошёл: жетон «люди к смотру» закрыт"]);
  // ревизор, «Открыть всё»: умолчанный излишек найден — вскрылось, шкалы резко; спрятанного нет — подозрение падает до «присматривается»
  for (const estChto of [true, false]) {
    const r = startMarka("ледоход");
    r.sily.svetlost.shkaly.podozrenie = "шлёт ревизора";
    if (!estChto) r.tayny = [];
    else r.tayny.find((t) => t.id === "izlishek")!.monet = 10;
    r.khozyaystvo.spryatano = r.khozyaystvo.spryatano.filter((x) => !x.khudoe);
    const rev = sygrat(r, "svetlost", "revizor").sobytiya[0];
    posleKhoda(r, rev, 0, { kto: "igrok" }, zapisat(r, { chto: { rod: "kartochka", card: rev.card.id, n: rev.card.n }, kto: rev.roli, reshal: { kto: "igrok" }, vidimost: "na_vidu" }));
    assert.equal(r.sily.svetlost.vskrylos.length > 0, estChto);
    assert.equal(stupen(r, "svetlost", "podozrenie"), estChto ? "шлёт ревизора" : "присматривается");
    if (estChto) assert.equal(stupen(r, "svetlost", "raspolozhenie"), "недовольна");
  }
});

// ---------- молва о решениях ----------
test("молва о решениях Сенешаля: что он решил сам, идёт молвой — не ему; деревня помнит добро и обиду, корчма судит о суде, Ратша слышит худое", () => {
  const m = startMarka("ледоход"), glava: PersonId = m.dvory.find((d) => d.derevnya === "verkhnyaya" && !!d.glava && !seat(m, "starosta", "verkhnyaya")?.kto?.includes(d.glava))!.glava!;
  const card = DECK.find((c) => c.theme === "sovet" && c.variants.length > 0 && !c.skryto && c.kind === "sobytie")!, roli = { "двор": [glava] };
  // знак — глазами деревни: обида человека деревни — к худу; обида писаря — дело замка
  assert.equal(znakResheniya(m, roli, { text: "", otnosheniya: [{ kto: "{двор}", v: -1 }] }), -1);
  assert.equal(znakResheniya(m, { "писарь": [seat(m, "pisar")!.kto!] }, { text: "", otnosheniya: [{ kto: "{писарь}", v: -1 }] }), 0);
  assert.equal(znakResheniya(m, {}, { text: "", otnosheniya: [{ kto: "деревня", v: 1 }], dvory: 1 }), 1);
  // на людях о решении говорят; ответ на ход силы и разговор со своим человеком молвой не идут
  M.sledMolva = 1;
  const s = zap(m), sled = molvaOReshenii(m, { card: { ...card, variants: [{ ...card.variants[0], outcome: { text: "", otnosheniya: [{ kto: "{двор}", v: -1 }] } }] }, roli, gde: "verkhnyaya", glavnyy: glava }, 0, s)!;
  assert.deepEqual([sled.istochnik, sled.kanal, sled.reshenie?.znak, sled.reshenie?.sud, sled.o], ["reshenie", "molva", -1, true, glava]);
  assert.match(sled.text, /^Сенешаль решил: «/);
  assert.equal(molvaOReshenii(m, { card: cardById("kniga_protiv_dela"), roli: {}, gde: "zamok" }, 0, s), undefined);
  assert.equal(molvaOReshenii(m, { card: cardById("svoi_ushi"), roli: {}, gde: "zamok" }, 0, s), undefined);
  M.molvaResheniyaVZamke = 0;
  assert.equal(molvaOReshenii(m, { card, roli, gde: "zamok" }, 0, s), undefined, "решённое в замке — по жребию");
  // Сенешалю такая молва не «доходит»: он это знает
  assert.deepEqual(molvaNa(m, "verkhnyaya").filter((x) => x.id === sled.id), []);
  // молва дошла: деревня помнит обиду — она ложится на весы глав дворов; корчма судит о суде; за межой слышит Ратша
  const slava = m.slava.pravda, dvor = m.dvory.find((d) => d.glava === glava)!, tyaga = tyagaUyti(m, dvor).v;
  const n = stykSilDekady(m)[0];
  assert.deepEqual(m.pamyatDereven!.map((x) => [x.derevnya, x.znak]), [["verkhnyaya", -1]]);
  assert.equal(zapis(m, n).vidimost, "skryto");
  assert.ok(tyagaUyti(m, dvor).giri.some((g) => g.chto === "деревня помнит обиду" && g.v === M.dvorPamyatDerevni));
  assert.equal(tyagaUyti(m, dvor).v, tyaga + M.dvorPamyatDerevni);
  sled.gde = ["verkhnyaya", "korchma", "nizhnyaya", "zamok", "stavka", "sosed"];
  stykSilDekady(m);
  assert.equal(m.slava.pravda, slava - 1);
  assert.deepEqual(m.pamyatDereven!.map((x) => x.derevnya).sort(), ["nizhnyaya", "verkhnyaya"]);
  assert.ok(m.sily.ratsha.svedeniya.some((x) => x.rod === "reshenie" && x.znak === -1 && x.o === glava));
  assert.deepEqual(stykSilDekady(m), [], "там, где молва уже была, её второй раз не читают");
  // память деревни гаснет в свой срок
  vMesyats(m, 1, m.vremya.god + 1);
  stykSil(m, new Rng("срок"));
  assert.deepEqual(m.pamyatDereven, []);
});

// ---------- слой в месяце ----------
test("силы в месяце: слой стоит в часах; скрытые ходы игрок не видит; строка сил — по вестям; опись цела; одно семя — один текст", () => {
  for (const semya of ["ледоход", "брод"]) {
    const m = startMarka(semya), igrok = avtomat(semya), teksty: string[] = [];
    let khodov = 0;
    for (let i = 0; i < 12; i++) {
      const k = provestiMesyats(m, igrok), tI = mesyatsTekstom(m, k, "igrok"), tD = mesyatsTekstom(m, k, "dizayner");
      teksty.push(tI);
      // стык: каждая сила выбрала ход или ждёт — скрытой записью; игроку — ни выбора, ни скрытого хода
      const vybory = k.sily.map((n) => zapis(m, n)).filter((z) => z.chto.rod === "bez_kartochki" && z.chto.vid === VID_VYBOR);
      assert.equal(vybory.length, FORCES.length, `${semya}, месяц ${k.mesyats}`);
      for (const z of [...vybory, ...m.zhurnal.filter((x) => x.chto.rod === "khod" && x.kogda.god === k.god && x.kogda.mesyats === k.mesyats && x.vidimost === "skryto")]) {
        assert.equal(tI.includes(z.text!), false, `${semya}, месяц ${k.mesyats}: игрок видит скрытое — ${z.text}`);
      }
      assert.equal(/счёт поводов|из чего выбирала/.test(tI), false);
      assert.match(tD, /\nСИЛЫ\n/);
      assert.match(tD, /его светлость: расположение «/);
      // за месяц у силы — не больше хода месяца, смотра по календарю и опор
      for (const f of FORCES) {
        const sygrano = m.sily[f.id].khody.filter((x) => x.kogda.god === k.god && x.kogda.mesyats === k.mesyats);
        assert.ok(sygrano.filter((x) => !x.opora && !KALENDARNYE.includes(f.moves.find((y) => y.n === x.n)!.id)).length <= 1, `${semya}, месяц ${k.mesyats}: ${f.name}`);
        khodov += sygrano.length;
        // опись: ступени — слова своей шкалы; агентов — не больше меры; счёт поводов — меньше порога
        for (const sc of f.scales) {
          assert.ok(sc.steps.some((x) => x.name === m.sily[f.id].shkaly[sc.id]), `${semya}: ${sc.id}`);
          assert.ok(Math.abs(m.sily[f.id].schyot?.[sc.id] ?? 0) < M.silaPovodov, `${semya}: счёт ${sc.id}`);
        }
        assert.ok(m.sily[f.id].agenty.length <= M.silaAgentovDo);
        for (const sv of m.sily[f.id].svedeniya) if (sv.s) assert.ok(sv.s >= 1 && sv.s <= m.zhurnal.length);
      }
      for (const x of m.pamyatDereven ?? []) assert.ok(x.s >= 1 && x.s <= m.zhurnal.length && Math.abs(x.znak) === 1);
      for (const z of m.zhetony.filter((x) => x.vid === "ukaz")) assert.equal(z.polozhil, "sila");
    }
    assert.ok(khodov >= 6, `${semya}: ходов сил за год — ${khodov}`);
    // строка сил в записях Сенешаля — по ледоходу и когда пришла весть
    assert.match(teksty[0], /Силы, по последним вестям:\n {6}палата: расположение — «/);
    assert.ok(m.sledy.some((s) => s.istochnik === "reshenie"), `${semya}: молвы о решениях нет`);
    assert.equal(m.sledy.filter((s) => s.istochnik === "reshenie" && !!s.doshyol).length, 0, `${semya}: молва о своём решении дошла до Сенешаля`);
    // одно семя — один текст
    const m2 = startMarka(semya), igrok2 = avtomat(semya);
    for (let i = 0; i < 3; i++) assert.equal(mesyatsTekstom(m2, provestiMesyats(m2, igrok2), "igrok"), teksty[i], `${semya}: месяц ${i + 1} расходится`);
    assert.deepEqual(silyVZapisyakh(m, m.vremya.god, 5), m.zapisi.sily.raspolozhenie.kogda.mesyats === 5 && m.zapisi.sily.raspolozhenie.kogda.god === m.vremya.god ? silyVZapisyakh(m, m.vremya.god, 5) : []);
  }
});
