// Выбор по весам и исход в состояние — ядро «месяца текстом» (задача И37а; docs/design/svyazi.md, разделы 9 и 10; docs/design/srez.md, раздел 13).
import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { BALANCE as B, resetBalance } from "../src/sim/balance";
import { DEALS, DECK, cardById, type CardVariant, type DeckCard, type OutcomeFields } from "../src/data/deck";
import { DEAL_DEFS, dealDef } from "../src/data/marka/deals";
import { DEFER_TERMS, FAME_WORDS, GROUP_SIDES, STOCK_LATER, STOCK_WORDS } from "../src/data/marka/iskhody";
import { GOD } from "../src/data/marka/calendar";
import { PRIEZZHIE } from "../src/data/marka/people";
import { C3_POSTS, roleWord } from "../src/data/deck";
import { Rng } from "../src/sim/rng";
import { startMarka } from "../src/sim/marka/start";
import { chelovek, cherezDekad, cherezMesyatsev, cherezOtrezkov, dvorById, schyotKogda, seat, type Marka, type PersonId } from "../src/sim/marka/state";
import { zapis, zapisat } from "../src/sim/marka/journal";
import { estCherta, polyus, portretOf, razvernut, vesy } from "../src/sim/marka/people";
import { APPROACHES } from "../src/data/portrait";
import { zapasSlovo, zhilyeDvory } from "../src/sim/marka/derive";
import {
  glavnyeGiri, otsenit, podPrismotrom, podkhodItog, slovoVarianta, tyagotaZa, uderzhka, vybratPoVesam,
} from "../src/sim/marka/weigh";
import { dvinutNit, ktoIz, otlozhit, primenit, proveritOtlozhennoe, zapomnit, type IskhodCtx } from "../src/sim/marka/outcome";
import { nachalo } from "./_marka";

afterEach(() => resetBalance());

// Карточка с одним-двумя вариантами — чтобы мерить весы на известных метках.
const kartochka = (varianty: Partial<CardVariant>[]): DeckCard => ({
  ...cardById("kon_k_smotru"), id: "test", variants: varianty.map((v) => ({ text: "вариант", words: [], likes: [], outcome: { text: "" }, ...v })),
});
const sovetnik = (m: Marka, post: Parameters<typeof seat>[1], derevnya?: "nizhnyaya" | "verkhnyaya"): PersonId => seat(m, post, derevnya)!.kto!;
// Запись-причина и контекст исхода: решал Сенешаль, карточка — «Конь к смотру», роли названы тестом.
function ctxDlya(m: Marka, roli: Record<string, PersonId[]> = {}, extra: Partial<IskhodCtx> = {}): { ctx: IskhodCtx; s: number } {
  const s = zapisat(m, { chto: { rod: "bez_kartochki", vid: "test" }, reshal: { kto: "igrok" }, vidimost: "na_vidu" });
  return { ctx: { card: cardById("kon_k_smotru"), roli, reshal: { kto: "igrok" }, rng: new Rng("тест"), ...extra }, s };
}
const pole = (m: Marka, o: OutcomeFields, roli: Record<string, PersonId[]> = {}, extra: Partial<IskhodCtx> = {}): string[] => {
  const { ctx, s } = ctxDlya(m, roli, extra);
  return primenit(m, o, ctx, s).map((x) => `${x.stroka}: ${x.text}`);
};

// ---------- данные: слова исходов и дела ----------
test("слова исходов колоды читаются движком: хлеб и сено, группа в «отношениях», срок отложенного, слово славы", () => {
  const polya = DECK.flatMap((c) => c.variants.flatMap((v) => {
    const otl = v.outcome.otlozhen ?? [];
    return [{ c, o: v.outcome as OutcomeFields }, ...otl.flatMap((d) => [...(d.pole ? [{ c, o: d.pole }] : []), ...(d.vetvi ?? []).filter((b) => b.pole).map((b) => ({ c, o: b.pole! }))])];
  }));
  for (const { c, o } of polya) {
    for (const slovo of [o.khleb, o.seno]) if (slovo) assert.ok(slovo in STOCK_WORDS, `${c.n}: слова запаса «${slovo}» нет в таблице`);
    if (o.slava) assert.ok(o.slava.slovo ? o.slava.slovo in FAME_WORDS : !!o.slava.storona, `${c.n}: у славы нет ни слова из таблицы, ни стороны по смыслу`);
    for (const r of o.otnosheniya ?? []) {
      const slot = r.kto.replace(/^\{|\}$/g, ""), rol = c.who.some((w) => w.slot === slot), post = Object.values(C3_POSTS).includes(slot);
      assert.ok(rol || post || r.kto in GROUP_SIDES, `${c.n}: «${r.kto}» в отношениях — не роль карточки, не должность и не группа из таблицы`);
    }
  }
  for (const c of DECK) for (const v of c.variants) for (const d of v.outcome.otlozhen ?? []) if (d.srok) assert.ok(d.srok in DEFER_TERMS, `${c.n}: срока «${d.srok}» нет в таблице`);
  // таблицы не держат лишнего: всякое слово запаса и срока встречается в колоде
  const slovaZapasa = new Set(polya.flatMap(({ o }) => [o.khleb, o.seno])), sroki = new Set(DECK.flatMap((c) => c.variants.flatMap((v) => (v.outcome.otlozhen ?? []).map((d) => d.srok))));
  for (const k of [...Object.keys(STOCK_WORDS), ...Object.keys(STOCK_LATER)]) assert.ok(slovaZapasa.has(k), `слово запаса «${k}» в колоде не встречается`);
  for (const k of Object.keys(STOCK_LATER)) assert.equal(STOCK_WORDS[k], 0, `«${k}»: слово о том, что будет позже, сейчас запас не трогает`);
  for (const k of Object.keys(DEFER_TERMS)) assert.ok(sroki.has(k), `срок «${k}» в колоде не встречается`);
  // приезжие — слоты словаря ролей: человек силы или стороны, которого сборщик приводит сам
  for (const slot of Object.keys(PRIEZZHIE)) { const w = roleWord(slot); assert.ok(w.rod === "sila" && (w.priezzhiy || w.storona), `${slot}: не приезжий`); }
});

