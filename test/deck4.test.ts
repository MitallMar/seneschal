// Четвёртая пачка колоды — добрые карточки 164–177 (задача И39; docs/design/koloda.md, разделы 13 и 14): данные пачки, её разметка и то, что она добавила движку:
// слоты-приезжие «лесной» и «вернувшийся», слот текста {имя}, достаток двора вверх, милость «к своему столу», добро и обида между двумя людьми карточки, повод «по случаю».
import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { BALANCE as B, resetBalance } from "../src/sim/balance";
import { DECK, cardById, roleWord, type DeckCard, type OutcomeFields } from "../src/data/deck";
import { flatConds } from "../src/data/conditions";
import { THREAD_DEFS } from "../src/data/threads";
import { DEFER_TERMS, FAME_WORDS } from "../src/data/marka/iskhody";
import { PRIEZZHIE } from "../src/data/marka/people";
import { DECK_TOKENS } from "../src/data/marka/tokens";
import { neZhdyot, pravoKartochki, znakKartochki } from "../src/data/marka/razmetka";
import { Rng } from "../src/sim/rng";
import { startMarka } from "../src/sim/marka/start";
import { chelovek, dvorById, seat, type Marka, type PersonId } from "../src/sim/marka/state";
import { zapis, zapisat } from "../src/sim/marka/journal";
import { estCherta, rodstvo } from "../src/sim/marka/people";
import { postavit } from "../src/sim/marka/cast";
import { primenit } from "../src/sim/marka/outcome";
import { sTekstom } from "../src/sim/marka/events";
import { sozrevaet } from "../src/sim/marka/collect";
import { khozyainPrava, reshitSamo } from "../src/sim/marka/resolve";

afterEach(() => resetBalance());

const FOURTH = DECK.filter((c) => c.n > 163);
const card = (n: number): DeckCard => DECK.find((c) => c.n === n)!;
const out = (n: number, v: number) => card(n).variants[v - 1].outcome;
const sovetnik = (m: Marka, post: Parameters<typeof seat>[1], derevnya?: "nizhnyaya" | "verkhnyaya"): PersonId => seat(m, post, derevnya)!.kto!;
const pole = (m: Marka, o: OutcomeFields, roli: Record<string, PersonId[]> = {}): string[] => {
  const s = zapisat(m, { chto: { rod: "bez_kartochki", vid: "test" }, reshal: { kto: "igrok" }, vidimost: "na_vidu" });
  return primenit(m, o, { card: card(165), roli, reshal: { kto: "igrok" }, rng: new Rng("тест") }, s).map((x) => `${x.stroka}: ${x.text}`);
};

