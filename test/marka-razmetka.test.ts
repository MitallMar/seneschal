// Разметка колоды под движок месяца и ответы автора на вопросы И37а (задача И37а2; docs/design/srez.md, раздел 13 и «Как сделано (И37а2)»):
// знак у каждой карточки, право у каждой карточки стола, помета «не ждёт»; кто решает без Сенешаля; слава по смыслу, укрытие замка, гиря «дело идёт».
import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { BALANCE as B, resetBalance } from "../src/sim/balance";
import { DECK, cardById, cardDecider, type CardVariant, type OutcomeFields } from "../src/data/deck";
import { PRAVA } from "../src/data/marka/ramka";
import { CARD_ZNAKI, NE_ZHDYOT, RAZMETKA, bezNego, kartochkaStola, neZhdyot, pravoKartochki, samNaMeste, znakKartochki } from "../src/data/marka/razmetka";
import { Rng } from "../src/sim/rng";
import { startMarka } from "../src/sim/marka/start";
import { cherezMesyatsev, seat, type Marka, type PersonId } from "../src/sim/marka/state";
import { kandidatNaMesto, naRoli } from "../src/sim/marka/roles";
import { vypadalaVMesyatse } from "../src/sim/marka/collect";
import { provestiMesyatsy } from "../src/sim/marka/month";
import { zapis, zapisat } from "../src/sim/marka/journal";
import { vekhi } from "../src/sim/marka/derive";
import { postavit, sovetnikSfery } from "../src/sim/marka/cast";
import { primenit } from "../src/sim/marka/outcome";
import { avtomat, deloIdyot } from "../src/sim/marka/player";
import { khozyainPrava, naStol, reshitBezSeneshalya, reshitIgrokom, reshitSamo } from "../src/sim/marka/resolve";
import { otsenkiSeneshalya } from "../src/sim/marka/resolve";
import type { Sobytie } from "../src/sim/marka/events";

afterEach(() => resetBalance());

const sovetnik = (m: Marka, post: Parameters<typeof seat>[1], derevnya?: "nizhnyaya" | "verkhnyaya"): PersonId => seat(m, post, derevnya)!.kto!;
const polozhit = (m: Marka, card: string, gde = {}): Sobytie => {
  const r = postavit(m, cardById(card), new Rng(`тест/${card}`), 1, gde);
  if ("net" in r) throw new Error(`${card} не легла: ${r.net}`);
  return r.ev;
};
// Событие без сборщика: карточка, место и роли названы тестом.
const sobytie = (card: string, extra: Partial<Sobytie> = {}): Sobytie => ({ n: 1, card: cardById(card), roli: {}, reshayut: [], stol: true, neZhdyot: false, izZa: [], ves: { v: 1, pochemu: [] }, ...extra });
const pole = (m: Marka, o: OutcomeFields, card = "kon_k_smotru"): string[] => {
  const s = zapisat(m, { chto: { rod: "bez_kartochki", vid: "test" }, reshal: { kto: "igrok" }, vidimost: "na_vidu" });
  return primenit(m, o, { card: cardById(card), roli: {}, reshal: { kto: "igrok" }, rng: new Rng("тест") }, s).map((x) => `${x.stroka}: ${x.text}`);
};

