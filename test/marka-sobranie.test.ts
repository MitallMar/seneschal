// Собрание совета, рамка, жетоны и авторитет нового ядра — «месяц текстом», третий слой (задача И37в; docs/design/svyazi.md, разделы 22–26 и 31–34;
// docs/design/golosa.md, раздел 1; docs/design/srez.md, раздел 25): авторитет и его ведомость; примерка жетонов, срок, сдвиг, чужое слово; правка рамки,
// запрет, надзор, ослушание и что с ним делать; дело, пролежавшее на столе; слово советников из мешка голосов; спор и голоса; вопрос права; обмен
// со встречным; второй помощник; собрание в часах месяца, файл выборов и печать.
import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { BALANCE as B, resetBalance } from "../src/sim/balance";
import { cardById, cardDecider, type OutcomeFields } from "../src/data/deck";
import { flatConds } from "../src/data/conditions";
import { VOICE_FRAMES, VOICE_TOPICS, voiceTopic } from "../src/data/marka/voices";
import { Rng } from "../src/sim/rng";
import { startMarka } from "../src/sim/marka/start";
import { chelovek, cherezMesyatsev, paraKey, seat, type Marka, type PersonId, type Ref, type Zheton } from "../src/sim/marka/state";
import { byloRanshe, zapis, zapisat } from "../src/sim/marka/journal";
import { datChertu, gotovyatVSovet, portretOf, razvernut } from "../src/sim/marka/people";
import { primenit, zapomnit } from "../src/sim/marka/outcome";
import { platyozh, primerit, prognoz } from "../src/sim/marka/dokhod";
import { avtoritetHod, potratit, vedomostMesyatsa } from "../src/sim/marka/avtoritet";
import { estCemPlatit, mozhnoSdvinut, reshitDolzhnika, sdvinutZheton, srokVyshel, stykZhetonov } from "../src/sim/marka/zhetony";
import { METKA_OSLUSHALSYA, pravitRamku, reshitOslushnika, vskrytNarusheniya } from "../src/sim/marka/ramka";
import { otsenit, vybratPoVesam } from "../src/sim/marka/weigh";
import { postavit } from "../src/sim/marka/cast";
import { naRoli } from "../src/sim/marka/roles";
import { naStol, reshitBezSeneshalya, reshitSamo, sgnilo } from "../src/sim/marka/resolve";
import { dostavit, polozhit } from "../src/sim/marka/sledy";
import { ktoOChyom, otvetitNaVopros, priskazkaOf, replika, slovoSovetnikov, voprosyPrava } from "../src/sim/marka/sobranie";
import { pereshitSoshlis, reshitSpor, silaVSpore, sobratSpor, soshlis, tretiPuti, type Spor } from "../src/sim/marka/spor";
import { METKA_ZHRETS_SOYUZA, obmenVopros, obmenyat, storonaDela, zhretsPerestal } from "../src/sim/marka/obmen";
import { avtomat, gubitZheton, poedetZaZhretsom, sovetAvtomata, type Igrok } from "../src/sim/marka/player";
import { otsenkiSeneshalya } from "../src/sim/marka/resolve";
import { PRAVO2, RAZMETKA } from "../src/data/marka/razmetka";
import { PRAVA } from "../src/data/marka/ramka";
import { estZhrets, smotr, vekhi } from "../src/sim/marka/derive";
import { poFaylu, razobratVybory, variantPoSlovu } from "../src/sim/marka/choices";
import { provestiMesyats, provestiMesyatsy } from "../src/sim/marka/month";
import { mesyatsTekstom } from "../src/sim/marka/text";

afterEach(() => resetBalance());

const sov = (m: Marka, post: Parameters<typeof seat>[1], derevnya?: "nizhnyaya" | "verkhnyaya"): PersonId => seat(m, post, derevnya)!.kto!;
const pomnit = (m: Marka) => (u: PersonId, kto: PersonId, znak: "dobro" | "obida", chto: string, s: Ref): string => zapomnit(m, u, kto, znak, chto, s);
const pomnitSen = (m: Marka) => (u: PersonId, znak: "dobro" | "obida", chto: string, s: Ref): string => zapomnit(m, u, m.seneschal.kto, znak, chto, s);
const delo = (m: Marka): Ref => zapisat(m, { chto: { rod: "bez_kartochki", vid: "test" }, reshal: { kto: "nikto" }, vidimost: "skryto" });
const shag = (m: Marka) => ({ nMesyatsa: 1, ...m.vremya });
const zheton = (m: Marka, vid: Zheton["vid"]): Zheton => m.zhetony.find((z) => z.vid === vid)!;
const pole = (m: Marka, o: OutcomeFields, roli: Record<string, PersonId[]> = {}): string[] => {
  const s = zapisat(m, { chto: { rod: "bez_kartochki", vid: "test" }, reshal: { kto: "igrok" }, vidimost: "na_vidu" });
  return primenit(m, o, { card: cardById("kon_k_smotru"), roli, reshal: { kto: "igrok" }, rng: new Rng("тест") }, s).map((x) => x.text);
};
const igrok = (i = 0): Igrok => ({ name: "тест", zametki: [], plan: () => ({ dela: [] }), epizod: () => null, variant: () => ({ i }), proverit: () => [] });
const pamyat = (m: Marka, u: PersonId, znak: "dobro" | "obida"): number => m.pamyat.filter((x) => x.u === u && x.kto === m.seneschal.kto && x.znak === znak).length;

// ---------- авторитет (33) ----------
test("авторитет (33): прибавка и трата — строкой в ведомость; сверх потолка сгорает; нет авторитета — слово без веса", () => {
  const m = startMarka("ледоход");
  assert.deepEqual([m.avtoritet, m.vedomost], [B.marka.avtoritetStart, undefined]);
  assert.match(avtoritetHod(m, 2, "слово сдержано", 1).text, /авторитет \+2 — слово сдержано: стало 12/);
  assert.match(avtoritetHod(m, 5, "ещё слово").text, /стало 15; сверх потолка сгорело 2/);
  assert.deepEqual(m.vedomost!.map((x) => [x.v, x.sgorelo]), [[2, undefined], [3, 2]]);
  assert.deepEqual([potratit(m, 1, "наказ").khvatilo, m.avtoritet], [true, B.marka.avtoritetPotolok - 1]);
  m.avtoritet = 0;
  const bez = potratit(m, 1, "против совета");
  assert.deepEqual([bez.khvatilo, m.avtoritet, m.vedomost!.at(-1)!.bezVesa], [false, 0, true]);
  assert.match(bez.text, /слово без веса/);
  assert.equal(vedomostMesyatsa(m, 1, 1).length, 4);
  // слово Сенешаля в исходе карточки — тоже через ведомость
  pole(m, { slovo: 1 });
  assert.deepEqual([m.avtoritet, m.vedomost!.at(-1)!.v], [1, 1]);
});

// ---------- жетоны (32) ----------
test("жетон: примерка по состоянию — смотр, жрец, укрытие; уплата и руки — по прогнозу к сроку; слово карточки сильнее примерки", () => {
  const m = startMarka("ледоход"), smotr = zheton(m, "lyudi_k_smotru"), podat = zheton(m, "podat");
  // на старте конных один из двух — под угрозой; подать к торгу примеряется по прогнозу к сроку: запас сейчас плюс приход и минус расход месяцев до торга (И37г1)
  assert.deepEqual(primerit(m, smotr), { khvatit: false, prichina: "конных один из двух" });
  const kSroku = platyozh(m, podat, prognoz(m, { god: 1, mesyats: 7 }));
  assert.deepEqual(primerit(m, podat), kSroku >= 500 ? { khvatit: true } : { khvatit: false, prichina: `к сроку серебра и добра ${kSroku} мон. из 500` });
  assert.ok(kSroku > estCemPlatit(m), "к торгу придёт оброк, мыто, мёд и воск: прогноз больше того, что есть сейчас");
  // коня заняли у соседа — карточка сказала «цел»: смотр примет, хотя в книге служилых конный один
  pole(m, { zhetonHod: { zheton: "люди к смотру", chto: "tsel" } });
  assert.deepEqual([smotr.poKartochke, primerit(m, smotr), smotr.sostoyanie], ["tsel", { khvatit: true }, "lezhit"]);
  // жрец к покосу — состояние: жреца нет
  pole(m, { zheton: "жрец к покосу" });
  assert.deepEqual(primerit(m, m.zhetony.at(-1)!), { khvatit: false, prichina: "жреца в марке нет" });
  // месяц срока — прогнозу прибавить нечего: серебра и добра меньше урока
  m.vremya = { god: 1, mesyats: 7, dekada: 1, otrezok: 1 };
  m.khozyaystvo.serebro = 10; m.khozyaystvo.myod = 0; m.khozyaystvo.vosk = 0; m.khozyaystvo.shkury = 0;
  assert.equal(primerit(m, podat)!.prichina, "серебра и добра 10 мон. из 500");
  m.khozyaystvo.serebro = 600;
  assert.deepEqual(primerit(m, podat), { khvatit: true });
});

test("жетон на стыке декад: «под угрозой» с причиной — записью; вышел срок — закрыт или сорван; авторитет, доверие, слава, уплата", () => {
  // смотр — во второй декаде ледохода: конного нет — сорван; большое слово — авторитет −3, недоимка, расположение вниз, слава «слову не верь»
  const a = startMarka("ледоход"), smotr = zheton(a, "lyudi_k_smotru");
  smotr.sostoyanie = "lezhit"; delete smotr.prichina;
  const ugroza = stykZhetonov(a, new Rng("т"));
  assert.deepEqual([smotr.sostoyanie, ugroza.zapisi.length, srokVyshel(a, smotr)], ["ugroza", 1, false]);
  assert.match(zapis(a, ugroza.zapisi[0]).text!, /жетон «люди к смотру» под угрозой: конных один из двух/);
  assert.deepEqual(stykZhetonov(a, new Rng("т")).zapisi, [], "та же угроза второй раз не пишется");
  a.vremya.dekada = 2;
  const sryv = zapis(a, stykZhetonov(a, new Rng("т")).zapisi[0]);
  assert.deepEqual([smotr.sostoyanie, a.avtoritet, a.slava.slovo, a.sily.svetlost.dolgi.length], ["sorvan", B.marka.avtoritetStart - B.marka.avtSryvBolshoe, -1, 1]);
  assert.ok(sryv.metki.includes("удар по испытанию") && sryv.vidimost === "na_vidu");
  // конный нашёлся — закрыт в срок: +2 и слава «слово держит»
  const b = startMarka("ледоход"), peshiy = Object.values(b.lyudi).find((p) => p.sluzhba === "служилый" && !p.kon)!;
  peshiy.kon = true; b.vremya.dekada = 2;
  stykZhetonov(b, new Rng("т"));
  assert.deepEqual([zheton(b, "lyudi_k_smotru").sostoyanie, b.avtoritet, b.slava.slovo], ["zakryt", B.marka.avtoritetStart + B.marka.avtSlovoBolshoe, 1]);
  // подать к торгу — уплата: серебром, а чего не хватило — добром; урок уходит из казны
  const c = startMarka("ледоход"), podat = zheton(c, "podat"), urok = podat.nado!.monet;
  c.vremya = { god: 1, mesyats: 7, dekada: 3, otrezok: 3 };
  for (const z of c.zhetony) if (z !== podat) z.sostoyanie = "zakryt";
  c.khozyaystvo.serebro = urok - 20; c.khozyaystvo.myod = 100;
  const zakryt = zapis(c, stykZhetonov(c, new Rng("т")).zapisi[0]).izmenilos.map((x) => x.text).join(" | ");
  // добро идёт по цене, по которой его берут в уплату, — ниже торговой: на двадцать монет уходит девять пудов мёда, а не семь
  assert.match(zakryt, /жетон «подать» закрыт в срок: отдано серебром 480 мон\., мёд — 9 пуд\. на 20 мон\./);
  assert.deepEqual([podat.sostoyanie, c.khozyaystvo.serebro, c.khozyaystvo.myod < 100], ["zakryt", 0, true]);
  // закрыт исходом карточки раньше месяца срока — досрочно: ещё +1
  const d = startMarka("ледоход");
  pole(d, { zheton: "конь соседу" });
  assert.match(pole(d, { zhetonHod: { zheton: "конь соседу", chto: "zakryt" } }).join(" | "), /закрыт досрочно.*авторитет \+2/);
});

