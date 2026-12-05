// Знание нового ядра — «месяц текстом», слой следов (задача И37б; docs/design/svyazi.md, разделы 13–19 и 27; docs/design/srez.md, раздел 21):
// носитель следа по каналу, «дойдёт ли», ясность и срок, молва и навет, пять источников; записи Сенешаля и пометка «проверить»; знакомство, догадка,
// раскрытие и дело по следу (145); доклады с пристрастием; свои уши (146); тайны Сенешаля наружу; счёт предвестия.
import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { BALANCE as B, resetBalance } from "../src/sim/balance";
import { DECK, cardById, type DeckCard, type OutcomeFields } from "../src/data/deck";
import { u } from "../src/data/conditions";
import type { Approach, Bias, BiasTheme } from "../src/data/types";
import { TEMA_DELA, TYAZHEST } from "../src/data/marka/znanie";
import { Rng } from "../src/sim/rng";
import { startMarka } from "../src/sim/marka/start";
import { chelovek, cherezDekad, cherezMesyatsev, paraKey, schyotKogda, seat, znakomstvo, type Marka, type PersonId, type Ref, type Sled } from "../src/sim/marka/state";
import { zapis, zapisat } from "../src/sim/marka/journal";
import { MESTA_GOSTYA, datChertu, gotovyatVSovet, portretOf } from "../src/sim/marka/people";
import { sprosit } from "../src/sim/marka/ask";
import { primenit, proveritOtlozhennoe } from "../src/sim/marka/outcome";
import { avtomat, type Igrok } from "../src/sim/marka/player";
import { poFaylu, razobratVybory } from "../src/sim/marka/choices";
import { reshitIgrokom, reshitSamo } from "../src/sim/marka/resolve";
import { provestiMesyats, provestiMesyatsy } from "../src/sim/marka/month";
import { mesyatsTekstom } from "../src/sim/marka/text";
import type { GdeSeneshal } from "../src/sim/marka/collect";
import {
  dostavit, gromkoe, molvaNa, osmotr, peredat, polozhit, prinyatZhaloby, sdvinutYasnost, sledCherty, sledStupeni, sledyKartochki, srokSleda, stykSledov, uUkha, uslyshat,
  vedomostTochno, vstrecha, zapisO, type NovyySled,
} from "../src/sim/marka/sledy";
import { dogadatsya, epizodyZnaniya, mozhnoProverit, pomechennye, pometit, poSledu, predvestie, raskryt, udar, vstretil, UDAR_PO_ISPYTANIYU, UDAR_PO_SENESHALYU } from "../src/sim/marka/znanie";
import { biasPoTeme, dolozhit, pereskazat, poTemeOf, strokDoklada, vskrytoSlovo, vskrytPristrastiya } from "../src/sim/marka/doklad";
import { stykUtechek } from "../src/sim/marka/utechki";

afterEach(() => resetBalance());

const DOMA: GdeSeneshal = { mesta: ["zamok"], vne: [], delo: "doma_v_zamke" };
const sov = (m: Marka, post: Parameters<typeof seat>[1], derevnya?: "nizhnyaya" | "verkhnyaya"): PersonId => seat(m, post, derevnya)!.kto!;
const ukho = (m: Marka, gde: string): PersonId => m.ushi.find((x) => x.gde === gde)!.kto;
// Без жребия: след ложится наверняка, тень человека шанса не трогает; нити сами следов не кладут, молва не искажается.
function navernyaka(): void {
  const M = B.marka;
  M.sledVid = M.sledUshi = M.sledDoklad = M.sledVedomost = M.sledZhaloba = M.sledMolva = M.sledMesto = 1;
  M.sledTen = 0; M.nitSledDekada = 0; M.boltaetDekada = 0; M.molvaIskazhenie = 0; M.chertaSled = 0;
}
// Скрытое дело — запись журнала с людьми на ролях.
const delo = (m: Marka, kto: Record<string, PersonId[]> = {}, izZa: Ref[] = []): Ref => zapisat(m, { chto: { rod: "bez_kartochki", vid: "test" }, kto, reshal: { kto: "nikto" }, vidimost: "skryto", izZa });
const sled = (m: Marka, x: Partial<NovyySled>): Sled => polozhit(m, { zapis: x.zapis ?? delo(m), yasnost: "zametno", text: "след", istochnik: "kartochka", ...x });
// Тот же след с ясностью ровно как названа: у человека с путаными следами («лукавство») движок сам делает её на шаг смутнее.
const rovno = (m: Marka, x: Partial<NovyySled>): Sled => { const s = sled(m, x); if (x.yasnost) s.yasnost = x.yasnost; return s; };
// Глава двора, который не сидит в совете и никому не помощник: проситель, свидетель, «мужик».
const muzhikIz = (m: Marka, derevnya: "nizhnyaya" | "verkhnyaya"): PersonId =>
  m.dvory.find((d) => d.derevnya === derevnya && !!d.glava && !m.sovet.some((x) => x.kto === d.glava || x.pomoshchniki.includes(d.glava!)) && !chelovek(m, d.glava).sluzhba)!.glava!;
const cherez = (m: Marka, dekad: number): void => { m.vremya = cherezDekad(m.vremya, dekad); };
const igrok = (i: number, podkhod?: Approach, proverit: PersonId[] = []): Igrok => ({
  name: "тест", zametki: [], plan: () => ({ dela: [] }), epizod: () => 0, variant: () => ({ i, ...(podkhod ? { podkhod } : {}) }), proverit: () => proverit,
});
const shag = (m: Marka) => ({ nMesyatsa: 1, ...m.vremya });
const pole = (m: Marka, o: OutcomeFields, extra: { roli?: Record<string, PersonId[]>; glavnyy?: PersonId } = {}): Ref => {
  const s = zapisat(m, { chto: { rod: "bez_kartochki", vid: "test" }, reshal: { kto: "igrok" }, vidimost: "na_vidu" });
  primenit(m, o, { card: cardById("kon_k_smotru"), roli: extra.roli ?? {}, reshal: { kto: "igrok" }, rng: new Rng("тест"), ...(extra.glavnyy ? { glavnyy: extra.glavnyy } : {}) }, s);
  return s;
};

// ---------- 1. следы: носитель по каналу (13.1) ----------
test("след лежит у носителя по каналу: вид — у человека, присутствие — только при Сенешале, свои уши — у того, кто служит рядом, доклад — у советника сферы", () => {
  const m = startMarka("ледоход"); navernyaka();
  const pisar = sov(m, "pisar"), klyuch = sov(m, "klyuchnik"), starosta = sov(m, "starosta", "nizhnyaya"), muzhik = muzhikIz(m, "nizhnyaya");
  // вид — сам человек; до встречи не доходит
  const vid = sled(m, { kanal: "vid", o: pisar });
  assert.deepEqual([vid.nositel, vid.doshyol, vid.pogas], [{ kto: pisar }, undefined, undefined]);
  // присутствие: Сенешаль в замке — дошло сразу; на мельнице его нет — след пропал
  assert.ok(sled(m, { kanal: "prisutstvie", mesto: "zamok" }).doshyol);
  const tam = sled(m, { kanal: "prisutstvie", mesto: "melnitsa" });
  assert.deepEqual([tam.pogas, tam.pochemu, tam.doshyol], [true, "Сенешаля там не было", undefined]);
  // свои уши: писарская слышит дела писаря, кухня — ключника; взрослый воспитанник видит ясно — на шаг яснее, мальчишка-истопник — как есть
  const uPisarya = sled(m, { kanal: "ushi", mesto: "zamok", lyudi: [pisar], yasnost: "smutno" }), uKlyuchnitsy = sled(m, { kanal: "ushi", mesto: "zamok", lyudi: [klyuch], yasnost: "smutno" });
  assert.deepEqual([uPisarya.nositel.kto, uPisarya.yasnost], [ukho(m, "pisarskaya"), "zametno"]);
  assert.deepEqual([uKlyuchnitsy.nositel.kto, uKlyuchnitsy.yasnost], [ukho(m, "kukhnya"), "smutno"]);
  // советник, что зашёл в замок, — покои; в деревне своих ушей нет: они только в замке
  assert.equal(sled(m, { kanal: "ushi", mesto: "zamok", lyudi: [starosta] }).nositel.kto, ukho(m, "pokoi"));
  assert.equal(sled(m, { kanal: "ushi", mesto: "nizhnyaya", lyudi: [starosta] }).pochemu, "рядом нет своего человека");
  // свой человек, которого Сенешаль взял с собой, в эту декаду не слышит (6.7)
  m.seneschal.sNim = [ukho(m, "pisarskaya")];
  assert.notEqual(sled(m, { kanal: "ushi", mesto: "zamok", lyudi: [pisar] }).nositel.kto, ukho(m, "pisarskaya"));
  m.seneschal.sNim = [];
  // доклад — советник сферы; о себе не докладывают
  assert.equal(sled(m, { kanal: "doklad", o: muzhik, lyudi: [klyuch, muzhik] }).nositel.kto, klyuch);
  assert.equal(sled(m, { kanal: "doklad", o: klyuch, lyudi: [klyuch] }).pochemu, "советника сферы нет: о себе не докладывают");
  // ведомость — книги писаря; жалоба — у просителя: не у того, о ком след, и не у советника
  assert.equal(sled(m, { kanal: "vedomost", o: klyuch }).nositel.kto, pisar);
  assert.equal(sled(m, { kanal: "zhaloba", o: klyuch, lyudi: [klyuch, starosta, muzhik] }).nositel.kto, muzhik);
  assert.equal(sled(m, { kanal: "zhaloba", o: klyuch, lyudi: [klyuch] }).pochemu, "жаловаться некому");
  // молва рождается на месте; угодья — по деревне, что их ведёт; место — на месте: при Сенешале видно сразу, громкое — тоже
  const molva = sled(m, { kanal: "molva", mesto: "melnitsa" });
  assert.deepEqual([molva.nositel, molva.gde, molva.doshyol], [{ mesto: "melnitsa" }, ["nizhnyaya"], undefined]);
  assert.deepEqual([sled(m, { kanal: "mesto", mesto: "melnitsa" }).doshyol, !!sled(m, { kanal: "mesto", mesto: "zamok" }).doshyol, !!sled(m, { kanal: "mesto", mesto: "melnitsa", yasnost: "gromko" }).doshyol], [undefined, true, true]);
  // след, что лёг, — у своей записи журнала; несостоявшийся — только в описи, с причиной. Общего «шанса узнать» нет: что не дошло, лежит у носителя
  for (const s of m.sledy) assert.equal(zapis(m, s.zapis).sledy.includes(s.id), !(s.pogas && !s.doshyol), `след ${s.id}`);
});

test("«дойдёт ли» (13.2): шанс — от канала; тень человека, рука против лиха, освещённое место и «замкнулся» его двигают", () => {
  const m = startMarka("ледоход"), M = B.marka; navernyaka();
  const pisar = sov(m, "pisar"), klyuch = sov(m, "klyuchnik");
  // шанс канала — ручка: ноль — не ложится
  M.sledVid = 0;
  assert.deepEqual([sled(m, { kanal: "vid", o: klyuch }).pogas, sled(m, { kanal: "vid", o: klyuch }).pochemu], [true, "не заметили"]);
  M.sledVid = 1;
  // тень: у писаря этого семени тень +1 — он на виду, следов о нём больше; у ключницы −2 — скрытна: при той же ручке её следы не ложатся
  assert.deepEqual([portretOf(m, pisar).traces.ten, portretOf(m, klyuch).traces.ten], [1, -2]);
  M.sledTen = 1; M.sledVid = B.marka.sledVid / 2;
  assert.equal(sled(m, { kanal: "vid", o: pisar }).pogas, undefined, "шанс вдвое выше — при половинной ручке след писаря ложится наверняка");
  assert.equal(sled(m, { kanal: "vid", o: klyuch }).pochemu, "не заметили");
  M.sledTen = 0; M.sledVid = 1;
  // рука: при твёрдой руке молва и жалобы почти не идут, а свои уши и присутствие работают как прежде (likho.md, 7)
  m.likho.ruka = "tvyordaya"; M.sledTvyordaya = 0;
  assert.equal(sled(m, { kanal: "molva", mesto: "korchma" }).pochemu, "люди промолчали");
  assert.equal(sled(m, { kanal: "zhaloba", o: klyuch, lyudi: [klyuch, muzhikIz(m, "nizhnyaya")] }).pochemu, "люди промолчали");
  assert.ok(!sled(m, { kanal: "ushi", mesto: "zamok", lyudi: [pisar] }).pogas && !!sled(m, { kanal: "prisutstvie", mesto: "zamok" }).doshyol);
  m.likho.ruka = "tikho";
  // освещённое место: след оттуда на шаг яснее (13.3) — и ложится вернее (ручка marka.sledOsveshcheno)
  m.mesta.korchma.osveshchenoDo = cherezMesyatsev(m.vremya, 1);
  assert.deepEqual([sled(m, { kanal: "molva", mesto: "korchma", yasnost: "smutno" }).yasnost, sled(m, { kanal: "molva", mesto: "nizhnyaya", yasnost: "smutno" }).yasnost], ["zametno", "smutno"]);
  // замкнулся после не того подхода: следов о нём меньше
  zapisO(m, klyuch).zamknulsyaDo = cherezMesyatsev(m.vremya, 1); M.sledZamknulsya = 0;
  assert.equal(sled(m, { kanal: "vid", o: klyuch }).pochemu, "не заметили");
});