test("четвёртая пачка: четырнадцать добрых карточек 164–177 — стол или спор, знак «доброе» у всех, право по предмету, «не ждёт» у четырёх", () => {
  assert.deepEqual(FOURTH.map((c) => [c.n, c.id]), [
    [164, "les_po_vode"], [165, "vytashchil_iz_polyni"], [166, "zhernov_iz_ila"], [167, "svaty_iz_nizhney"], [168, "vernulsya_s_remeslom"], [169, "vsem_mirom"],
    [170, "artel_v_korchme"], [171, "gosti_s_opushki"], [172, "dvoynya"], [173, "obruch_na_kolokol"], [174, "sluzhka_prosit_knigu"],
    [175, "pismo_ot_prezhnego_vospitannika"], [176, "k_lovchemu_v_uchenie"], [177, "trava_v_poyas"],
  ]);
  for (const c of FOURTH) {
    assert.equal(znakKartochki(c), "dobroe", `${c.n}: знак`);
    assert.ok(c.kind === "sobytie" && (c.level === "stol" || (c.level === "peresechenie" && c.rises === "stol")) && !c.skryto, `${c.n}: видимая — стол или спор`);
    assert.ok(c.kogda && c.whenNote && c.povod && c.intro && c.decides, `${c.n}: срок или сезон, повод, завязка, кто решает`);
    assert.ok(c.source.how === "po_zamyslu" && c.source.po!.includes("koloda.md, 13"), `${c.n}: источник`);
  }
  // право — по таблице раздела 13; нет права у спора о приданом и у письма Сенешалю
  assert.deepEqual(FOURTH.map(pravoKartochki), ["naryad", "traty", "traty", null, "priyom", "naryad", "traty", "prodazha", "vydacha", "traty", "traty", null, "sud", "vydacha"]);
  assert.deepEqual(FOURTH.filter((c) => neZhdyot(c)).map((c) => [c.n, neZhdyot(c)]), [[164, "srok"], [170, "ukhodit"], [171, "ukhodit"], [177, "srok"]]);
  // срок — у двух: лес идёт, пока идёт лёд; покос в межень
  assert.deepEqual(FOURTH.filter((c) => c.kogda === "srok").map((c) => [c.n, c.when]), [[164, "ledokhod"], [177, "mezhen"]]);
  // в ледоход время приходит восьми карточкам со своей порой и пяти «в любой месяц»; 177 — только в межень
  const vLedokhod = (c: DeckCard) => c.when === "lyuboy" || c.when === "ledokhod" || flatConds(c.usl).some((x) => x.chto === "mesyatsy" && !x.net && x.mesyatsy!.includes("ledokhod"));
  assert.deepEqual(FOURTH.filter((c) => !vLedokhod(c)).map((c) => c.n), [177]);
  // спор решают участники, остальное — Сенешаль
  assert.deepEqual(FOURTH.filter((c) => c.reshaet).map((c) => [c.n, c.reshaet!.kto === "roli" ? c.reshaet!.slots.join("+") : ""]),
    [[167, "отец+сваты"], [176, "ловчий+хозяин"], [177, "староста+староста_верх+десятник"]]);
  for (const c of FOURTH.filter((x) => x.reshaet)) assert.deepEqual(c.vysheUsl, [{ rod: "bylo", chto: "ne_soshlis" }], `${c.n}: не сошлись — на стол`);
  // вариантов 57: у тринадцати карточек четыре, у 167 пять; «разговор» — один, 171.3
  assert.deepEqual([FOURTH.reduce((s, c) => s + c.variants.length, 0), FOURTH.filter((c) => c.variants.length !== 4).map((c) => [c.n, c.variants.length])], [57, [[167, 5]]]);
  assert.deepEqual(FOURTH.flatMap((c) => c.variants.map((v, i) => (v.razgovor ? `${c.n}.${i + 1}:${v.razgovor}` : ""))).filter(Boolean), ["171.3:лесной"]);
});

test("четвёртая пачка: у семи карточек-ступеней повод — «или»: нить на ступени или то, что есть в первый день; исход сам открывает нить", () => {
  const stupeni = FOURTH.filter((c) => c.thread);
  assert.deepEqual(stupeni.map((c) => [c.n, c.thread!.nit, c.thread!.step]), [
    [165, "dobroe_imya", "помог"], [167, "svadba", "сватовство"], [168, "vernulsya", "пришёл"], [169, "svoy_dvor", "рубит"], [173, "obet", "исполняет"],
    [174, "gramota", "по складам"], [176, "rebyonok", "ученье"],
  ]);
  for (const c of stupeni) {
    const t = THREAD_DEFS.find((x) => x.id === c.thread!.nit)!;
    assert.equal(t.sign, "dobraya", `${c.n}: нить добрая`);
    assert.ok(t.steps.some((s) => s.name.toLowerCase() === c.thread!.step), `${c.n}: ступень «${c.thread!.step}» есть у нити`);
    // в поводе — группа «или», где нить карточки стоит рядом с тем, что есть на старте
    const gruppa = c.usl.find((x) => "ili" in x && x.ili.some((y) => y.rod === "nit" && y.nit === c.thread!.nit));
    assert.ok(gruppa && "ili" in gruppa && gruppa.ili.some((y) => y.rod !== "nit" || y.net), `${c.n}: «или» с первым днём`);
    // нить карточки открывает или двигает хотя бы один вариант — сразу или отложенным исходом
    const nitki = c.variants.flatMap((v) => [v.outcome.nit, ...(v.outcome.otlozhen ?? []).map((d) => d.pole?.nit)]).filter((x) => x?.nit === c.thread!.nit);
    assert.ok(nitki.length > 0, `${c.n}: исход открывает нить`);
  }
  // ступени в исходах — из каталога нитей
  for (const c of FOURTH) for (const v of c.variants) {
    const n = v.outcome.nit;
    if (n?.step) assert.ok(THREAD_DEFS.find((x) => x.id === n.nit)!.steps.some((s) => s.name.toLowerCase() === n.step), `${c.n}: ступень «${n.step}» нити ${n.nit}`);
  }
  // три названия уже стояли в каталоге нитей — у них теперь номер
  assert.deepEqual(THREAD_DEFS.flatMap((t) => t.cards.filter((x) => (x.card ?? 0) > 163).map((x) => [t.id, x.card])), [["svoy_dvor", 169], ["rebyonok", 176], ["dobroe_imya", 165]]);
});