test("разметка колоды: строка у каждой карточки и ни одной лишней; знак — из трёх; право — у каждой карточки стола и только у неё, из словаря прав", () => {
  assert.deepEqual(Object.keys(RAZMETKA).sort(), DECK.map((c) => c.id).sort());
  for (const c of DECK) {
    const x = RAZMETKA[c.id];
    assert.ok(x.znak in CARD_ZNAKI, `${c.n}: знак`);
    assert.equal("pravo" in x, kartochkaStola(c), `${c.n}: право стоит у карточки стола — где решает Сенешаль или дело поднимается на стол`);
    if (x.pravo) assert.ok(PRAVA.some((p) => p.id === x.pravo), `${c.n}: права ${x.pravo} нет в словаре`);
    if (x.neZhdyot) assert.ok(x.neZhdyot in NE_ZHDYOT, `${c.n}: «не ждёт»`);
  }
  // карточки, где право названо в словаре прав, размечены тем же правом; 64 «Кому кромка» — спор о самом праве: его решает только стол
  for (const p of PRAVA) for (const id of p.kartochki ?? []) assert.equal(pravoKartochki(cardById(id)), id === "komu_kromka" ? null : p.id, id);
  // помета «беда» из данных колоды — всегда «не ждёт»
  for (const c of DECK) if (c.tags?.includes("beda")) assert.equal(neZhdyot(c), "beda", `${c.n}`);
  const schyot = (po: (c: typeof DECK[number]) => string | null | undefined) => DECK.reduce<Record<string, number>>((a, c) => { const k = po(c); if (k) a[k] = (a[k] ?? 0) + 1; return a; }, {});
  assert.deepEqual(schyot(znakKartochki), { durnoe: 113, smeshannoe: 42, dobroe: 23 });   // 178 «Сена до травы не хватит» — дурное (И37е)
  // 161 «У околицы» — не «не ждёт»: у пришлых срок волны, дело ждёт стола до него (И37е, ошибка «г»)
  assert.deepEqual(schyot(neZhdyot), { beda: 12, srok: 26, ukhodit: 14 });   // 178 — «срок»: к концу месяца сено съедят
  assert.equal(neZhdyot(cardById("u_okolitsy")), undefined);
  assert.equal(DECK.filter(kartochkaStola).length, 129);   // 178 «Сена до травы не хватит» — дело стола (И37е)
  assert.equal(DECK.filter((c) => kartochkaStola(c) && pravoKartochki(c)).length, 62);
  // покосы и межа (И37а3): 1, 2, 3, 140 — право старосты; 5 и 6 остаются малым судом
  assert.deepEqual(DECK.filter((c) => RAZMETKA[c.id].pravo === "pokosy").map((c) => c.n), [1, 2, 3, 140]);
  assert.deepEqual([5, 6].map((n) => RAZMETKA[DECK.find((c) => c.n === n)!.id].pravo), ["sud", "sud"]);
});

test("право на дело стола (25.1): решает хозяин права карточки, даже не на роли; человек на роли чужое дело своим правом не решает; права нет — дело ждёт стола", () => {
  const m = startMarka("ледоход"), klyuchnik = sovetnik(m, "klyuchnik"), desyatnik = sovetnik(m, "desyatnik"), pisar = sovetnik(m, "pisar");
  // «Подводы сена острожку» — выдача из запаса: хозяин права — ключница, хотя на ролях её нет
  const khleb = sobytie("podvody_sena_ostrozhku", { gde: "zamok" });
  assert.deepEqual([khozyainPrava(m, khleb)?.pravo.id, khozyainPrava(m, khleb)?.kto], ["vydacha", klyuchnik]);
  const r1 = reshitSamo(m, khleb, false), z1 = zapis(m, r1.zapis);
  if (r1.itog === "sami") { assert.deepEqual(z1.reshal, { kto: "chelovek", id: klyuchnik }); assert.match(z1.text!, /решила по праву «выдача из запаса/); }
  else assert.match(z1.text!, /несёт на стол/);
  // «Просит» — права нет ни у кого: десятник на роли своим правом службы дело не решает, оно ждёт Сенешаля
  const prosit = sobytie("prosit", { gde: "zamok", roli: { "старший": [desyatnik] } });
  assert.equal(khozyainPrava(m, prosit), undefined);
  const r2 = reshitSamo(m, prosit, true);
  assert.deepEqual([r2.itog, m.stol.at(-1)!.card, m.stol.at(-1)!.zhdyot], ["na_stol", "prosit", true]);
  assert.match(zapis(m, r2.zapis).text!, /права на такое дело нет ни у кого/);
  // малый суд — староста своей деревни: той, где событие; без деревни и без старосты на роли хозяина нет
  const sud = (extra: Partial<Sobytie>) => khozyainPrava(m, sobytie("izba_starika", extra))?.kto;
  assert.deepEqual([sud({ derevnya: "nizhnyaya" }), sud({ derevnya: "verkhnyaya" }), sud({})], [sovetnik(m, "starosta", "nizhnyaya"), sovetnik(m, "starosta", "verkhnyaya"), undefined]);
  assert.equal(sud({ roli: { "старший": [sovetnik(m, "starosta", "verkhnyaya")] } }), sovetnik(m, "starosta", "verkhnyaya"));
  // кромка — десятник и ловчий: тот, кто на роли, иначе первый
  const staya = (roli: Record<string, PersonId[]>) => khozyainPrava(m, sobytie("staya_idyot_na_derevnyu", { derevnya: "verkhnyaya", roli }))?.kto;
  assert.deepEqual([staya({}), staya({ "ловчий": [sovetnik(m, "lovchiy")] })], [desyatnik, sovetnik(m, "lovchiy")]);
  // траты — каждый в своей сфере: советник сферы события
  const lodka = sobytie("lodku_perevozchiku", { gde: "perevoz", roli: { "ключник": [klyuchnik] } });
  assert.deepEqual([khozyainPrava(m, lodka)?.pravo.id, khozyainPrava(m, lodka)?.kto, sovetnikSfery(m, lodka)], ["traty", klyuchnik, klyuchnik]);
  // приём — ничей, пока «всё ко мне»; дан — старосте деревни
  const okolitsa = sobytie("u_okolitsy", { derevnya: "nizhnyaya" });
  assert.equal(khozyainPrava(m, okolitsa), undefined);
  m.ramka.prava.priyom = "krupnoe";
  assert.equal(khozyainPrava(m, okolitsa)?.kto, sovetnik(m, "starosta", "nizhnyaya"));
  // отписки — писарь; хозяина права нет на месте — решает его помощник или дело ждёт
  assert.equal(khozyainPrava(m, sobytie("pishi_ukhodyashchikh"))?.kto, pisar);
});