test("ясность и срок (13.3–13.4): смутный живёт месяц, заметный — два, ясный — сезон, громкий — до конца года; свои уши помнят вдвое дольше; залежалый — смутнее", () => {
  const m = startMarka("ледоход"); navernyaka();
  const mesyatsev = (s: Sled): number => (schyotKogda(s.do) - schyotKogda(s.kogda)) / 9;
  assert.deepEqual((["smutno", "zametno", "yasno"] as const).map((y) => mesyatsev(sled(m, { kanal: "molva", mesto: "korchma", yasnost: y }))), [1, 2, 3]);
  assert.deepEqual(srokSleda(m, "gromko"), { god: 1, mesyats: 12, dekada: 3, otrezok: 3 });
  assert.equal(mesyatsev(sled(m, { kanal: "ushi", mesto: "zamok", lyudi: [sov(m, "klyuchnik")], yasnost: "smutno" })), 2);
  // шаг ясности: громкий не тускнеет; шагом вверх громким не стать
  assert.deepEqual([sdvinutYasnost("smutno", -1), sdvinutYasnost("zametno", 1), sdvinutYasnost("yasno", 1), sdvinutYasnost("gromko", -2)], ["smutno", "yasno", "yasno", "gromko"]);
  // след пролежал дольше половины срока — при доставке на шаг смутнее; свежий — как есть
  const svezhiy = rovno(m, { kanal: "vid", o: sov(m, "pisar"), yasnost: "yasno" }), staryy = rovno(m, { kanal: "vid", o: sov(m, "klyuchnik"), yasnost: "yasno" });
  assert.equal(dostavit(m, svezhiy).yasnost, "yasno");
  cherez(m, 6);
  assert.equal(dostavit(m, staryy).yasnost, "zametno");
  // не взяли за срок — погас; дошедший в записях не гаснет
  const nevzyatyy = rovno(m, { kanal: "vid", o: sov(m, "desyatnik"), yasnost: "smutno" });
  nevzyatyy.do = srokSleda(m, "smutno");
  cherez(m, 3);
  assert.ok(stykSledov(m).pogasli.includes(nevzyatyy));
  assert.deepEqual([nevzyatyy.pogas, nevzyatyy.pochemu, svezhiy.pogas, dostavit(m, nevzyatyy).doshyol], [true, "не взяли за срок", undefined, undefined]);
});

// ---------- молва: шаг в декаду, искажение, навет (13.5) ----------
test("молва идёт по шагу в декаду: своя деревня → корчма и вторая деревня → замок → ставка и соседи; ставочная — обратно тем же путём", () => {
  const m = startMarka("ледоход"); navernyaka();
  const verkhnyaya = sled(m, { kanal: "molva", mesto: "verkhnyaya", yasnost: "yasno" }), stavochnaya = sled(m, { kanal: "molva", mesto: "stavka", yasnost: "yasno" });
  const put = (s: Sled): string[][] => [0, 1, 2, 3].map(() => { const tut = [...(s.gde ?? [])]; cherez(m, 1); stykSledov(m); return tut; });
  assert.deepEqual(put(verkhnyaya), [["verkhnyaya"], ["verkhnyaya", "korchma", "nizhnyaya"], ["verkhnyaya", "korchma", "nizhnyaya", "zamok"], ["verkhnyaya", "korchma", "nizhnyaya", "zamok", "stavka", "sosed"]]);
  assert.deepEqual(stavochnaya.gde, ["stavka", "zamok", "korchma", "nizhnyaya", "verkhnyaya"]);
  // молва лежит там, куда дошла: её слышит тот, кто там, — вопрос словаря поводов читает то же
  const novaya = sled(m, { kanal: "molva", mesto: "nizhnyaya", yasnost: "yasno" });
  assert.deepEqual([molvaNa(m, "nizhnyaya").includes(novaya), molvaNa(m, "zamok").includes(novaya), sprosit(m, u.mesto("molva", { mesto: "nizhnyaya" }))], [true, false, true]);
  assert.equal(sprosit(m, u.mesto("molva", { mesto: "chasovnya" })), false);
  // Сенешаль слышит молву там, где он: за отрезок — по жребию (ручка); посидел с людьми — всю
  B.marka.molvaSlyshit = 0;
  assert.deepEqual(uslyshat(m, new Rng("тест"), ["nizhnyaya"]), []);
  assert.deepEqual(uslyshat(m, new Rng("тест"), ["zamok"], { posidel: true }).map((s) => s.id).sort(), [verkhnyaya.id, stavochnaya.id].sort());
  assert.deepEqual(uslyshat(m, new Rng("тест"), ["nizhnyaya"], { posidel: true, sdvig: -1 }).map((s) => [s.id, s.yasnost]), [[novaya.id, "zametno"]]);
});

test("молва искажается: прибавляет, теряет имя или меняет лицо — навет; искажение лежит у следа, Сенешаль его не видит; громкое не искажается", () => {
  const m = startMarka("ледоход"), M = B.marka; navernyaka();
  const vinovat = sov(m, "desyatnik"), drugoy = sov(m, "starosta", "nizhnyaya"), z = delo(m, { "десятник": [vinovat], "староста": [drugoy] });
  M.molvaIskazhenie = 1; M.molvaNavet = 1;
  const navet = sled(m, { kanal: "molva", mesto: "nizhnyaya", o: vinovat, zapis: z }), gromkaya = sled(m, { kanal: "molva", mesto: "nizhnyaya", o: vinovat, zapis: z, yasnost: "gromko" });
  cherez(m, 1); stykSledov(m);
  // вину повесили на другого из того же дела; кто на самом деле — хранится у следа
  assert.deepEqual([navet.iskazhenie?.chto, navet.o, navet.iskazhenie?.nastoyashchiy], ["smenil_litso", drugoy, vinovat]);
  assert.equal(gromkaya.iskazhenie, undefined);
  // без навета — прибавила или потеряла; второе искажение поверх первого не ложится
  M.molvaNavet = 0;
  const prostaya = sled(m, { kanal: "molva", mesto: "nizhnyaya", o: vinovat, zapis: z });
  cherez(m, 1); stykSledov(m);
  assert.ok(["pribavil", "poteryal"].includes(prostaya.iskazhenie!.chto) && prostaya.o === vinovat && navet.iskazhenie!.chto === "smenil_litso");
  // навет дошёл: в записях он — о невиновном; вопрос «в следах навет» отвечает о нём, а не о виноватом
  uslyshat(m, new Rng("тест"), ["nizhnyaya"], { posidel: true });
  const oRoli = (kto: PersonId) => sprosit(m, u.seneschal("navet", { rol: "тот, о ком след" }), { roli: { "тот, о ком след": [kto] } });
  assert.deepEqual([oRoli(drugoy), oRoli(vinovat)], [true, false]);
  // в тексте игрока искажения нет: он видит след как есть
  M.molvaIskazhenie = 0;
});

// ---------- пять источников (13.6) ----------
test("источники следа: строки карточки с людьми на ролях, ступень нити, черта участника, знающий болтает, перемена на месте", () => {
  const m = startMarka("ледоход"), M = B.marka; navernyaka();
  const klyuch = sov(m, "klyuchnik"), pisar = sov(m, "pisar");
  // 1. строка карточки: текст — карточки, люди — движка; «Паёк челяди» слышит кухня
  const z = delo(m, { "ключник": [klyuch] }), [payok] = sledyKartochki(m, { card: cardById("payok_chelyadi"), roli: { "ключник": [klyuch] }, gde: "zamok", glavnyy: klyuch }, z, klyuch);
  assert.deepEqual([payok.text, payok.kanal, payok.nositel.kto, payok.o, payok.istochnik, payok.zapis], ["челяди урезали паёк, ворчат", "ushi", ukho(m, "kukhnya"), klyuch, "kartochka", z]);
  // вставка по роду — по человеку на роли; оговорка «кроме …» — вариант, названный в ней, следа не кладёт
  const poSleduCard = cardById("po_sledu"), ev = { card: poSleduCard, roli: { "тот, о ком след": [klyuch] }, gde: "zamok" as const, glavnyy: klyuch };
  assert.deepEqual(sledyKartochki(m, ev, z).map((s) => s.text), ["«Сенешаль о ней спрашивал»"]);
  assert.deepEqual(sledyKartochki(m, ev, z, undefined, poSleduCard.variants.findIndex((x) => x.text === "Знать и молчать")), []);
  // след — от того, что случилось (И37е): «сожжённый первый ряд» ложится, только если писарь ряд жёг — согласился наполовину и переписал набело
  const skupshchik = { card: cardById("skupshchik_nochuet_u"), roli: { "писарь": [pisar] }, gde: "zamok" as const, glavnyy: pisar };
  const ryadSozhzhyon = (i: number) => sledyKartochki(m, skupshchik, z, pisar, i).some((s) => s.text === "сожжённый первый ряд");
  assert.deepEqual([0, 1, 2, 3].map(ryadSozhzhyon), [false, true, false, false]);
  // каналов несколько — видно по любому: по первому не легло — ложится по второму; без канала — дело само на виду: громко и сразу
  const sKanalami = (traces: DeckCard["traces"]): DeckCard => ({ ...cardById("payok_chelyadi"), traces });
  m.seneschal.mesta = ["korchma"]; m.seneschal.gde = "korchma";
  const [vtorym] = sledyKartochki(m, { card: sKanalami([{ gde: ["prisutstvie", "ushi"], text: "видели" }]), roli: { "ключник": [klyuch] }, gde: "zamok", glavnyy: klyuch }, z);
  assert.deepEqual([vtorym.kanal, vtorym.pogas], ["ushi", undefined]);
  const [naVidu] = sledyKartochki(m, { card: sKanalami([{ gde: [], text: "все видели" }]), roli: { "ключник": [klyuch] }, gde: "zamok", glavnyy: klyuch }, z);
  assert.deepEqual([naVidu.kanal, naVidu.yasnost, !!naVidu.doshyol], ["molva", "gromko", true]);
  m.seneschal.mesta = ["zamok"]; m.seneschal.gde = "zamok";
  // 2. ступень нити: у писаря идёт «азарт» — след о нити, без оговорки каталога в скобках; та же строка второй раз не ложится; спящая нить следов не кладёт
  const azart = m.niti.find((n) => n.u === pisar && n.nit === "azart")!, pervyy = sledStupeni(m, azart)!;
  assert.deepEqual([pervyy.istochnik, pervyy.o, pervyy.nit, pervyy.zapis, /[()]/.test(pervyy.text)], ["nit", pisar, { u: pisar, nit: "azart" }, 1, false]);
  const vtoroy = sledStupeni(m, azart);
  assert.ok(!vtoroy || vtoroy.text !== pervyy.text);
  azart.idyot = false;
  assert.equal(sledStupeni(m, azart), undefined);
  azart.idyot = true;
  // 3. черта участника: поступок с шансом оставляет строку следа его черты
  M.chertaSled = 1;
  const cherta = sledCherty(m, pisar, z, "zamok")!;
  assert.deepEqual([cherta.istochnik, cherta.o, typeof cherta.cherta, portretOf(m, pisar).traces.lines.some((l) => l.text === cherta.text && l.from === cherta.cherta)], ["cherta", pisar, "string", true]);
  M.chertaSled = 0;
  assert.equal(sledCherty(m, pisar, z), undefined);
  // ясный след черты открывает её в записях — знакомство скрытого не открывает; смутный — нет
  const smutnyy = rovno(m, { kanal: "vid", o: pisar, istochnik: "cherta", cherta: "Играет в кости", yasnost: "smutno" }), yasnyy = rovno(m, { kanal: "vid", o: pisar, istochnik: "cherta", cherta: "Играет в кости", yasnost: "yasno" });
  dostavit(m, smutnyy);
  assert.deepEqual(m.zapisi.lyudi[pisar].otkryto, []);
  dostavit(m, yasnyy);
  assert.deepEqual(m.zapisi.lyudi[pisar].otkryto, ["Играет в кости"]);
  // 4. держатель болтает: корчмарь держит нить писаря; «Язык без костей» — пускает о ней молву там, где живёт сам
  const korchmar = azart.derzhit!;
  assert.deepEqual(stykSledov(m).leglo, []);
  datChertu(m, korchmar, "yazyk_bez_kostey"); M.boltaetDekada = 1;
  const boltovnya = stykSledov(m).leglo.find((s) => s.o === pisar)!;
  assert.deepEqual([boltovnya.istochnik, boltovnya.kanal, boltovnya.o, boltovnya.nositel.mesto, /хвастал/.test(boltovnya.text)], ["boltaet", "molva", pisar, chelovek(m, korchmar).gde, true]);
  M.boltaetDekada = 0;
  // 5. перемена на месте: ступень места и пустой двор — след «место», крупное видно сразу
  const bylo = m.sledy.length, dvor = m.dvory.find((d) => d.derevnya === "verkhnyaya" && d.slovo === "sobiraetsya")!;
  pole(m, { mesto: { mesto: "melnitsa", v: -1 } });
  pole(m, { dvory: -1 }, { roli: { "двор": [dvor.glava!] } });
  assert.deepEqual(m.sledy.slice(bylo).map((s) => [s.istochnik, s.kanal, s.nositel.mesto, s.yasnost, !!s.doshyol]), [["mesto", "mesto", "melnitsa", "gromko", true], ["mesto", "mesto", "verkhnyaya", "gromko", true]]);
});

test("у каждой идущей нити старта строка следа ложится только с каналом; строка без канала — карточка-ступень, а не след", () => {
  navernyaka();
  for (const semya of ["ледоход", "брод", "герцог"]) {
    const m = startMarka(semya);
    for (const n of m.niti.filter((x) => x.idyot)) {
      const s = sledStupeni(m, n);
      if (s) assert.ok(s.text.length > 0 && !/[()]/.test(s.text) && s.nit?.nit === n.nit, `${semya}: ${n.nit} — «${s.text}»`);
    }
  }
});

