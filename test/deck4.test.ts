// Четвёртая пачка колоды — добрые карточки 164–177 (задача И39; docs/design/koloda.md, разделы 13 и 14): данные пачки, её разметка и то, что она добавила движку:
// слоты-приезжие «лесной» и «вернувшийся», слот текста {имя}, достаток двора вверх, милость «к своему столу», добро и обида между двумя людьми карточки, повод «по случаю».
import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { BALANCE as B, resetBalance } from "../src/sim/balance";
import { DECK, DOLZHNOSTI_PO_RODU, PREZHNIE_NAZVANIYA, ROLE_WORDS, SLOT_POL, cardById, roleWord, type DeckCard, type OutcomeFields } from "../src/data/deck";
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
import { VSTAVKA_PO_RODU, formyTeksta, imyaV, sTekstom } from "../src/sim/marka/events";
import { postSlovo } from "../src/sim/marka/derive";
import { avtomat } from "../src/sim/marka/player";
import { provestiMesyatsy } from "../src/sim/marka/month";
import { mesyatsTekstom } from "../src/sim/marka/text";
import { variantPoSlovu } from "../src/sim/marka/choices";
import { naRoli } from "../src/sim/marka/roles";
import { poSluchayu, sluchayVypal, sozrevaet } from "../src/sim/marka/collect";
import { khozyainPrava, reshitSamo } from "../src/sim/marka/resolve";

afterEach(() => resetBalance());

const FOURTH = DECK.filter((c) => c.n > 163 && c.n <= 177);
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
  assert.deepEqual(pole(m, { dostatok: { kto: "отец", v: 1 } }, { "отец": [glava] }), [`4: двор ${imyaV(m, glava, "r")}: достаток — крепкий`]);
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
  // сборщик: у «Двойни» в причинах веса — «вес карточки ×0,5»; случай — выпал (И39б)
  B.marka.sluchayShans = 1;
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
  // 165 зовёт 173 со своими людьми: староста нижней на слот старосты верхней не встаёт — роль называет деревню (И39б)
  const m = startMarka("ледоход"), nizh = sovetnik(m, "starosta", "nizhnyaya"), verkh = sovetnik(m, "starosta", "verkhnyaya");
  for (let i = 0; i < 10; i++) {
    const r = postavit(m, card(173), new Rng(`з/${i}`), 1, { roli: { "староста": [nizh] } });
    if ("ev" in r) { assert.deepEqual(r.ev.roli["староста"], [verkh]); return; }
  }
  assert.fail("173 не встала на роли");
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

// ---------- ответы автора на вопросы И39а (задача И39б; koloda.md, раздел 16) ----------
test("И39б: «по случаю» в поводе — жребий раз в месяц на карточку, одна ручка на все; основной ряд сборщика жребий не сдвигает", () => {
  // «по случаю» в поводе — у шести карточек; в отложенных исходах старой колоды — не жребий сборщика
  assert.deepEqual(DECK.filter(poSluchayu).map((c) => c.n), [164, 166, 168, 172, 175, 177]);
  const m = startMarka("ледоход"), shest = DECK.filter(poSluchayu);
  // шанс 0 — не выпадает никому, шанс 1 — всем; карточке без «по случаю» жребий не нужен
  B.marka.sluchayShans = 0;
  assert.ok(shest.every((c) => !sluchayVypal(m, c)) && sluchayVypal(m, card(165)));
  B.marka.sluchayShans = 1;
  assert.ok(shest.every((c) => sluchayVypal(m, c)));
  // жребий — от семени, месяца и карточки: в месяце ответ один, сколько ни спрашивай; в другой месяц и на другом семени — свой
  resetBalance();
  const raz = shest.map((c) => sluchayVypal(m, c));
  assert.deepEqual(shest.map((c) => sluchayVypal(m, c)), raz);
  m.vremya.otrezok = 3; m.vremya.dekada = 2;
  assert.deepEqual(shest.map((c) => sluchayVypal(m, c)), raz, "отрезок и декада жребий не меняют");
  const poMesyatsam = Array.from({ length: 40 }, (_, i) => { m.vremya.mesyats = 1 + (i % 7); m.vremya.god = 1 + Math.floor(i / 7); return sluchayVypal(m, card(172)); });
  const dolya = poMesyatsam.filter(Boolean).length / poMesyatsam.length;
  assert.ok(dolya > 0 && dolya < 2 * B.marka.sluchayShans + 0.1, `за сорок месяцев «Двойне» случай выпал в доле ${dolya}`);
  // случай не выпал — карточки в месяце нет вовсе: сборщик её не кладёт ни на один отрезок
  B.marka.sluchayShans = 0;
  const m2 = startMarka("ледоход"), schyot = { n: 0 }, legli = new Set<number>();
  for (let i = 0; i < 12; i++) for (const ev of sozrevaet(m2, new Rng(`ж/${i}`), { mesta: ["zamok"], vne: [], delo: "doma_v_zamke" }, schyot, () => false).sobytiya) legli.add(ev.card.n);
  assert.deepEqual([164, 166, 168, 172, 175, 177].filter((n) => legli.has(n)), []);
  assert.ok(legli.size > 0);
});