test("жетон: сдвинуть — один раз, до срока, просьбой: доверие стороны или расположение силы вниз; подать палате так не сдвигают", () => {
  const m = startMarka("ледоход");
  pole(m, { zheton: "конь соседу" });
  const kon = m.zhetony.at(-1)!, podat = zheton(m, "podat"), bylo = { ...kon.srok };
  assert.deepEqual([mozhnoSdvinut(m, kon), mozhnoSdvinut(m, podat)], [true, false]);
  const text = sdvinutZheton(m, kon).map((x) => x.text).join(" | ");
  assert.match(text, /сдвинут просьбой.*соседи: доверие вниз/);
  assert.deepEqual([kon.sostoyanie, kon.sdvigali, kon.srok.pora !== bylo.pora, mozhnoSdvinut(m, kon)], ["sdvinut", true, true, false]);
  // сдвинутый жетон — всё ещё на дорожке: примерка и срок идут дальше
  assert.ok(m.zhetony.filter((z) => z.sostoyanie === "sdvinut").length === 1);
});

test("чужое слово Сенешалю (32.4): его закрывает или срывает должник; авторитета не трогает; простить или взыскать — в славу марки", () => {
  const m = startMarka("ледоход"), dolzhnik = sov(m, "starosta", "nizhnyaya");
  const s = zapisat(m, { chto: { rod: "bez_kartochki", vid: "test" }, reshal: { kto: "igrok" }, vidimost: "na_vidu" });
  primenit(m, { zheton: "условие просителю" }, { card: cardById("prosit"), roli: {}, reshal: { kto: "igrok" }, glavnyy: dolzhnik, rng: new Rng("т") }, s);
  const z = m.zhetony.at(-1)!;
  assert.deepEqual([z.slovo, z.dolzhnik, primerit(m, z)], ["chuzhoe", dolzhnik, null]);
  m.vremya = { god: z.srok.god, mesyats: 12, dekada: 3, otrezok: 3 };
  for (const x of m.zhetony) if (x !== z) x.sostoyanie = "zakryt";
  B.marka.chuzhoeSlovo = 0;
  const avt = m.avtoritet, r = stykZhetonov(m, new Rng("т"));
  assert.deepEqual([z.sostoyanie, r.dolzhniki, m.avtoritet], ["sorvan", [z], avt]);
  const n = reshitDolzhnika(m, z, "prostit", pomnitSen(m));
  assert.match(zapis(m, n).text!, /Сенешаль простил/);
  assert.deepEqual([pamyat(m, dolzhnik, "dobro"), m.slava.prinimayut], [1, 1]);
  reshitDolzhnika(m, z, "vzyskat", pomnitSen(m));
  assert.deepEqual([pamyat(m, dolzhnik, "obida"), m.slava.pravda], [1, 1]);
});

// ---------- рамка (25) ----------
test("рамка на собрании: наказ — за авторитет, один на советника; надзор — до двух и обида; милость — не челяди; права — добро и обида по натуре", () => {
  const m = startMarka("ледоход"), klyuch = sov(m, "klyuchnik"), pisar = sov(m, "pisar"), des = sov(m, "desyatnik"), lov = sov(m, "lovchiy"), zametki: string[] = [];
  const n = pravitRamku(m, { nakazy: [{ komu: klyuch, nakaz: "berech_khleb" }], nadzor: [{ kto: pisar, za: klyuch }], kStolu: [lov] }, pomnit(m), zametki)!;
  assert.deepEqual([m.ramka.nakazy.map((x) => [x.komu, x.nakaz]), m.avtoritet], [[[klyuch, "berech_khleb"]], B.marka.avtoritetStart - B.marka.avtNakaz]);
  assert.deepEqual([m.ramka.nadzor.map((x) => [x.kto, x.za]), pamyat(m, klyuch, "obida"), m.ramka.uStola, pamyat(m, lov, "dobro")], [[[pisar, klyuch]], 1, [lov], 1]);
  assert.match(zapis(m, n).text!, /рамка — наказ: .* — «беречь хлеб до нови»; надзор: .*; милость: /);
  assert.ok(zapis(m, n).vidimost === "na_vidu" && zapis(m, n).metki.includes("милость"));
  // у позванного верность крепче, пока он у стола; отставили — поправка ушла, обида осталась
  assert.equal(m.popravki.filter((x) => x.u === lov && x.chto === "vernost").length, 1);
  pravitRamku(m, { otStola: [lov] }, pomnit(m), zametki);
  assert.deepEqual([m.ramka.uStola, m.popravki.filter((x) => x.u === lov).length, pamyat(m, lov, "obida")], [[], 0, 1]);
  // тот же наказ второй раз не стоит ничего; снять — даром; нет авторитета — наказ не встал
  const avt = m.avtoritet;
  pravitRamku(m, { nakazy: [{ komu: klyuch, nakaz: "berech_khleb" }] }, pomnit(m), zametki);
  pravitRamku(m, { nakazy: [{ komu: klyuch, nakaz: null }] }, pomnit(m), zametki);
  assert.deepEqual([m.avtoritet, m.ramka.nakazy], [avt, []]);
  m.avtoritet = 0;
  pravitRamku(m, { nakazy: [{ komu: des, nakaz: "zverya_bit" }] }, pomnit(m), zametki);
  assert.ok(m.ramka.nakazy.length === 0 && zametki.some((x) => /авторитета нет/.test(x)));
  // надзоров — не больше двух; челядь к столу не зовут
  const chelyad = Object.values(m.lyudi).find((p) => p.gde === "zamok" && p.sluzhba === "истопник")!.id;
  pravitRamku(m, { nadzor: [{ kto: klyuch, za: pisar }, { kto: des, za: lov }], kStolu: [chelyad] }, pomnit(m), zametki);
  assert.deepEqual([m.ramka.nadzor.length, m.ramka.uStola], [B.marka.nadzorDo, []]);
  assert.ok(zametki.some((x) => /челядь, к столу не зовут/.test(x)) && zametki.some((x) => /надзоров разом/.test(x)));
  // права: правка авторитета не стоит; забрать — в журнал, со старой и новой ступенью
  const p = pravitRamku(m, { prava: { ryady: "vsyo" } }, pomnit(m), zametki)!;
  assert.equal(m.ramka.prava.ryady, "vsyo");
  assert.match(zapis(m, p).text!, /право «ряды и сделки.*» — «всё ко мне» \(было «сам»\)/);
  assert.equal(pravitRamku(m, {}, pomnit(m), zametki), null);
});

test("запрет и надзор в деле: «не делай» держит вариант правилом; тот, кто смотрит за человеком, несёт следы о нём в свой доклад", () => {
  const m = startMarka("ледоход"), klyuch = sov(m, "klyuchnik"), pisar = sov(m, "pisar"), card = cardById("payok_chelyadi");
  const bez = otsenit(m, klyuch, card)[0].tyaga;
  m.ramka.zaprety = [{ kto: klyuch, card: card.id, variant: 0, s: 1 }];
  const o = otsenit(m, klyuch, card)[0];
  assert.ok(o.tyaga < bez && o.giri.some((g) => g.chto === "держит правило: запрет Сенешаля"));
  assert.equal(otsenit(m, pisar, card)[0].giri.some((g) => g.chto.includes("запрет")), false, "запрет — только тому, кому сказан");
  // надзор: след канала «доклад» о ключнице ложится у писаря
  B.marka.sledDoklad = 1; B.marka.sledTen = 0;
  m.ramka.nadzor = [{ kto: pisar, za: klyuch, s: 1 }];
  const sled = polozhit(m, { zapis: delo(m), kanal: "doklad", yasnost: "zametno", text: "мешков меньше", istochnik: "kartochka", o: klyuch, lyudi: [klyuch], naverno: true });
  assert.equal(sled.nositel.kto, pisar);
});

// «Ряд на подпись» — только после скупщика (ответ автора по сверке И37д, 4): в 76 писарь согласился наполовину и несёт ряд Сенешалю.
const skupshchikByl = (m: Marka): Ref => {
  const c = cardById("skupshchik_nochuet_u"), pisar = seat(m, "pisar")!.kto!;
  return zapisat(m, { chto: { rod: "kartochka", card: c.id, n: c.n }, kto: { "писарь": [pisar] }, reshal: { kto: "chelovek", id: pisar }, vidimost: "skryto", vybor: { variant: c.variants[1].text, i: 1, giri: [] } });
};
test("мёд (И37е): ряд на подпись — только после скупщика; ряд — дело крупное: при «крупное — ко мне» ждёт стола; слов Сенешаля писарь не говорит", () => {
  const m = startMarka("ледоход"), pisar = sov(m, "pisar"), ryad = cardById("ryad_na_podpis");
  assert.ok("net" in postavit(m, ryad, new Rng("ряд"), 1, { bezMesyatsev: true }), "скупщика не было — ряда нет");
  skupshchikByl(m);
  const r = postavit(m, ryad, new Rng("ряд"), 1, { bezMesyatsev: true });
  assert.ok("ev" in r);
  // право «сам» — писарь решает ряд сам, и не вариантом, который говорит Сенешаль: «Пообещать долю с разницы» — разговор с ним самим
  B.marka.oslushaniePorog = 99;
  const dolya = ryad.variants.findIndex((x) => x.tolkoSeneshal);
  assert.equal(ryad.variants[dolya].text, "Пообещать долю с разницы");
  for (let i = 0; i < 40; i++) assert.notEqual(vybratPoVesam(m, pisar, ryad, new Rng(`писарь/${i}`), { card: ryad, roli: r.ev.roli }, 5).vybor.i, dolya);
  assert.equal(reshitSamo(m, { ...r.ev, n: 1 }, false).itog, "sami");
  // «крупное — ко мне»: какой бы вариант писарь ни выбрал, ряд ложится на стол и ждёт Сенешаля
  m.ramka.prava.ryady = "krupnoe";
  const naStole = reshitSamo(m, { ...r.ev, n: 2 }, false);
  assert.deepEqual([naStole.itog, m.stol.at(-1)!.card, m.stol.at(-1)!.zhdyot, m.stol.at(-1)!.prinyos], ["na_stol", "ryad_na_podpis", true, pisar]);
});