test("дела Сенешаля (6.1): пятнадцать дел каталога, у каждого — где он; восемь дел среза полные; календарные — в свою пору", () => {
  assert.deepEqual(DEAL_DEFS.map((d) => d.id).sort(), DEALS.map((d) => d.id).sort());
  for (const d of DEAL_DEFS) assert.ok(d.mesta.length || d.derevnya || d.raboty || d.vne?.length, `${d.id}: не сказано, где Сенешаль`);
  assert.deepEqual(DEAL_DEFS.filter((d) => d.polno).map((d) => d.id).sort(),
    ["doma_v_zamke", "k_sosedyam", "knigi_i_schyot", "kromka", "obezd_derevni", "osmotr_rabot", "smotr_po_ledokhodu", "sud_i_skhod"]);
  assert.deepEqual(DEAL_DEFS.filter((d) => d.rod === "kalendarnoe").map((d) => [d.id, d.pora]), [["smotr_po_ledokhodu", ["ledokhod"]], ["osenniy_torg", ["torg"]], ["vyezdnoy_sud", ["sanny_put"]]]);
  assert.deepEqual([dealDef("sud_i_skhod").yadro, dealDef("knigi_i_schyot").yadro, dealDef("v_vadelu").dekad], ["разбор жалоб", "точная ведомость", 6]);
});

test("время: момент через отрезки, декады и месяцы — обратный счёт к schyotKogda", () => {
  const k = { god: 1, mesyats: 12, dekada: 3, otrezok: 3 };
  assert.deepEqual(cherezOtrezkov(k, 1), { god: 2, mesyats: 1, dekada: 1, otrezok: 1 });
  assert.deepEqual(cherezDekad({ god: 1, mesyats: 1, dekada: 2, otrezok: 2 }, 2), { god: 1, mesyats: 2, dekada: 1, otrezok: 2 });
  assert.deepEqual(cherezMesyatsev({ god: 1, mesyats: 7, dekada: 1, otrezok: 1 }, 12), { god: 2, mesyats: 7, dekada: 1, otrezok: 1 });
  for (const n of [0, 5, 80, 400]) assert.equal(schyotKogda(cherezOtrezkov({ god: 1, mesyats: 1, dekada: 1, otrezok: 1 }, n)), n);
});

// ---------- выбор по весам (раздел 9) ----------
test("весы (9.1): тяга — среднее по меткам; полюс — признак ÷ 2,5, желание и удержка — их величина; у вольного метка «порядок» тянет в минус", () => {
  const m = nachalo("ледоход"), lovchiy = sovetnik(m, "lovchiy"), signs = razvernut(m, lovchiy).signs, w = vesy(m, lovchiy);
  const [odna, dve, tri] = otsenit(m, lovchiy, kartochka([{ likes: ["chestnost+"] }, { likes: ["chestnost+", "dengi"] }, { likes: ["chestnost-"] }]));
  const D = B.natura.portrait.divisor;
  assert.equal(D, 2.5);
  assert.ok(Math.abs(odna.tyaga - polyus(signs, "chestnost+") / D) < 0.011);
  assert.ok(Math.abs(dve.tyaga - (polyus(signs, "chestnost+") / D + w.wants.dengi) / 2) < 0.011, "вариант с двумя метками — среднее, а не сумма");
  assert.ok(tri.tyaga < 0 && odna.tyaga > 0, "ловчий не лжёт: «по душе лукавым» ему против");
  // гиря названа полюсом, на котором человек стоит
  assert.equal(odna.giri[0].chto, "прямота");
  assert.equal(tri.giri[0].chto, "прямота");
  // основа: у Сенешаля — его черта «Крепкая основа», у остальных — вполсилы от терпения и порядка
  const sen = m.seneschal.kto, osnova = (id: PersonId) => otsenit(m, id, kartochka([{ likes: ["osnova"] }]))[0].tyaga;
  assert.ok(estCherta(chelovek(m, sen), "krepkaya_osnova"));
  assert.equal(osnova(sen), 1);
  assert.ok(Math.abs(osnova(lovchiy) - (B.marka.osnovaDolya * (signs.terpenie + signs.poryadok)) / D) < 0.011);
});