test("И39б: пол на ролях — у слота с родом в имени сборщик ставит человека этого пола; у роли карточки род бывает свой", () => {
  // каждый слот словаря рода — слот словаря ролей; в одной строке словаря слоты бывают разного рода
  const sloty = ROLE_WORDS.flatMap((w) => w.slots);
  for (const s of Object.keys(SLOT_POL)) assert.ok(sloty.includes(s), `слот «${s}» есть в словаре ролей`);
  assert.deepEqual([SLOT_POL["меченый"], SLOT_POL["меченая"], SLOT_POL["тулл"], SLOT_POL["туллья"]], [undefined, "zh", undefined, "zh"]);
  // слова роли — без рода: на них встаёт любой
  for (const s of ["староста", "хозяин", "ребёнок", "служка", "ключник", "ловчий", "пришлый", "проситель"]) assert.equal(SLOT_POL[s], undefined, s);
  const m = startMarka("ледоход"), zh = (id: PersonId) => !!chelovek(m, id).zh;
  for (const d of ["nizhnyaya", "verkhnyaya"] as const) {
    for (const s of ["мужик", "отец", "муж", "старик", "сваты", "жених", "сын", "вдовец"]) assert.ok(naRoli(m, s, { derevnya: d }).every((id) => !zh(id)), `${s}: мужчины`);
    for (const s of ["жена", "вдова", "мать", "невеста", "повитуха", "роженица"]) assert.ok(naRoli(m, s, { derevnya: d }).every(zh), `${s}: женщины`);
  }
  // вдовьи дворы есть: среди глав дворов — женщины, и на «хозяин» они встают, а на «отец» — нет
  assert.ok(naRoli(m, "хозяин").length > naRoli(m, "отец").length);
  assert.ok(naRoli(m, "хозяин").some(zh) && naRoli(m, "ребёнок").some(zh) && naRoli(m, "ребёнок").some((id) => !zh(id)));
  assert.ok(naRoli(m, "мужик").length > 20 && naRoli(m, "повитуха").length >= 1);
  // 165 «Вытащил из полыньи»: спаситель и отец — мужчины на любом жребии; спасённый — мальчик или девочка
  const deti = new Set<boolean>();
  for (let i = 0; i < 40; i++) {
    const mm = startMarka(`пол-${i % 8}`), r = postavit(mm, card(165), new Rng(`п/${i}`), 1);
    if (!("ev" in r)) continue;
    assert.ok(!chelovek(mm, r.ev.roli["мужик"][0]).zh && !chelovek(mm, r.ev.roli["отец"][0]).zh);
    deti.add(!!chelovek(mm, r.ev.roli["ребёнок"][0]).zh);
  }
  assert.deepEqual([...deti].sort(), [false, true]);
  // род роли в карточке, когда слот его не называет, а смысл требует
  assert.deepEqual(DECK.flatMap((c) => c.who.filter((w) => w.pol).map((w) => `${c.n}:${w.slot}:${w.pol}`)), ["32:меченый:m", "81:десятник:m", "86:хозяин нити:m", "87:хозяин нити:m", "89:хозяин нити:m", "90:пришлый:m", "93:пришлый:m"]);
});