test("ослушание (25.1): желание перевесило «правило» — советник решает сам и прячет; вскрылось — запись, при людях — удар по слову; что с ним делать", () => {
  const m = startMarka("ледоход"), pisar = sov(m, "pisar");
  skupshchikByl(m);
  const r = postavit(m, cardById("ryad_na_podpis"), new Rng("ryad_na_podpis"), 1, { bezMesyatsev: true });
  assert.ok("ev" in r, "ряд на подпись ложится");
  m.ramka.prava.ryady = "vsyo";
  // по праву «всё ко мне» писарь несёт ряд на стол
  B.marka.oslushaniePorog = 99;
  const poPravu = reshitSamo(m, { ...r.ev, n: 1 }, false);
  assert.deepEqual([poPravu.itog, m.stol.at(-1)!.prinyos], ["na_stol", pisar]);
  // желание сильнее правила — решил сам, запись скрыта и помечена
  B.marka.oslushaniePorog = -99;
  const mimo = reshitSamo(m, { ...r.ev, n: 2 }, false), z = zapis(m, mimo.zapis);
  assert.deepEqual([mimo.itog, z.vidimost, z.metki.includes(METKA_OSLUSHALSYA), z.reshal], ["sami", "skryto", true, { kto: "chelovek", id: pisar }]);
  assert.match(z.text!, /мимо стола/);
  assert.deepEqual(vskrytNarusheniya(m, pomnit(m)), [], "пока следа нет — не вскрылось");
  // ясный след молвой — вскрылось при людях: авторитет −1
  B.marka.sledMolva = 1; B.marka.sledTen = 0;
  dostavit(m, polozhit(m, { zapis: mimo.zapis, kanal: "molva", yasnost: "yasno", text: "ряд подписан без Сенешаля", istochnik: "kartochka", o: pisar, mesto: "zamok", naverno: true, rovno: true }));
  const avt = m.avtoritet, [v] = vskrytNarusheniya(m, pomnit(m));
  assert.deepEqual([v.kto, v.chto, v.priLyudyakh, m.avtoritet, vskrytNarusheniya(m, pomnit(m))], [pisar, "oslushalsya", true, avt - B.marka.avtOslushalsya, []]);
  assert.match(zapis(m, v.s).text!, /вскрылось: писарь .* мимо стола Сенешаля, и об этом говорят/);
  // забрать право — «всё ко мне»; выговор — правило держит крепче; простить — помнит добро
  m.ramka.prava.ryady = "sam";
  reshitOslushnika(m, v, "pravo", pomnit(m));
  assert.deepEqual([m.ramka.prava.ryady, pamyat(m, pisar, "obida")], ["vsyo", 1]);
  reshitOslushnika(m, v, "vygovor", pomnit(m));
  assert.ok(m.popravki.some((x) => x.u === pisar && x.chto === "pravilo" && x.v === 1));
  reshitOslushnika(m, v, "prostit", pomnit(m));
  assert.equal(pamyat(m, pisar, "dobro"), 1);
});

// ---------- очередь стола (26) ----------
test("очередь стола (26): дело ждёт срок; пролежало дольше — решается само, принёсший помнит «Сенешаль не принял»; спор-пересечение ждёт собрания", () => {
  const m = startMarka("ледоход"), pisar = sov(m, "pisar");
  skupshchikByl(m);
  const r = postavit(m, cardById("ryad_na_podpis"), new Rng("ryad_na_podpis"), 1, { bezMesyatsev: true });
  assert.ok("ev" in r);
  naStol(m, r.ev, "pravo", "несёт на стол", undefined, [], pisar);
  const d = m.stol.at(-1)!;
  assert.deepEqual([d.do, d.prinyos, d.naSobranie], [cherezMesyatsev(m.vremya, B.marka.stolSrokMesyatsev), pisar, undefined]);
  assert.deepEqual(sgnilo(m, pomnitSen(m)), [], "срок не вышел — лежит");
  m.vremya = cherezMesyatsev(m.vremya, B.marka.stolSrokMesyatsev);
  const [n] = sgnilo(m, pomnitSen(m)), z = zapis(m, n);
  assert.deepEqual([m.stol.length, z.metki.includes("Сенешаль не принял"), z.vidimost, pamyat(m, pisar, "obida")], [0, true, "na_vidu", 1]);
  assert.match(z.text!, /дело пролежало на столе дольше срока/);
  // спор участников — на собрание совета: в очереди он помечен
  const spor = postavit(m, cardById("kon_k_smotru"), new Rng("конь"), 2);
  assert.ok("ev" in spor);
  naStol(m, spor.ev, "spor", "не сошлись");
  naStol(m, spor.ev, "okno", "ждёт");
  assert.deepEqual(m.stol.map((x) => x.naSobranie), [true, undefined]);
});

// ---------- слово советников (22–23; golosa.md, 1) ----------
test("слово советников: у каждого одна реплика — о самой тяжёлой теме его сферы; говорит первый по сфере; реплика — запись «на виду» и анонс", () => {
  const m = startMarka("ледоход"), kto = ktoOChyom(m);
  // на старте ледохода созрели: конных меньше, срок жетона, зверь у сёл, хлеб впритык, сено кончается
  assert.deepEqual(kto.map((x) => [x.t.id, x.s.post]), [
    ["konnykh_menshe", "desyatnik"], ["srok_zhetona", "pisar"], ["zver_u_syol", "lovchiy"], ["khleb_vprityk", "klyuchnik"], ["seno_konchaetsya", "starosta"], ["znamenie", "starosta"],
  ]);
  assert.equal(new Set(kto.map((x) => x.s.kto)).size, kto.length, "у советника одна реплика");
  for (const x of kto) assert.ok(VOICE_TOPICS.find((t) => t.id === x.t.id)!.sfera.includes(x.s.post));
  // слёг — за него говорит помощник; нет и помощника — тема идёт следующему по сфере
  const lov = sov(m, "lovchiy"), pom = seat(m, "lovchiy")!.pomoshchniki[0]!;
  chelovek(m, lov).slyogDo = cherezMesyatsev(m.vremya, 1);
  assert.equal(ktoOChyom(m).find((x) => x.t.id === "zver_u_syol")!.govorit, pom);
  delete chelovek(m, lov).slyogDo;
  const repliki = slovoSovetnikov(m);
  for (const r of repliki) {
    const z = zapis(m, r.zapis);
    assert.deepEqual([z.vidimost, z.reshal.kto, z.metki.slice(0, 2)], ["na_vidu", "nikto", ["собрание", r.tema]]);
    assert.ok(z.text!.includes(`«${r.text}»`) && /[.!?»]$/.test(r.text) && !/[{}[\]|]/.test(r.text), `в реплике не осталось слотов и пар рода: ${r.text}`);
  }
  // реплика — анонс: о чём сказали, созреет в месяце — карточка позвана записью реплики
  const oKhlebe = repliki.find((r) => r.tema === "khleb_vprityk")!;
  assert.ok(m.ritm.zhdut.some((x) => x.card === "payok_chelyadi" && x.s === oKhlebe.zapis));
});