test("«не ждёт» (6.4): помета — из разметки; на стыке декад дело решает хозяин права, где права нет — советник сферы, в отлучке — оставленный за главного", () => {
  const m = startMarka("ледоход"), klyuchnik = sovetnik(m, "klyuchnik");
  assert.equal(polozhit(m, "kon_k_smotru").neZhdyot, true);
  assert.equal(polozhit(m, "brat_s_pustoy_telegoy").neZhdyot, false);
  // хозяин права, а не человек на роли: «Сена служилым не дам» — выдача, решит ключница
  const seno = sobytie("sena_sluzhilym_ne_dam", { gde: "zamok", neZhdyot: true, roli: { "староста": [sovetnik(m, "starosta", "nizhnyaya")], "десятник": [sovetnik(m, "desyatnik")] } });
  naStol(m, seno, "spor", "не сошлись");
  assert.deepEqual([m.stol[0].zhdyot, m.stol[0].reshitBezNego], [false, klyuchnik]);
  const n = reshitBezSeneshalya(m, m.stol[0])!;
  assert.deepEqual(zapis(m, n).reshal, { kto: "chelovek", id: klyuchnik });
  assert.match(zapis(m, n).text!, /решила хозяйка права/);
});

test("Сенешаль сам на месте (И37е, ошибка «д»): карточка, где он слушает или сидит с людьми, на стол не ложится — не взял, прошло мимо; чашу за союз без него поднимает староста", () => {
  assert.deepEqual(DECK.filter(samNaMeste).map((c) => c.n), [94, 148, 149, 160]);
  for (const c of DECK.filter(samNaMeste)) assert.ok(kartochkaStola(c) && cardDecider(c).kto === "seneschal", `${c.n}: решает Сенешаль`);
  const m = startMarka("ледоход"), starosta = sovetnik(m, "starosta", "nizhnyaya");
  // «Посидеть с людьми»: была в окне, Сенешаль взял другое — запись «прошло мимо», стол пуст, исхода нет
  const posidet = sobytie("posidet_s_lyudmi", { gde: "verkhnyaya", derevnya: "verkhnyaya" }), stol = m.stol.length;
  const r = reshitSamo(m, posidet, true), z = zapis(m, r.zapis);
  assert.deepEqual([r.itog, z.reshal.kto, z.vybor, z.vidimost, m.stol.length], ["mimo", "nikto", undefined, "na_vidu", stol]);
  assert.match(z.text!, /Сенешаль не взял — прошло мимо/);
  // «Чаша за союз»: без него чашу поднимает староста — вариант «Дать поднять старосте» случается сам, от его имени; молвы «Сенешаль пил за союз» нет
  assert.deepEqual(bezNego(cardById("chasha_za_soyuz"))?.variant, 2);
  const chasha = sobytie("chasha_za_soyuz", { gde: "verkhnyaya", derevnya: "verkhnyaya", roli: { "староста": [starosta] }, neZhdyot: true });
  const r2 = reshitSamo(m, chasha, true), z2 = zapis(m, r2.zapis);
  assert.deepEqual([r2.itog, z2.reshal, z2.vybor!.i, z2.vidimost, m.stol.length], ["sami", { kto: "chelovek", id: starosta }, 1, "na_vidu", stol]);
  assert.match(z2.text!, /Сенешаль не взял: чашу поднял.? .+ — заслуга е(му|й)/);
  assert.equal(m.sledy.some((x) => x.zapis === r2.zapis && /пил за союз/.test(x.text)), false);
  // в месяце: ни одна такая карточка не лежала на столе и не решалась за столом
  for (const semya of ["ледоход", "герцог", "замок"]) {
    const mm = startMarka(semya);
    provestiMesyatsy(mm, avtomat(semya), 2);
    for (const x of mm.zhurnal) if (x.chto.rod === "kartochka" && samNaMeste(cardById(x.chto.card!))) assert.notEqual(x.vidimost, "na_stole", `${semya}: ${x.chto.card} легла на стол`);
    assert.ok(!mm.stol.some((d) => !!d.card && samNaMeste(cardById(d.card))), semya);
  }
});