test("И39б: вставка по роду человека на слоте — «[слот:он|она]»; слот вставки объявлен в «Кто»", () => {
  const m = startMarka("ледоход"), dvory = m.dvory.filter((d) => d.glava), devochka = Object.values(m.lyudi).find((p) => p.zh && p.dom === "ditya" && p.dvor)!;
  const malchik = Object.values(m.lyudi).find((p) => !p.zh && p.dom === "ditya" && p.dvor)!, otets = dvory.find((d) => !chelovek(m, d.glava!).zh)!.glava!, muzhik = dvory.filter((d) => !chelovek(m, d.glava!).zh)[1].glava!;
  const zavyazka = (rebyonok: PersonId) => sTekstom(m, card(165).intro!, { "ребёнок": [rebyonok], "отец": [otets], "мужик": [muzhik] });
  assert.match(zavyazka(malchik.id), /^Сын \S+ побежал по последнему льду к перевозу и ушёл под воду.*Мальчишку отпоили, к вечеру он уже хвастал\./);
  assert.match(zavyazka(devochka.id), /^Дочь \S+ побежала по последнему льду к перевозу и ушла под воду.*Девчонку отпоили, к вечеру она уже хвастала\./);
  // на слоте никого — первая форма, слот остаётся словом
  assert.equal(sTekstom(m, "[хозяин:Хозяин|Хозяйка] угощает, {хозяин} рад", {}), "Хозяин угощает, хозяин рад");
  // пара мешка голосов — без слота — вставкой карточки не считается
  assert.equal(sTekstom(m, "такую трату я [сам|сама] не подниму", {}), "такую трату я [сам|сама] не подниму");
  // во всей колоде: слот вставки — роль этой карточки, и роль без рода; вставка бывает и в названии варианта (И39в: файл выборов узнаёт название в любой форме)
  let vsego = 0, vNazvaniyakh = 0; const kartochki = new Set<number>();
  for (const c of DECK) {
    const sloty = c.who.map((w) => w.slot);
    const iskhody = c.variants.flatMap((v) => [v.outcome.text, ...(v.outcome.otlozhen ?? []).flatMap((d) => [d.text, ...(d.vetvi ?? []).map((b) => b.text)])]);
    const nazvaniya = c.variants.map((v) => v.text), teksty = [c.intro ?? "", ...nazvaniya, ...iskhody, ...c.traces.map((t) => t.text), ...(c.zametki ?? [])];
    for (const t of teksty) for (const x of t.matchAll(VSTAVKA_PO_RODU)) {
      vsego++; kartochki.add(c.n);
      if (nazvaniya.includes(t)) vNazvaniyakh++;
      assert.ok(sloty.includes(x[1]), `${c.n}: слот вставки «${x[1]}» объявлен в «Кто»`);
      assert.ok(!SLOT_POL[x[1]] && !c.who.find((w) => w.slot === x[1])!.pol, `${c.n}: вставка — у слота без рода, «${x[1]}»`);
      assert.ok(x[2] !== x[3] && x[2].length > 0 && x[3].length > 0, `${c.n}: две разные формы`);
    }
  }
  assert.deepEqual([vsego, vNazvaniyakh, kartochki.size], [162, 8, 64]);   // И37ж: у 144 строка о свидетеле ушла в слово по месту   // И37е: 178 «Сена до травы не хватит» — «[ключник:Ключник|Ключница]»; 78 «Брат с пустой телегой» — «к [хозяин нити:нему|ней]»
});