test("реплика: позиция — по карточке-анонсу; слоты и род говорящего; рамка — по ручке, не два собрания подряд; вставка пристрастия; присказка", () => {
  const m = startMarka("ледоход"), mesto = seat(m, "klyuchnik")!, klyuch = mesto.kto!, khleb = voiceTopic("khleb_vprityk");
  // ключница решает «Паёк челяди» сама — предлагает свой вариант: строка — того варианта, что она выбрала бы
  B.marka.golosRamka = 0;
  // первое крупное дело своего рода (И37в4): рамка по выдаче ей ещё не отвечала — спрашивает, как Сенешаль на такое смотрит; ответ закрывает повод по роду
  const cherty = razvernut(m, klyuch).traits, shapka = cherty.findIndex((x) => x.id === "shapku_ne_lomaet");
  if (shapka >= 0) cherty.splice(shapka, 1);
  razvernut(m, klyuch).signs.smelost = 0;
  const pervoe = replika(m, khleb, mesto, klyuch);
  assert.deepEqual([pervoe.poz, pervoe.povod, pervoe.pravo, pervoe.card], ["prosit", "pervoe", "vydacha", "payok_chelyadi"]);
  // наказ, что говорит об этом варианте, — тоже ответ рамки
  m.ramka.nakazy.push({ komu: klyuch, nakaz: "berech_khleb", s: 1 });
  assert.equal(replika(m, khleb, mesto, klyuch).poz, cardById("payok_chelyadi").variants[pervoe.variant!].words.includes("основа") ? "predlagaet" : "prosit");
  m.ramka.nakazy = [];
  otvetitNaVopros(m, { kto: klyuch, card: cardById(pervoe.card!), variant: pervoe.variant!, pravo: { id: "vydacha", name: "выдача из запаса", chyo: ["klyuchnik"], chyoText: "ключник" } as never, otsenki: [], povod: "pervoe" }, "pokazhi");
  assert.match(m.zhurnal.at(-1)!.text!, /первое такое дело: как Сенешаль смотрит на «выдача из запаса»/);
  assert.deepEqual(m.ramka.otvetila!.map((x) => [x.pravo, x.kto]), [["vydacha", klyuch]]);
  m.zhurnal.pop(); m.ramka.prava.vydacha = "sam";
  const bez = replika(m, khleb, mesto, klyuch), card = cardById("payok_chelyadi");
  assert.deepEqual([bez.poz, bez.card, bez.ramka, bez.vstavka, bez.pravo], ["predlagaet", card.id, undefined, undefined, undefined]);
  assert.ok(khleb.stroki.predlagaet.some((l) => bez.text.startsWith(l.text.slice(0, 12))), bez.text);
  // право «всё ко мне» — вариант писаря по делу стола выходит за его право: просит, и это вопрос права
  const pisarMesto = seat(m, "pisar")!, torg = voiceTopic("torg_skupshchik");
  // сговор со скупщиком трогает продажу запаса — право ключника: писарь спрашивает и при «как повелось» (И37в2)
  const chuzhoe = replika(m, torg, pisarMesto, pisarMesto.kto!);
  assert.deepEqual([chuzhoe.poz, chuzhoe.povod, chuzhoe.pravo, chuzhoe.card], ["prosit", "chuzhoe", "prodazha", "skupshchik_nochuet_u"]);
  // на вопрос ответили — о том же деле он снова не спрашивает, пока ответ свеж; следующая карточка темы — по праву «всё ко мне»
  otvetitNaVopros(m, { kto: pisarMesto.kto!, card: cardById(chuzhoe.card!), variant: chuzhoe.variant!, pravo: { id: "prodazha", name: "продажа", chyo: ["klyuchnik"], chyoText: "ключник" } as never, otsenki: [], povod: "chuzhoe" }, "delay");
  assert.match(m.zhurnal.at(-1)!.text!, /задевает право «продажа» \(ключник\)/);
  m.ramka.prava.ryady = "vsyo";
  const prosit = replika(m, torg, pisarMesto, pisarMesto.kto!);
  assert.deepEqual([prosit.poz, prosit.povod, prosit.pravo, torg.anons.includes(prosit.card!), voprosyPrava([{ ...prosit, zapis: 1 }]).length], ["prosit", "za_pravom", "ryady", true, 1]);
  assert.ok(!/\[|\|/.test(prosit.text), "род говорящего подставлен");
  m.ramka.prava.ryady = "sam";
  // рамка — зачин или концовка одного из двух сильнейших полюсов; ту же рамку два собрания подряд не говорят
  B.marka.golosRamka = 1; B.marka.golosObe = 0;
  const a = replika(m, khleb, mesto, klyuch), b = replika(m, khleb, mesto, klyuch);
  assert.ok(a.ramka && b.ramka && a.text !== bez.text);
  const ramkiPolyusa = VOICE_FRAMES.find((x) => x.pole === a.ramka!.pole)!.ramki.map((x) => x.text.replace(/\[([^\]|]+)\|[^\]]+\]/g, "$1").replace(/^…\s*/, "").slice(0, 8));
  assert.ok(ramkiPolyusa.some((x) => a.text.includes(x) || a.text.replace(/а/g, "").includes(x)) || a.text.length > bez.text.length);
  assert.notEqual(a.text, b.text, "рамка второй раз подряд — другая");
  // любимая присказка — одна на человека, по его зерну: та же при каждом вызове
  const lyubimaya = priskazkaOf(m, klyuch)!;
  assert.deepEqual([priskazkaOf(m, klyuch), chelovek(m, klyuch).priskazka], [lyubimaya, lyubimaya]);
  assert.ok(VOICE_FRAMES.find((x) => x.pole === lyubimaya.pole)!.ramki.some((x) => x.text === lyubimaya.text));
  // пристрастие тронуло тему — вставка встаёт концовкой вместо рамки: «сгущает» тревожится о беде
  const st = seat(m, "starosta", "nizhnyaya")!, n = razvernut(m, st.kto!);
  n.traits = []; n.signs = Object.fromEntries(Object.keys(n.signs).map((k) => [k, k === "smelost" ? -4 : 0])) as typeof n.signs;
  assert.equal(portretOf(m, st.kto!).voice.bias, "sgushchaet");
  const sgushchaet = replika(m, voiceTopic("sev_na_nosu"), st, st.kto!);
  assert.deepEqual([sgushchaet.poz, sgushchaet.vstavka], ["trevozhitsya", undefined], "сев — не беда: сгущать нечего");
  const oZvere = replika(m, voiceTopic("zver_u_syol"), { ...st, post: "starosta" }, st.kto!);
  assert.ok(oZvere.poz !== "uspokaivaet" && (oZvere.vstavka === "sgushchaet" || !!oZvere.card), `${oZvere.poz}: ${oZvere.text}`);
});

// ---------- спор (24) ----------
// Спор «Конь к смотру» с названными вариантами участников: десятник — за вариант a, староста — за вариант b.
function spor(m: Marka, a: number, b: number): Spor {
  const r = postavit(m, cardById("kon_k_smotru"), new Rng("конь"), 1);
  if (!("ev" in r)) throw new Error("«Конь к смотру» не легла");
  const s = sobratSpor(m, r.ev)!, otsenki = (id: PersonId) => otsenit(m, id, r.ev.card);
  s.storony[0].o = otsenki(s.storony[0].kto)[a]; s.storony[1].o = otsenki(s.storony[1].kto)[b]; s.golosa = [];
  return s;
}
test("спор на собрании: участники называют варианты с гирями; рассудить — выигравший помнит добро, проигравший уязвлён при всех; третий путь — бесплатно", () => {
  const m = startMarka("ледоход"), s = spor(m, 0, 3), [des, st] = s.storony.map((x) => x.kto);
  assert.deepEqual([des, s.storony.every((x) => x.giri.length <= 2), tretiPuti(s)], [sov(m, "desyatnik"), true, [1, 2]]);
  const avt = m.avtoritet, itog = reshitSpor(m, s, { kak: "rassudit", za: des }, igrok(), shag(m)), z = zapis(m, itog.zapis);
  // голоса поровну — суд, а не приказ: бесплатно
  assert.deepEqual([itog.za, itog.protiv, itog.protivSoveta, m.avtoritet, z.reshal.kto, z.vidimost, z.vybor!.i], [1, 1, false, avt, "igrok", "na_vidu", 0]);
  assert.match(z.text!, /на собрании: рассудил — прав десятник/);
  assert.deepEqual([pamyat(m, des, "dobro"), pamyat(m, st, "obida")], [1, 1]);
  // запись «проиграл спор при всех»: по ней 147 и 67 находят проигравшего
  const proigral = m.zhurnal.find((x) => x.chto.rod === "bez_kartochki" && x.chto.vid === "spor_proigran")!;
  assert.deepEqual([proigral.reshal, proigral.kto["соперник"], proigral.metki.length], [{ kto: "chelovek", id: st }, [des], 2]);
  // мерин старосты — в описи: жетон «люди к смотру» примеряет его сам, слова карточки о жетоне нет (И37в2)
  assert.deepEqual([zheton(m, "lyudi_k_smotru").poKartochke, m.khozyaystvo.koniKSmotru!.map((x) => [x.chto, x.v]), primerit(m, zheton(m, "lyudi_k_smotru"))], [undefined, [["мерин старосты", 1]], { khvatit: true }]);
  // третий путь: ни один не продавлен, авторитет цел
  const m2 = startMarka("ледоход"), s2 = spor(m2, 0, 3), t = reshitSpor(m2, s2, { kak: "tretiy", i: 1 }, igrok(), shag(m2));
  assert.deepEqual([t.protivSoveta, t.prodavleny, m2.avtoritet, zapis(m2, t.zapis).vybor!.i, m2.zhurnal.some((x) => x.chto.rod === "bez_kartochki" && x.chto.vid === "spor_proigran")], [false, [], B.marka.avtoritetStart, 1, false]);
  assert.ok(m2.zhetony.some((x) => x.vid === "podmoga_sosedu"), "занял коня у соседа — встречный жетон");
});

test("против совета (24.2): за решение голосов меньше, чем против, — 1 авторитета; авторитета нет — слово без веса, продавлены все; гордый — «Продавили»", () => {
  const m = startMarka("ледоход"), s = spor(m, 0, 3), [des, st] = s.storony.map((x) => x.kto), golos = sov(m, "klyuchnik");
  s.golosa = [{ kto: golos, za: st }];
  const itog = reshitSpor(m, s, { kak: "rassudit", za: des }, igrok(), shag(m));
  assert.deepEqual([itog.za, itog.protiv, itog.protivSoveta, itog.bezVesa, m.avtoritet], [1, 2, true, false, B.marka.avtoritetStart - B.marka.avtProtivSoveta]);
  assert.ok(zapis(m, itog.zapis).metki.includes("против совета"));
  // авторитета нет: приказ без веса — проигравший встаёт на «Продавили», каков бы ни был нрав
  const m2 = startMarka("ледоход"), s2 = spor(m2, 0, 3), st2 = s2.storony[1].kto;
  s2.golosa = [{ kto: sov(m2, "klyuchnik"), za: st2 }]; m2.avtoritet = 0;
  const bez = reshitSpor(m2, s2, { kak: "rassudit", za: s2.storony[0].kto }, igrok(), shag(m2));
  assert.deepEqual([bez.bezVesa, bez.prodavleny], [true, [st2]]);
  assert.ok(m2.niti.some((n) => n.u === st2 && n.nit === "sabotazh" && n.idyot));
  // нрав: гордый проигравший встаёт на «Продавили» и при обычном суде; смирный — нет
  const m3 = startMarka("ледоход"), s3 = spor(m3, 0, 3), st3 = s3.storony[1].kto, n3 = razvernut(m3, st3);
  n3.signs = { ...n3.signs, gordost: 4, chestolyubie: 0, terpenie: 0 };
  assert.deepEqual(reshitSpor(m3, s3, { kak: "rassudit", za: s3.storony[0].kto }, igrok(), shag(m3)).prodavleny, [st3]);
  const m4 = startMarka("ледоход"), s4 = spor(m4, 0, 3), n4 = razvernut(m4, s4.storony[1].kto);
  n4.signs = { ...n4.signs, gordost: 0, chestolyubie: 0, terpenie: 0 };
  assert.deepEqual(reshitSpor(m4, s4, { kak: "rassudit", za: s4.storony[0].kto }, igrok(), shag(m4)).prodavleny, []);
});