// ---------- доставка по каналам (13.1) ----------
test("доставка: встреча берёт «вид», осмотр — след на месте, суд — жалобы, «Книги и счёт» — ведомость; громкое доходит по возвращении", () => {
  const m = startMarka("ледоход"); navernyaka();
  const pisar = sov(m, "pisar"), klyuch = sov(m, "klyuchnik"), muzhik = muzhikIz(m, "verkhnyaya");
  const vid = sled(m, { kanal: "vid", o: pisar }), naMeste = sled(m, { kanal: "mesto", mesto: "melnitsa", yasnost: "smutno" }), kniga = rovno(m, { kanal: "vedomost", o: klyuch, yasnost: "smutno" });
  const zhaloba = sled(m, { kanal: "zhaloba", o: klyuch, lyudi: [klyuch, muzhik] });
  assert.deepEqual(vstrecha(m, [klyuch]), []);
  assert.deepEqual(vstrecha(m, [pisar]).map((s) => s.id), [vid.id]);
  // осмотр — на шаг яснее: смутный след на месте становится заметным (6.6)
  assert.deepEqual(osmotr(m, ["pokosy"]), []);
  assert.deepEqual(osmotr(m, ["melnitsa"]).map((s) => [s.id, s.yasnost]), [[naMeste.id, "zametno"]]);
  // жалоба ждёт у просителя: в окне дела — там, где он живёт, по жребию; на суде разбирают все
  B.marka.zhalobaDoydyot = 0;
  assert.deepEqual(prinyatZhaloby(m, new Rng("тест"), ["verkhnyaya"], false), []);
  assert.deepEqual(prinyatZhaloby(m, new Rng("тест"), ["nizhnyaya"], true), []);
  assert.deepEqual(prinyatZhaloby(m, new Rng("тест"), ["zamok"], true).map((s) => s.id), [zhaloba.id]);
  // точная ведомость — ясно
  assert.deepEqual(vedomostTochno(m).map((s) => [s.id, s.yasnost]), [[kniga.id, "yasno"]]);
  // что дошло — в записях Сенешаля: от кого и когда; счётчик ритма считает дошедшее
  assert.deepEqual(m.zapisi.sledy.map((x) => [x.sled, x.otKogo]), [[vid.id, undefined], [naMeste.id, undefined], [zhaloba.id, muzhik], [kniga.id, pisar]]);
  assert.equal(m.ritm.mesyats.doshlo, 4);
  // в отъезде громкое копится и доходит по возвращении
  m.seneschal.gde = "stavka"; m.seneschal.mesta = [];
  const gromkiy = sled(m, { kanal: "mesto", mesto: "melnitsa", yasnost: "gromko" });
  assert.deepEqual([gromkiy.doshyol, gromkoe(m)], [undefined, []]);
  m.seneschal.gde = "zamok"; m.seneschal.mesta = ["zamok"];
  assert.deepEqual(gromkoe(m).map((s) => s.id), [gromkiy.id]);
});

// ---------- 3. знакомство, догадка, раскрытие (15–16) ----------
test("знакомство (15.1): на старте совет, челядь и воспитанников Сенешаль знает; чужой после дела — «в лицо», после нескольких — «знает», близкий — «знает хорошо»", () => {
  const m = startMarka("ледоход"), M = B.marka, pisar = sov(m, "pisar");
  const chuzhoy = Object.values(m.lyudi).find((p) => !p.net && znakomstvo(m, p.id) === "chuzhoy" && p.krug === "ostalnye")!.id;
  assert.equal(znakomstvo(m, pisar), "znaet");
  assert.equal(vstretil(m, chuzhoy), "v_litso");
  for (let i = 1; i < M.znaetVstrech - 1; i++) assert.equal(vstretil(m, chuzhoy), undefined);
  assert.equal(vstretil(m, chuzhoy), "znaet");
  // «знает хорошо» — долгая служба рядом и близость: без близости встреч мало
  chelovek(m, chuzhoy).blizost = 0;
  assert.equal(vstretil(m, chuzhoy, M.znaetKhoroshoVstrech), undefined);
  chelovek(m, chuzhoy).blizost = M.blizostBlizko;
  assert.equal(vstretil(m, chuzhoy), "znaet_khorosho");
  assert.equal(vstretil(m, m.seneschal.kto), undefined);
});

test("догадка (15.2): два следа одной цепочки о человеке, которого Сенешаль знает; чужому — нет; кого знает хорошо — хватает одного ясного; слова — по близости к правде", () => {
  const m = startMarka("ледоход"); navernyaka();
  const pisar = sov(m, "pisar"), azart = m.niti.find((n) => n.u === pisar && n.nit === "azart")!;
  const oNiti = (yasnost: Sled["yasnost"] = "smutno") => dostavit(m, rovno(m, { kanal: "vid", o: pisar, zapis: 1, nit: { u: pisar, nit: "azart" }, yasnost }));
  oNiti();
  assert.deepEqual(dogadatsya(m), [], "одного смутного следа мало");
  oNiti();
  const [d] = dogadatsya(m);
  assert.deepEqual([d.o, d.stupen, d.sledy.length, d.text.endsWith("что-то не так")], [pisar, 1, 2, true]);
  assert.deepEqual(dogadatsya(m), [], "та же догадка второй раз не складывается");
  // третий след, ясный, — догадка ближе к правде: что на самом деле и кто держит
  oNiti("yasno");
  const [blizhe] = dogadatsya(m);
  assert.deepEqual([blizhe.id, blizhe.stupen, m.zapisi.dogadki.length], [d.id, 3, 1]);
  assert.match(blizhe.text, /держит — /);
  assert.ok(chelovek(m, azart.derzhit!).imya.length > 0 && blizhe.text.includes(chelovek(m, azart.derzhit!).imya));
  // о человеке, которого Сенешаль не знает, догадки нет; узнал — есть
  const muzhik = muzhikIz(m, "verkhnyaya"), z = delo(m, { "мужик": [muzhik] });
  assert.equal(znakomstvo(m, muzhik), "v_litso");
  for (let i = 0; i < 2; i++) dostavit(m, sled(m, { kanal: "vid", o: muzhik, zapis: z }));
  assert.deepEqual(dogadatsya(m), []);
  zapisO(m, muzhik).znakomstvo = "znaet";
  assert.deepEqual(dogadatsya(m).map((x) => [x.o, x.stupen]), [[muzhik, 1]]);
  // кого знает хорошо — хватает одного ясного следа; цепочка — по «из-за чего»: след причины и след следствия — об одном
  const klyuch = sov(m, "klyuchnik"), prichina = delo(m, { "ключник": [klyuch] }), sledstvie = delo(m, { "ключник": [klyuch] }, [prichina]);
  zapisO(m, klyuch).znakomstvo = "znaet_khorosho";
  dostavit(m, rovno(m, { kanal: "vid", o: klyuch, zapis: prichina, yasnost: "yasno" }));
  const [odin] = dogadatsya(m);
  assert.deepEqual([odin.o, odin.sledy.length], [klyuch, 1]);
  dostavit(m, sled(m, { kanal: "vid", o: klyuch, zapis: sledstvie }));
  assert.deepEqual(dogadatsya(m).map((x) => [x.id, x.sledy.length]), [[odin.id, 2]]);
  // о деле на виду и о доложенном догадка не нужна: это весть
  const desyatnik = sov(m, "desyatnik"), naVidu = zapisat(m, { chto: { rod: "bez_kartochki", vid: "test" }, kto: { "десятник": [desyatnik] }, reshal: { kto: "nikto" }, vidimost: "na_vidu" });
  for (let i = 0; i < 2; i++) dostavit(m, sled(m, { kanal: "vid", o: desyatnik, zapis: naVidu }));
  assert.deepEqual(dogadatsya(m), []);
});

test("догадка честна, но может стоять на навете: тогда она — не о том человеке; раскрытие возвращает след тому, о ком дело", () => {
  const m = startMarka("ледоход"), M = B.marka; navernyaka();
  const vinovat = sov(m, "desyatnik"), nevinnyy = sov(m, "lovchiy"), z = delo(m, { "десятник": [vinovat], "ловчий": [nevinnyy] });
  M.molvaIskazhenie = 1; M.molvaNavet = 1;
  const navety = [0, 1].map(() => sled(m, { kanal: "molva", mesto: "verkhnyaya", o: vinovat, zapis: z }));
  cherez(m, 1); stykSledov(m);
  uslyshat(m, new Rng("тест"), ["verkhnyaya"], { posidel: true });
  const [d] = dogadatsya(m);
  assert.deepEqual([d.o, d.naLozhnom, navety.every((s) => s.o === nevinnyy)], [nevinnyy, true, true]);
  // спросили невиновного — правда вышла: молва лгала; след вернулся к виноватому, догадки о невиновном больше нет
  const r = raskryt(m, nevinnyy, z)!;
  assert.match(r.text, /молва лгала/);
  assert.deepEqual([navety.map((s) => [s.o, s.raskryt]), m.zapisi.dogadki.filter((x) => x.o === nevinnyy)], [[[vinovat, true], [vinovat, true]], []]);
});

test("раскрытие (16.2): открывается причина в пределах одного человека и его нити; ссылка наружу — новой догадкой «за ним кто-то стоит»", () => {
  const m = startMarka("ледоход"); navernyaka();
  const pisar = sov(m, "pisar"), skupshchik = m.sily.ratsha.lyudi.zaimodavets, azart = m.niti.find((n) => n.u === pisar && n.nit === "azart")!;
  // цепочка: чужое дело (заимодавец) → дело писаря; след — о деле писаря
  const chuzhoe = delo(m, { "заимодавец": [skupshchik] }), svoyo = delo(m, { "писарь": [pisar] }, [chuzhoe]);
  for (let i = 0; i < 2; i++) dostavit(m, sled(m, { kanal: "vid", o: pisar, zapis: svoyo }));
  const oNiti = dostavit(m, sled(m, { kanal: "vid", o: pisar, zapis: 1, nit: { u: pisar, nit: "azart" } }));
  assert.equal(dogadatsya(m).length, 1);
  const r = raskryt(m, pisar, svoyo)!, rz = zapis(m, r.zapis);
  // раскрытие — событие: запись журнала «на виду» с метой «узнали»; в раскрытом — она и дело писаря, но не чужое
  assert.deepEqual([rz.chto, rz.vidimost, rz.metki.includes("узнали"), rz.kto], [{ rod: "bez_kartochki", vid: "raskrytie" }, "na_vidu", true, { "раскрыт": [pisar] }]);
  assert.deepEqual([m.zapisi.raskryto.includes(r.zapis), m.zapisi.raskryto.includes(svoyo), m.zapisi.raskryto.includes(chuzhoe)], [true, true, false]);
  // нить открыта: что было, кто держит; Сенешаль теперь среди знающих, человека он знает хорошо; следы причины раскрыты, догадка стала знанием
  assert.match(r.text, /держит — /);
  assert.deepEqual([azart.znayut.includes(m.seneschal.kto), znakomstvo(m, pisar), oNiti.raskryt, m.zapisi.dogadki.filter((d) => d.o === pisar).length], [true, "znaet_khorosho", true, 0]);
  // наружу — не целиком: о заимодавце только догадка
  const naruzhu = m.zapisi.dogadki.find((d) => d.o === skupshchik)!;
  assert.deepEqual([naruzhu.zaKem, /кто-то стоит$/.test(naruzhu.text)], [r.zapis, true]);
  // раскрытое в новую догадку не идёт; о том, у кого скрывать нечего, раскрывать нечего
  assert.deepEqual(dogadatsya(m), []);
  const chistyy = Object.values(m.lyudi).find((p) => !p.net && p.id !== m.seneschal.kto && !m.niti.some((n) => n.u === p.id))!.id;
  assert.equal(raskryt(m, chistyy, svoyo), null);
});

// ---------- 2. записи и пометка «проверить»; дело по следу — карточка 145 (14, 16.3) ----------
// Писарь под подозрением: два смутных следа его нити «азарт» в записях — догадка; помечено «проверить».
function podozrenie(m: Marka): { pisar: PersonId; sledy: Sled[] } {
  navernyaka();
  const pisar = sov(m, "pisar"), sledy = [0, 1].map(() => dostavit(m, rovno(m, { kanal: "vid", o: pisar, zapis: 1, istochnik: "nit", nit: { u: pisar, nit: "azart" }, yasnost: "smutno" })));
  dogadatsya(m);
  pometit(m, [pisar]);
  return { pisar, sledy };
}
test("пометка «проверить» (14, 16.3): заметка на догадке — и «По следу» становится эпизодом там, где Сенешаль и этот человек; иначе дело выносится на стол", () => {
  const m = startMarka("ледоход"), klyuch = sov(m, "klyuchnik");
  assert.deepEqual([mozhnoProverit(m), pomechennye(m), epizodyZnaniya(m, DOMA, { n: 0 })], [[], [], []]);
  const { pisar } = podozrenie(m);
  assert.deepEqual([mozhnoProverit(m).map((x) => x.o), pomechennye(m), m.zapisi.dogadki[0].proverit], [[pisar], [pisar], true]);
  // пометить можно только то, что есть в записях: о ключнице ни догадки, ни ясного следа
  assert.deepEqual(pometit(m, [klyuch]), []);
  assert.equal(sprosit(m, u.seneschal("zapis", { rol: "тот, о ком след" }), { roli: { "тот, о ком след": [pisar] } }), true);
  // писарь живёт в замке: Сенешаль дома — эпизод в окне; в объезде деревни — нет
  const [ev] = epizodyZnaniya(m, DOMA, { n: 0 });
  assert.deepEqual([ev.card.id, ev.glavnyy, ev.gde, ev.stol], ["po_sledu", pisar, "zamok", true]);
  assert.deepEqual(epizodyZnaniya(m, { mesta: ["verkhnyaya"], vne: [], delo: "obezd_derevni" }, { n: 0 }), []);
  // не взял в окне — дело ждёт стола, пометка остаётся; второго эпизода о том же в этом месяце нет
  const r = reshitSamo(m, ev, true);
  assert.deepEqual([r.itog, m.stol.map((d) => [d.otkuda, d.card]), pomechennye(m)], ["na_stol", [["sled", "po_sledu"]], [pisar]]);
  assert.deepEqual(epizodyZnaniya(m, DOMA, { n: 0 }), []);
  // файл выборов: «проверить: писарь»; кого в записях нет — в заметки
  const fayl = poFaylu(razobratVybory("месяц 1\nпроверить: писарь, ключница\n"), avtomat("ледоход"));
  assert.deepEqual(fayl.proverit(m, shag(m), mozhnoProverit(m)), [pisar]);
  assert.equal(fayl.zametki.filter((x) => /пометить «проверить» некого/.test(x)).length, 1);
  // автомат помечает одну догадку в месяц; ясный след без догадки оставляет лежать
  assert.deepEqual(avtomat("ледоход").proverit(m, shag(m), [{ o: pisar, pochemu: "догадка: …" }, { o: klyuch, pochemu: "догадка: …" }, { o: klyuch, pochemu: "ясный след: …" }]), [pisar]);
  assert.deepEqual(avtomat("ледоход").proverit(m, shag(m), [{ o: klyuch, pochemu: "ясный след: …" }]), []);
});