test("«держит» (9.2): удержка против варианта снимает тягу; у слабой совести — почти ничего; под присмотром страх выше (9.3)", () => {
  const m = startMarka("ледоход"), pisar = sovetnik(m, "pisar"), lovchiy = sovetnik(m, "lovchiy");
  const k = kartochka([{ likes: ["dengi"] }, { likes: ["dengi"], derzhit: ["sovest"] }, { likes: ["dengi"], derzhit: ["strakh"] }]);
  for (const id of [pisar, lovchiy]) {
    const [bez, sovest] = otsenit(m, id, k), nado = Math.max(0, B.marka.derzhitBaza + uderzhka(m, id, "sovest"));
    assert.ok(Math.abs(bez.tyaga - sovest.tyaga - nado) < 0.011);
  }
  const derzhit = (id: PersonId) => { const [bez, s] = otsenit(m, id, k); return bez.tyaga - s.tyaga; };
  assert.ok(derzhit(lovchiy) > derzhit(pisar), "совесть честного держит крепче, чем совесть хитрого");
  // присмотр: воспитанник служит при писарской — писарь под присмотром, ловчий нет; освещённое место — под присмотром любой
  assert.equal(podPrismotrom(m, pisar), true);
  assert.equal(podPrismotrom(m, lovchiy), false);
  const strakhBez = uderzhka(m, lovchiy, "strakh");
  m.mesta.kromka.osveshchenoDo = { ...m.vremya, dekada: 3, otrezok: 3 };
  assert.equal(podPrismotrom(m, lovchiy, "kromka"), true);
  assert.equal(uderzhka(m, lovchiy, "strakh", { mesto: "kromka" }), strakhBez + B.marka.prismotrStrakh);
  // свой человек, которого Сенешаль взял с собой, не смотрит (6.7)
  m.seneschal.sNim = [m.ushi.find((u) => u.gde === "pisarskaya")!.kto];
  assert.equal(podPrismotrom(m, pisar), false);
  // надзор (25.3) — тот же присмотр
  m.ramka.nadzor.push({ kto: lovchiy, za: pisar, s: 1 });
  assert.equal(podPrismotrom(m, pisar), true);
});

test("наказ (25.2): вариант по наказу получает прибавку, вариант против — держит «правило»", () => {
  const m = startMarka("замок"), klyuchnik = sovetnik(m, "klyuchnik");
  const k = kartochka([{ words: ["основа"], likes: [] }, { words: [], likes: [], outcome: { text: "", khleb: "хлеба меньше" } }, { words: [], likes: [] }]);
  assert.deepEqual(otsenit(m, klyuchnik, k).map((o) => o.tyaga), [0, 0, 0]);
  m.ramka.nakazy.push({ komu: klyuchnik, nakaz: "berech_khleb", s: 1 });
  const [po, protiv, mimo] = otsenit(m, klyuchnik, k);
  assert.ok(po.tyaga > 0 && po.giri[0].chto.includes("беречь хлеб"));
  assert.ok(protiv.tyaga <= 0 && (protiv.tyaga === 0 || protiv.giri[0].chto.startsWith("держит правило")));
  assert.equal(mimo.tyaga, 0);
  // наказ одному советнику другого не касается
  assert.deepEqual(otsenit(m, sovetnik(m, "pisar"), k).map((o) => o.tyaga), [0, 0, 0]);
});

test("случай и «неожиданно» (9.1, 9.7): без случая выбор один и тот же; со случаем бывает другой — и это помечено; в журнал идут главные гири", () => {
  const m = nachalo("лес"), kto = sovetnik(m, "desyatnik"), card = cardById("kon_k_smotru");
  const bezSluchaya = vybratPoVesam(m, kto, card, new Rng("а"), {}, 0);
  assert.equal(bezSluchaya.neozhidanno, false);
  assert.equal(bezSluchaya.vybor.tyaga, Math.max(...bezSluchaya.otsenki.map((o) => o.bezSluchaya)));
  let neozhidanno = 0;
  for (let i = 0; i < 60; i++) {
    const r = vybratPoVesam(m, kto, card, new Rng(`случай-${i}`), {}, 3);
    assert.equal(r.vybor.tyaga, Math.max(...r.otsenki.map((o) => o.tyaga)));
    assert.equal(r.neozhidanno, r.vybor.i !== bezSluchaya.vybor.i);
    if (r.neozhidanno) { neozhidanno++; assert.ok(r.vybor.giri.some((g) => g.chto === "случай")); }
  }
  assert.ok(neozhidanno > 5, "при большом случае выбор гуляет");
  assert.ok(glavnyeGiri(bezSluchaya.vybor).length <= 3);
  // одно семя — один выбор
  assert.deepEqual(vybratPoVesam(m, kto, card, new Rng("б")).vybor.i, vybratPoVesam(m, kto, card, new Rng("б")).vybor.i);
});