test("спор: «пусть сговорятся сами» — ладят: договорились, иначе продавил сильный; отложить — на стол, уже не на собрание; сила в споре; голоса по памяти", () => {
  // ладят — договариваются о лучшем для обоих; запись скрыта: итог дойдёт докладом
  const m = startMarka("ледоход"), s = spor(m, 0, 3), [des, st] = s.storony.map((x) => x.kto);
  m.otnosheniya[paraKey(des, st)] = B.marka.sporLadyat;
  const lad = reshitSpor(m, s, { kak: "sami" }, igrok(), shag(m)), z = zapis(m, lad.zapis);
  assert.match(lad.text, /ладят — договорились/);
  assert.deepEqual([z.vidimost, z.reshal.kto, lad.protivSoveta], ["skryto", "chelovek", false]);
  // не ладят — продавил тот, кто сильнее в споре; проигравший помнит обиду победителю
  const m2 = startMarka("ледоход"), s2 = spor(m2, 0, 3), [d2, st2] = s2.storony.map((x) => x.kto);
  m2.otnosheniya[paraKey(d2, st2)] = 0;
  B.marka.sporSilaGlavnyy = 9; m2.ramka.zaGlavnogo = st2;
  assert.ok(silaVSpore(m2, st2) > silaVSpore(m2, d2));
  const prod = reshitSpor(m2, s2, { kak: "sami" }, igrok(), shag(m2));
  assert.match(prod.text, /продавил/);
  assert.deepEqual([zapis(m2, prod.zapis).reshal, zapis(m2, prod.zapis).vybor!.i, m2.pamyat.some((x) => x.u === d2 && x.kto === st2 && x.znak === "obida")], [{ kto: "chelovek", id: st2 }, 3, true]);
  // манера черты: «хоть кол на голове теши» в споре не уступает
  const bylo = silaVSpore(m2, d2);
  datChertu(m2, d2, "khot_kol_teshi");
  assert.ok(silaVSpore(m2, d2) >= bylo + B.marka.sporSilaManera - 1);
  // отложить: дело лежит в очереди стола и на собрание второй раз не выносится
  const m3 = startMarka("ледоход"), s3 = spor(m3, 0, 3), otl = reshitSpor(m3, s3, { kak: "otlozhit" }, igrok(), shag(m3));
  assert.deepEqual([m3.stol.length, m3.stol[0].naSobranie, m3.stol[0].zapis], [1, undefined, otl.zapis]);
  // голос: у кого к участнику память — услуга, тот за него
  const m4 = startMarka("ледоход"), r4 = postavit(m4, cardById("kon_k_smotru"), new Rng("конь"), 1);
  assert.ok("ev" in r4);
  const uch = sobratSpor(m4, r4.ev)!.storony.map((x) => x.kto), pisar = sov(m4, "pisar");
  B.marka.sporPamyat = 99;
  zapomnit(m4, pisar, uch[1], "dobro", "услуга", 1);
  const g = sobratSpor(m4, r4.ev)!.golosa.find((x) => x.kto === pisar)!;
  assert.deepEqual([g.za, g.gira?.chto], [uch[1], "помнит добро"]);
});

// ---------- вопрос права (24.3) ----------
test("вопрос права: делай — разрешение на это дело; не делай — запрет на вариант; покажи прежде — право «крупное — ко мне»; сам займусь — дело к Сенешалю", () => {
  const vopros = (m: Marka) => ({ kto: sov(m, "pisar"), card: cardById("ryad_na_podpis"), variant: 0, pravo: { id: "ryady" as const, name: "ряды и сделки" } as never, otsenki: [] });
  const postav = (m: Marka) => { skupshchikByl(m); const r = postavit(m, cardById("ryad_na_podpis"), new Rng("ryad_na_podpis"), 1, { bezMesyatsev: true }); if (!("ev" in r)) throw new Error("не легла"); return r.ev; };
  // делай: по праву «всё ко мне» он нёс бы на стол — а с позволения решает сам, один раз
  const a = startMarka("ледоход"), va = vopros(a), evA = postav(a);
  a.ramka.prava.ryady = "vsyo"; B.marka.oslushaniePorog = 99;
  const da = otvetitNaVopros(a, va, "delay");
  assert.deepEqual([a.ramka.razresheno!.map((x) => [x.kto, x.card]), zapis(a, da.zapis).vidimost], [[[va.kto, "ryad_na_podpis"]], "na_vidu"]);
  const sam = reshitSamo(a, evA, false);
  assert.deepEqual([sam.itog, a.ramka.razresheno, /с позволения Сенешаля/.test(zapis(a, sam.zapis).text!)], ["sami", [], true]);
  assert.equal(reshitSamo(a, { ...evA, n: 2 }, false).itog, "na_stol", "разрешение — на одно дело");
  // не делай: названный вариант держит правило
  const b = startMarka("ледоход"), vb = vopros(b);
  otvetitNaVopros(b, vb, "ne_delay");
  assert.ok(otsenit(b, vb.kto, vb.card)[0].giri.some((g) => g.chto.includes("запрет Сенешаля")));
  // покажи прежде: право по этому роду дел — «крупное — ко мне»
  const c = startMarka("ледоход");
  assert.equal(c.ramka.prava.ryady, "sam");
  otvetitNaVopros(c, { ...vopros(c), pravo: { id: "ryady", name: "ряды и сделки" } as never }, "pokazhi");
  assert.equal(c.ramka.prava.ryady, "krupnoe");
  // сам займусь: созреет — ляжет на стол, чьё бы право ни было
  const d = startMarka("ледоход");
  otvetitNaVopros(d, vopros(d), "sam");
  const kSen = reshitSamo(d, postav(d), false);
  assert.deepEqual([kSen.itog, d.ramka.koMne, /Сенешаль взял это дело на себя/.test(zapis(d, kSen.zapis).text!)], ["na_stol", [], true]);
});

// ---------- обмен (34) ----------
test("обмен со встречным: размер — по доверию; косятся — не дают; встречное — жетон на дорожку; без встречного — за авторитет", () => {
  const m = startMarka("ледоход");
  assert.deepEqual([storonaDela({ delo: "obezd_derevni", mesto: "verkhnyaya" }), storonaDela({ delo: "k_sosedyam" }), storonaDela({ delo: "doma_v_zamke" })], ["verkhnyaya", "sosedi", undefined]);
  const ladyat = obmenVopros(m, "nizhnyaya")!, terpyat = obmenVopros(m, "verkhnyaya")!, V = B.marka.obmenVozov;
  assert.deepEqual([ladyat.doverie, ladyat.vstrechnoe, ladyat.bezVstrechnogo], ["ladyat", V, B.marka.obmenBezLadyat]);
  assert.deepEqual([terpyat.doverie, terpyat.vstrechnoe, terpyat.bezVstrechnogo], ["terpyat", Math.round(V * B.marka.obmenTerpyat), B.marka.obmenBezTerpyat]);
  m.storony.verkhnyaya = "kosyatsya";
  assert.equal(obmenVopros(m, "verkhnyaya"), null);
  m.storony.nizhnyaya = "zaodno";
  assert.equal(obmenVopros(m, "nizhnyaya")!.vstrechnoe, Math.round(V * B.marka.obmenZaodno));
  // со встречным: сено в закром, долг деревне — жетон к торгу, тем же добром
  const seno = m.khozyaystvo.seno, zhetonov = m.zhetony.length, n = obmenyat(m, ladyat, { chto: "seno" })!;
  const dolg = m.zhetony.at(-1)!;
  assert.deepEqual([m.khozyaystvo.seno, m.zhetony.length, dolg.vid, dolg.nado, dolg.komu, dolg.srok.pora, dolg.otkuda], [seno + V, zhetonov + 1, "dolg_derevne", { seno: V }, { storona: "nizhnyaya" }, "torg", n]);
  assert.match(zapis(m, n).text!, /обмен: нижняя деревня \(ладят\) — сено в долг/);
  // без встречного: жетона нет, авторитет −2 при «терпят»; авторитета нет — сторона не дала
  const avt = m.avtoritet;
  obmenyat(m, terpyat, { chto: "khleb", bezVstrechnogo: true });
  assert.deepEqual([m.zhetony.length, m.avtoritet], [zhetonov + 1, avt - B.marka.obmenBezTerpyat]);
  m.avtoritet = 0;
  const khleb = m.khozyaystvo.khleb;
  assert.deepEqual([obmenyat(m, terpyat, { chto: "khleb", bezVstrechnogo: true }), m.khozyaystvo.khleb], [null, khleb]);
  // соседи кладут встречным подмогу на покосе
  obmenyat(m, obmenVopros(m, "sosedi")!, { chto: "seno" });
  assert.deepEqual([m.zhetony.at(-1)!.vid, m.zhetony.at(-1)!.srok.pora], ["podmoga_sosedu", "mezhen"]);
});