test("четвёртая пачка: поля исхода по ответам автора — достаток вверх, милость в «рамке», обруч на колокол; новые слова исходов есть в таблицах", () => {
  // достаток двора вверх — 164.2 и 172.1; вниз отложенным исходом — 167.1, 172.4, 176.1
  assert.deepEqual([out(164, 2).dostatok, out(172, 1).dostatok], [{ kto: "перевозчик", v: 1 }, { kto: "отец", v: 1 }]);
  assert.deepEqual([167, 172, 176].map((n) => card(n).variants.flatMap((v) => v.outcome.otlozhen ?? []).find((d) => d.pole?.dostatok)!.pole!.dostatok!.v), [-1, -1, -1]);
  // милость — «к своему столу» — в поле «рамка»: 165.1
  assert.deepEqual(out(165, 1).ramka, { milost: "мужик" });
  // при любом варианте 165 отец помнит добро спасителю — отношения двоих
  for (const v of card(165).variants) assert.ok(v.outcome.otnosheniya!.some((r) => r.kto === "{отец}" && r.k === "мужик" && r.v === 1));
  // 173: часовня на ступень вверх — к покосу; жетон «жрец к покосу» карточка не трогает; 158 «Знамение» после неё — реже
  assert.deepEqual(out(173, 1).otlozhen![0], { esli: [], srok: "к покосу", text: "к покосу часовня на ступень вверх", pole: { mesto: { mesto: "chasovnya", v: 1 } } });
  assert.ok(card(173).variants.every((v) => !v.outcome.zheton && !v.outcome.zhetonHod));
  assert.deepEqual(cardById("znamenie").ves!.map((x) => [x.esli?.rod, x.esli?.chto, x.esli?.card, x.v]), [["bylo", "kartochka", "obruch_na_kolokol", -1]]);
  // 168 не ждёт волны пришлых: повод — старожил в годах и случай; сама по себе — реже (И39а), в месяц волны — весом чаще
  assert.ok(!flatConds(card(168).usl).some((x) => x.rod === "dvor"));
  assert.deepEqual(card(168).ves!.map((x) => [x.esli?.rod, x.esli?.chto, x.v]), [[undefined, undefined, -1], ["dvor", "volna", 1]]);
  // слова исходов: срок «к покосу», слава «здесь принимают», жетон «место гостю»
  assert.deepEqual([DEFER_TERMS["к покосу"], FAME_WORDS["здесь принимают"], DECK_TOKENS["место гостю"]], [{ pora: "mezhen" }, "prinimayut", "mesto_gostyu"]);
  assert.equal(out(175, 1).zheton, "место гостю");
});