test("Сенешаль (9.5): слово у варианта по тяге и тягота счётом; подход — работает, как обычно или не действует (9.4)", () => {
  const M = B.marka;
  assert.deepEqual([M.poDushe, 0, M.protivDushi - 0.1, M.krutoProtiv - 0.1].map(slovoVarianta), ["po_dushe", "vsyo_ravno", "protiv_dushi", "kruto_protiv"]);
  const prostoy = kartochka([{}]).variants[0], tyazhyolyy = kartochka([{ outcome: { text: "", tyagota: true } }]).variants[0];
  assert.deepEqual([tyagotaZa("po_dushe", prostoy), tyagotaZa("vsyo_ravno", prostoy), tyagotaZa("protiv_dushi", prostoy), tyagotaZa("kruto_protiv", prostoy)],
    [-M.tyagotaPoDushe, 0, M.tyagotaProtiv, M.tyagotaKruto]);
  assert.equal(tyagotaZa("vsyo_ravno", tyazhyolyy), M.tyagotaKartochki);
  const m = nachalo("ледоход"), kto = sovetnik(m, "desyatnik"), a = portretOf(m, kto).approach;
  assert.ok(a.da.length > 0 && a.net.length > 0);
  for (const da of a.da) assert.equal(podkhodItog(m, kto, da), "rabotaet");
  for (const net of a.net) assert.equal(podkhodItog(m, kto, net), "ne_deystvuet");
  assert.equal(podkhodItog(m, kto, APPROACHES.find((x) => !a.da.includes(x.id) && !a.net.includes(x.id))!.id), "obychno");
});

// ---------- исход → состояние (раздел 10) ----------
test("исход: серебро — трата, большая трата и приход в монетах лора; хлеб и сено словами — запас на шаг", () => {
  const m = startMarka("ледоход"), M = B.marka, kh = m.khozyaystvo;
  let bylo = kh.serebro;
  pole(m, { serebro: -1 });
  assert.ok(bylo - kh.serebro >= M.trataOt && bylo - kh.serebro <= M.trataDo);
  bylo = kh.serebro; pole(m, { serebro: -2 });
  assert.ok(bylo - kh.serebro >= M.bolshayaTrataOt && bylo - kh.serebro <= M.bolshayaTrataDo);
  bylo = kh.serebro; pole(m, { serebro: 1 });
  assert.ok(kh.serebro > bylo);
  // казна в минус не уходит
  kh.serebro = 3;
  assert.match(pole(m, { serebro: -2 })[0], /казна пуста/);
  assert.equal(kh.serebro, 0);
  // трата того, кто казной не распоряжается, — из своего двора
  const muzhik = m.dvory[10].glava!;
  kh.serebro = 50;
  assert.deepEqual(pole(m, { serebro: -1 }, {}, { reshal: { kto: "chelovek", id: muzhik } }), ["4: трата — из своего двора"]);
  assert.equal(kh.serebro, 50);
  // хлеб: слово сдвигает запас на шаг; слово «о другом» запаса не трогает
  const khleb = kh.khleb, slovo = zapasSlovo(m, "khleb");
  pole(m, { khleb: "хлеба меньше" });
  assert.ok(kh.khleb < khleb && zapasSlovo(m, "khleb") >= slovo);
  const posle = kh.khleb;
  assert.deepEqual(pole(m, { khleb: "помол медленнее" }), ["26: хлеб: «помол медленнее»"]);
  assert.equal(kh.khleb, posle);
  const seno = kh.seno;
  pole(m, { seno: "сено будет" });
  assert.ok(kh.seno > seno);
  // «сено своё» — забрали силой: сено с нашего покоса вернулось, запас вверх (ответ автора на вопрос И37а, 4)
  const seno2 = kh.seno;
  assert.match(pole(m, { seno: "сено своё" })[0], /сено: «сено своё» — \+/);
  assert.ok(kh.seno > seno2);
  // «полоса не сеяна» — не сейчас, а отложенным исходом к жатве: нови меньше на шаг
  const khleb2 = kh.khleb;
  assert.deepEqual(pole(m, { khleb: "полоса не сеяна" }), ["21: отложено: полоса не сеяна: нови меньше — жатва"]);
  assert.equal(kh.khleb, khleb2);
  const otl = m.otlozheno.at(-1)!;
  assert.deepEqual([otl.s_kogda, otl.zapas], [{ god: 1, mesyats: GOD.indexOf("zhatva") + 1, dekada: 1, otrezok: 1 }, { chto: "khleb", v: -1, text: "полоса не сеяна: нови меньше" }]);
  assert.deepEqual(proveritOtlozhennoe(m, new Rng("рано"), () => {}), []);
  m.vremya = { ...otl.s_kogda };
  const [n] = proveritOtlozhennoe(m, new Rng("жатва"), () => {});
  assert.match(zapis(m, n).izmenilos[0].text, /хлеб: «полоса не сеяна: нови меньше» — −/);
  assert.ok(kh.khleb < khleb2 && !m.otlozheno.includes(otl));
});