test("одна карточка — не больше раза за месяц (И37е, ошибка «е»): сборщик и шаг нити не кладут карточку, что в этом месяце уже выпадала; слои кладут свои эпизоды сами", () => {
  const SLOI = ["prosit", "u_okolitsy", "svoi_ushi", "po_sledu"];
  for (const semya of ["ледоход", "герцог", "замок", "брод"]) {
    const m = startMarka(semya);
    provestiMesyatsy(m, avtomat(semya), 3);
    for (const [card, byli] of Object.entries(m.ritm.vypadalo)) {
      if (SLOI.includes(card)) continue;
      const poMesyatsam = byli.map((x) => `${x.kogda.god}.${x.kogda.mesyats}`);
      assert.equal(new Set(poMesyatsam).size, poMesyatsam.length, `${semya}: «${cardById(card).name}» дважды за месяц — ${poMesyatsam.join(", ")}`);
    }
  }
  // выпала в этом месяце — в кандидаты не идёт; в следующем — снова может
  const m = startMarka("ледоход");
  assert.equal(vypadalaVMesyatse(m, "brat_s_pustoy_telegoy"), false);
  m.ritm.vypadalo.brat_s_pustoy_telegoy = [{ kogda: { ...m.vremya } }];
  assert.equal(vypadalaVMesyatse(m, "brat_s_pustoy_telegoy"), true);
  m.vremya = cherezMesyatsev(m.vremya, 1);
  assert.equal(vypadalaVMesyatse(m, "brat_s_pustoy_telegoy"), false);
});