test("145 «По следу»: спросить прямо — раскрытие при верном подходе, не тот подход — замкнётся; проверить делом — следы ясны; знать и молчать — крючок", () => {
  const sPisarem = () => { const m = startMarka("ледоход"), x = podozrenie(m); return { m, ...x, ev: poSledu(m, x.pisar, 1, ["zamok"])! }; };
  // спросить прямо: подход, который работает, — признание: раскрытие; пометка снята, знакомство — «знает хорошо»
  const a = sPisarem(), podkhody = portretOf(a.m, a.pisar).approach;
  const ra = reshitIgrokom(a.m, a.ev, igrok(0, podkhody.da[0]), shag(a.m), true);
  assert.ok(zapis(a.m, ra.zapis).izmenilos.some((x) => x.stroka === 23 && x.text.startsWith("раскрыто — ")));
  assert.deepEqual([a.m.zapisi.raskryto.length > 0, pomechennye(a.m), a.sledy.every((s) => s.raskryt), znakomstvo(a.m, a.pisar)], [true, [], true, "znaet_khorosho"]);
  // не тот подход — замкнулся: раскрытия нет, следов о нём месяц меньше, обида
  const b = sPisarem();
  reshitIgrokom(b.m, b.ev, igrok(0, podkhody.net[0]), shag(b.m), true);
  assert.deepEqual([b.m.zapisi.raskryto, b.m.zapisi.lyudi[b.pisar].zamknulsyaDo, b.m.pamyat.some((x) => x.u === b.pisar && x.znak === "obida")], [[], cherezMesyatsev(b.m.vremya, B.marka.zamknulsyaMesyatsev), true]);
  // проверить делом: смутные следы о нём становятся ясными; дело «Книги и счёт» встаёт в план; он знает, что под подозрением
  const c = sPisarem(), rc = reshitIgrokom(c.m, c.ev, igrok(1), shag(c.m), true);
  assert.deepEqual([c.sledy.map((s) => s.yasnost), c.m.seneschal.plan.some((p) => p.delo === "knigi_i_schyot"), zapis(c.m, rc.zapis).metki.includes("узнали")], [["yasno", "yasno"], true, true]);
  assert.equal(sprosit(c.m, u.bylo("uznali", { rol: "тот, о ком след" }), { roli: { "тот, о ком след": [c.pisar] } }), true);
  // знать и молчать: его нить засыпает, у Сенешаля тайна «крючок» и тягота; человек служит из страха
  const d = sPisarem(), tyagota = d.m.seneschal.tyagota;
  reshitIgrokom(d.m, d.ev, igrok(2), shag(d.m), true);
  assert.deepEqual([d.m.niti.find((n) => n.u === d.pisar && n.nit === "azart")!.idyot, d.m.tayny.some((t) => t.id === "kryuchok"), d.m.seneschal.tyagota > tyagota], [false, true, true]);
  assert.ok(d.m.popravki.some((x) => x.u === d.pisar && x.chto === "strakh" && x.v === 1));
  // что Сенешаль решил сам, следов карточки не кладёт: он это знает и так
  assert.equal(d.m.sledy.filter((s) => s.istochnik === "kartochka").length, 0);
});

test("145, «Открыть при людях»: если в следах навет — бьёт по Сенешалю: невиновный в обиде, слово слабеет; следы честные — нет", () => {
  const otkryt = (navet: boolean): { bylo: number; stalo: number; obida: boolean } => {
    const m = startMarka("ледоход"), M = B.marka; navernyaka();
    const vinovat = sov(m, "desyatnik"), nevinnyy = sov(m, "lovchiy"), z = delo(m, { "десятник": [vinovat], "ловчий": [nevinnyy] });
    M.molvaIskazhenie = navet ? 1 : 0; M.molvaNavet = 1;
    for (let i = 0; i < 2; i++) sled(m, { kanal: "molva", mesto: "verkhnyaya", o: navet ? vinovat : nevinnyy, zapis: z });
    cherez(m, 1); stykSledov(m);
    uslyshat(m, new Rng("тест"), ["verkhnyaya"], { posidel: true });
    dogadatsya(m); pometit(m, [nevinnyy]);
    const bylo = m.avtoritet;
    reshitIgrokom(m, poSledu(m, nevinnyy, 1)!, igrok(3), shag(m), true);
    cherez(m, 1);
    proveritOtlozhennoe(m, new Rng("тест"), () => undefined);
    return { bylo, stalo: m.avtoritet, obida: m.pamyat.some((x) => x.u === nevinnyy && x.kto === m.seneschal.kto && x.znak === "obida") };
  };
  const sNavetom = otkryt(true), chestno = otkryt(false);
  assert.deepEqual([sNavetom.stalo - sNavetom.bylo, sNavetom.obida], [-1, true]);
  assert.deepEqual([chestno.stalo - chestno.bylo, chestno.obida], [0, false]);
});

// ---------- 4. доклады с пристрастием (17) ----------
// Советник с заданным пристрастием. Ловчий семени «ледоход» докладывает без пристрастия — он «Как на духу»; десятник преуменьшает — по натуре;
// остальные пристрастия десятнику даёт черта мешка. «Сгущает» в мешке черт нет — оно бывает только от натуры: его строку проверяет пересказ с названным пристрастием.
const CHERTA_PRISTRASTIYA: Partial<Record<Bias, string>> = { priukrashivaet: "khvastun", pryachet: "sor_iz_izby", vygorazhivaet: "kumovya", chernit: "glaza_zavidushchie", znameniya: "chtit_primety" };
function sPristrastiem(bias: Bias): { m: Marka; kto: PersonId; post: "lovchiy" | "desyatnik"; drugoy: PersonId } {
  const m = startMarka("ледоход"), post = bias === "bez" ? "lovchiy" : "desyatnik", kto = sov(m, post), drugoy = sov(m, bias === "bez" ? "desyatnik" : "lovchiy");
  navernyaka();
  // строк — с запасом: эти тесты о том, что пристрастие делает со строкой; счёт строк проверяет свой тест
  B.marka.dokladStrokDo = 12;
  if (CHERTA_PRISTRASTIYA[bias]) datChertu(m, kto, CHERTA_PRISTRASTIYA[bias]!);
  assert.equal(portretOf(m, kto).voice.bias, bias, `пристрастие ${bias}`);
  return { m, kto, post, drugoy };
}
// Вариант колоды с нужным исходом и запись журнала о нём: решал человек, дело скрыто.
const variant = (da: (o: OutcomeFields, v: DeckCard["variants"][number]) => boolean, level?: string): { card: DeckCard; i: number } => {
  for (const card of DECK) for (const [i, v] of card.variants.entries()) if ((!level || card.level === level) && !card.thread && !v.outcome.nit && da(v.outcome, v)) return { card, i };
  throw new Error("В колоде нет такого варианта");
};
const odnoPole = (o: OutcomeFields, pole: string): boolean => Object.keys(o).filter((k) => k !== "text").join() === pole;
const chistyy = (v: DeckCard["variants"][number]): boolean => !v.derzhit?.length && !v.likes.includes("dengi");
const ubytok = () => variant((o, v) => o.serebro === -1 && odnoPole(o, "serebro") && chistyy(v), "dolzhnostnoe");
const beda = () => variant((o, v) => (o.dvory ?? 0) < 0 && odnoPole(o, "dvory") && chistyy(v));
const dobro = () => variant((o, v) => (o.dvory ?? 0) > 0 && odnoPole(o, "dvory") && chistyy(v));
const sebe = () => variant((o, v) => v.likes.includes("dengi") || !!v.derzhit?.length, "dolzhnostnoe");
const reshil = (m: Marka, x: { card: DeckCard; i: number }, reshal: PersonId, kto: PersonId[] = [reshal]): Ref => zapisat(m, {
  chto: { rod: "kartochka", card: x.card.id, n: x.card.n }, kto: { "люди": kto }, reshal: { kto: "chelovek", id: reshal }, vidimost: "skryto", gde: "kromka",
  vybor: { variant: x.card.variants[x.i].text, i: x.i, giri: [] },
});
const dokladOf = (m: Marka, kto: PersonId) => dolozhit(m).doklady.find((d) => d.kto === kto);
const slovo = (text: string): string => text.split("; ").at(-1)!.split(" — ")[0];

test("доклад (17): советник пересказывает, что знает, — где решал сам или был участником; о себе не докладывает, кроме «Как на духу»; строка — след «доклад»", () => {
  const { m, kto, drugoy } = sPristrastiem("bez");
  const svoyo = reshil(m, ubytok(), kto), chuzhoe = reshil(m, ubytok(), drugoy), sNim = reshil(m, beda(), drugoy, [drugoy, kto]);
  // личное, где решал сам, — о себе: десятник о таком молчит; ловчий «Как на духу» докладывает и о себе
  const lichnoeLovchego = reshil(m, variant(() => true, "lichnoe"), kto), lichnoeDesyatnika = reshil(m, variant(() => true, "lichnoe"), drugoy);
  const vse = dolozhit(m).doklady, d = vse.find((x) => x.kto === kto)!, dDrugogo = vse.find((x) => x.kto === drugoy)!;
  const stroka = (z: Ref) => d.stroki.find((x) => x.zapis === z)!;
  assert.deepEqual([d.pristrastie, d.govorit, d.stroki.map((x) => x.zapis).sort((a, b) => a - b), d.umolchal], ["bez", kto, [svoyo, sNim, lichnoeLovchego], []]);
  assert.ok(!d.stroki.some((x) => x.zapis === chuzhoe), "чего не знает — о том не докладывает");
  assert.ok(![...dDrugogo.stroki.map((x) => x.zapis), ...dDrugogo.umolchal].includes(lichnoeDesyatnika), "о себе десятник не докладывает");
  // без пристрастия — как есть: убыток — «убыток», ушедший двор — «беда»; правда и сказанное совпадают
  assert.deepEqual([svoyo, sNim].map((z) => [slovo(stroka(z).text), stroka(z).pravda]), [["убыток", undefined], ["беда", undefined]]);
  assert.match(stroka(svoyo).text, /решил сам|решила сама/);
  assert.match(stroka(sNim).text, /решал десятник|решала десятница/);
  // строка лежит в записях дошедшим следом канала «доклад» — от советника; в счёт следов месяца не идёт
  const s = m.sledy.find((x) => x.id === stroka(svoyo).sled)!;
  assert.deepEqual([s.kanal, s.istochnik, s.nositel.kto, s.zapis, !!s.doshyol, s.iskazhenie, m.ritm.mesyats.doshlo], ["doklad", "doklad", kto, svoyo, true, undefined, 0]);
  assert.ok(m.zapisi.sledy.some((x) => x.sled === s.id && x.otKogo === kto));
  // второй доклад — только о новом; слёг — за советника говорит первый помощник
  assert.equal(dokladOf(m, kto), undefined);
  cherez(m, 1);
  reshil(m, ubytok(), kto);
  chelovek(m, kto).slyogDo = cherezMesyatsev(m.vremya, 1);
  assert.equal(dokladOf(m, kto)!.govorit, seat(m, "lovchiy")!.pomoshchniki[0]);
});