test("исход «дворы»: уходит тот двор, что на роли; садится — новый двор на льготе, глава — человек на роли без двора", () => {
  const m = startMarka("ледоход"), bylo = zhilyeDvory(m).length, d = m.dvory.find((x) => x.derevnya === "verkhnyaya" && !m.sovet.some((s) => s.kto === x.glava))!, glava = d.glava!;
  assert.match(pole(m, { dvory: -1 }, { "хозяин": [glava] })[0], /двор ушёл/);
  assert.equal(zhilyeDvory(m).length, bylo - 1);
  assert.deepEqual([d.slovo, d.pust], ["ushyol", true]);
  for (const id of d.lyudi) assert.equal(chelovek(m, id).net?.chto, "ushyol");
  // двору набольшего уйти нельзя: на роли только совет — уходит тот, кто собирался
  const sobiralis = m.dvory.filter((x) => x.slovo === "sobiraetsya").length;
  pole(m, { dvory: -1 }, { "староста": [sovetnik(m, "starosta", "verkhnyaya")] }, { derevnya: "verkhnyaya" });
  assert.equal(m.dvory.filter((x) => x.slovo === "sobiraetsya").length, sobiralis - 1);
  // двор садится: глава — пришлый без двора, приведённый под карточку
  const dvorov = m.dvory.length, lyudey = Object.keys(m.lyudi).length;
  pole(m, { dvory: 2 }, {}, { derevnya: "nizhnyaya" });
  assert.equal(m.dvory.length, dvorov + 2);
  const novyy = m.dvory.at(-1)!;
  assert.deepEqual([novyy.derevnya, novyy.lgotaDo, novyy.slovo], ["nizhnyaya", m.vremya.god + B.marka.lgotaLet, "derzhitsya"]);
  assert.ok(Object.keys(m.lyudi).length > lyudey + 2 && chelovek(m, novyy.glava!).natura, "у главы нового двора натура развёрнута");
  assert.equal(zhilyeDvory(m).length, bylo - 2 + 2);
});

test("исход «отношения»: человеку — память поступка со ссылкой на журнал; о Сенешале — верность, о другом — отношения двоих; группе — доверие стороны мелким счётом", () => {
  const m = startMarka("ледоход"), starosta = sovetnik(m, "starosta", "nizhnyaya"), desyatnik = sovetnik(m, "desyatnik"), vernost = chelovek(m, starosta).vernost!;
  const { ctx, s } = ctxDlya(m, { "староста": [starosta], "десятник": [desyatnik] }, { derevnya: "nizhnyaya" });
  primenit(m, { otnosheniya: [{ kto: "{староста}", v: -1 }] }, ctx, s);
  assert.deepEqual(m.pamyat.map((p) => [p.u, p.kto, p.znak, p.s]), [[starosta, m.seneschal.kto, "obida", s]]);
  assert.ok(chelovek(m, starosta).vernost! < vernost, "обида на Сенешаля — верность вниз");
  // решал десятник — обида на него: отношения двоих вниз, верность Сенешалю прежняя
  const v2 = chelovek(m, starosta).vernost!;
  primenit(m, { otnosheniya: [{ kto: "{староста}", v: -1 }] }, { ...ctx, reshal: { kto: "chelovek", id: desyatnik } }, s);
  assert.equal(chelovek(m, starosta).vernost, v2);
  assert.equal(m.pamyat.at(-1)!.kto, desyatnik);
  // группа: «деревня» — доверие своей деревни; «соседи» — доверие соседей; не сторона — строка журнала
  assert.equal(m.storony.nizhnyaya, "ladyat");
  // доверие стороны — мелкий счёт под ступенью (35): ступень сдвигается после marka.doverieShagov исходов в одну сторону
  assert.equal(B.marka.doverieShagov, 2);
  assert.deepEqual(pole(m, { otnosheniya: [{ kto: "деревня", v: -1 }] }, {}, { derevnya: "nizhnyaya" }), ["14: нижняя деревня: доверие вниз: шаг 1 из 2 до ступени «терпят»"]);
  assert.deepEqual([m.storony.nizhnyaya, m.doverieSchyot.nizhnyaya], ["ladyat", -1]);
  assert.deepEqual(pole(m, { otnosheniya: [{ kto: "деревня", v: -1 }] }, {}, { derevnya: "nizhnyaya" }), ["14: нижняя деревня: доверие — «терпят»"]);
  assert.deepEqual([m.storony.nizhnyaya, m.doverieSchyot.nizhnyaya], ["terpyat", 0]);
  // шаг вверх и шаг вниз гасят друг друга
  pole(m, { otnosheniya: [{ kto: "верхние", v: 1 }] }); pole(m, { otnosheniya: [{ kto: "верхние", v: -1 }] });
  assert.deepEqual([m.storony.verkhnyaya, m.doverieSchyot.verkhnyaya], ["terpyat", 0]);
  assert.deepEqual(pole(m, { otnosheniya: [{ kto: "соседи", v: 1 }], doverie: 1 }), ["14: соседи: доверие вверх: шаг 1 из 2 до ступени «ладят»", "14: соседи: доверие — «ладят»"]);
  // исход называет ступень — сразу
  assert.deepEqual(pole(m, { doverieDo: "заодно" }), ["14: соседи: доверие — «заодно»"]);
  B.marka.doverieShagov = 1;
  assert.deepEqual(pole(m, { otnosheniya: [{ kto: "служилые", v: 1 }] }), ["14: служилые: доверие — «ладят»"]);
  assert.deepEqual(pole(m, { otnosheniya: [{ kto: "старики", v: -1 }] }), ["9: старики: в обиде"]);
  // храма-стороны пока нет: без жреца доверию двигаться некуда
  assert.equal(m.storony.khram, null);
  assert.deepEqual(pole(m, { otnosheniya: [{ kto: "храм", v: 1 }] }), ["9: храм: довольны"]);
  assert.equal(m.storony.khram, null);
  assert.deepEqual(ktoIz(m, "Сенешаль", ctx), [m.seneschal.kto]);
  assert.deepEqual(ktoIz(m, "десятник", { roli: {} }), [desyatnik]);
  // память напрямую: добро о Сенешале поднимает верность
  const do_ = chelovek(m, desyatnik).vernost!;
  zapomnit(m, desyatnik, m.seneschal.kto, "dobro", "выручил", s);
  assert.ok(chelovek(m, desyatnik).vernost! > do_);
});