test("слоты-приезжие четвёртой пачки: «лесной» — человек стороны «лесные»; «вернувшийся» — сын двора, сборщик приводит его сам и пишет родство; {имя} — слот текста", () => {
  assert.deepEqual([roleWord("лесной").rod, roleWord("лесной").priezzhiy, roleWord("лесной").lesnye, PRIEZZHIE["лесной"].gde], ["sila", true, true, "les"]);
  assert.deepEqual([roleWord("вернувшийся").rod, roleWord("вернувшийся").vernulsya], ["dvor", "отец"]);
  // 171 «Гости с опушки»: Сенешаль на кромке — сборщик приводит лесного
  const m = startMarka("ледоход");
  m.seneschal.delo = "kromka"; m.seneschal.gde = "kromka"; m.seneschal.mesta = ["kromka", "verkhnyaya"];
  const lyudey = m.schyot.lyudi, gosti = postavit(m, card(171), new Rng("171"), 1, { bezMesyatsev: true });
  assert.ok("ev" in gosti, "ev" in gosti ? "" : gosti.net);
  if ("ev" in gosti) {
    const lesnoy = chelovek(m, gosti.ev.roli["лесной"][0]);
    assert.deepEqual([lesnoy.storona, lesnoy.gde, lesnoy.sluzhba, !!lesnoy.natura, m.schyot.lyudi], ["lesnye", "les", "лесной", true, lyudey + 1]);
    assert.deepEqual([gosti.ev.roli["ловчий"], gosti.ev.stol, gosti.ev.neZhdyot], [[sovetnik(m, "lovchiy")], true, true]);
  }
  // 168 «Вернулся с ремеслом»: отец — старожил в годах из нижней; сын заведён сборщиком, родство записано, умение — «Кузнец», своего двора пока нет
  const m2 = startMarka("ледоход"), vernulsya = postavit(m2, card(168), new Rng("168"), 1);
  assert.ok("ev" in vernulsya, "ev" in vernulsya ? "" : vernulsya.net);
  if ("ev" in vernulsya) {
    const otets = chelovek(m2, vernulsya.ev.roli["отец"][0]), syn = chelovek(m2, vernulsya.ev.roli["вернувшийся"][0]);
    assert.deepEqual([otets.origin, otets.gde, m2.vremya.god - otets.rodilsya >= B.marka.vGodakh], ["starozhil", "nizhnyaya", true]);
    assert.deepEqual([syn.otets, rodstvo(m2, syn.id, otets.id), syn.dvor, estCherta(syn, "kuznets"), syn.origin], [otets.id, "ditya", undefined, true, "starozhil"]);
    assert.ok(m2.vremya.god - syn.rodilsya < m2.vremya.god - otets.rodilsya - 17, "сын моложе отца на поколение");
    assert.equal(vernulsya.ev.derevnya, "nizhnyaya");
    // «принять и дать место под кузню»: двор +1 — садится он сам, на льготе
    const dvorov = m2.dvory.length, s = zapisat(m2, { chto: { rod: "bez_kartochki", vid: "test" }, reshal: { kto: "igrok" }, vidimost: "na_vidu" });
    primenit(m2, out(168, 1), { card: card(168), roli: vernulsya.ev.roli, derevnya: "nizhnyaya", reshal: { kto: "igrok" }, rng: new Rng("т"), glavnyy: otets.id }, s);
    assert.deepEqual([m2.dvory.length, m2.dvory.at(-1)!.glava, m2.niti.at(-1)!.nit, m2.niti.at(-1)!.u], [dvorov + 1, syn.id, "svoe_delo", syn.id]);
  }
  // карточка не сошлась — приведённого в мире не остаётся
  const m3 = startMarka("ледоход"), bylo = m3.schyot.lyudi;
  B.marka.vGodakh = 200;
  assert.ok("net" in postavit(m3, card(168), new Rng("168"), 1));
  assert.equal(m3.schyot.lyudi, bylo);
  resetBalance();
  // 175 «Письмо от прежнего воспитанника»: {имя} в завязке — имя человека, которого в марке нет; на ролях карточки он не стоит
  assert.deepEqual(card(175).vstavki, ["имя"]);
  const m4 = startMarka("ледоход"), pismo = postavit(m4, card(175), new Rng("175"), 1);
  assert.ok("ev" in pismo, "ev" in pismo ? "" : pismo.net);
  if ("ev" in pismo) {
    const vosp = chelovek(m4, pismo.ev.roli["имя"][0]);
    assert.deepEqual([vosp.sluzhba, vosp.gde, vosp.origin, vosp.dvor], ["прежний воспитанник", "stavka", "zamkovy_sirota", undefined]);
    assert.ok(sTekstom(m4, card(175).intro!, pismo.ev.roli).includes(`Пишет ${vosp.imya}, из прежних сирот замка`));
    assert.ok(!card(175).who.some((w) => w.slot === "имя"));
    // второе письмо — от того же человека
    const snova = postavit(m4, card(175), new Rng("175-2"), 2);
    if ("ev" in snova) assert.equal(snova.ev.roli["имя"][0], vosp.id);
  }
});

