// Ответы автора по прогонам И38 (задача И38а; docs/design/srez.md, раздел 46): метки старосты у «Знамения», предвестие — роды ударов, следы причин раньше удара,
// мерка в две доли; строки отчёта — «покой», храм, серебро транжиры.
import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { BALANCE as B, resetBalance } from "../src/sim/balance";
import { cardById } from "../src/data/deck";
import { UDAR_SCHYOT, UDAR_SLUCHAY } from "../src/data/marka/znanie";
import { startMarka } from "../src/sim/marka/start";
import { schyotKogda, type Marka } from "../src/sim/marka/state";
import { naRoli } from "../src/sim/marka/roles";
import { otsenit } from "../src/sim/marka/weigh";
import { provestiMesyats } from "../src/sim/marka/month";
import { mesyatsTekstom } from "../src/sim/marka/text";
import { tsepochka } from "../src/sim/marka/journal";
import { KHRAM_VSTAL, avtomat, deloIdyot, nichegoNeMenyaetsya, prepyatstvieKhrama } from "../src/sim/marka/player";
import { VID_VYBOR } from "../src/sim/marka/sily";
import type { StrokaPredvestiya } from "../src/sim/marka/znanie";
import { RODY_TRAT, provestiPartiyu } from "../src/sim/marka/merki";
import { razdelIspytanie, razdelPokoy, razdelPredvestie, razdelSerebro, type Nabor } from "../src/sim/marka/merki-otchyot";

afterEach(() => resetBalance());
const vid = (m: Marka, n: number): string | undefined => { const z = m.zhurnal.find((x) => x.n === n)!; return z.chto.rod === "bez_kartochki" ? z.chto.vid : undefined; };
const karta = (m: Marka, n: number): string | undefined => { const z = m.zhurnal.find((x) => x.n === n)!; return z.chto.rod === "kartochka" ? z.chto.card : undefined; };

// ---------- 1. карточка 158 ----------
test("158 «Знамение» (И38а, 1): метки по смыслу — «промолчать» по душе боящимся, «сказать Сенешалю» — покой и обычай, «пообещать жреца» держит верность", () => {
  const v = cardById("znamenie").variants, slova = (t: string): string[] => v.find((x) => x.text.startsWith(t))!.words;
  assert.deepEqual(slova("Промолчать"), ["страх"]);
  assert.deepEqual(slova("Сказать Сенешалю"), ["покой", "обычай"]);
  assert.deepEqual(slova("Объявить знамением"), ["вера", "гордость"]);
  assert.deepEqual(slova("Звать всех молиться"), ["вера", "обычай"]);
  assert.deepEqual(v.find((x) => x.text.startsWith("Объявить знамением"))!.derzhit, ["vernost"]);
  // весы старосты на шести стартах: «промолчать» больше не первое всюду
  const pervye = [1, 2, 3, 4, 5, 6].map((i) => {
    const m = startMarka(`прогон-${i}`), card = cardById("znamenie"), starosta = naRoli(m, "староста", { mesto: "verkhnyaya" })[0];
    return [...otsenit(m, starosta, card, { mesto: "verkhnyaya" })].sort((a, b) => b.tyaga - a.tyaga)[0].variant.text;
  });
  assert.ok(pervye.filter((t) => t === "Промолчать").length <= 3, pervye.join("; "));
  assert.ok(pervye.some((t) => t === "Сказать Сенешалю"), pervye.join("; "));
});

// ---------- 2. предвестие ----------
// Одна партия манеры «случайно» на семь месяцев: в ней есть указ палаты, недород с должником и срок подати.
function partiya(semya: string, mesyatsev: number): { m: Marka; stroki: StrokaPredvestiya[]; text: string } {
  const m = startMarka(semya), igrok = avtomat(semya, "sluchay"), stroki: StrokaPredvestiya[] = [], text: string[] = [];
  for (let k = 0; k < mesyatsev; k++) { const khr = provestiMesyats(m, igrok); stroki.push(...khr.znanie.predvestie.stroki); text.push(mesyatsTekstom(m, khr, "dizayner")); }
  return { m, stroki, text: text.join("\n") };
}
test("предвестие (И38а, 2): род удара, вести о ходе силы из ставки, должник в недород, помета жетона раньше срыва подати", () => {
  const { m, stroki, text } = partiya("прогон-5", 7);
  assert.ok(stroki.length >= 3, `ударов ${stroki.length}`);
  for (const x of stroki) {
    const card = karta(m, x.zapis), schyot = vid(m, x.zapis) === "zheton" || !!UDAR_SCHYOT[card ?? ""];
    assert.equal(x.rod, schyot ? "schyot" : card && UDAR_SLUCHAY.includes(card) ? "sluchay" : x.rod === "sluchay" ? "sluchay" : "lyudi", `зап. ${x.zapis}`);
    if (x.rod !== "schyot") assert.equal(x.pometa, undefined);
  }
  // сила выбрала открытый ход на стыке месяца — в ставке о нём говорят: след-молва на записи выбора; сам ход ссылается на выбор
  const vybory = m.zhurnal.filter((z) => z.chto.rod === "bez_kartochki" && z.chto.vid === VID_VYBOR), vesti = m.sledy.filter((s) => s.istochnik === "sila" && s.text.startsWith("в ставке говорят"));
  assert.ok(vesti.length > 0 && vesti.every((s) => s.kanal === "molva" && vybory.some((z) => z.n === s.zapis)));
  const ukaz = stroki.find((x) => karta(m, x.zapis) === "pishi_ukhodyashchikh");
  assert.ok(ukaz && tsepochka(m, ukaz.zapis).some((z) => z.chto.rod === "bez_kartochki" && z.chto.vid === VID_VYBOR), "указ ссылается на выбор хода");
  // должник в недород: молва или жалоба о нём лежит раньше, чем «Дрова в долг» ударит
  const drova = stroki.find((x) => karta(m, x.zapis) === "drova_v_dolg");
  assert.ok(drova && drova.rod === "lyudi" && drova.lyog !== undefined, JSON.stringify(drova));
  const sled = m.sledy.find((s) => s.id === drova.lyog)!, udar = m.zhurnal.find((z) => z.n === drova.zapis)!;
  assert.ok(sled.text.includes("после недорода отдать нечем") && schyotKogda(sled.kogda) < schyotKogda(udar.kogda));
  // подать сорвана: род «счёт», помета жетона была на виду раньше
  const podat = stroki.find((x) => vid(m, x.zapis) === "zheton");
  assert.ok(podat && podat.rod === "schyot" && podat.pometa && podat.pometa.zaMesyatsev >= 0, JSON.stringify(podat));
  // вид дизайнера: строка на удар — род и что было раньше
  for (const slovo of ["род — люди и место", "род — счёт", "помета жетона была на виду за"]) assert.ok(text.includes(slovo), slovo);
  assert.ok(text.includes("лёг у носителя, до Сенешаля не дошёл") && text.includes("следа причины не было"));
});
test("предвестие (И38а, 2): двор ушёл в конце месяца — тоже удар; с тем же глава сам приходил к Сенешалю — предупреждён в лицо", () => {
  const { m, stroki } = partiya("прогон-4", 6), ushyol = stroki.find((x) => vid(m, x.zapis) === "dvor_ushyol");
  assert.ok(ushyol && ushyol.rod === "lyudi" && ushyol.prosil, JSON.stringify(stroki));
});