test("исход: лихо копит шаги до порога; шкалы сил — повод под ступенью (расположение «вверх» — к «довольна»); место, укрытие, слава, слово Сенешаля", () => {
  const m = startMarka("ледоход"), M = B.marka;
  for (let i = 0; i < M.likhoPorog - 1; i++) pole(m, { likho: 1 });
  assert.equal(m.likho.stupen, 0);
  pole(m, { likho: 1 });
  assert.deepEqual([m.likho.stupen, m.likho.ochki], [1, 0]);
  assert.deepEqual([m.sily.svetlost.shkaly.raspolozhenie, m.sily.svetlost.shkaly.podozrenie], ["ждёт", "присматривается"]);
  // исход карточки — повод: ступень шкалы силы сдвигается, когда поводов в одну сторону набралось marka.silaPovodov (sily.md, 3.2; И37г4)
  const shag = { shkala: [{ sila: "svetlost" as const, scale: "raspolozhenie" as const, v: 1 as const }, { sila: "svetlost" as const, scale: "podozrenie" as const, v: 1 as const }] };
  for (let i = 0; i < M.silaPovodov - 1; i++) pole(m, shag);
  assert.deepEqual([m.sily.svetlost.shkaly.raspolozhenie, m.sily.svetlost.shkaly.podozrenie], ["ждёт", "присматривается"], "повод ещё не ступень");
  pole(m, shag);
  assert.deepEqual([m.sily.svetlost.shkaly.raspolozhenie, m.sily.svetlost.shkaly.podozrenie], ["довольна", "подозревает"]);
  for (let i = 0; i < M.silaPovodov; i++) pole(m, { shkala: [{ sila: "svetlost", scale: "raspolozhenie", v: 1 }] });
  assert.equal(m.sily.svetlost.shkaly.raspolozhenie, "довольна", "дальше края шкала не идёт");
  assert.equal(m.sily.svetlost.schyot?.raspolozhenie ?? 0, 0, "у края счёт не копится");
  pole(m, { mesto: { mesto: "korchma", v: 1 }, ukrytie: { derevnya: "verkhnyaya", v: 1 }, slava: { v: -1, slovo: "здесь не принимают" }, slovo: -1 });
  assert.deepEqual([m.mesta.korchma.stupen, m.kromka.ukrytie.verkhnyaya, m.slava.prinimayut, m.avtoritet], ["krepko", "tyn", -1, M.avtoritetStart - 1]);
  // авторитет держит потолок
  m.avtoritet = M.avtoritetPotolok;
  pole(m, { slovo: 1 });
  assert.equal(m.avtoritet, M.avtoritetPotolok);
});

test("исход «нить»: открывается у человека на роли, шагает на названную ступень, засыпает, шагает вниз", () => {
  const m = startMarka("ледоход"), kto = m.dvory[5].glava!, s = zapisat(m, { chto: { rod: "bez_kartochki", vid: "test" }, reshal: { kto: "nikto" }, vidimost: "skryto" });
  m.niti = m.niti.filter((n) => n.u !== kto);
  assert.match(dvinutNit(m, kto, { nit: "dengi" }, s), /открыта/);
  const nit = m.niti.find((n) => n.u === kto && n.nit === "dengi")!;
  assert.deepEqual([nit.stupen, nit.idyot, nit.otkuda], [0, true, { chto: "sobytie", s }]);
  dvinutNit(m, kto, { nit: "dengi", step: "первая кража" }, s);
  assert.equal(nit.stupen, 1);
  dvinutNit(m, kto, { nit: "dengi" }, s);
  assert.equal(nit.stupen, 2);
  dvinutNit(m, kto, { nit: "dengi", kak: "vniz" }, s);
  assert.equal(nit.stupen, 1);
  dvinutNit(m, kto, { nit: "dengi", kak: "spit" }, s);
  assert.equal(nit.idyot, false);
  // полем исхода — у главной роли
  pole(m, { nit: { nit: "azart" } }, {}, { glavnyy: kto });
  assert.ok(m.niti.some((n) => n.u === kto && n.nit === "azart"));
});