// ---------- жрец союза (И37г1з; sily.md, 16) ----------
test("жрец союза: просят у соседей обменом, когда они ладят; встречное — жетон соседям; ездит, пока доверие не ниже порога; упало — перестал, запись и след", () => {
  // на старте соседи терпят — жреца не дают, автомат за ним не едет (И37г1и); дают, когда ладят
  const m = startMarka("ледоход");
  assert.deepEqual([B.marka.zhretsSoyuzaDoverie, m.storony.sosedi, obmenVopros(m, "sosedi")!.zhrets, poedetZaZhretsom(m)], [2, "terpyat", undefined, false]);
  m.storony.sosedi = "ladyat";
  const v = obmenVopros(m, "sosedi")!, khram = () => vekhi(m).find((x) => x.id === "храм и жрец")!.text;
  assert.ok(v.zhrets && ["lyudi_na_gat", "podmoga_sosedu", "zakryt_glaza"].includes(v.zhrets.vstrechnoe));
  assert.deepEqual([obmenVopros(m, "nizhnyaya")!.zhrets, estZhrets(m), m.storony.khram], [undefined, false, null]);
  // жреца нет — автомат ставит «К соседям» в план и просит жреца
  assert.equal(poedetZaZhretsom(m), true);
  assert.ok(avtomat("ледоход").plan(m, { nMesyatsa: 1, dolzhen: [], dekady: [1, 2, 3] }).dela.some((x) => x.delo === "k_sosedyam"));
  assert.deepEqual(sovetAvtomata().obmen(m, shag(m), v), { chto: "zhrets" });
  // сговорились: жрец ездит — «есть жрец» засчитано, храм — сторона, встречное лежит на дорожке, след — в часовне
  const zhetonov = m.zhetony.length, n = obmenyat(m, v, { chto: "zhrets" })!, z = m.zhetony.at(-1)!;
  assert.equal(zapis(m, n).text, "обмен: соседи (ладят) — жрец союза ездит к нам");
  assert.deepEqual([estZhrets(m), m.storony.khram, m.sosedi.zhretsEzdit, m.zhetony.length, z.vid, z.komu, z.srok.pora], [true, "terpyat", { s: n }, zhetonov + 1, v.zhrets!.vstrechnoe, { storona: "sosedi" }, "mezhen"]);
  assert.ok(zapis(m, n).metki.includes(METKA_ZHRETS_SOYUZA) && m.sledy.some((x) => x.zapis === n && x.text === "жрец в часовне по праздникам" && x.nositel.mesto === "chasovnya"));
  assert.match(khram(), /ездит жрец союза$/);
  // пока ездит — второй раз не просят и в план не ставят; доверие держится — ездит дальше
  assert.deepEqual([obmenVopros(m, "sosedi")!.zhrets, poedetZaZhretsom(m), zhretsPerestal(m)], [undefined, false, null]);
  // доверие упало ниже порога — перестал: запись на виду с причиной, удар по испытанию, храм снова не сторона
  m.storony.sosedi = "terpyat";
  const p = zapis(m, zhretsPerestal(m)!);
  assert.deepEqual([p.text, p.metki, p.izZa, p.vidimost, p.gde], ["жрец союза перестал ездить: соседи — «терпят»", [METKA_ZHRETS_SOYUZA, "удар по испытанию"], [n], "na_vidu", "chasovnya"]);
  assert.deepEqual([estZhrets(m), m.storony.khram, m.sosedi.zhretsEzdit, zhretsPerestal(m)], [false, null, undefined, null]);
  assert.ok(m.sledy.some((x) => x.zapis === p.n && /жрец союза больше не ездит/.test(x.text)));
  assert.match(khram(), /без жреца$/);
  // терпят — жреца не дают и за встречное; порог — ручка: при «терпят» дают
  assert.deepEqual([obmenVopros(m, "sosedi")!.zhrets, obmenyat(m, obmenVopros(m, "sosedi")!, { chto: "zhrets" })], [undefined, null]);
  // без встречного — за авторитет, жетона нет
  B.marka.zhretsSoyuzaDoverie = 1;
  assert.ok(obmenVopros(m, "sosedi")!.zhrets);
  const avt = m.avtoritet, bylo = m.zhetony.length;
  obmenyat(m, obmenVopros(m, "sosedi")!, { chto: "zhrets", bezVstrechnogo: true });
  assert.deepEqual([estZhrets(m), m.zhetony.length, m.avtoritet], [true, bylo, avt - B.marka.obmenBezTerpyat]);
});
test("жрец союза в месяце: файл выборов просит «жрец» в деле «К соседям»; в деле не у соседей — в заметки", () => {
  const v = razobratVybory(["месяц 1", "план: К соседям | Дома в замке | Дома в замке", "обмен 1: жрец"].join("\n"));
  const m = startMarka("мерка-2");
  m.storony.sosedi = "ladyat";
  const k = provestiMesyats(m, poFaylu(v, avtomat("мерка-2")));
  assert.deepEqual([v.oshibki, !!byloRanshe(m, { vid: "obmen", metka: METKA_ZHRETS_SOYUZA }).length], [[], true]);
  assert.match(mesyatsTekstom(m, k, "igrok"), /обмен: соседи \(ладят\) — жрец союза ездит к нам/);
  // соседи терпят — не дают: в заметки
  const m3 = startMarka("мерка-2"), k3 = provestiMesyats(m3, poFaylu(v, avtomat("мерка-2")));
  assert.ok(!estZhrets(m3) && k3.zametki.some((x) => /жреца союза просят у соседей/.test(x)), k3.zametki.join(" | "));
  // в деле не у соседей жреца не просят — в заметки
  const v2 = razobratVybory(["месяц 1", "план: Объезд деревни: нижняя | Дома в замке | Дома в замке", "обмен 1: жрец"].join("\n"));
  const m2 = startMarka("мерка-2"), k2 = provestiMesyats(m2, poFaylu(v2, avtomat("мерка-2")));
  assert.ok(!estZhrets(m2) && k2.zametki.some((x) => /жреца союза просят у соседей/.test(x)), k2.zametki.join(" | "));
});

// ---------- ответы автора на вопросы И37в (И37в2) ----------
test("конь к смотру — через опись: мерин и заёмный — до конца смотра, купленный — насовсем; «Конь захромал» снова ставит жетон под угрозу", () => {
  const m = startMarka("ледоход"), z = zheton(m, "lyudi_k_smotru"), kon150 = cardById("kon_k_smotru").variants;
  // три варианта 150 и ветвь «воевода принял» кладут коня полем, слова «жетон цел» у них нет
  assert.deepEqual(kon150.map((v) => [!!v.outcome.kon, !!v.outcome.zhetonHod]), [[true, false], [true, false], [true, false], [false, false]]);
  assert.deepEqual(kon150[3].outcome.otlozhen![0].vetvi!.map((b) => [b.pole?.kon?.v, b.pole?.zhetonHod?.chto]), [[1, undefined], [undefined, "sorvan"]]);
  // занятый у соседа: конных двое из двух — жетон примеряет сам
  const stroki = pole(m, kon150[1].outcome);
  assert.deepEqual([smotr(m).estKonnykh, primerit(m, z), z.poKartochke], [2, { khvatit: true }, undefined]);
  assert.ok(stroki.some((x) => /занятый у соседа — до конца смотра: конных двое из двух/.test(x)), stroki.join("; "));
  // «Конь захромал»: коня оставили в острожке — жетон снова под угрозой, с настоящей причиной; воевода принял пешего — цел
  const ostavit = cardById("kon_zakhromal").variants[1].outcome, ugroza = pole(m, ostavit);
  assert.deepEqual([z.sostoyanie, z.prichina, gubitZheton(cardById("kon_zakhromal").variants[1])], ["ugroza", "конных один из двух", true]);
  assert.ok(ugroza.some((x) => /под угрозой: конных один из двух/.test(x)));
  pole(m, ostavit.otlozhen![0].vetvi![0].pole!);
  assert.deepEqual([z.sostoyanie, z.prichina, primerit(m, z)], ["lezhit", undefined, { khvatit: true }]);
  // срок вышел — жетон закрыт, кони, взятые на время, больше не в счёт
  m.vremya = { ...m.vremya, dekada: 2 };
  stykZhetonov(m, new Rng("жетоны"));
  assert.deepEqual([z.sostoyanie, m.khozyaystvo.koniKSmotru, smotr(m).estKonnykh], ["zakryt", undefined, 1]);
  // купленный — насовсем: конь пешего служилого; пал свой конь — служилый пеший, жетон под угрозой
  const m2 = startMarka("ледоход"), z2 = zheton(m2, "lyudi_k_smotru"), konnykh = () => Object.values(m2.lyudi).filter((p) => p.sluzhba === "служилый" && p.kon);
  pole(m2, { kon: kon150[2].outcome.kon! });
  assert.deepEqual([konnykh().length, m2.khozyaystvo.koniKSmotru, primerit(m2, z2)], [2, undefined, { khvatit: true }]);
  pole(m2, { dostatok: { kto: "служилый", v: -1, peshiy: true } }, { "служилый": [konnykh()[0].id] });
  assert.deepEqual([konnykh().length, z2.sostoyanie, z2.prichina], [1, "ugroza", "конных один из двух"]);
});

test("сошлись сами: итог объявлен — Сенешаль согласен даром или перерешает как «против совета»; автомат перерешает то, что губит жетон испытания", () => {
  const m = startMarka("ледоход"), s = spor(m, 3, 3), [des, st] = s.storony.map((x) => x.kto), avt = m.avtoritet;
  assert.ok(soshlis(s));
  // «Ехать с одним конным» губит жетон испытания: автомат перерешает на вариант, что его не губит
  const otvet = sovetAvtomata().soshlis(m, shag(m), s, otsenkiSeneshalya(m, s.ev));
  assert.ok(gubitZheton(s.ev.card.variants[3]) && otvet.kak === "pereshit" && otvet.i !== 3 && !gubitZheton(s.ev.card.variants[otvet.i]), JSON.stringify(otvet));
  const itog = pereshitSoshlis(m, s, 0, igrok(), shag(m)), z = zapis(m, itog.zapis);
  assert.deepEqual([itog.otvet, itog.protivSoveta, itog.bezVesa, m.avtoritet, z.vybor!.i, z.vidimost, z.metki.includes("против совета")], [{ kak: "pereshit", i: 0 }, true, false, avt - B.marka.avtProtivSoveta, 0, "na_vidu", true]);
  assert.match(z.text!, /сошлись на «Ехать с одним конным» — Сенешаль перерешил/);
  // поправка сверху (И37в3): обида и «Продавили» — только гордым, честолюбивым и вспыльчивым. Для каждого участника это тоже «спор решён против него, при всех» (И37е):
  // запись «Сенешаль перерешил при всех» несёт обе меты — по ней его находят и 67, и 147; решал в ней сам участник, соперника в ней нет
  const zapisi = m.zhurnal.filter((x) => x.chto.rod === "bez_kartochki" && x.chto.vid === "seneshal_pereshil");
  assert.deepEqual([zapisi.length, zapisi.every((x) => x.metki.length === 2 && /спор решён против советника/.test(x.metki[0]) && /спор решили против него/.test(x.metki[1]))], [2, true]);
  assert.deepEqual([zapisi.map((x) => x.reshal), zapisi.some((x) => !!x.kto["соперник"]), m.zhurnal.some((x) => x.chto.rod === "bez_kartochki" && x.chto.vid === "spor_proigran")],
    [[des, st].map((id) => ({ kto: "chelovek", id })), false, false]);
  assert.deepEqual([pamyat(m, des, "obida"), pamyat(m, st, "obida")], [des, st].map((id) => Number(itog.prodavleny.includes(id))));
  const mg = startMarka("ледоход"), sg = spor(mg, 3, 3), gordyy = sg.storony[0].kto;
  razvernut(mg, gordyy).signs.gordost = 4; razvernut(mg, sg.storony[1].kto).signs.gordost = 0; razvernut(mg, sg.storony[1].kto).signs.chestolyubie = 0; razvernut(mg, sg.storony[1].kto).signs.terpenie = 0;
  const ig = pereshitSoshlis(mg, sg, 0, igrok(), shag(mg));
  assert.deepEqual([ig.prodavleny, pamyat(mg, gordyy, "obida"), pamyat(mg, sg.storony[1].kto, "obida")], [[gordyy], 1, 0]);
  // «Вечером после совета» (147) приходит к перерешённому гордому: роль «соперник» карточку не держит — участники были заодно, соперника нет
  const vecher = postavit(mg, cardById("vecherom_posle_soveta"), new Rng("вечер"), 1, { mesta: ["zamok"], bezMesyatsev: true });
  assert.ok("ev" in vecher, JSON.stringify(vecher));
  assert.deepEqual([vecher.ev.roli["советник"], vecher.ev.roli["соперник"], vecher.ev.glavnyy], [[gordyy], undefined, gordyy]);
  assert.equal(naRoli(mg, "соперник", { roli: { "советник": [gordyy] } }).length, 0);
  // а проигравший рассуженный спор приходит с соперником — тем, кто спор выиграл
  const mr = startMarka("ледоход"), sr = spor(mr, 0, 1), [pobedil, proigravshiy] = sr.storony.map((x) => x.kto);
  razvernut(mr, proigravshiy).signs.gordost = 4;
  reshitSpor(mr, sr, { kak: "rassudit", za: pobedil }, igrok(), shag(mr));
  assert.deepEqual(naRoli(mr, "соперник", { roli: { "советник": [proigravshiy] } }), [pobedil]);
  const vecher2 = postavit(mr, cardById("vecherom_posle_soveta"), new Rng("вечер"), 1, { mesta: ["zamok"], bezMesyatsev: true });
  assert.ok("ev" in vecher2, JSON.stringify(vecher2));
  assert.deepEqual([vecher2.ev.roli["советник"], vecher2.ev.roli["соперник"]], [[proigravshiy], [pobedil]]);
  // авторитета нет — слово без веса: продавлены оба
  const m2 = startMarka("ледоход"), s2 = spor(m2, 3, 3);
  m2.avtoritet = 0;
  const bez = pereshitSoshlis(m2, s2, 0, igrok(), shag(m2));
  assert.deepEqual([bez.bezVesa, bez.prodavleny.length, sovetAvtomata().soshlis(m2, shag(m2), s2, otsenkiSeneshalya(m2, s2.ev))], [true, 2, { kak: "soglasen" }]);
  // в часах месяца: объявлено и перерешено — в хронике и в тексте; строка файла выборов «сошлись: … = согласен» оставляет как решили
  const najti = (v?: string) => {
    for (const semya of Array.from({ length: 20 }, (_, i) => `мерка-${i + 1}`)) {
      const mm = startMarka(semya), k = provestiMesyats(mm, v ? poFaylu(razobratVybory(v), avtomat(semya)) : avtomat(semya));
      if (k.sobranie.obyavleno) return { mm, k };
    }
    throw new Error("ни в одной партии участники не сошлись");
  };
  const a = najti(), b = najti("месяц 1\nсошлись: Конь к смотру = согласен");
  const pereresheno = (k: typeof a.k) => k.sobranie.spory.filter((x) => x.otvet.kak === "pereshit").length;
  assert.equal(a.k.sobranie.obyavleno, pereresheno(a.k) + a.k.sobranie.soshlis.filter((x) => x.itog === "sami" && zapis(a.mm, x.zapis).vybor).length);
  assert.deepEqual([pereresheno(b.k), /Сенешаль согласен/.test(mesyatsTekstom(b.mm, b.k, "igrok"))], [0, true]);
});