test("пристрастие меняет строку доклада: сгущает, преуменьшает, приукрашивает, прячет, выгораживает, чернит, видит знамения", () => {
  const sledDoklada = (m: Marka, z: Ref): Sled => m.sledy.find((s) => s.zapis === z && s.istochnik === "doklad")!;
  // сгущает: убыток — «беда»; искажение — у строки; без ущерба сгущать нечего
  const a = sPristrastiem("bez"), aSeat = seat(a.m, "lovchiy")!, aStroka = pereskazat(a.m, aSeat, "sgushchaet", zapis(a.m, reshil(a.m, ubytok(), a.kto)), new Rng("тест"))!;
  assert.deepEqual([slovo(aStroka.text), aStroka.iskazhenie?.chto, !!aStroka.pravda], ["беда", "pribavil", true]);
  assert.equal(pereskazat(a.m, aSeat, "sgushchaet", zapis(a.m, reshil(a.m, dobro(), a.kto)), new Rng("тест"))!.iskazhenie, undefined);
  // преуменьшает: беда — «убыток»; мелочь пропадает — в докладе о ней ни слова
  const b = sPristrastiem("preumenshaet"), bMeloch = reshil(b.m, ubytok(), b.kto), bBeda = reshil(b.m, beda(), b.kto), bd = dokladOf(b.m, b.kto)!;
  assert.deepEqual([bd.stroki.map((x) => [x.zapis, slovo(x.text)]), bd.umolchal, sledDoklada(b.m, bBeda).iskazhenie?.chto], [[[bBeda, "убыток"]], [bMeloch], "poteryal"]);
  // приукрашивает: своё дело — «к добру»; чужую заслугу — себе
  const c = sPristrastiem("priukrashivaet"), cSvoyo = reshil(c.m, ubytok(), c.kto), cChuzhoe = reshil(c.m, dobro(), c.drugoy, [c.drugoy, c.kto]), cd = dokladOf(c.m, c.kto)!;
  assert.equal(slovo(cd.stroki.find((x) => x.zapis === cSvoyo)!.text), "к добру");
  assert.match(cd.stroki.find((x) => x.zapis === cChuzhoe)!.text, /решил сам|решила сама/);
  assert.deepEqual([sledDoklada(c.m, cChuzhoe).o, sledDoklada(c.m, cChuzhoe).iskazhenie?.chto, sledDoklada(c.m, cChuzhoe).iskazhenie?.nastoyashchiy], [c.kto, "smenil_litso", c.drugoy]);
  // прячет: запись, где решил себе в пользу или за спиной, в доклад не входит; обычная — входит
  const d = sPristrastiem("pryachet"), dSebe = reshil(d.m, sebe(), d.kto), dObychnoe = reshil(d.m, ubytok(), d.kto), dd = dokladOf(d.m, d.kto)!;
  assert.deepEqual([dd.stroki.map((x) => x.zapis), dd.umolchal], [[dObychnoe], [dSebe]]);
  // выгораживает: своего — первого помощника — не называет, вину смягчает
  const e = sPristrastiem("vygorazhivaet"), svoy = seat(e.m, e.post)!.pomoshchniki[0]!;
  reshil(e.m, beda(), svoy, [svoy, e.kto]);
  const ed = dokladOf(e.m, e.kto)!;
  assert.deepEqual([slovo(ed.stroki[0].text), /решал один из наших/.test(ed.stroki[0].text), ed.stroki[0].text.includes(chelovek(e.m, svoy).imya)], ["убыток", true, false]);
  // чернит: вину соперника прибавляет; свою переносит на него
  const f = sPristrastiem("chernit"), vrag = f.drugoy;
  f.m.otnosheniya[paraKey(f.kto, vrag)] = -B.marka.vrazhda;
  const fEgo = reshil(f.m, ubytok(), vrag, [vrag, f.kto]), fSvoyo = reshil(f.m, ubytok(), f.kto, [f.kto, vrag]), fd = dokladOf(f.m, f.kto)!;
  assert.equal(slovo(fd.stroki.find((x) => x.zapis === fEgo)!.text), "беда");
  assert.deepEqual([sledDoklada(f.m, fSvoyo).o, sledDoklada(f.m, fSvoyo).iskazhenie?.nastoyashchiy], [vrag, f.kto]);
  // видит знамения: причину объясняет приметой
  const g = sPristrastiem("znameniya");
  reshil(g.m, ubytok(), g.kto);
  assert.match(dokladOf(g.m, g.kto)!.stroki[0].text, /убыток — это знак: /);
});

test("пристрастие узнаётся (17): доклад разошёлся с ясным следом или с другим докладом — дальше доклады идут с пометой; умолчанное вскрывает ясный след", () => {
  // приукрашивает — и о той же записи дошёл ясный след
  const a = sPristrastiem("priukrashivaet"), az = reshil(a.m, ubytok(), a.kto);
  assert.equal(dokladOf(a.m, a.kto)!.izvestno, false);
  assert.deepEqual(vskrytPristrastiya(a.m), []);
  dostavit(a.m, rovno(a.m, { kanal: "vid", o: a.kto, zapis: az, yasnost: "zametno" }));
  assert.deepEqual(vskrytPristrastiya(a.m), [], "заметного следа мало — нужен ясный");
  dostavit(a.m, rovno(a.m, { kanal: "vid", o: a.kto, zapis: az, yasnost: "yasno" }));
  assert.deepEqual(vskrytPristrastiya(a.m), [{ kto: a.kto, pristrastie: "priukrashivaet" }]);
  assert.deepEqual([a.m.zapisi.lyudi[a.kto].pristrastie, vskrytPristrastiya(a.m)], [true, []]);
  // дальше его доклады идут с пометой — и в тексте месяца
  cherez(a.m, 1); reshil(a.m, ubytok(), a.kto);
  assert.equal(dokladOf(a.m, a.kto)!.izvestno, true);
  // разошёлся с другим докладом: о той же записи ловчий доложил как есть
  const b = sPristrastiem("priukrashivaet");
  reshil(b.m, ubytok(), b.kto, [b.kto, b.drugoy]);
  assert.equal(dolozhit(b.m).doklady.length, 2);
  assert.deepEqual(vskrytPristrastiya(b.m), [{ kto: b.kto, pristrastie: "priukrashivaet" }]);
  // строка без искажения пристрастия не выдаёт
  const c = sPristrastiem("priukrashivaet");
  reshil(c.m, dobro(), c.kto, [c.kto, c.drugoy]);
  dolozhit(c.m);
  assert.deepEqual(vskrytPristrastiya(c.m), []);
  // прячет: о спрятанной записи дошёл ясный след
  const d = sPristrastiem("pryachet"), dz = reshil(d.m, sebe(), d.kto);
  dolozhit(d.m);
  assert.ok(d.m.sledy.some((s) => s.zapis === dz && s.istochnik === "doklad" && s.pogas && s.pochemu === "умолчал: прячет"));
  assert.deepEqual(vskrytPristrastiya(d.m), []);
  dostavit(d.m, rovno(d.m, { kanal: "vid", o: d.kto, zapis: dz, yasnost: "yasno" }));
  assert.deepEqual(vskrytPristrastiya(d.m), [{ kto: d.kto, pristrastie: "pryachet" }]);
});

// ---------- 4а. ответы автора на вопросы И37б (И37б2; srez.md, 22) ----------
test("доклад скуп (И37б2, И37ж): две строки — сначала свои решения, по тяжести, потом чужие; общительному — на строку больше, молчуну — на строку меньше, не меньше одной", () => {
  const { m, kto, drugoy } = sPristrastiem("bez"), obshchitelnost = (v: number): number => { chelovek(m, kto).natura!.signs.obshchitelnost = v; return strokDoklada(m, kto); };
  resetBalance(); navernyaka();
  assert.deepEqual([B.marka.dokladStrokDo, strokDoklada(m, kto)], [2, 2]);
  const meloch = reshil(m, ubytok(), kto), chuzhayaBeda = reshil(m, beda(), drugoy, [drugoy, kto]), svoyaBeda = reshil(m, beda(), kto), eshchyo = reshil(m, ubytok(), drugoy, [drugoy, kto]);
  const d = dokladOf(m, kto)!;
  // дело стоит в докладе у того, кто его решал (И37ж): свои решения — первыми, по тяжести; чужая беда по счёту строк не вошла
  assert.deepEqual([d.strokDo, d.stroki.map((x) => x.zapis), d.umolchal], [2, [svoyaBeda, meloch], []]);
  // что не вошло — не «умолчал»: следа о нём нет вовсе, Сенешалю оно неизвестно
  for (const z of [chuzhayaBeda, eshchyo]) assert.ok(!m.sledy.some((s) => s.zapis === z && s.nositel.kto === kto), "о не вошедшем по счёту строк следа нет");
  // общительный и молчун — те же признаки, что у невзятого следа: заметная общительность и заметная замкнутость
  assert.deepEqual([obshchitelnost(3), obshchitelnost(-3), obshchitelnost(0)], [3, 1, 2]);
  B.marka.dokladStrokDo = 1;
  assert.deepEqual([obshchitelnost(3), obshchitelnost(-3)], [2, 1], "меньше одной строки не бывает");
  // ключница «ледохода» — молчунья: «молчит» о чужих тайнах — та же строка короче
  resetBalance();
  assert.equal(strokDoklada(m, sov(m, "klyuchnik")), 1);
  // «прячет» по не вошедшему не вскрывается: спрятанная мелочь в счёт строк не попала — «умолчал» о ней нет, ясный след пристрастия не выдаёт
  const p = sPristrastiem("pryachet");
  resetBalance(); navernyaka();
  const sebeVPolzu = sebe(), spryatano = reshil(p.m, sebeVPolzu, p.kto);
  reshil(p.m, beda(), p.kto); reshil(p.m, beda(), p.kto);
  assert.ok(ushcherbSlovo(p.m, p.kto, spryatano) !== "беда", "спрятанное легче беды");
  const pd = dokladOf(p.m, p.kto)!;
  assert.deepEqual([pd.stroki.length, pd.umolchal], [strokDoklada(p.m, p.kto), []]);
  dostavit(p.m, rovno(p.m, { kanal: "vid", o: p.kto, zapis: spryatano, yasnost: "yasno" }));
  assert.deepEqual(vskrytPristrastiya(p.m), []);
});

// Вариант колоды из дел одной темы пристрастия: должностное или выше, с тратой серебра, без нити и без выгоды себе.
const vTeme = (tema: BiasTheme, krome: BiasTheme): { card: DeckCard; i: number } => {
  for (const card of DECK) for (const [i, v] of card.variants.entries()) {
    if (TEMA_DELA[tema](card) && !TEMA_DELA[krome](card) && !card.thread && card.level !== "lichnoe" && !v.outcome.nit && (v.outcome.serebro ?? 0) < 0 && chistyy(v)) return { card, i };
  }
  throw new Error(`В колоде нет дела темы ${tema}`);
};
// Слово тяжести записи как есть — без пристрастия.
const ushcherbSlovo = (m: Marka, kto: PersonId, z: Ref): string => slovo(pereskazat(m, m.sovet.find((s) => s.kto === kto)!, "bez", zapis(m, z), new Rng("тест"))!.text);

test("пристрастие по теме (И37б2): «Боится леса» сгущает про зверя и кромку, «Копейка к копейке» — про запасы; вне темы — прежнее пристрастие; узнаётся отдельно", () => {
  const { m, kto } = sPristrastiem("preumenshaet");
  datChertu(m, kto, "boitsya_lesa"); datChertu(m, kto, "kopeyka_k_kopeyke");
  // пристрастие по теме главного не заменяет: стоит рядом
  const golos = portretOf(m, kto).voice;
  assert.deepEqual([golos.bias, golos.poTeme], ["preumenshaet", [{ bias: "sgushchaet", tema: "kromka", from: "Боится леса" }, { bias: "sgushchaet", tema: "zapasy", from: "Копейка к копейке" }]]);
  const oKromke = vTeme("kromka", "zapasy"), oZapasakh = vTeme("zapasy", "kromka"), vneTemy = beda();
  assert.deepEqual([TEMA_DELA.kromka(vneTemy.card), TEMA_DELA.zapasy(vneTemy.card)], [false, false]);
  const zK = reshil(m, oKromke, kto), zZ = reshil(m, oZapasakh, kto), zV = reshil(m, vneTemy, kto), d = dokladOf(m, kto)!;
  const sledDoklada = (z: Ref): Sled => m.sledy.find((s) => s.zapis === z && s.istochnik === "doklad")!, stroka = (z: Ref) => d.stroki.find((x) => x.zapis === z)!;
  const naShag = (z: Ref, n: number): string => TYAZHEST[Math.min(TYAZHEST.length - 1, TYAZHEST.indexOf(ushcherbSlovo(m, kto, z)) + n)];
  // в деле темы — сгущает: на шаг больше; у следа — чьё это искажение
  assert.deepEqual([slovo(stroka(zK).text), sledDoklada(zK).iskazhenie?.chto, sledDoklada(zK).poTeme], [naShag(zK, 1), "pribavil", "kromka"]);
  assert.deepEqual([slovo(stroka(zZ).text), sledDoklada(zZ).iskazhenie?.chto, sledDoklada(zZ).poTeme], [naShag(zZ, 1), "pribavil", "zapasy"]);
  assert.match(stroka(zK).pravda!, /^про зверя и кромку сгущает — /);
  // вне темы — прежнее пристрастие: преуменьшает
  assert.deepEqual([slovo(stroka(zV).text), sledDoklada(zV).iskazhenie?.chto, sledDoklada(zV).poTeme], [naShag(zV, -1), "poteryal", undefined]);
  // узнаётся отдельно от главного: ясный след о деле кромки открывает «про зверя и кромку сгущает» — и только его
  dostavit(m, rovno(m, { kanal: "vid", o: kto, zapis: zK, yasnost: "yasno" }));
  const vskryto = vskrytPristrastiya(m);
  assert.deepEqual([vskryto, vskryto.map(vskrytoSlovo)], [[{ kto, pristrastie: "sgushchaet", tema: "kromka" }], ["про зверя и кромку сгущает"]]);
  assert.deepEqual([m.zapisi.lyudi[kto].pristrastie, m.zapisi.lyudi[kto].poTeme], [undefined, ["kromka"]]);
  dostavit(m, rovno(m, { kanal: "vid", o: kto, zapis: zV, yasnost: "yasno" }));
  assert.deepEqual(vskrytPristrastiya(m), [{ kto, pristrastie: "preumenshaet" }]);
  dostavit(m, rovno(m, { kanal: "vid", o: kto, zapis: zZ, yasnost: "yasno" }));
  assert.deepEqual(vskrytPristrastiya(m).map(vskrytoSlovo), ["про запасы и зиму сгущает"]);
  assert.deepEqual(vskrytPristrastiya(m), []);
  // дальше доклад идёт с пометами — главное и по темам
  cherez(m, 1); reshil(m, oKromke, kto);
  const sleduyushchiy = dokladOf(m, kto)!;
  assert.deepEqual([sleduyushchiy.izvestno, sleduyushchiy.poTeme.map((x) => [biasPoTeme(x), x.izvestno])], [true, [["про зверя и кромку сгущает", true], ["про запасы и зиму сгущает", true]]]);
  // пристрастие по теме, что совпало с главным, отдельным не считается: кто сгущает всегда, сгущает и про зверя
  const vsegda = sPristrastiem("bez");
  datChertu(vsegda.m, vsegda.kto, "boitsya_lesa");
  assert.deepEqual(poTemeOf(vsegda.m, vsegda.kto), [{ bias: "sgushchaet", tema: "kromka", from: "Боится леса" }]);
  const trus = sov(vsegda.m, "starosta", "nizhnyaya"), natura = chelovek(vsegda.m, trus).natura!;
  datChertu(vsegda.m, trus, "boitsya_lesa");
  natura.traits = natura.traits.filter((t) => t.id === "boitsya_lesa");
  natura.signs = Object.fromEntries(Object.keys(natura.signs).map((k) => [k, k === "smelost" ? -4 : 0])) as typeof natura.signs;
  assert.deepEqual([portretOf(vsegda.m, trus).voice.bias, portretOf(vsegda.m, trus).voice.poTeme.length, poTemeOf(vsegda.m, trus)], ["sgushchaet", 1, []]);
});