test("«Второй помощник» (И37е, ошибка «з»): на роль «кандидаты» встают те, кого прочат на место, — воспитанник Сенешаля, родич советника, парень из деревни; исход берёт того же", () => {
  const m = startMarka("ледоход"), pisar = sovetnik(m, "pisar"), starosta = sovetnik(m, "starosta", "nizhnyaya");
  const vosp = kandidatNaMesto(m, "vospitannik")!;
  assert.deepEqual([vosp.sluzhba, m.vremya.god - vosp.rodilsya >= B.marka.rabotnikOt], ["воспитанник", true]);
  // у замкового советника двора нет — родича нет; у старосты — взрослый из его двора
  assert.equal(kandidatNaMesto(m, "rodich", pisar), undefined);
  const rodich = kandidatNaMesto(m, "rodich", starosta);
  if (rodich) assert.deepEqual([rodich.dvor, rodich.id !== starosta], [m.lyudi[starosta].dvor, true]);
  assert.ok(naRoli(m, "кандидаты", { roli: { "советник": [pisar] } }).includes(vosp.id));
  // постановка: карточка ложится, на роли — все найденные; занятых местом среди них нет
  const ev = polozhit(m, "vtoroy_pomoshchnik", { mesta: ["zamok"], bezMesyatsev: true });
  const kandidaty = ev.roli["кандидаты"];
  assert.ok(kandidaty.length >= 1 && kandidaty.includes(vosp.id), JSON.stringify(ev.roli));
  for (const id of kandidaty) assert.ok(!m.sovet.some((x) => x.kto === id || x.pomoshchniki.includes(id)), id);
  // исход «Воспитанника» сажает того, кто стоял на роли
  const n = zapisat(m, { chto: { rod: "bez_kartochki", vid: "test" }, reshal: { kto: "igrok" }, vidimost: "na_vidu" });
  const stroki = primenit(m, ev.card.variants[0].outcome, { card: ev.card, roli: ev.roli, reshal: { kto: "igrok" }, glavnyy: ev.glavnyy, rng: new Rng("тест") }, n).map((x) => x.text);
  assert.ok(stroki.some((x) => x.includes(`второй помощник: ${vosp.polnoe}`)), stroki.join(" | "));
  assert.ok(m.sovet.some((x) => x.pomoshchniki.includes(vosp.id)));
  // взрослых воспитанников больше нет — «свой глаз» берётся из сирот замка в челяди
  for (const p of Object.values(m.lyudi)) if (p.sluzhba === "воспитанник") p.rodilsya = m.vremya.god;
  const sirota = kandidatNaMesto(m, "vospitannik")!;
  assert.deepEqual([sirota.pri, sirota.origin, sirota.sluzhba !== "воспитанник"], ["zamok", "zamkovy_sirota", true]);
});

test("слава (42): сторона — по слову исхода или по его смыслу; «здесь строго» в славу не входит — строка летописи", () => {
  const m = startMarka("ледоход"), slava = () => ({ ...m.slava });
  const nol = slava();
  assert.match(pole(m, { slava: { v: -1, slovo: "здесь строго" } })[0], /^21: в округе говорят: «здесь строго»/);
  assert.deepEqual(slava(), nol);
  pole(m, { slava: { v: 1, storona: "slovo" } });
  assert.deepEqual(slava(), { ...nol, slovo: 1 });
  assert.match(pole(m, { slava: { v: -1, slovo: "здесь не принимают" } })[0], /^31: слава марки вниз — «здесь не принимают»/);
  assert.equal(m.slava.prinimayut, -1);
  // в колоде: слово или сторона — у каждого исхода со славой; должник отпущен с коровой — «слово держит»
  assert.equal(cardById("poselenets_ukhodit_do_sroka").variants[1].outcome.slava!.storona, "slovo");
});

test("укрытие замка — ступень места «замок»: исход чинит и рушит, но острог — верх ступени и условие испытания — исходом не ставится", () => {
  const m = startMarka("ледоход"), ostrog = () => vekhi(m).find((v) => v.id === "острог")!.vypolneno;
  assert.equal(m.mesta.zamok.stupen, "ispravno");
  assert.match(pole(m, { ukrytie: { derevnya: "zamok", v: 1 } })[0], /^3: укрытие замка вверх: место «замок» — исправно, ступень прежняя/);
  assert.deepEqual([m.mesta.zamok.stupen, ostrog()], ["ispravno", false]);
  pole(m, { ukrytie: { derevnya: "zamok", v: -1 } });
  assert.equal(m.mesta.zamok.stupen, "zapushcheno");
  pole(m, { ukrytie: { derevnya: "zamok", v: 1 } });
  assert.equal(m.mesta.zamok.stupen, "ispravno");
  // ступень места исходом «место» идёт до верха
  pole(m, { mesto: { mesto: "zamok", v: 1 } });
  assert.deepEqual([m.mesta.zamok.stupen, ostrog()], ["krepko", true]);
  // укрытие деревни — по-прежнему строка 17
  assert.match(pole(m, { ukrytie: { derevnya: "verkhnyaya", v: 1 } })[0], /^17: укрытие, верхняя деревня: тын/);
});