test("спор с пометой «не ждёт» собрания не ждёт: на стыке декад его решают без Сенешаля, как другое срочное", () => {
  const m = startMarka("ледоход"), r = postavit(m, cardById("kon_k_smotru"), new Rng("конь"), 1);
  if (!("ev" in r)) throw new Error("«Конь к смотру» не легла");
  naStol(m, { ...r.ev, neZhdyot: true }, "spor", "не сошлись");
  const d = m.stol.at(-1)!;
  assert.deepEqual([d.naSobranie, d.zhdyot], [true, false]);
  const n = reshitBezSeneshalya(m, d);
  assert.ok(n !== null && !m.stol.includes(d) && zapis(m, n).reshal.kto === "chelovek" && /дело не ждало/.test(zapis(m, n).text!));
});

test("вопрос права — по характеру и «заодно» без встречного; разметка второго права сходится с колодой", () => {
  // второе право — у варианта карточки, где решают советники по ролям; право — из словаря, и не «траты»: право трат действует у каждой карточки
  for (const [id, varianty] of Object.entries(PRAVO2)) {
    const card = cardById(id);
    for (const [n, pravo] of Object.entries(varianty)) assert.ok(!!RAZMETKA[id] && !!card.variants[Number(n) - 1] && PRAVA.some((p) => p.id === pravo && !p.kazhdyy) && cardDecider(card).kto === "roli", `${id}.${n}`);
  }
  // характер: осторожная ключница о крупном спрашивает и в своём праве «сам»; смелая — нет
  const m = startMarka("ледоход"), mesto = seat(m, "klyuchnik")!, klyuch = mesto.kto!, khleb = voiceTopic("khleb_vprityk"), signs = razvernut(m, klyuch).signs;
  B.marka.golosRamka = 0;
  const cherty = razvernut(m, klyuch).traits, bezChert = () => { for (const id of ["privyk_podchinyatsya", "shapku_ne_lomaet"]) { const i = cherty.findIndex((x) => x.id === id); if (i >= 0) cherty.splice(i, 1); } };
  m.ramka.otvetila = [{ pravo: "vydacha", s: 1 }];
  bezChert(); signs.smelost = -3; signs.poryadok = 3;
  const ostorozhna = replika(m, khleb, mesto, klyuch);
  assert.deepEqual([ostorozhna.poz, ostorozhna.povod, ostorozhna.pravo, m.ramka.prava.vydacha], ["prosit", "kharakter", "vydacha", "sam"]);
  // «Шапку не ломает» не спрашивает никогда; один полюс порядка — не повод; «Привык подчиняться» — спрашивает (И37в3)
  datChertu(m, klyuch, "shapku_ne_lomaet");
  assert.equal(replika(m, khleb, mesto, klyuch).poz, "predlagaet");
  bezChert(); signs.smelost = 0; signs.poryadok = 3;
  assert.equal(replika(m, khleb, mesto, klyuch).poz, "predlagaet");
  datChertu(m, klyuch, "privyk_podchinyatsya"); signs.smelost = 0; signs.poryadok = 3;
  assert.equal(replika(m, khleb, mesto, klyuch).povod, "kharakter");
  bezChert(); signs.smelost = 3; signs.poryadok = -3;
  assert.equal(replika(m, khleb, mesto, klyuch).poz, "predlagaet");
  // второе право: «Трава в пояс» в таблице нет — лишек сена деревенский
  assert.deepEqual([PRAVO2.trava_v_poyas, Object.keys(PRAVO2).length, Object.values(PRAVO2).flatMap((x) => Object.keys(x)).length], [undefined, 12, 15]);
  // «конь пал — занятый» — ветвь только при занятом коне; автомат при «заодно» просит без встречного, когда вернуть будет нечем
  assert.equal(cardById("kon_zakhromal").variants[0].outcome.otlozhen![0].vetvi![2].tolko, "kon_zanyat");
  // «не по силам» — по прогнозу к торгу (И37г1): покос даст сена на зиму — встречное по силам; покосы брошены — вернуть будет нечем
  const mz = startMarka("ледоход");
  mz.storony.nizhnyaya = "zaodno"; mz.khozyaystvo.seno = 0; mz.khozyaystvo.khleb = 9999;
  assert.deepEqual(sovetAvtomata().obmen(mz, shag(mz), obmenVopros(mz, "nizhnyaya")!), { chto: "seno" });
  mz.mesta.pokosy.stupen = "brosheno";
  assert.deepEqual(sovetAvtomata().obmen(mz, shag(mz), obmenVopros(mz, "nizhnyaya")!), { chto: "seno", bezVstrechnogo: true });
  mz.mesta.pokosy.stupen = "ispravno";
  mz.storony.nizhnyaya = "ladyat";
  assert.deepEqual(sovetAvtomata().obmen(mz, shag(mz), obmenVopros(mz, "nizhnyaya")!), { chto: "seno" });
  // «заодно» без встречного — даром, но шаг мелкого счёта доверия вниз
  m.storony.nizhnyaya = "zaodno";
  const v = obmenVopros(m, "nizhnyaya")!, avt = m.avtoritet, zhetonov = m.zhetony.length, n = obmenyat(m, v, { chto: "seno", bezVstrechnogo: true })!;
  assert.deepEqual([v.bezVstrechnogo, m.avtoritet, m.zhetony.length, m.doverieSchyot.nizhnyaya, m.storony.nizhnyaya], [0, avt, zhetonov, -1, "zaodno"]);
  assert.ok(zapis(m, n).izmenilos.some((x) => x.stroka === 14 && /по-свойски/.test(x.text)));
});

// ---------- второй помощник (69) ----------
test("второй помощник (69): кандидата берут без оглядки на черты — выбор за Сенешалем; на место он встаёт до развёртывания: правило редкости берёт его само", () => {
  const m = startMarka("ледоход"), des = sov(m, "desyatnik"), mesto = seat(m, "desyatnik")!;
  assert.equal(mesto.pomoshchniki[1], null);
  const text = pole(m, { pomoshchnik: { komu: "советник", iz: "vospitannik" } }, { "советник": [des] }).join(" | ");
  const novyy = mesto.pomoshchniki[1]!;
  assert.match(text, /второй помощник: .* — при /);
  assert.deepEqual([chelovek(m, novyy).sluzhba, chelovek(m, novyy).krug, gotovyatVSovet(m, novyy), !!chelovek(m, novyy).natura], ["воспитанник", "blizhnie", true, true]);
  // место занято — второй раз не ставят; родич — из двора советника, и он «чей»
  assert.match(pole(m, { pomoshchnik: { komu: "советник", iz: "rodich" } }, { "советник": [des] }).join(), /свободного места нет/);
  const st = sov(m, "starosta", "nizhnyaya");
  pole(m, { pomoshchnik: { komu: "советник", iz: "rodich" } }, { "советник": [st] });
  const rodich = seat(m, "starosta", "nizhnyaya")!.pomoshchniki[1]!;
  assert.deepEqual([chelovek(m, rodich).chey, rodich !== st], [st, true]);
  // у всех четырёх вариантов карточки — поле «помощник»
  assert.deepEqual(cardById("vtoroy_pomoshchnik").variants.map((v) => v.outcome.pomoshchnik?.iz), ["vospitannik", "rodich", "syn_starosty", "rodich"]);
});