test("дело темы пристрастия (И37б3): кромка — тема карточки «кромка и зверь»; запасы — метка на карточке руками: тринадцать дел, где на кону сам запас", () => {
  const nomera = (tema: BiasTheme): number[] => DECK.filter(TEMA_DELA[tema]).map((c) => c.n);
  assert.deepEqual(nomera("kromka"), DECK.filter((c) => c.theme === "kromka").map((c) => c.n));
  assert.deepEqual(nomera("zapasy"), [27, 37, 59, 60, 61, 63, 77, 96, 142, 152, 153, 177, 178]);
  assert.deepEqual(nomera("zapasy"), DECK.filter((c) => c.tags?.includes("zapasy")).map((c) => c.n));
  // где хлеб или сено — только цена варианта, дело — о том, о чём спор: межи и покосы, «Десятый сноп», «Ушёл до весны» — вне темы
  assert.deepEqual([1, 2, 3, 5, 7, 23, 21, 172, 161, 170, 171, 13, 16].filter((n) => TEMA_DELA.zapasy(DECK.find((c) => c.n === n)!)), []);
});

test("оси пристрастия (И37б3): в деле темы меру беды называет пристрастие по теме, а «чернит», «выгораживает», «видит знамения» работают в той же строке; вскрываются по своей оси", () => {
  const oKromke = vTeme("kromka", "zapasy"), sledDoklada = (m: Marka, z: Ref): Sled => m.sledy.find((s) => s.zapis === z && s.istochnik === "doklad")!;
  const naShag = (m: Marka, kto: PersonId, z: Ref, n: number): string => TYAZHEST[Math.min(TYAZHEST.length - 1, TYAZHEST.indexOf(ushcherbSlovo(m, kto, z)) + n)];
  // чернит и боится леса: своё дело на кромке, соперник в деле — «беда, и виноват соперник»
  const a = sPristrastiem("chernit"), vrag = a.drugoy;
  datChertu(a.m, a.kto, "boitsya_lesa");
  a.m.otnosheniya[paraKey(a.kto, vrag)] = -B.marka.vrazhda;
  const az = reshil(a.m, oKromke, a.kto, [a.kto, vrag]), ad = dokladOf(a.m, a.kto)!, as = sledDoklada(a.m, az);
  assert.deepEqual([slovo(ad.stroki[0].text), as.o, as.iskazhenie?.chto, as.iskazhenie?.nastoyashchiy, as.poTeme, as.iGlavnoe], [naShag(a.m, a.kto, az, 1), vrag, "smenil_litso", a.kto, "kromka", true]);
  assert.match(ad.stroki[0].pravda!, /^про зверя и кромку сгущает — беду назвал на шаг больше; чернит — вину перенёс на соперника: по правде — /);
  // ясный след о той же записи вскрывает оба — каждое по своей оси
  dostavit(a.m, rovno(a.m, { kanal: "vid", o: a.kto, zapis: az, yasnost: "yasno" }));
  assert.deepEqual(vskrytPristrastiya(a.m).map(vskrytoSlovo), ["чернит", "про зверя и кромку сгущает"]);
  // вину соперника в деле темы «чернит» не прибавляет: мера беды — за пристрастием по теме, на шаг, а не на два
  const b = sPristrastiem("chernit");
  datChertu(b.m, b.kto, "boitsya_lesa");
  b.m.otnosheniya[paraKey(b.kto, b.drugoy)] = -B.marka.vrazhda;
  const bz = reshil(b.m, oKromke, b.drugoy, [b.drugoy, b.kto]), bs = (dokladOf(b.m, b.kto), sledDoklada(b.m, bz));
  assert.deepEqual([slovo(bs.text), bs.poTeme, bs.iGlavnoe], [naShag(b.m, b.kto, bz, 1), "kromka", undefined]);
  // строка разошлась только мерой беды — вскрыто пристрастие по теме, главное — нет
  dostavit(b.m, rovno(b.m, { kanal: "vid", o: b.drugoy, zapis: bz, yasnost: "yasno" }));
  assert.deepEqual([vskrytPristrastiya(b.m).map(vskrytoSlovo), b.m.zapisi.lyudi[b.kto].pristrastie], [["про зверя и кромку сгущает"], undefined]);
  // выгораживает: своего не называет, а беду на кромке всё равно сгущает; видит знамения: «беда — это знак»
  const c = sPristrastiem("vygorazhivaet"), svoy = seat(c.m, c.post)!.pomoshchniki[0]!;
  datChertu(c.m, c.kto, "boitsya_lesa");
  const cz = reshil(c.m, oKromke, svoy, [svoy, c.kto]), cs = (dokladOf(c.m, c.kto), sledDoklada(c.m, cz));
  assert.deepEqual([slovo(cs.text), /решал один из наших/.test(cs.text), cs.poTeme, cs.iGlavnoe], [naShag(c.m, c.kto, cz, 1), true, "kromka", true]);
  const g = sPristrastiem("znameniya");
  datChertu(g.m, g.kto, "boitsya_lesa");
  const gz = reshil(g.m, oKromke, g.kto), gs = (dokladOf(g.m, g.kto), sledDoklada(g.m, gz));
  assert.match(gs.text, new RegExp(`; ${naShag(g.m, g.kto, gz, 1)} — это знак: `));
  assert.deepEqual([gs.poTeme, gs.iGlavnoe], ["kromka", true]);
  // приукрашивает: своё дело темы добрым не называет — меру беды в деле темы оно не трогает
  const e = sPristrastiem("priukrashivaet");
  datChertu(e.m, e.kto, "boitsya_lesa");
  const ez = reshil(e.m, oKromke, e.kto), es = (dokladOf(e.m, e.kto), sledDoklada(e.m, ez));
  assert.deepEqual([slovo(es.text), es.poTeme, es.iGlavnoe], [naShag(e.m, e.kto, ez, 1), "kromka", undefined]);
  // прячет — раньше всех: спрятанную строку искажать нечего
  const d = sPristrastiem("pryachet"), sebeNaKromke = { card: oKromke.card, i: oKromke.i };
  datChertu(d.m, d.kto, "boitsya_lesa");
  d.m.ramka.nakazy.length = 0;
  const dz = reshil(d.m, sebe(), d.kto), dk = reshil(d.m, sebeNaKromke, d.kto), dd = dokladOf(d.m, d.kto)!;
  assert.deepEqual([dd.umolchal, dd.stroki.map((x) => x.zapis), d.m.sledy.find((s) => s.zapis === dz && s.pogas)!.pochemu], [[dz], [dk], "умолчал: прячет"]);
});

test("спрятанная строка места в докладе не занимает (И37б3): на её место встаёт следующее по тяжести дело — и у «прячет», и когда «преуменьшает» счёл запись мелочью", () => {
  // преуменьшает: беда — «убыток», убыток — мелочь, о ней ни слова; вторая строка — следующее дело
  const a = sPristrastiem("preumenshaet");
  resetBalance(); navernyaka();
  chelovek(a.m, a.kto).natura!.signs.obshchitelnost = 0;
  const aBeda = reshil(a.m, beda(), a.kto), aMeloch = reshil(a.m, ubytok(), a.kto), aDobro = reshil(a.m, dobro(), a.kto), ad = dokladOf(a.m, a.kto)!;
  assert.deepEqual([ad.strokDo, ad.stroki.map((x) => [x.zapis, slovo(x.text)]), ad.umolchal], [2, [[aBeda, "убыток"], [aDobro, "к добру"]], [aMeloch]]);
  // прячет: убыток, спрятанный пустяк, чужой пустяк — две строки: спрятанное пропущено, на его место встал чужой пустяк. Доклад той же длины
  const p = sPristrastiem("pryachet");
  resetBalance(); navernyaka();
  chelovek(p.m, p.kto).natura!.signs.obshchitelnost = 0;
  const pustyak = variant((o, v) => odnoPole(o, "faktura") && chistyy(v), "peresechenie");
  const chuzhoy = reshil(p.m, pustyak, p.drugoy, [p.drugoy, p.kto]), spryatano = reshil(p.m, sebe(), p.kto), ubytochnoe = reshil(p.m, ubytok(), p.drugoy, [p.drugoy, p.kto]);
  assert.deepEqual([chuzhoy, spryatano].map((z) => ushcherbSlovo(p.m, p.kto, z)), ["пустяк", "пустяк"], "при равной тяжести своё — первым: спрятанное вошло бы второй строкой");
  const pd = dokladOf(p.m, p.kto)!;
  assert.deepEqual([pd.strokDo, pd.stroki.map((x) => x.zapis), pd.umolchal], [2, [ubytochnoe, chuzhoy], [spryatano]]);
  // «умолчал» лежит погасшим следом — ясный след о спрятанном вскрывает «прячет», как прежде
  dostavit(p.m, rovno(p.m, { kanal: "vid", o: p.kto, zapis: spryatano, yasnost: "yasno" }));
  assert.deepEqual(vskrytPristrastiya(p.m), [{ kto: p.kto, pristrastie: "pryachet" }]);
});

test("пристрастие по теме — находка (И37б3, И37б4): «Копейка к копейке» ложится реже у советников, помощников и гостей скамейки; ключник и его помощник от правила свободны", () => {
  const semena = Array.from({ length: 12 }, (_, i) => `мерка-${i + 1}`), sKopeykoy = (m: Marka, id: PersonId): boolean => portretOf(m, id).voice.poTeme.some((x) => x.from === "Копейка к копейке");
  // сколько их: у советников и помощников под правилом и на месте ключника — по семенам
  const schyot = (dolya: number) => {
    B.marka.redkoUSoveta = dolya;
    const out = { sovet: 0, pomoshchniki: 0, klyuchniki: 0 };
    for (const semya of semena) {
      const m = startMarka(semya);
      for (const s of m.sovet) for (const id of [s.kto, ...s.pomoshchniki]) {
        if (!id || !sKopeykoy(m, id)) continue;
        if (s.post === "klyuchnik") out.klyuchniki++; else if (id === s.kto) out.sovet++; else out.pomoshchniki++;
        assert.equal(gotovyatVSovet(m, id), s.post !== "klyuchnik");
      }
    }
    return out;
  };
  const nikomu = schyot(0), kakUVsekh = schyot(1);
  resetBalance();
  const poUmolchaniyu = schyot(B.marka.redkoUSoveta);
  assert.deepEqual([nikomu.sovet, nikomu.pomoshchniki], [0, 0]);
  // ключника правило не касается: при любой доле у него столько же
  assert.ok(nikomu.klyuchniki > 0 && nikomu.klyuchniki === kakUVsekh.klyuchniki && poUmolchaniyu.klyuchniki === kakUVsekh.klyuchniki, `ключники: ${nikomu.klyuchniki} и ${kakUVsekh.klyuchniki}`);
  const podPravilom = (x: typeof nikomu): number => x.sovet + x.pomoshchniki;
  assert.ok(kakUVsekh.sovet > 0 && kakUVsekh.pomoshchniki > 0 && podPravilom(poUmolchaniyu) > 0 && podPravilom(poUmolchaniyu) * 2 <= podPravilom(kakUVsekh), `реже: ${podPravilom(poUmolchaniyu)} из ${podPravilom(kakUVsekh)}`);
  // воевода — «Копейка к копейке» в ядре: черта у него и при нулевой доле; остальные люди марки растут как прежде
  B.marka.redkoUSoveta = 0;
  const m = startMarka("ледоход"), sYadrom = Object.values(m.lyudi).filter((x) => x.yadro?.cherty.includes("kopeyka_k_kopeyke"));
  assert.ok(sYadrom.length > 0 && sYadrom.every((x) => sKopeykoy(m, x.id)));
  const muzhik = muzhikIz(m, "nizhnyaya");
  assert.equal(gotovyatVSovet(m, muzhik), false);
  // гость скамейки, что ждёт места, — под правилом; гость, что ждёт двора, — нет
  m.gosti.push({ kto: muzhik, rod: "svoy", chego: "двора", gde: "nizhnyaya", s: { ...m.vremya } });
  assert.equal(gotovyatVSovet(m, muzhik), false);
  m.gosti[m.gosti.length - 1].chego = MESTA_GOSTYA;
  assert.equal(gotovyatVSovet(m, muzhik), true);
});