test("И39б: 165.1 — ревность старосты не ложится, когда отметил он сам; когда решал Сенешаль — ложится", () => {
  const m = startMarka("ледоход"), st = sovetnik(m, "starosta", "nizhnyaya"), muzhik = m.dvory[3].glava!, otets = m.dvory[5].glava!, roli = { "мужик": [muzhik], "староста": [st], "отец": [otets] };
  const s = zapisat(m, { chto: { rod: "bez_kartochki", vid: "test" }, reshal: { kto: "chelovek", id: st }, vidimost: "skryto" });
  primenit(m, out(165, 1), { card: card(165), roli, reshal: { kto: "chelovek", id: st }, rng: new Rng("т") }, s);
  assert.ok(!m.pamyat.some((x) => x.u === st), "староста не в обиде на своё решение");
  assert.deepEqual(m.pamyat.map((x) => [x.u, x.kto, x.znak]).sort(), [[muzhik, st, "dobro"], [otets, muzhik, "dobro"]].sort());
  const m2 = startMarka("ледоход"), st2 = sovetnik(m2, "starosta", "nizhnyaya"), roli2 = { "мужик": [m2.dvory[3].glava!], "староста": [st2], "отец": [m2.dvory[5].glava!] };
  pole(m2, out(165, 1), roli2);
  assert.ok(m2.pamyat.some((x) => x.u === st2 && x.kto === m2.dvory[3].glava && x.znak === "obida"));
});

// ---------- ответы автора на вопросы И39б (задача И39в; koloda.md, раздел 17) ----------
test("И39в: тексты без рода — названия вариантов, завязки и заметка по таблице автора", () => {
  const nazv = (n: number, v: number) => card(n).variants[v - 1].text;
  assert.deepEqual([nazv(6, 1), nazv(6, 2)], ["Вернуть избу прежним хозяевам, пришлым дать место на выселке", "Оставить пришлых, прежним хозяевам дать льготу на новый двор"]);
  assert.deepEqual([nazv(15, 1), nazv(15, 2), nazv(25, 1)], ["Тому, чья стрела", "Тому, кто нашёл", "Платить за двор из своих"]);
  assert.deepEqual([nazv(37, 4), nazv(67, 2)], ["Промолчать: меченым против людей кладовой не верят", "Кому и сколько — пусть решает кладовая"]);
  assert.deepEqual([nazv(68, 3), nazv(69, 2), nazv(69, 4)], ["Позвать отдельно того, кого обошли, и спросить совета", "Племянника", "Не вмешиваться в выбор"]);
  assert.deepEqual([nazv(82, 1), nazv(94, 3)], ["Прикрыть и вести дело в одиночку", "Дать место — ловчему в помощь или к острожку"]);
  assert.deepEqual([nazv(146, 4), nazv(147, 2), nazv(154, 4)], ["Спросить, чего боится", "Как исполнять — не указывать", "Пообещать долю с разницы"]);
  assert.deepEqual([nazv(163, 1), nazv(173, 3)], ["Спросить сразу, в глаза", "Не помогать: зарок есть зарок"]);
  // 69: в завязке слот, а не слово «десятник»
  assert.match(card(69).intro!, /^У \{советник\} второе место пусто\. Просит взять племянника: «Свой не продаст»\./);
  assert.match(card(94).intro!, /^В корчме человек с обожжёнными руками/);
  assert.match(card(144).intro!, /и не знает, куда деть руки\./);
  assert.match(out(174, 1).text, /«замковые книги — в чужие руки»/);
  assert.match(card(176).zametki![0], /первый помощник ловчего, свой по крови, ревнует: семейные тропы показывают чужому/);
});