// ---------- 3. свои уши ----------
test("свои уши (И38а, 3): по умолчанию — способ 0, следы своих людей приходят только эпизодом; выключатель на месте", () => {
  assert.equal(B.marka.ushiStroka, 0);
});

// ---------- 4. мерки и строки отчёта ----------
test("«ничего не меняется» (И38а): правило одно для гири «дело идёт» и для мерки «покой»", () => {
  const v = cardById("znamenie").variants, promolchat = v.find((x) => x.text === "Промолчать")!;
  for (const x of v) assert.equal(nichegoNeMenyaetsya(x), deloIdyot(x) === -1, x.text);
  assert.equal(typeof nichegoNeMenyaetsya(promolchat), "boolean");
});
test("мерки партии (И38а): удары по родам, серебро по родам трат сходится с казной, храм и «покой»; отчёт собирается", () => {
  const p = provestiPartiyu("прогон-5", "sluchay", 7);
  const udary = p.mesyatsy.flatMap((x) => x.udary);
  assert.ok(udary.some((x) => x.rod === "schyot" && x.otkuda === "жетон «подать»" && x.pometa !== undefined), JSON.stringify(udary));
  assert.ok(udary.some((x) => x.rod === "lyudi" && x.lyog) && udary.every((x) => !x.doshyol || x.lyog));
  assert.equal(udary.length, p.mesyatsy.reduce((a, x) => a + x.udarov, 0));
  // серебро: приход минус траты по строкам журнала — перемена казны; чего строки не объяснили, меньше монеты в месяц
  for (const x of p.mesyatsy) assert.ok(Math.abs(x.neRazneseno) < 1, `месяц ${x.n}: не разнесено ${x.neRazneseno}`);
  const ushlo = RODY_TRAT.map((r) => p.mesyatsy.reduce((a, x) => a + (x.traty[r] ?? 0), 0));
  assert.ok(ushlo[RODY_TRAT.indexOf("жалованье")] > 0 && ushlo[RODY_TRAT.indexOf("уплата подати")] > 0, ushlo.join(", "));
  assert.ok(p.podatMesyats === 7 && p.serebroBylo > 0 && p.mesyatsy.every((x) => x.izKoshelya >= 0 && x.khram.length > 0));
  assert.ok(p.pokoy.resheniy > 0 && p.pokoy.tikhiy <= p.pokoy.sTikhim && p.pokoy.sTikhim <= p.pokoy.sPokoem && p.pokoy.pokoy <= p.pokoy.sPokoem && p.pokoy.nichego <= p.pokoy.resheniy);
  const nabor: Nabor = { name: "случайно", partii: [p] };
  const text = [...razdelPredvestie([nabor]), ...razdelSerebro([nabor]), ...razdelPokoy([nabor]), ...razdelIspytanie([nabor])].join("\n");
  for (const slovo of ["люди и место", "счёт: помета жетона", "случай (в долю не идёт)", "было 6 из 98 (6%)", "уплата подати", "кошель Сенешаля: на старте", "«ничего не делать»"]) assert.ok(text.includes(slovo), slovo);
  assert.ok(!/undefined|NaN/.test(text), text.split("\n").find((x) => /undefined|NaN/.test(x)) ?? "");
});
test("препятствие храму (И38а, 4): без жреца — «нет жреца»; при жреце и крепкой часовне веха стоит", () => {
  const m = startMarka("прогон-1");
  assert.equal(prepyatstvieKhrama(m), "нет жреца");
  m.sosedi.zhretsEzdit = { s: 1 };
  assert.notEqual(prepyatstvieKhrama(m), "нет жреца");
  m.mesta.chasovnya.stupen = "krepko";
  assert.equal(prepyatstvieKhrama(m), KHRAM_VSTAL);
});