test("«Посидеть с людьми» (И37б2): не больше трёх самых свежих следов молвы места, при равной свежести — яснее; остальная молва лежит дальше", () => {
  const m = startMarka("ледоход"), M = B.marka; navernyaka();
  const molva = (yasnost: Sled["yasnost"]): Sled => rovno(m, { kanal: "molva", mesto: "nizhnyaya", yasnost });
  const staryySmutnyy = molva("smutno"), staryyYasnyy = molva("yasno");
  cherez(m, 1);
  const novyyZametnyy = molva("zametno"), novyyYasnyy = molva("yasno");
  assert.equal(M.posidetSledovDo, 3);
  // два свежих и тот из старых, что яснее
  assert.deepEqual(uslyshat(m, new Rng("тест"), ["nizhnyaya"], { posidel: true }).map((s) => s.id), [staryyYasnyy.id, novyyZametnyy.id, novyyYasnyy.id]);
  // остальное лежит: не дошло и не погасло — дойдёт позже
  assert.deepEqual([staryySmutnyy.doshyol, staryySmutnyy.pogas, molvaNa(m, "nizhnyaya")], [undefined, undefined, [staryySmutnyy]]);
  assert.deepEqual(uslyshat(m, new Rng("тест"), ["nizhnyaya"], { posidel: true }).map((s) => s.id), [staryySmutnyy.id]);
  // ручка: один след — самый свежий, из равных — ясный
  M.posidetSledovDo = 1;
  const a = molva("smutno"), b = molva("yasno");
  assert.deepEqual([uslyshat(m, new Rng("тест"), ["nizhnyaya"], { posidel: true }).map((s) => s.id), !!a.doshyol], [[b.id], false]);
  // по жребию за отрезок предела нет: он — только у «Посидеть с людьми»
  M.molvaSlyshit = 1; molva("smutno"); molva("smutno");
  assert.equal(uslyshat(m, new Rng("тест"), ["nizhnyaya"]).length, 3);
});

test("следы, что советник унёс в доклад (13.5): канал «доклад» — у него, книги — у писаря; о себе писарь книг не открывает — их возьмёт «Книги и счёт»", () => {
  const m = startMarka("ледоход"); navernyaka();
  const pisar = sov(m, "pisar"), klyuch = sov(m, "klyuchnik"), muzhik = muzhikIz(m, "nizhnyaya");
  const vDoklad = sled(m, { kanal: "doklad", o: muzhik, lyudi: [klyuch, muzhik], text: "мешков меньше" }), kniga = sled(m, { kanal: "vedomost", o: klyuch, text: "недостача" });
  const oSebe = sled(m, { kanal: "vedomost", o: pisar, text: "правленая строка" });
  const d = dolozhit(m).doklady;
  assert.deepEqual(d.find((x) => x.kto === klyuch)!.stroki.map((x) => x.sled), [vDoklad.id]);
  assert.deepEqual(d.find((x) => x.kto === pisar)!.stroki.map((x) => [x.sled, /^записал[а]? в книгу о .+: недостача$/.test(x.text)]), [[kniga.id, true]]);
  assert.deepEqual([!!vDoklad.doshyol, !!kniga.doshyol, oSebe.doshyol, m.zapisi.sledy.find((x) => x.sled === kniga.id)!.otKogo], [true, true, undefined, pisar]);
  // след из доклада — след: в счёт дошедших идёт; а точная ведомость берёт и то, что писарь не показал
  assert.equal(m.ritm.mesyats.doshlo, 2);
  assert.deepEqual(vedomostTochno(m).map((s) => s.id), [oSebe.id]);
});

// ---------- 5. свои уши (27) ----------
// У истопника лежит след о ключнице.
function sUshami(m: Marka): { vasil: PersonId; klyuch: PersonId; sledy: Sled[] } {
  navernyaka();
  const klyuch = sov(m, "klyuchnik"), vasil = ukho(m, "kukhnya"), z = delo(m, { "ключник": [klyuch] });
  return { vasil, klyuch, sledy: [sled(m, { kanal: "ushi", mesto: "zamok", o: klyuch, lyudi: [klyuch], zapis: z, yasnost: "smutno" })] };
}
test("146 «Свои уши» — эпизодом, когда Сенешаль занят делом в замке, а у своего человека лежит след; в отлучке свои уши ждут", () => {
  const m = startMarka("ледоход"), M = B.marka, { vasil } = sUshami(m);
  M.ushiEpizod = 1;
  assert.equal(sprosit(m, u.seneschal("ushi", { rol: "свой человек" }), { roli: { "свой человек": [vasil] } }), true);
  const [ev] = epizodyZnaniya(m, DOMA, { n: 0 });
  assert.deepEqual([ev.card.id, ev.roli["свой человек"], ev.gde, ev.stol], ["svoi_ushi", [vasil], "zamok", true]);
  // не в замке — эпизода нет; шанс — ручка; свой человек в дороге с Сенешалем — нет; у кого следа нет — не подойдёт
  assert.deepEqual(epizodyZnaniya(m, { mesta: ["verkhnyaya"], vne: [], delo: "obezd_derevni" }, { n: 0 }), []);
  M.ushiEpizod = 0;
  assert.deepEqual(epizodyZnaniya(m, DOMA, { n: 0 }), []);
  M.ushiEpizod = 1;
  m.seneschal.sNim = [vasil];
  assert.deepEqual(epizodyZnaniya(m, DOMA, { n: 0 }), []);
  m.seneschal.sNim = [];
  // не взял в окне — прошло мимо: на стол эпизод-след не ложится, след остаётся у своего человека; в эту декаду он больше не подойдёт
  const r = reshitSamo(m, ev, true);
  assert.deepEqual([r.itog, m.stol, uUkha(m, vasil).length], ["mimo", [], 1]);
  assert.deepEqual(epizodyZnaniya(m, DOMA, { n: 0 }), []);
  cherez(m, 1);
  assert.equal(epizodyZnaniya(m, DOMA, { n: 0 }).length, 1);
});

test("146: выслушать — след доходит от своего человека; велеть присмотреть — месяц о том же человеке идут ясные следы; некогда — след идёт дальше по натуре", () => {
  const sEpizodom = () => { const m = startMarka("ледоход"), x = sUshami(m); B.marka.ushiEpizod = 1; return { m, ...x, ev: epizodyZnaniya(m, DOMA, { n: 0 })[0] }; };
  // выслушать сейчас
  const a = sEpizodom();
  reshitIgrokom(a.m, a.ev, igrok(0), shag(a.m), true);
  assert.deepEqual([!!a.sledy[0].doshyol, a.m.zapisi.sledy.map((x) => [x.sled, x.otKogo]), uUkha(a.m, a.vasil)], [true, [[a.sledy[0].id, a.vasil]], []]);
  // велеть присмотреть: след доходит, свой человек смотрит за ключницей; новые следы о ней — ему, ясные, каким бы каналом ни шли
  const b = sEpizodom(), rb = reshitIgrokom(b.m, b.ev, igrok(1), shag(b.m), true);
  const ukhoB = b.m.ushi.find((x) => x.kto === b.vasil)!;
  assert.deepEqual([!!b.sledy[0].doshyol, ukhoB.smotrit], [true, { za: b.klyuch, do: cherezMesyatsev(b.m.vremya, B.marka.prismotrMesyatsev), s: rb.zapis }]);
  const novyy = sled(b.m, { kanal: "vid", o: b.klyuch, yasnost: "smutno" });
  assert.deepEqual([novyy.kanal, novyy.nositel.kto, novyy.yasnost], ["ushi", b.vasil, "yasno"]);
  // присмотр кончается сроком
  b.m.vremya = cherezMesyatsev(b.m.vremya, B.marka.prismotrMesyatsev); stykSledov(b.m);
  assert.equal(ukhoB.smotrit, undefined);
  // некогда: молчун держит след при себе; общительный передаёт другому своему — дойдёт пересказом, на шаг смутнее (13.5)
  const c = sEpizodom();
  c.sledy[0].yasnost = "zametno";
  reshitIgrokom(c.m, c.ev, igrok(2), shag(c.m), true);
  assert.deepEqual([c.sledy[0].nositel.kto, c.sledy[0].pereskaz, c.sledy[0].doshyol], [c.vasil, undefined, undefined]);
  datChertu(c.m, c.vasil, "dusha_naraspashku");
  const [ushyol] = peredat(c.m, c.vasil);
  assert.deepEqual([ushyol.id, ushyol.nositel.kto !== c.vasil && c.m.ushi.some((x) => x.kto === ushyol.nositel.kto), ushyol.pereskaz, ushyol.yasnost], [c.sledy[0].id, true, true, "smutno"]);
  assert.deepEqual(peredat(c.m, ushyol.nositel.kto!), [], "пересказ дальше не идёт");
});

test("«заметили» (27.4): своего человека на присмотре могут заметить — тот, за кем смотрели, осторожнее, присмотр снят, срабатывает отложенный исход карточки", () => {
  const m = startMarka("ледоход"), M = B.marka, { vasil, klyuch } = sUshami(m);
  M.ushiEpizod = 1;
  const r = reshitIgrokom(m, epizodyZnaniya(m, DOMA, { n: 0 })[0], igrok(1), shag(m), true);
  M.zametiliDekada = 0; cherez(m, 1);
  assert.deepEqual(stykUtechek(m, []), []);
  M.zametiliDekada = 1;
  const [n] = stykUtechek(m, []), z = zapis(m, n);
  assert.deepEqual([z.chto, z.vidimost, z.kto, z.izZa, z.metki.includes("узнали")], [{ rod: "bez_kartochki", vid: "zametili" }, "skryto", { "свой человек": [vasil], "тот, за кем смотрели": [klyuch] }, [r.zapis], true]);
  assert.deepEqual([m.ushi.find((x) => x.kto === vasil)!.smotrit, !!m.zapisi.lyudi[klyuch].zamknulsyaDo, m.popravki.filter((x) => x.chto === "strakh").map((x) => x.u).sort()], [undefined, true, [vasil, klyuch].sort()]);
  // «если заметят» — отложенный исход «Велеть присмотреть» срабатывает на этом стыке декад
  const otlozhennoe = proveritOtlozhennoe(m, new Rng("тест"), () => undefined).map((x) => zapis(m, x));
  assert.ok(otlozhennoe.some((x) => /если заметят/.test(x.text ?? "") && x.izZa.includes(r.zapis)));
  assert.deepEqual(stykUtechek(m, []), [], "присмотра больше нет — замечать некого");
});

test("свои уши — строка в конце месяца (19.1): выключателем, по умолчанию выключена; включена — одна-две строки без события и выбора, смутнее", () => {
  const mesyats = (stroka: number) => {
    const m = startMarka("ледоход"), { vasil, klyuch } = sUshami(m);
    for (let i = 0; i < 3; i++) sled(m, { kanal: "ushi", mesto: "zamok", o: klyuch, lyudi: [klyuch], yasnost: "zametno", text: `след ${i}` });
    B.marka.ushiStroka = stroka; B.marka.ushiEpizod = 0;
    const khr = provestiMesyats(m, avtomat("ледоход"));
    return { m, khr, vasil };
  };
  assert.equal(B.marka.ushiStroka, 0);
  const bez = mesyats(0), so = mesyats(1);
  assert.deepEqual([bez.khr.znanie.ushi, uUkha(bez.m, bez.vasil).length >= 4], [[], true]);
  assert.equal(so.khr.znanie.ushi.length, B.marka.ushiStrokDo);
  for (const id of so.khr.znanie.ushi) { const s = so.m.sledy.find((x) => x.id === id)!; assert.ok(!!s.doshyol && s.yasnost === "smutno"); }
  assert.match(mesyatsTekstom(so.m, so.khr, "igrok"), /От своих людей:/);
  assert.equal(/От своих людей:/.test(mesyatsTekstom(bez.m, bez.khr, "igrok")), false);
});

// ---------- 6. тайны Сенешаля наружу (18) ----------
test("тайна Сенешаля утекает тем же правилом: знающий — носитель; дошедшее становится сведением силы; пока оно в пути, сила его не знает", () => {
  const m = startMarka("ледоход"), M = B.marka, pisar = sov(m, "pisar"), tayna = m.tayny.find((t) => t.id === "izlishek")!;
  assert.deepEqual(tayna.znayut, [m.seneschal.kto]);
  M.utechkaDekada = 1; M.utechkaVernost = 0;
  // знает один Сенешаль — утекать нечему
  assert.deepEqual(stykUtechek(m, []), []);
  tayna.znayut.push(pisar);
  const [n] = stykUtechek(m, []), z = zapis(m, n), sved = m.sily.ratsha.svedeniya.find((x) => x.tayna === "izlishek")!;
  // язык несёт её к Ратше — его окно — люди; запись утечки скрыта; сведение — зеркало следа: ясность, путь, дорога
  assert.deepEqual([z.chto, z.vidimost, z.kto, z.metki], [{ rod: "bez_kartochki", vid: "utechka" }, "skryto", { "знающий": [pisar] }, ["утечка"]]);
  assert.deepEqual([sved.otkuda, sved.yasnost, sved.vPuti, sved.s, schyotKogda(sved.kogda!) > schyotKogda(m.vremya)], ["pyanyy_yazyk", "smutno", true, n, true]);
  assert.equal(sprosit(m, u.sila("svedenie", { sila: "ratsha" })), false, "в пути — сила ещё не знает");
  // та же тайна той же силе второй раз не идёт; дорога к Ратше — декада-другая
  assert.deepEqual(stykUtechek(m, []), []);
  cherez(m, M.utechkaDekadDo); stykUtechek(m, []);
  assert.deepEqual([sved.vPuti, sprosit(m, u.sila("svedenie", { sila: "ratsha" }))], [undefined, true]);
  // молчун не выносит; шанс — ручка
  const m2 = startMarka("ледоход"), klyuch = sov(m2, "klyuchnik");
  assert.equal(portretOf(m2, klyuch).traces.chuzhie, "molchit");
  m2.tayny[0].znayut.push(klyuch); M.utechkaMolchun = 0;
  assert.deepEqual(stykUtechek(m2, []), []);
  M.utechkaMolchun = 1; M.utechkaDekada = 0;
  assert.deepEqual(stykUtechek(m2, []), []);
});