test("исходы четвёртой пачки в состоянии: достаток двора вверх и вниз; милость — к столу, не больше двух, верность вверх; добро и обида между двумя людьми карточки", () => {
  const m = startMarka("ледоход"), dvor = m.dvory.find((d) => d.dostatok === "seredniy" && d.glava)!, glava = dvor.glava!;
  assert.deepEqual(pole(m, { dostatok: { kto: "отец", v: 1 } }, { "отец": [glava] }), [`4: двор ${chelovek(m, glava).imya}: достаток — крепкий`]);
  assert.equal(dvorById(m, dvor.id).dostatok, "krepkiy");
  pole(m, { dostatok: { kto: "отец", v: 1 } }, { "отец": [glava] });
  assert.equal(dvor.dostatok, "krepkiy", "выше крепкого некуда");
  pole(m, { dostatok: { kto: "отец", v: -1 } }, { "отец": [glava] }); pole(m, { dostatok: { kto: "отец", v: -1 } }, { "отец": [glava] });
  assert.equal(dvor.dostatok, "bednyy");
  // милость: позван к столу — в рамке, помнит добро, верность вверх
  const muzhik = m.dvory[3].glava!, starosta = sovetnik(m, "starosta", "nizhnyaya"), otets = m.dvory[5].glava!, roli = { "мужик": [muzhik], "староста": [starosta], "отец": [otets] };
  const stroki = pole(m, out(165, 1), roli), p = chelovek(m, muzhik);
  assert.ok(stroki.includes(`12: милость: ${p.imya} позван к столу Сенешаля`));
  assert.deepEqual(m.ramka.uStola, [muzhik]);
  assert.ok(m.pamyat.some((x) => x.u === muzhik && x.kto === m.seneschal.kto && x.znak === "dobro") && (p.vernost ?? 0) > B.marka.vernostStart, "позванный помнит добро — верность вверх");
  // староста ревнует — обида на мужика, а не на Сенешаля; отец помнит добро спасителю
  assert.deepEqual(m.pamyat.filter((x) => x.kto === muzhik).map((x) => [x.u, x.znak]), [[starosta, "obida"], [otets, "dobro"]]);
  assert.ok(!m.pamyat.some((x) => x.u === starosta && x.kto === m.seneschal.kto));
  // у стола — не больше marka.uStolaDo человек: третий вытесняет первого
  for (const d of [m.dvory[7], m.dvory[8]]) pole(m, { ramka: { milost: "мужик" } }, { "мужик": [d.glava!] });
  assert.deepEqual(m.ramka.uStola, [m.dvory[7].glava, m.dvory[8].glava]);
});

test("повод «по случаю» — случай даёт сборщик: карточка ложится жребием по весу; карточка-ступень, что легла по первому дню, ждёт срока повтора", () => {
  // 172 «Двойня»: женатый глава двора нижней и повитуха; условие «по случаю» постановке не мешает
  const m = startMarka("ледоход"), dvoynya = postavit(m, card(172), new Rng("172"), 1);
  assert.ok("ev" in dvoynya, "ev" in dvoynya ? "" : dvoynya.net);
  if ("ev" in dvoynya) {
    const otets = chelovek(m, dvoynya.ev.roli["отец"][0]);
    assert.ok(otets.suprug && otets.gde === "nizhnyaya" && chelovek(m, dvoynya.ev.roli["повитуха"][0]).gde === "nizhnyaya");
  }
  // добрые карточки доходят до отрезка: Сенешаль в замке — за двенадцать отрезков ложится хотя бы одна из четвёртой пачки
  const m2 = startMarka("ледоход"), schyot = { n: 0 }, legli = new Set<number>();
  for (let i = 0; i < 12; i++) for (const ev of sozrevaet(m2, new Rng(`с/${i}`), { mesta: ["zamok"], vne: [], delo: "doma_v_zamke" }, schyot, () => false).sobytiya) legli.add(ev.card.n);
  assert.ok([...legli].some((n) => n > 163), `легли: ${[...legli].join(", ")}`);
  // 173 «Обруч на колокол» — карточка-ступень; нити «обет» на «Исполняет» ни у кого нет — после первого раза действует срок повтора
  const m3 = startMarka("ледоход");
  m3.ritm.vypadalo[card(173).id] = [{ kogda: { ...m3.vremya } }];
  assert.ok(!m3.niti.some((n) => n.nit === "obet" && n.stupen === 2));
  const s3 = { n: 0 }, legli3 = new Set<number>();
  for (let i = 0; i < 20; i++) for (const ev of sozrevaet(m3, new Rng(`п/${i}`), { mesta: ["zamok"], vne: [], delo: "doma_v_zamke" }, s3, () => false).sobytiya) legli3.add(ev.card.n);
  assert.equal(legli3.has(173), false);
});