// ---------- собрание в часах месяца ----------
test("собрание в часах месяца: слово → споры и вопросы → рамка → план; в тихий месяц спор один; в отлучке собрания нет; печать в два вида", () => {
  const m = startMarka("ледоход"), k = provestiMesyats(m, avtomat("ледоход")), s = k.sobranie;
  assert.ok(s.byl && s.repliki.length >= 3 && s.spory.length + s.voprosy.length <= B.marka.sobranieSporovDo);
  // записи собрания — до плана
  const plan = k.plan.zapis;
  for (const r of s.repliki) assert.ok(r.zapis < plan);
  if (s.ramka) assert.ok(s.ramka < plan && zapis(m, s.ramka).reshal.kto === "igrok");
  // автомат ставит один наказ советнику, что сказал о беде, — за авторитет: строка в ведомости
  assert.equal(m.ramka.nakazy.length, 1);
  assert.ok(vedomostMesyatsa(m, 1, 1).some((x) => x.chto.startsWith("наказ") && x.v === -B.marka.avtNakaz));
  const igrokText = mesyatsTekstom(m, k, "igrok"), diz = mesyatsTekstom(m, k, "dizayner");
  assert.match(igrokText, /СОБРАНИЕ СОВЕТА\n {2}Слово советников:\n {4}десятник .*: «.*»/);
  assert.match(igrokText, /Рамка — наказ: /);
  assert.match(igrokText, /Авторитет за месяц: 10 → \d+\n(?: {4}.+\n)* {4}−1 — наказ/);
  assert.equal(/зап\. \d|тема «|рамка полюса/.test(igrokText), false, "ссылок на журнал и устройства реплики игрок не видит");
  assert.match(diz, /\[тема «Конных меньше нужного»; позиция — /);
  assert.match(diz, /\nРАМКА\n {2}права не «как повелось»: /);
  // в долгой поездке собрания нет: рамка стоит прежняя
  const m2 = startMarka("ледоход"), vadela = poFaylu(razobratVybory("месяц 1\nплан: В Ваделу\n"), avtomat("ледоход")), [, b] = provestiMesyatsy(m2, vadela, 2);
  assert.deepEqual([b.sobranie.byl, b.sobranie.repliki, b.sobranie.spory], [false, [], []]);
  assert.match(mesyatsTekstom(m2, b, "igrok"), /Собрания не было: Сенешаль в отлучке/);
  // тихий месяц — спор и вопрос на собрании один
  B.marka.tikhiyMesyats = 1;
  const m3 = startMarka("мерка-2"), k3 = provestiMesyats(m3, avtomat("мерка-2"));
  assert.ok(k3.tikhiy && k3.sobranie.spory.length + k3.sobranie.voprosy.length <= 1);
});

test("файл выборов (И37в): спор, наказ, надзор, к столу, права, обмен — строками; чего нет — в заметки, решает автомат", () => {
  const fayl = [
    "месяц 1", "спор: Конь к смотру = отложить", "наказ: ключница = беречь хлеб", "надзор: писарь = ключница", "к столу: ловчий", "права: ряды и сделки = крупное",
    "обмен 3: сено; без встречного", "плана: ерунда", "наказ: никто = беречь хлеб", "план: Дома в замке | Дома в замке | Объезд деревни: нижняя",
  ].join("\n");
  const v = razobratVybory(fayl), mes = v.mesyatsy[1];
  assert.deepEqual([mes.spory.map((x) => [x.epizod, x.variant]), mes.ramka.map((x) => x.klyuch), mes.obmen[3].chto, v.oshibki.length], [
    [["Конь к смотру", "отложить"]], ["наказ", "надзор", "к столу", "права", "наказ"], "сено; без встречного", 1,
  ]);
  // кто на местах — до месяца: за месяц советник может уйти из марки, и рамка о нём снимается
  const m = startMarka("мерка-2"), klyuch = sov(m, "klyuchnik"), pisar = sov(m, "pisar"), lovchiy = sov(m, "lovchiy"), ig = poFaylu(v, avtomat("мерка-2")), k = provestiMesyats(m, ig);
  // строка рамки меняет только своё (И37е): наказ ключнице — из файла, остальную рамку автомат ставит как обычно — и свой наказ другому тоже
  assert.deepEqual(m.ramka.nakazy.filter((x) => x.komu === klyuch).map((x) => x.nakaz), ["berech_khleb"]);
  const bezFayla = startMarka("мерка-2"); provestiMesyats(bezFayla, avtomat("мерка-2"));
  for (const x of bezFayla.ramka.nakazy.filter((y) => y.komu !== sov(bezFayla, "klyuchnik"))) assert.ok(m.ramka.nakazy.some((y) => y.komu === x.komu && y.nakaz === x.nakaz), "наказ автомата на месте");
  const ramka = m.zhurnal.find((z) => z.chto.rod === "bez_kartochki" && z.chto.vid === "ramka")!;
  assert.deepEqual([ramka.kto["надзор"], m.ramka.uStola, m.ramka.prava.ryady], [[pisar, klyuch], [lovchiy], "krupnoe"]);
  assert.ok(k.zametki.some((x) => /человека «никто» в марке нет/.test(x)));
  // спор отложен — не решён на собрании и лежит в очереди стола до конца месяца
  const spory = k.sobranie.spory.filter((x) => x.spor.ev.card.id === "kon_k_smotru");
  if (spory.length) assert.equal(spory[0].otvet.kak, "otlozhit");
  // обмен без встречного в третьей декаде: жетона долга нет, авторитет потрачен
  assert.ok(m.zhurnal.some((z) => z.chto.rod === "bez_kartochki" && z.chto.vid === "obmen" && z.kogda.dekada === 3));
  assert.ok(!m.zhetony.some((z) => z.vid === "dolg_derevne") && (m.vedomost ?? []).some((x) => x.chto.startsWith("просьба без встречного")));
});

test("файл выборов (И37е): строка-запас в окне, вариант в споре, кто бы его ни назвал, карточка — точным названием, вариант — целиком, «проверить» без цели", () => {
  // вариант — целиком: «Дать» — не «Дать с условием»; начало названия годится, только если так начинается один вариант
  const m0 = startMarka("ледоход"), prosit = { card: cardById("prosit")!, roli: {} };
  assert.deepEqual(["Дать", "Дать с условием", "Отказ", "Нет такого"].map((x) => prosit.card.variants[variantPoSlovu(m0, prosit, x)]?.text), ["Дать", "Дать с условием", "Отказать", undefined]);
  // строка-запас: карточки первой строки шага в окне нет — берётся вторая; «-» на своём месте — дальше ничего не брать
  const okno = (imena: string[]) => imena.map((name) => ({ ev: { card: { name, variants: [] }, roli: {} }, otsenki: [] })) as unknown as Parameters<Igrok["epizod"]>[2];
  const shag = { nMesyatsa: 1, dekada: 1, otrezok: 1 } as Parameters<Igrok["epizod"]>[1];
  const ig = poFaylu(razobratVybory("месяц 1\n1.1: Смотр = 1\n1.1: Брат с пустой телегой = 2\n1.2: Смотр\n1.2: -\n1.3: Смотр\n"), avtomat("ледоход"));
  assert.equal(ig.epizod(m0, shag, okno(["Конь к смотру", "Брат с пустой телегой", "Смотр по ледоходу"])), 1, "«Смотр» — не «Смотр по ледоходу» и не «Конь к смотру»; запасная строка взята");
  assert.equal(ig.epizod(m0, { ...shag, otrezok: 2 }, okno(["Брат с пустой телегой"])), null, "«-» второй строкой: нет первой — никакой");
  assert.equal(ig.zametki.length, 0);
  ig.epizod(m0, { ...shag, otrezok: 3 }, okno(["Брат с пустой телегой"]));
  assert.ok(ig.zametki.some((x) => /эпизода «Смотр» в окне нет \(в окне: «Брат с пустой телегой»\) — решил автомат/.test(x)), ig.zametki.join(" | "));
  // стол: какие три дела взять, выбирает игрок — дела, названные строками «стол:», первыми и в порядке строк; остальные — за ними, как лежали (старые первыми)
  const delo = (id: number, card: string) => ({ id, card, otkuda: "okno", zapis: 1, polozheno: m0.vremya, zhdyot: true }) as Parameters<NonNullable<Igrok["stol"]>>[2][number];
  const zaStol = poFaylu(razobratVybory("месяц 1\nстол: Ряд на подпись = Подписать\nстол: Просит = Дать\n"), avtomat("ледоход"));
  const lezhat = [delo(1, "brat_s_pustoy_telegoy"), delo(2, "prosit"), delo(3, "u_okolitsy"), delo(4, "ryad_na_podpis"), delo(5, "prosit")];
  assert.deepEqual(zaStol.stol!(m0, { ...shag, stol: true }, lezhat).map((d) => d.id), [4, 2, 5, 1, 3]);
  assert.equal(avtomat("ледоход").stol, undefined, "автомат берёт старые первыми — метода у него нет");
  // «Ряд на подпись» — только после скупщика: писарь в 76 согласился — целиком или наполовину; отказал или сказал Сенешалю — ряда нет
  assert.deepEqual(flatConds(cardById("ryad_na_podpis").usl).filter((c) => c.rod === "bylo").map((c) => [c.card, c.varianty]), [["skupshchik_nochuet_u", [1, 2]]]);
  // спор: «этот вариант, кто бы его ни назвал» — назвал участник: рассудить за него; не назвал никто: третий путь
  const spor = { ev: prosit, storony: [{ kto: "a", o: { i: 1 } }, { kto: "b", o: { i: 3 } }] } as unknown as Parameters<NonNullable<Igrok["spor"]>>[2];
  const otvet = (stroka: string) => poFaylu(razobratVybory(`месяц 1\nспор: Просит = ${stroka}\n`), avtomat("ледоход")).spor!(m0, shag, spor, []);
  assert.deepEqual([otvet("Дать с условием"), otvet("Дать"), otvet("третий: Отказать")], [{ kak: "rassudit", za: "a" }, { kak: "tretiy", i: 0 }, { kak: "rassudit", za: "b" }]);
  // «проверить» без цели: пометки нет — и заметка не говорит «решил автомат»
  const ig2 = poFaylu(razobratVybory("месяц 1\nпроверить: писарь\n"), avtomat("ледоход"));
  assert.deepEqual(ig2.proverit(m0, shag, []), []);
  assert.ok(ig2.zametki.length === 1 && /пометки нет$/.test(ig2.zametki[0]) && !/решил автомат/.test(ig2.zametki[0]), ig2.zametki.join(" | "));
});

test("мерка собрания: первый месяц на двадцати семенах печатается; под ориентиры ручки не подгоняются", (t) => {
  const stroki = Array.from({ length: 20 }, (_, i) => { const semya = `мерка-${i + 1}`, m = startMarka(semya), k = provestiMesyats(m, avtomat(semya)); return { m, k }; }).map(({ m, k }) => ({
    replik: k.sobranie.repliki.length, sRamkoy: k.sobranie.repliki.filter((r) => r.ramka || r.vstavka).length, sporov: k.sobranie.spory.length, voprosov: k.sobranie.voprosy.length,
    avtoritet: m.avtoritet, zakryto: m.zhetony.filter((z) => z.sostoyanie === "zakryt").length, sorvano: m.zhetony.filter((z) => z.sostoyanie === "sorvan").length,
  }));
  const ryad = (pole: keyof (typeof stroki)[number]) => { const xs = stroki.map((b) => b[pole]).sort((a, b) => a - b); return `${xs[0]}–${xs.at(-1)}, в среднем ${(xs.reduce((a, b) => a + b, 0) / xs.length).toFixed(1)}`; };
  t.diagnostic(`собрание ледохода на 20 семенах: реплик ${ryad("replik")} (бумажный месяц — семь), из них с рамкой или вставкой ${ryad("sRamkoy")}; споров ${ryad("sporov")}, вопросов права ${ryad("voprosov")}; авторитет в конце месяца ${ryad("avtoritet")}; жетонов закрыто ${ryad("zakryto")}, сорвано ${ryad("sorvano")}`);
  for (const b of stroki) assert.ok(b.replik >= 1 && b.sporov + b.voprosov <= B.marka.sobranieSporovDo && b.avtoritet >= 0 && b.avtoritet <= B.marka.avtoritetPotolok);
});