test("И39в: слово должности — по роду человека на роли: во всём тексте и в названии варианта; никого на роли — слово как есть", () => {
  const m = startMarka("ледоход"), klyuchnitsa = sovetnik(m, "klyuchnik"), desyatnik = sovetnik(m, "desyatnik"), zh = (id: PersonId) => !!chelovek(m, id).zh;
  assert.deepEqual([zh(klyuchnitsa), zh(desyatnik)], [true, false]);
  const t = (text: string, roli: Record<string, PersonId[]>) => sTekstom(m, text, roli);
  // пять падежей, первая буква сохраняет регистр; «-а» — родительный
  assert.equal(t("Ключник против; дело ключника; дать ключнику; говорить с ключником; о ключнике", { "ключник": [klyuchnitsa] }), "Ключница против; дело ключницы; дать ключнице; говорить с ключницей; о ключнице");
  // мужчина на роли и роль без человека — слово как есть; множественное число не трогается
  assert.equal(t("десятник в обиде, ключник доволен, ключники молчат", { "десятник": [desyatnik] }), "десятник в обиде, ключник доволен, ключники молчат");
  assert.equal(t("ключники и помощники", { "ключник": [klyuchnitsa], "помощник": [klyuchnitsa] }), "ключники и помощники");
  // «ловчий» склоняется как прилагательное; «помощник» ищет человека на слотах «помощник», «помощник писаря», «помощник ключника»
  assert.equal(t("Ловчий идёт по следу; изба ловчего; сено ловчему", { "ловчий": [klyuchnitsa] }), "Ловчая идёт по следу; изба ловчей; сено ловчей");
  assert.equal(t("вор свой: помощник ключника", { "помощник ключника": [klyuchnitsa], "ключник": [desyatnik] }), "вор свой: помощница ключника");
  // вставку движок не трогает: винительный падеж автор даёт сам; «[=…]» — слово о другом человеке, как есть
  assert.equal(t("староста в обиде на [десятник:десятника|десятницу], люди десятника", { "десятник": [klyuchnitsa] }), "староста в обиде на десятницу, люди десятницы");
  assert.equal(t("узнал своего бывшего [=десятника]; десятник ревнует", { "десятник": [klyuchnitsa] }), "узнал своего бывшего десятника; десятница ревнует");
  // в колоде: женские слова — те же, что у должности в строках движка
  const zhenskoe = Object.fromEntries(DOLZHNOSTI_PO_RODU.map((d) => [d.slots[0], d.formy[0][1]]));
  assert.deepEqual(zhenskoe, { "ключник": "ключница", "десятник": "десятница", "помощник": "помощница", "советник": "советница", "ловчий": "ловчая", "жрец": "жрица" });
  assert.equal(postSlovo(m, m.sovet.find((x) => x.kto === klyuchnitsa)!), zhenskoe["ключник"]);
  for (const d of DOLZHNOSTI_PO_RODU) { assert.equal(d.formy.length, 5); for (const s of d.slots) assert.ok(roleWord(s) && !SLOT_POL[s], s); }
  // 67 «Согласился на совете» при ключнице: завязка, название варианта и исход — в женском роде
  const roli = { "ключник": [klyuchnitsa] }, c67 = card(67);
  assert.match(t(c67.intro!, roli), /Ключница была против: запас впритык\. Согласилась вслух/);
  assert.equal(t(c67.variants[0].text, roli), "Поговорить с ключницей с глазу на глаз");
  assert.match(t(c67.variants[3].outcome.text, roli), /ключница видит недоверие и в обиде/);
  // файл выборов узнаёт название варианта в любой форме: как печатается, как в колоде, в мужском и в женском роде
  assert.deepEqual(formyTeksta(m, c67.variants[0].text, roli), ["Поговорить с ключницей с глазу на глаз", "Поговорить с ключником с глазу на глаз"]);
  assert.deepEqual(formyTeksta(m, card(156).variants[1].text, { "десятник": [desyatnik] }), ["Послать десятника", "Послать [десятник:десятника|десятницу]", "Послать десятницу"]);
  // по всей колоде в женском роде: после предлога винительного падежа нет родительной формы, рядом с женским словом — нет мужского глагола
  const vse = (c: DeckCard) => Object.fromEntries(c.who.filter((w) => w.slot).map((w) => [w.slot!, [klyuchnitsa]]));
  const plokho = /(?<![а-яё])(на|про|за) (ключницы|десятницы|помощницы|советницы|жрицы)(?![а-яё])|(взял|велел|был|сказал|увёз|скуп|доволен|недоволен|уязвлён|зол|ранен|цел) (ключница|десятница|ловчая|жрица|помощница)|(ключница|десятница|ловчая|жрица|помощница|советница) (взял|велел|был|сказал|увёз|скуп|доволен|недоволен|уязвлён|зол|ранен|цел)(?![а-яё])/i;
  for (const c of DECK) {
    const teksty = [c.intro ?? "", ...c.variants.flatMap((v) => [v.text, v.outcome.text, ...(v.outcome.otlozhen ?? []).flatMap((d) => [d.text, ...(d.vetvi ?? []).map((b) => b.text)])]), ...c.traces.map((x) => x.text)];
    for (const x of teksty) assert.ok(!plokho.test(sTekstom(m, x, vse(c))), `${c.n}: ${sTekstom(m, x, vse(c))}`);
  }
});