test("исход «жетон»: ложится на дорожку со сроком по слову; ход жетона — сорван, под угрозой, цел, закрыт", () => {
  const m = startMarka("ледоход");
  assert.match(pole(m, { zheton: "жрец к покосу" }, {}, { derevnya: "verkhnyaya" })[0], /лёг на дорожку: срок — межень/);
  const z = m.zhetony.at(-1)!;
  assert.deepEqual([z.vid, z.srok, z.komu, z.polozhil, z.sostoyanie], ["zhrets_k_pokosu", { god: 1, pora: "mezhen", kak: "k" }, { storona: "verkhnyaya" }, "igrok", "lezhit"]);
  assert.equal(zapis(m, z.otkuda).chto.rod, "bez_kartochki");
  const smotr = m.zhetony.find((x) => x.vid === "lyudi_k_smotru")!;
  pole(m, { zhetonHod: { zheton: "люди к смотру", chto: "tsel" } });
  assert.deepEqual([smotr.sostoyanie, smotr.prichina], ["lezhit", undefined]);
  // сорвано большое слово Сенешаля (33.1): авторитет −3, расположение воеводы вниз, недоимка в книгу; строка — в ведомость авторитета
  const sryv = pole(m, { zhetonHod: { zheton: "люди к смотру", chto: "sorvan" } }).join(" | ");
  assert.equal(smotr.sostoyanie, "sorvan");
  assert.match(sryv, /жетон «люди к смотру» сорван.*авторитет −3 — слово сорвано — «люди к смотру»: стало 7.*недоимка записана в книгу/);
  assert.deepEqual([m.avtoritet, m.vedomost!.at(-1)!.v], [B.marka.avtoritetStart - B.marka.avtSryvBolshoe, -B.marka.avtSryvBolshoe]);
  // сорван жетон стороне (35.2): срыв большого слова и «на два» двигают ступень доверия сразу, малое слово — шаг мелкого счёта
  assert.equal(m.storony.verkhnyaya, "terpyat");
  assert.match(pole(m, { zhetonHod: { zheton: "жрец к покосу", chto: "sorvan" } }).join(" | "), /сорван.*верхняя деревня: доверие — «косятся»/);
  assert.equal(m.storony.verkhnyaya, "kosyatsya");
  pole(m, { zheton: "конь соседу" });
  assert.match(pole(m, { zhetonHod: { zheton: "конь соседу", chto: "sorvan" } }).join(" | "), /соседи: доверие вниз: шаг 1 из 2/);
  assert.equal(m.storony.sosedi, "terpyat");
  assert.match(pole(m, { zhetonHod: { zheton: "люди к смотру", chto: "ugroza" } })[0], /на дорожке его нет/);
  // срок, чья пора в этом году уже прошла, — на будущий год
  m.vremya = { god: 1, mesyats: 8, dekada: 1, otrezok: 1 };
  pole(m, { zheton: "жрец к покосу" });
  assert.equal(m.zhetony.at(-1)!.srok.god, 2);
});

test("исход: человек — поправка весов со сроком, черта, уход; здоровье — ранен, слёг, погиб; достаток, тайна, рамка, спрятанное", () => {
  const m = startMarka("ледоход"), pisar = sovetnik(m, "pisar"), klyuchnik = sovetnik(m, "klyuchnik"), pom = seat(m, "pisar")!.pomoshchniki[0]!;
  const strakh = uderzhka(m, pisar, "strakh");
  pole(m, { chelovek: { kto: "писарь", chto: "vesy", hold: "strakh", v: 1 } }, { "писарь": [pisar] });
  assert.equal(uderzhka(m, pisar, "strakh"), strakh + 1);
  assert.deepEqual(m.popravki.at(-1)!.do, cherezMesyatsev(m.vremya, B.marka.popravkaMesyatsev));
  // слёг — на срок; погиб — место в совете берёт первый помощник
  pole(m, { zdorovye: { kto: "писарь", chto: "slyog" } }, { "писарь": [pisar] });
  assert.deepEqual(chelovek(m, pisar).slyogDo, cherezDekad(m.vremya, B.marka.slyogDekad));
  pole(m, { zdorovye: { kto: "писарь", chto: "pogib" } }, { "писарь": [pisar] });
  assert.equal(chelovek(m, pisar).net?.chto, "umer");
  assert.deepEqual([seat(m, "pisar")!.kto, seat(m, "pisar")!.pomoshchniki], [pom, [null, null]]);
  // ранен — черта здоровья; достаток двора — на ступень вниз
  const muzhik = m.dvory.find((d) => d.dostatok === "krepkiy" && !m.sovet.some((s) => s.kto === d.glava))!;
  pole(m, { zdorovye: { kto: "мужик", chto: "ranen", trait: "staraya_rana" }, dostatok: { kto: "мужик", v: -1 } }, { "мужик": [muzhik.glava!] });
  assert.ok(chelovek(m, muzhik.glava!).zdorovye.traits.includes("staraya_rana"));
  assert.equal(dvorById(m, muzhik.id).dostatok, "seredniy");
  // тайна Сенешаля и кто её знает; рамка — право и надзор
  pole(m, { tayna: { id: "lozh_v_otpiske", znaet: ["ключник"] }, ramka: { pravo: "vydacha", stupen: "vsyo" } }, { "ключник": [klyuchnik] });
  assert.deepEqual(m.tayny.find((t) => t.id === "lozh_v_otpiske")!.znayut, [m.seneschal.kto, klyuchnik]);
  assert.equal(m.ramka.prava.vydacha, "vsyo");
  pole(m, { ramka: { nadzor: { kto: "десятник", za: "ключник" } } }, { "ключник": [klyuchnik], "десятник": [sovetnik(m, "desyatnik")] });
  assert.deepEqual(m.ramka.nadzor.map((n) => n.za), [klyuchnik]);
  // спрятанное: запас по докладу меньше, чем по правде; пущено в паёк — хлеба меньше
  const khleb = m.khozyaystvo.khleb;
  pole(m, { spryatannoe: { kto: "ключник", chto: "rastyot" } }, { "ключник": [klyuchnik] });
  const spryatano = m.khozyaystvo.spryatano.find((x) => x.kem === klyuchnik)!;
  assert.ok(spryatano.skolko > 0 && m.khozyaystvo.khleb === khleb);
  pole(m, { spryatannoe: { kto: "ключник", chto: "v_payok" } }, { "ключник": [klyuchnik] });
  assert.equal(m.khozyaystvo.khleb, khleb - spryatano.skolko);
  assert.equal(m.khozyaystvo.spryatano.some((x) => x.kem === klyuchnik), false);
});