// ---------- ответы автора на вопросы И39 (задача И39а; koloda.md, раздел 15) ----------
test("И39а: находкам и вестям — вес «реже» без условия; ступени нитей не тронуты; сборщик читает вес без условия", () => {
  const rezhe = FOURTH.filter((c) => c.ves?.some((x) => !x.esli && x.v === -1)).map((c) => c.n);
  assert.deepEqual(rezhe, [166, 168, 172, 175]);
  for (const n of [167, 169, 173, 174, 176]) assert.equal(card(n).ves, undefined, `${n}: ступень нити — как есть`);
  // вес без условия во всей колоде — только у этих четырёх
  assert.deepEqual(DECK.filter((c) => c.ves?.some((x) => !x.esli)).map((c) => c.n), rezhe);
  // сборщик: у «Двойни» в причинах веса — «вес карточки ×0,5»
  const m = startMarka("ледоход"), schyot = { n: 0 }, vesa: string[] = [];
  for (let i = 0; i < 12 && !vesa.length; i++) {
    for (const ev of sozrevaet(m, new Rng(`в/${i}`), { mesta: ["zamok"], vne: [], delo: "doma_v_zamke" }, schyot, () => false).sobytiya) if (ev.card.n === 172) vesa.push(...ev.ves.pochemu);
  }
  assert.ok(vesa.includes(`вес карточки ×${String(1 - B.marka.vesKartochki).replace(".", ",")}`), vesa.join("; "));
});