test("Сенешаль-автомат, гиря «дело идёт»: за вариант, что двигает веху испытания; против варианта, после которого ничего не меняется или веха падает", () => {
  const v = (outcome: Partial<CardVariant["outcome"]>): CardVariant => ({ text: "вариант", words: [], likes: [], outcome: { text: "", ...outcome } });
  const obida = { kto: "проситель", v: -1 as const }, dobro = { kto: "проситель", v: 1 as const };
  assert.deepEqual([v({}), v({ faktura: true }), v({ otnosheniya: [obida] }), v({ otnosheniya: [obida, dobro] }), v({ serebro: -1 })].map(deloIdyot), [-1, -1, -1, 0, 0]);
  assert.deepEqual(cardById("prosit").variants.map((x) => [x.text, deloIdyot(x)]), [["Дать", 0], ["Дать с условием", 0], ["Отложить", -1], ["Отказать", -1], ["Спросить, что за нужда", 0]]);
  assert.deepEqual([v({ dvory: 1 }), v({ dvory: -1 }), v({ mesto: { mesto: "chasovnya", v: 1 } }), v({ ukrytie: { derevnya: "zamok", v: -1 } }), v({ mesto: { mesto: "korchma", v: 1 } })].map(deloIdyot), [1, -1, 1, -1, 0]);
  const hod = (zheton: string, chto: "sorvan" | "ugroza" | "tsel" | "zakryt" | "sdvinut") => deloIdyot(v({ zhetonHod: { zheton, chto } }));
  assert.deepEqual([hod("люди к смотру", "tsel"), hod("подать", "zakryt"), hod("подать", "sorvan"), hod("люди к смотру", "ugroza"), hod("конь соседу", "sorvan")], [1, 1, -1, -1, 0]);
  // «Обозники в корчме»: по натуре Сенешалю семени «ледоход» по душе уйти спать; с гирей автомат так не делает, без гири — делает
  const vybor = (gira: number, uznat = 0): { text: string; giri: string[] } => {
    B.marka.avtomatDeloIdyot = gira; B.marka.avtomatSluchay = 0; B.marka.avtomatUznat = uznat;
    const m = startMarka("ледоход"), ev = sobytie("obozniki_v_korchme", { gde: "stavka" }), sam = avtomat("ледоход");
    const r = reshitIgrokom(m, ev, sam, { nMesyatsa: 1, ...m.vremya }, true), z = zapis(m, r.zapis);
    return { text: z.vybor!.variant, giri: z.vybor!.giri.map((g) => g.chto) };
  };
  const m0 = startMarka("ледоход"), poDushe = otsenkiSeneshalya(m0, sobytie("obozniki_v_korchme")).reduce((a, b) => (b.tyaga > a.tyaga ? b : a));
  assert.equal(deloIdyot(poDushe.variant), -1, "лучший по натуре вариант ничего не меняет");
  assert.equal(vybor(0).text, poDushe.variant.text);
  assert.notEqual(vybor(4).text, poDushe.variant.text);
  // в журнал гиря идёт, когда перевесила натуру; без гири её в записи нет
  assert.ok(vybor(4).giri.includes("дело идёт") && !vybor(0).giri.includes("дело идёт"));
  // гиря «узнать» (И37б): игрок хочет знать — за вариант, после которого Сенешаль что-то узнаёт; без гири «дело идёт» она одна ведёт его слушать обозников
  const uznal = vybor(0, 4);
  assert.ok(!!cardById("obozniki_v_korchme").variants.find((x) => x.text === uznal.text)!.outcome.znanie && uznal.giri.includes("узнать"));
});