// ---------- отложенный исход (10.2) ----------
test("отложенный исход: запись с условием и сроком ждёт в описи; срок пришёл — кладёт событие без карточки со ссылкой на причину", () => {
  const m = startMarka("ледоход"), desyatnik = sovetnik(m, "desyatnik"), lovchiy = sovetnik(m, "lovchiy"), card = cardById("komu_kromka");
  // 64, вариант 4 «Пусть сговорятся сами»: по случаю — кромку взял десятник или ловчий
  const { ctx, s } = ctxDlya(m, { "десятник": [desyatnik], "ловчий": [lovchiy] }, { card });
  assert.match(otlozhit(m, card, 3, ctx, s)[0].text, /^отложено: возьмёт тот, кто сильнее/);
  assert.equal(m.otlozheno.length, 1);
  assert.deepEqual([m.otlozheno[0].card, m.otlozheno[0].variant, m.otlozheno[0].s], ["komu_kromka", 3, s]);
  const zapisi = proveritOtlozhennoe(m, new Rng("а"), () => undefined);
  assert.equal(zapisi.length, 1);
  const z = zapis(m, zapisi[0]);
  assert.deepEqual([z.chto, z.izZa, m.otlozheno.length], [{ rod: "bez_kartochki", vid: "otlozhennoe" }, [s], 0]);
  assert.match(z.text!, /кромку взял (десятник|ловчий)/);
  // у проигравшего — обида: её несёт запись отложенного
  assert.equal(m.pamyat.length, 1);
  assert.ok([desyatnik, lovchiy].includes(m.pamyat[0].u) && m.pamyat[0].s === z.n);
});

test("отложенный исход со сроком ждёт своей декады; условие, которое не сошлось до срока, гаснет", () => {
  const m = startMarka("ледоход");
  const sOtlozhennym = DECK.flatMap((c) => c.variants.map((v, i) => ({ c, i, d: v.outcome.otlozhen ?? [] }))).filter((x) => x.d.some((d) => d.srok === "через месяц" && !d.esli.length))[0];
  const { ctx, s } = ctxDlya(m, {}, { card: sOtlozhennym.c });
  otlozhit(m, sOtlozhennym.c, sOtlozhennym.i, ctx, s);
  const o = m.otlozheno.find((x) => sOtlozhennym.c.variants[x.variant].outcome.otlozhen![x.i].srok === "через месяц")!;
  assert.deepEqual(o.s_kogda, cherezDekad(m.vremya, 3));
  m.otlozheno = [o];
  assert.deepEqual(proveritOtlozhennoe(m, new Rng("а"), () => undefined), [], "срок ещё не пришёл");
  m.vremya = cherezDekad(m.vremya, 3);
  assert.equal(proveritOtlozhennoe(m, new Rng("а"), () => undefined).length, 1);
  // условие не сходится — запись ждёт до своего срока и гаснет без события
  const sUsloviem = DECK.flatMap((c) => c.variants.map((v, i) => ({ c, i, d: v.outcome.otlozhen ?? [] }))).filter((x) => x.d.length === 1 && x.d[0].esli.some((e) => !("ili" in e) && e.rod === "sila" && e.chto === "vskrylos" && !e.net))[0];
  const k2 = ctxDlya(m, {}, { card: sUsloviem.c });
  otlozhit(m, sUsloviem.c, sUsloviem.i, k2.ctx, k2.s);
  assert.equal(m.otlozheno.length, 1);
  assert.deepEqual(proveritOtlozhennoe(m, new Rng("а"), () => undefined), []);
  assert.equal(m.otlozheno.length, 1, "условие не сошлось — ждёт");
  m.vremya = cherezMesyatsev(m.vremya, B.marka.otlozhenoZhdyotMesyatsev + 1);
  assert.deepEqual(proveritOtlozhennoe(m, new Rng("а"), () => undefined), []);
  assert.equal(m.otlozheno.length, 0, "срок вышел — погасло");
});