test("пути наружу (sily.md, 7.2): соглядатай пишет в палату — письмом, месяцами, зимой путь спит; жалоба, которую не приняли, идёт выше — к воеводе", () => {
  const m = startMarka("ледоход"), M = B.marka, pisar = sov(m, "pisar"); navernyaka();
  M.utechkaDekada = 0; M.utechkaNit = 1;
  m.tayny[0].znayut.push(pisar);
  m.niti.push({ u: pisar, nit: "soglyadatay", stupen: 1, idyot: true, dekad: 0, znayut: [], otkuda: { chto: "stsenariy" } });
  // зима: письмо послать не с кем
  m.vremya = { god: 1, mesyats: 11, dekada: 1, otrezok: 1 };
  assert.deepEqual(stykUtechek(m, []), []);
  m.vremya = { god: 2, mesyats: 2, dekada: 1, otrezok: 1 };
  stykUtechek(m, []);
  const sved = m.sily.svetlost.svedeniya.find((x) => x.tayna === "izlishek")!;
  assert.deepEqual([sved.otkuda, sved.yasnost, sved.vPuti], ["agenty", "yasno", true]);
  assert.ok(schyotKogda(sved.kogda!) - schyotKogda(m.vremya) >= M.utechkaPalataMesyatsevOt * 9);
  // жалоба погасла невзятой — проситель пошёл к воеводе: сведение путём жалоб
  const klyuch = sov(m, "klyuchnik"), muzhik = muzhikIz(m, "nizhnyaya"), zhaloba = rovno(m, { kanal: "zhaloba", o: klyuch, lyudi: [klyuch, muzhik], yasnost: "smutno", text: "ключница обвесила" });
  zhaloba.do = srokSleda(m, "smutno");
  cherez(m, 3);
  const { pogasli } = stykSledov(m);
  assert.deepEqual(pogasli.map((s) => s.id), [zhaloba.id]);
  const [n] = stykUtechek(m, pogasli), vyshe = m.sily.svetlost.svedeniya.find((x) => x.otkuda === "zhaloby")!;
  assert.deepEqual([zapis(m, n).chto, zapis(m, n).kto, vyshe.fakt, vyshe.vPuti], [{ rod: "bez_kartochki", vid: "zhaloba_vyshe" }, { "проситель": [muzhik] }, "ключница обвесила", true]);
});

// ---------- 7. предвестие: только счёт (19.1) ----------
test("предвестие — счётом, без правила: удар по испытанию и по Сенешалю метится у записи; считается, пришёл ли он после дошедшего следа причины", () => {
  assert.deepEqual([udar({ dvory: -1 }), udar({ zhetonHod: { zheton: "подать", chto: "sorvan" } }), udar({ mesto: { mesto: "zamok", v: -1 } }), udar({ ukrytie: { derevnya: "zamok", v: -1 } })], Array(4).fill(UDAR_PO_ISPYTANIYU));
  assert.deepEqual([udar({ slovo: -1 }), udar({ shkala: [{ sila: "svetlost", scale: "podozrenie", v: 1 }] })], [UDAR_PO_SENESHALYU, UDAR_PO_SENESHALYU]);
  assert.deepEqual([udar({ dvory: 1 }), udar({ serebro: -2 }), udar({ zhetonHod: { zheton: "конь соседу", chto: "sorvan" } }), udar({ mesto: { mesto: "korchma", v: -1 } })], [undefined, undefined, undefined, undefined]);
  const m = startMarka("ледоход"); navernyaka();
  const starosta = sov(m, "starosta", "verkhnyaya"), prichina = delo(m, { "староста": [starosta] });
  const udarZapis = (izZa: Ref[]) => zapisat(m, { chto: { rod: "bez_kartochki", vid: "test" }, kto: { "староста": [starosta] }, reshal: { kto: "nikto" }, vidimost: "na_vidu", izZa, metki: [UDAR_PO_ISPYTANIYU] });
  // удар без причины в журнале; удар с причиной, о которой следа не было
  udarZapis([]); const bezSleda = udarZapis([prichina]);
  assert.deepEqual((({ udarov, sPrichinoy, posleSleda }) => [udarov, sPrichinoy, posleSleda])(predvestie(m, 1, 1)), [2, 1, 0]);
  // след причины дошёл позже удара — не предвестие; дошёл раньше — предвестие
  const pozdno = dostavit(m, sled(m, { kanal: "vid", o: starosta, zapis: prichina }));
  assert.equal(predvestie(m, 1, 1).posleSleda, 0);
  cherez(m, 1);
  const posle = udarZapis([prichina]);
  const p = predvestie(m, 1, 1);
  assert.deepEqual([p.udarov, p.sPrichinoy, p.posleSleda, p.stroki.find((x) => x.zapis === posle)!.sled, p.stroki.find((x) => x.zapis === bezSleda)!.sled], [3, 2, 1, pozdno.id, undefined]);
  // правила нет: беда случается и без следа — исход ложится в состояние, метится запись
  const s = pole(m, { slovo: -1 });
  assert.ok(m.avtoritet < B.marka.avtoritetStart && !zapis(m, s).metki.length, "поле исхода само меты не ставит: её ставит розыгрыш");
});

// ---------- месяц целиком ----------
const partiya = (semya: string, mesyatsev: number) => { const m = startMarka(semya), khr = provestiMesyatsy(m, avtomat(semya), mesyatsev); return { m, khr }; };
test("знание в месяце: следы целы, записи ссылаются на дошедшее, игрок не видит ни журнала, ни искажений; дизайнер видит, где след лёг и почему не лёг", () => {
  for (const semya of ["ледоход", "герцог", "брод"]) {
    const { m, khr } = partiya(semya, 3);
    for (const s of m.sledy) {
      assert.ok(m.zhurnal[s.zapis - 1] && zapis(m, s.zapis).n === s.zapis, `${semya}: след ${s.id} без записи`);
      assert.ok(!(s.pogas && s.doshyol), `${semya}: след ${s.id} и дошёл, и погас`);
      assert.ok(schyotKogda(s.do) >= schyotKogda(s.kogda) && (!s.o || m.lyudi[s.o]) && (!s.nositel.kto || m.lyudi[s.nositel.kto]), `${semya}: след ${s.id}`);
      assert.equal(!!s.doshyol, m.zapisi.sledy.some((x) => x.sled === s.id), `${semya}: след ${s.id} — записи и «дошёл» расходятся`);
      if (s.pogas) assert.ok(s.pochemu && s.konets, `${semya}: погасший след ${s.id} без причины`);
    }
    assert.equal(new Set(m.zapisi.sledy.map((x) => x.sled)).size, m.zapisi.sledy.length, `${semya}: след в записях дважды`);
    for (const d of m.zapisi.dogadki) for (const id of d.sledy) assert.ok(m.sledy.find((s) => s.id === id)?.doshyol, `${semya}: догадка ${d.id} на недошедшем следе`);
    for (const n of m.zapisi.raskryto) assert.ok(m.zhurnal[n - 1], `${semya}: раскрыта запись ${n}, которой нет`);
    for (const k of khr) {
      // счётчик ритма: дошло — то, что легло в записи за месяц, кроме строк доклада
      const vZapisi = m.zapisi.sledy.filter((x) => x.kogda.god === k.god && x.kogda.mesyats === k.mesyats).map((x) => m.sledy.find((s) => s.id === x.sled)!);
      const strokDoklada = k.znanie.doklady.flatMap((d) => d.stroki.map((x) => x.sled)).filter((id) => m.sledy.find((s) => s.id === id)!.istochnik === "doklad");
      assert.equal(k.byudzhet.doshlo, vZapisi.length - strokDoklada.length, `${semya}, месяц ${k.mesyats}`);
      const igrok = mesyatsTekstom(m, k, "igrok"), dizayner = mesyatsTekstom(m, k, "dizayner");
      // «по правде» — помета правды у строки доклада и у закромов; слава «суд по правде» (svyazi.md, 42) — не она (И37г2)
      assert.equal(/зап\. \d|\[след \d|след \d+ ·|НА НАВЕТЕ|по правде(?: —|:)|умолчано|предвестие/.test(igrok), false, `${semya}, месяц ${k.mesyats}: игрок видит скрытое`);
      assert.match(igrok, /Записи Сенешаля:\n {4}за месяц дошло следов — \d+/);
      assert.match(dizayner, /\nСЛЕДЫ\n {2}за месяц: легло у носителей — \d+; не легло — \d+[\s\S]*предвестие: ударов по испытанию и по Сенешалю — \d+/);
    }
    assert.ok(khr.some((k) => k.znanie.doklady.length > 0) && m.sledy.some((s) => !!s.doshyol && s.istochnik !== "doklad"), `${semya}: за три месяца ни доклада, ни следа`);
  }
});

test("часы знания: на собрании доходит «вид» советников; при приезде — осмотр и ядро дела; в долгой отлучке докладов нет — первый по возвращении покрывает всё", () => {
  const m = startMarka("ледоход"); navernyaka();
  const pisar = sov(m, "pisar"), klyuch = sov(m, "klyuchnik");
  const vid = sled(m, { kanal: "vid", o: pisar, text: "обновы не по доходу" }), kniga = sled(m, { kanal: "vedomost", o: klyuch, text: "недостача в описи" });
  const naMeste = sled(m, { kanal: "mesto", mesto: "chasovnya", yasnost: "smutno", text: "крыша течёт" });
  const fayl = poFaylu(razobratVybory("месяц 1\nплан: Книги и счёт | Объезд деревни: верхняя | Дома в замке\n"), avtomat("ледоход"));
  const khr = provestiMesyats(m, fayl);
  assert.ok(khr.znanie.sobranie.includes(vid.id));
  assert.ok(khr.dekady[0].otrezki[0].doshlo.includes(kniga.id) && kniga.yasnost === "yasno", "точная ведомость — в первый отрезок «Книг и счёта»");
  assert.ok(khr.dekady[1].otrezki[0].doshlo.includes(naMeste.id), "осмотр — при приезде в объезд");
  const text = mesyatsTekstom(m, khr, "igrok");
  assert.match(text, /На собрании замечено:\n.*«обновы не по доходу»: видно при встрече; (смутно|заметно)/);
  // писарь к концу месяца может и уйти из марки — тогда в записях он уже без должности
  assert.match(text, /Замечено:\n.*«недостача в описи»: книги, (писарь )?Эвар/);
  // поездка в Ваделу — шесть декад: два конца месяца без Сенешаля — докладов нет; по возвращении — один доклад за всё
  const m2 = startMarka("ледоход"), vadela = poFaylu(razobratVybory("месяц 1\nплан: В Ваделу\n"), avtomat("ледоход")), [a, b, c] = provestiMesyatsy(m2, vadela, 3);
  assert.deepEqual([a.znanie.doklady, b.znanie.doklady], [[], []]);
  const dolozheno = c.znanie.doklady.flatMap((d) => d.stroki.map((x) => zapis(m2, x.zapis).kogda.mesyats));
  assert.ok(dolozheno.length > 0 && dolozheno.some((mes) => mes < 3), "первый доклад по возвращении — и о том, что было без него");
});

test("мерка знания: следы первого месяца на двадцати семенах печатаются; под ориентир 13.2 — три-шесть дошедших — ручки не подгоняются", (t) => {
  const stroki = Array.from({ length: 20 }, (_, i) => partiya(`мерка-${i + 1}`, 1)).map(({ m, khr: [k] }) => {
    const sledy = m.sledy.filter((s) => s.istochnik !== "doklad");
    return { leglo: sledy.filter((s) => !(s.pogas && s.pochemu !== "не взяли за срок")).length, doshlo: k.byudzhet.doshlo, dokladov: k.znanie.doklady.reduce((n, d) => n + d.stroki.length, 0), uUshey: k.znanie.uUshey, dogadok: m.zapisi.dogadki.length };
  });
  const ryad = (pole: keyof (typeof stroki)[number]) => { const xs = stroki.map((b) => b[pole]).sort((a, b) => a - b); return `${xs[0]}–${xs.at(-1)}, в среднем ${(xs.reduce((a, b) => a + b, 0) / xs.length).toFixed(1)}`; };
  t.diagnostic(`следы ледохода на 20 семенах: легло у носителей ${ryad("leglo")}; дошло ${ryad("doshlo")} (ориентир 3–6); строк докладов ${ryad("dokladov")}; у своих людей ждёт ${ryad("uUshey")}; догадок ${ryad("dogadok")}`);
  for (const b of stroki) assert.ok(b.doshlo <= b.leglo && b.doshlo >= 0);
  assert.ok(stroki.some((b) => b.doshlo > 0) && stroki.some((b) => b.dokladov > 0), "знание не пусто");
});