test("И39а: 164, 165 и 170 ложатся без Сенешаля — в поводе его нет; дело стола решает хозяин права, найм на тын — на стол", () => {
  for (const n of [164, 165, 170]) assert.ok(!flatConds(card(n).usl).some((x) => x.rod === "seneschal"), `${n}: повод без Сенешаля`);
  // Сенешаль в замке, событие — у перевоза, в нижней, в корчме
  const m = startMarka("ледоход"), nizh = sovetnik(m, "starosta", "nizhnyaya"), verkh = sovetnik(m, "starosta", "verkhnyaya");
  assert.equal(m.seneschal.gde, "zamok");
  // староста нижней — сам глава двора: жребий может поставить его спасителем или отцом, тогда на свой слот он не встаёт — берём жребий, где карточка сошлась
  const postav = (n: number, extra = {}) => {
    for (let i = 0; i < 10; i++) { const r = postavit(m, card(n), new Rng(`к/${n}/${i}`), n, extra); if ("ev" in r) return r.ev; }
    throw new Error(`${n}: карточка не встала на роли`);
  };
  const les = postav(164), polynya = postav(165), artel = postav(170, { bezMesyatsev: true });
  assert.deepEqual([les.gde, polynya.gde, artel.gde, les.stol && polynya.stol && artel.stol], ["perevoz", "nizhnyaya", "korchma", true]);
  assert.deepEqual([khozyainPrava(m, les)?.pravo.id, khozyainPrava(m, les)?.kto], ["naryad", nizh]);
  assert.deepEqual([khozyainPrava(m, polynya)?.pravo.id, khozyainPrava(m, polynya)?.kto], ["traty", nizh]);
  assert.deepEqual([khozyainPrava(m, artel)?.pravo.id, khozyainPrava(m, artel)?.kto], ["traty", verkh]);
  // «Лес по воде»: наряд — «сам»: староста нижней решает скрыто, Сенешаль узнает по следу
  const r1 = reshitSamo(m, les, false), z1 = zapis(m, r1.zapis);
  assert.deepEqual([r1.itog, z1.reshal, z1.vidimost], ["sami", { kto: "chelovek", id: nizh }, "skryto"]);
  assert.match(z1.text!, /решил по праву «наряд мужиков/);
  // «Артель в корчме»: решает староста верхней; найм на тын — большая трата, крупное — несёт на стол
  const r3 = reshitSamo(m, artel, false), z3 = zapis(m, r3.zapis);
  if (r3.itog === "sami") assert.deepEqual(z3.reshal, { kto: "chelovek", id: verkh });
  else { assert.equal(r3.itog, "na_stol"); assert.match(z3.text!, /несёт на стол/); }
  assert.equal(out(170, 1).serebro, -2);
  // «позвать к своему столу» без Сенешаля: стол — его; староста отметил человека от себя — добро помнят старосте, у стола Сенешаля никого
  const m2 = startMarka("ледоход"), st = sovetnik(m2, "starosta", "nizhnyaya"), muzhik = m2.dvory[3].glava!, otets = m2.dvory[5].glava!;
  const s = zapisat(m2, { chto: { rod: "bez_kartochki", vid: "test" }, reshal: { kto: "chelovek", id: st }, vidimost: "skryto" });
  primenit(m2, out(165, 1), { card: card(165), roli: { "мужик": [muzhik], "староста": [st], "отец": [otets] }, reshal: { kto: "chelovek", id: st }, rng: new Rng("т") }, s);
  assert.deepEqual(m2.ramka.uStola, []);
  assert.ok(m2.pamyat.some((x) => x.u === muzhik && x.kto === st && x.znak === "dobro") && !m2.pamyat.some((x) => x.kto === m2.seneschal.kto));
});

test("И39а: строка «дальше» на 173 — у всех трёх радостей двора: 165, 168, 172", () => {
  assert.deepEqual(DECK.filter((c) => c.dalshe.some((d) => d.card === "obruch_na_kolokol")).map((c) => c.n), [165, 168, 172]);
});

test("И39а: «к кому» в первых трёх пачках — где исход называет второго человека карточки, он стоит слотом k; обида не ложится на того, кто решал", () => {
  const stroki = DECK.filter((c) => c.n <= 163).flatMap((c) => c.variants.flatMap((v, i) => (v.outcome.otnosheniya ?? []).filter((r) => r.k).map((r) => `${c.n}.${i + 1}: ${r.kto} ${r.v > 0 ? "+" : "−"} ${r.k}`)));
  assert.deepEqual(stroki, [
    "32.2: {рыбак} − меченый", "59.3: {десятник} + староста", "63.1: {староста} − десятник", "70.1: {ключник} − помощник", "82.2: советник − помощник",
    "89.2: {муж} − хозяин нити", "91.2: {старый_товарищ} − пришлый", "93.2: {десятник} − пришлый", "126.1: {семья} − доносчица", "150.1: {староста} − десятник",
  ]);
  // второй человек — слот своей карточки
  for (const c of DECK) for (const v of c.variants) for (const r of v.outcome.otnosheniya ?? []) if (r.k) assert.ok(c.who.some((w) => w.slot === r.k), `${c.n}: слот «${r.k}»`);
  // 150.1 «Взять мерина у старосты» решил Сенешаль: староста помнит обиду десятнику, а не Сенешалю
  const m = startMarka("ледоход"), st = sovetnik(m, "starosta", "nizhnyaya"), des = sovetnik(m, "desyatnik");
  const s = zapisat(m, { chto: { rod: "bez_kartochki", vid: "test" }, reshal: { kto: "igrok" }, vidimost: "na_vidu" });
  primenit(m, out(150, 1), { card: card(150), roli: { "староста": [st], "десятник": [des] }, reshal: { kto: "igrok" }, rng: new Rng("т") }, s);
  assert.deepEqual(m.pamyat.map((x) => [x.u, x.kto, x.znak]), [[st, des, "obida"]]);
});