// ---------- ответы автора на вопросы И39в (задача И39г; koloda.md, раздел 18) ----------
test("И39г: 80.1 и 94.2 — без рода; файл выборов узнаёт вариант и по прежнему названию", () => {
  assert.deepEqual([card(80).variants[0].text, card(94).variants[1].text], ["Выкупить у держателя", "Позвать в замок и расспросить о деле"]);
  // прежние названия: карточка и вариант есть, прежнее название отличается от нынешнего
  assert.equal(PREZHNIE_NAZVANIYA.length, 20);   // И37ж: 178.1 «Купить пару возов»
  for (const x of PREZHNIE_NAZVANIYA) assert.ok(card(x.n).variants[x.v - 1] && card(x.n).variants[x.v - 1].text !== x.bylo, `${x.n}.${x.v}`);
  // файл выборов: прежнее название, нынешнее и номер — один и тот же вариант; чужое слово — никакой
  const m = startMarka("ледоход"), ev = { card: card(173), roli: {} };
  assert.deepEqual(["Пусть исполняет сам", "Не помогать: зарок есть зарок", "3", "Такого варианта нет"].map((x) => variantPoSlovu(m, ev, x)), [2, 2, 2, -1]);
  assert.deepEqual(["Выкупить его у держателя", "Выкупить у держателя"].map((x) => variantPoSlovu(m, { card: card(80), roli: {} }, x)), [0, 0]);
  assert.equal(variantPoSlovu(m, { card: card(94), roli: {} }, "Позвать его в замок и расспросить о деле"), 1);
});

test("И39г: строки движка в тексте месяца — по роду человека: «решала ключница», а не «решал ключница»", () => {
  let zhenskikh = 0;
  for (const semya of ["ледоход", "мерка-3", "мерка-7"]) {
    const m = startMarka(semya), khr = provestiMesyatsy(m, avtomat(semya), 2);
    const text = khr.map((k) => `${mesyatsTekstom(m, k, "igrok")}\n${mesyatsTekstom(m, k, "dizayner")}`).join("\n");
    // «староста верхней» — слово без рода: на месте старосты за два месяца может оказаться и мужчина, поэтому здесь — только слова женского рода
    assert.ok(!/(решал|решил|продавил|выбрал) (ключница|десятница|ловчая)/.test(text), semya);
    assert.ok(!/решала (десятник|ловчий|писарь|староста нижней) /.test(text), semya);
    zhenskikh += (text.match(/решала (ключница|староста верхней)/g) ?? []).length;
  }
  assert.ok(zhenskikh > 0, "ключница и староста верхней в сценарии старта — женщины, и они решали");
  // слово должности у движка — из той же таблицы форм, что в тексте карточек
  const m = startMarka("ледоход");
  assert.equal(postSlovo(m, m.sovet.find((x) => x.post === "klyuchnik")!), DOLZHNOSTI_PO_RODU[0].formy[0][1]);
});
