// Часы месяца (задача И37а; замысел — docs/design/svyazi.md, раздел 4): стык месяцев → собрание совета и план → три декады по три отрезка → стык декад → конец месяца.
// На каждом отрезке четыре шага: созревает (сборщик) → окно (что созрело там, где Сенешаль) → игрок выбирает один эпизод и решает его → остальное разыгрывается само.
// Игрок ходит раньше скрытого слоя: его решение действует на скрытое того же отрезка. Слой знания (И37б; svyazi.md, 13–19 и 27) стоит в часах так: на собрании —
// «вид» советников; в начале декады — осмотр мест дела и ядро дела (книги, суд); на отрезке — эпизоды из следов, молва и жалобы там, где Сенешаль; на стыке декад —
// нити кладут следы, молва шагает, невзятое гаснет, тайны утекают; в конце месяца — доклады, записи, пометки «проверить». Собрание, рамка, жетоны и авторитет
// (И37в; svyazi.md, 22–26 и 31–34): на собрании — слово советников, споры и вопросы права, правка рамки; в первый отрезок декады — обмен со стороной дела;
// на стыке декад — примерка жетонов и те, чей срок вышел; в конце месяца — вскрывшиеся ослушания, стол, «оказался прав» и дела, что пролежали дольше срока.
// Жизнь марки, часть первая (И37г1; svyazi.md, 39–40, 44–45): на стыке месяцев — погода и вести, с новым годом — жетоны календаря; на стыке декад — ход работ;
// в конце месяца — нужды мест, недосмотр и беда, запись прихода и расхода, доклад ключника.
// Жизнь марки, часть вторая (И37г2; svyazi.md, 42–43; likho.md; naselenie.md): на стыке месяцев — население (рождения и смерти фоном, волна пришлых) и давления:
// натиск кромки и лихо пересчитывают ступень; на отрезке — набег с кромки и семья у околицы; в конце месяца — голова месяца, что нужда замка сделала с людьми,
// дворы: причины, слова, кто ушёл.
// Жизнь марки, часть третья (И37г3; niti.md, 1.3; svyazi.md, 11.4): на стыке месяцев — дни, когда люди в сборе; на стыке декад — шаг нитей: сон и пробуждение,
// карточка ступени или немая карточка, развязки.
// Силы и молва о решениях (И37г4; sily.md, 6.1; svyazi.md, 4.1, пункт 6, и 18): на стыке месяцев каждая сила выбирает ход и его декаду; в первый отрезок своей
// декады ход ложится — открытый событием в окно или на стол, скрытый разыгрывается сам; опоры — в свой срок; на стыке декад сведения доходят до сил, молва
// о решениях Сенешаля — до деревень и ставки.
import type { DealId, DeckPlace, Outside } from "../../data/deck";
import { DEALS, cardById } from "../../data/deck";
import { DELO_DOMA, dealDef } from "../../data/marka/deals";
import { flatConds } from "../../data/conditions";
import { DECK_TOKENS, type TokenId } from "../../data/marka/tokens";
import { ZA_GLAVNOGO_PO_UMOLCHANIYU } from "../../data/marka/ramka";
import { BALANCE as B } from "../balance";
import { Rng } from "../rng";
import { round1 } from "../util";
import {
  DEKAD, MESYATSEV, OTREZKOV, chelovek, cherezMesyatsev, schyotKogda, seat, zhiv, type DeloStola, type Kogda, type Marka, type PlanDela, type Ref,
} from "./state";
import { zapisat } from "./journal";
import { portretOf } from "./people";
import { dorozhka, poraSeychas, slovoDerevniText, sostoyanieSlovo } from "./derive";
import { podnyalos, poraSlovo, proveritOtlozhennoe } from "./outcome";
import { neVypala, pozvat, sozrevaet, uchest, uTseli, vypadalaVMesyatse, type GdeSeneshal } from "./collect";
import { bezNego, samNaMeste } from "../../data/marka/razmetka";
import { delaMesyatsa, gdeDelo, type Igrok, type Shag } from "./player";
import { naStol, otsenkiSeneshalya, reshitBezSeneshalya, reshitDeloStola, reshitIgrokom, reshitSamo, sobytieIzOcheredi } from "./resolve";
import { ktoSlovo, mestoName, type KhronikaDekady, type KhronikaMesyatsa, type KhronikaOtrezka, type KhronikaZnaniya, type Razygrano, type Sobytie } from "./events";
import { izSledov } from "../../data/marka/znanie";
import { ZNAKOMSTVA } from "./state";
import { dostavit, gromkoe, osmotr, prinyatZhaloby, stykSledov, ukhoNaSluzhbe, uslyshat, uUkha, vedomostTochno, vstrecha } from "./sledy";
import { dogadatsya, epizodyZnaniya, mozhnoProverit, pometit, poSledu, predvestie, vstretil, zhdutProverki } from "./znanie";
import { dolozhit, vskrytoSlovo, vskrytPristrastiya } from "./doklad";
import { stykUtechek } from "./utechki";
import { otsenit } from "./weigh";
import { iskhodDobryy } from "./doklad";
import { zapis } from "./journal";
import { pravoDef } from "../../data/marka/ramka";
import { zapomnit } from "./outcome";
import { sobratSpory } from "./collect";
import { postavit } from "./cast";
import { sgnilo } from "./resolve";
import { itogSmotra, reshitDolzhnika, stykZhetonov } from "./zhetony";
import { avtoritetHod } from "./avtoritet";
import { mozhnoProsit, pravitRamku, reshitOslushnika, vskrytNarusheniya } from "./ramka";
import { otvetitNaVopros, slovoSovetnikov, voprosyPrava } from "./sobranie";
import { obidaOtSlova, pereshitSoshlis, reshitSpor, sobratSpor, soshlis, soshlisSami, tretiPuti, type SporItog, type SporOtvet } from "./spor";
import { obmenVopros, obmenyat, storonaDela, zhretsPerestal } from "./obmen";
import { deloIdyot, sovetAvtomata, sovetIgroka } from "./player";
import type { KhronikaSobraniya } from "./events";
import type { PersonId } from "./state";
import type { Pora } from "../../data/marka/calendar";
import { START } from "../../data/marka/start";
import { stykMira } from "./mir";
import { mestaVKontse, mestoRaboty, stykRabot } from "./mesta";
import { WORKS } from "../../data/marka/places";
import { otvetitORukakh, veletRaboty, voprosyRuk, type Veleno } from "./velit";
import { epizodSena, epizodSenaSluzhilym, khozyaystvoMesyatsa, sveritZapasy, vyruchkaVernulas, zapasyZastavki } from "./khozyaystvo";
import { kalendarnyeZhetony } from "./zhetony";
import { kromkaVKontse, nabegi, stykKromki } from "./kromka";
import { likhoSlovo, smenitRuku, stykLikha } from "./likho";
import { dvoryVKontse, epizodyVolny, posledstviyaNuzhdy, stykNaseleniya, zhdutOtveta } from "./dvory";
import { VOLNA_KARTOCHKA, VOLNA_SLOT } from "../../data/marka/davleniya";
import { epizodyPrositeley, priglasheniya, sorvanoUslovie, stykDney, stykNitey, zvanyeKartochki } from "./niti";
import { slavaVidno } from "./derive";
import { DELO_SMOTR, KARTOCHKA_SMOTRA, khodSmotra, khodySil, stykSil, stykSilDekady } from "./sily";
import { PROSIT_KARTOCHKA } from "../../data/marka/niti";

// Работа — на одном из мест дела: у работы деревни — в названной деревне.
const naMeste = (x: Veleno, mesta: DeckPlace[]): boolean => { const w = WORKS.find((y) => y.id === x.id); return !w || mesta.includes(mestoRaboty(w, x.derevnya)); };
const deloName = (id: DealId): string => DEALS.find((d) => d.id === id)!.name;
// Какой по счёту месяц партии: первый — месяц старта.
export const nomerMesyatsa = (k: Kogda): number => (k.god - 1) * MESYATSEV + k.mesyats;
const ryad = (m: Marka, sloy: string) => new Rng(`${m.semya}/месяц/${m.vremya.god}.${m.vremya.mesyats}.${m.vremya.dekada}.${m.vremya.otrezok}/${sloy}`);
const konetsMesyatsa = (k: Kogda): Kogda => ({ god: k.god, mesyats: k.mesyats, dekada: DEKAD, otrezok: OTREZKOV });

// ---------- стык месяцев (4.1) ----------
// Календарь: новый месяц и что в нём стоит на дорожке года. Счётчик ритма начинает месяц; тихий месяц — жребием. Приезжие прошлого месяца разъезжаются.
// Мир — погода и вести (И37г1). Приход и расход прошедшего месяца записаны в его конце (khozyaystvoMesyatsa): здесь — слова запасов по докладу ключника.
// Население и давления (И37г2; 4.1, пункты 4 и 5): рождения и смерти фоном, волна пришлых; натиск кромки и лихо пересчитывают ступень. Лихо — скрытая сила:
// его запись скрыта (davleniya), в заставке — только то, что Сенешаль знает по докладам. Ходы сил придут с И37г4.
function stykMesyatsev(m: Marka): { styk: Ref[]; davleniya: Ref[]; sily: Ref[] } {
  const rng = ryad(m, "стык"), r = m.ritm;
  r.mesyats = { skrytykh: 0, epizodov: 0, vybrano: 0, doshlo: 0, naStole: 0, vidimykh: 0, dobrykh: 0 };
  r.glavnye = {};
  if (rng.chance(B.marka.tikhiyMesyats)) { r.tikhiy = true; r.tikhikh++; } else delete r.tikhiy;
  m.gosti = m.gosti.filter((g) => g.rod !== "proezzhiy" || schyotKogda(m.vremya) - schyotKogda(g.s) < DEKAD * OTREZKOV);
  // мир (4.1, пункт 2): погода месяца и вести — свой ряд случая, ряд стыка он не сдвигает
  const mir = stykMira(m, ryad(m, "мир"));
  const n = zapisat(m, { chto: { rod: "bez_kartochki", vid: "styk_mesyatsev" }, reshal: { kto: "nikto" }, vidimost: "na_vidu" }), z = m.zhurnal.at(-1)!;
  // население и давления — свои ряды случая: ряд стыка и ряд мира они не сдвигают
  const naselenie = stykNaseleniya(m, ryad(m, "население")), kromka = stykKromki(m, ryad(m, "кромка"), n), likho = stykLikha(m, ryad(m, "лихо"));
  // дни, когда люди в сборе (И37г3): праздник, свадьба, поминки — свой ряд случая
  const dni = stykDney(m, ryad(m, "дни"));
  // силы выбирают ход месяца и его декаду (sily.md, 6.1) — свой ряд случая; записи скрыты
  const sily = stykSil(m, ryad(m, "силы"));
  const poZapisyam = m.zapisi.likho.stupen, slava = slavaVidno(m);
  const d = dorozhka(m)[0], naDorozhke = [...d.kalendar, ...d.zhetony.map((x) => `жетон «${x.chto}»${x.sostoyanie === "ugroza" || x.vprityk ? ` — ${sostoyanieSlovo(x)}: ${x.prichina ?? "не хватает"}` : ""}`)];
  z.text = `${poraSlovo(poraSeychas(m))}, год ${m.vremya.god}, месяц ${m.vremya.mesyats}: на дорожке — ${naDorozhke.length ? naDorozhke.join("; ") : "ничего"}`;
  z.izmenilos = [
    { stroka: 1, text: `На дорожке года: ${naDorozhke.length ? naDorozhke.join("; ") : "в этом месяце ничего"}.` },
    ...mir,
    ...dni,
    ...kromka,
    ...(poZapisyam > 0 ? [{ stroka: 16, text: `Лихо, по докладам: «${likhoSlovo(poZapisyam)}»${m.zapisi.likho.gnyozda.length ? "; гнездо — в корчме" : ""}.` }] : []),
    ...naselenie,
    { stroka: 5, text: `Деревни: нижняя — «${slovoDerevniText(m, "nizhnyaya")}», верхняя — «${slovoDerevniText(m, "verkhnyaya")}».` },
    { stroka: 26, text: zapasyZastavki(m) },
    ...(slava.length ? [{ stroka: 31, text: `О марке говорят: ${slava.join("; ")}.` }] : []),
  ];
  return { styk: [n], davleniya: [likho], sily };
}

// ---------- собрание совета (4.2; 22–24) ----------
// Где игрок молчит, решает Сенешаль-автомат: у файла выборов и у тестовых игроков методов собрания может не быть.
const pomnit = (m: Marka) => (u: PersonId, kto: PersonId, znak: "dobro" | "obida", chto: string, s: Ref): string => zapomnit(m, u, kto, znak, chto, s);
const pomnitSeneshalyu = (m: Marka) => (u: PersonId, znak: "dobro" | "obida", chto: string, s: Ref): string => zapomnit(m, u, m.seneschal.kto, znak, chto, s);
// Слово советников → споры и вопросы права → рамка (22.1). Споров и вопросов — до marka.sobranieSporovDo, в тихий месяц — одно: сперва споры, что ждут
// в очереди стола, потом карточки, чьё место — собрание, потом вопросы права. Сенешаль в отлучке — собрания нет: споры ждут, рамка стоит прежняя.
function sovet(m: Marka, igrok: Igrok, schyot: { n: number }): KhronikaSobraniya {
  const out: KhronikaSobraniya = { byl: !m.seneschal.poezdka, repliki: [], spory: [], soshlis: [], obyavleno: 0, voprosy: [], zhdut: 0 };
  if (!out.byl) { out.zhdut = m.stol.filter((d) => d.naSobranie).length; return out; }
  const sv = sovetIgroka(igrok), shag: Shag = { nMesyatsa: nomerMesyatsa(m.vremya), ...m.vremya }, sen = m.seneschal.kto;
  out.repliki = slovoSovetnikov(m);
  let byudzhet = m.ritm.tikhiy ? 1 : B.marka.sobranieSporovDo;
  const rassudit = (s: NonNullable<ReturnType<typeof sobratSpor>>): SporItog => {
    const otsenki = otsenkiSeneshalya(m, s.ev);
    let otvet: SporOtvet = sv.spor(m, shag, s, otsenki);
    // ответ не к этому спору — сторона не участник, вариант уже назван кем-то — решает автомат
    const goden = otvet.kak === "rassudit" ? s.storony.some((x) => x.kto === (otvet as { za: PersonId }).za) : otvet.kak !== "tretiy" || tretiPuti(s).includes(otvet.i);
    if (!goden) { igrok.zametki.push(`собрание, спор «${s.ev.card.name}»: такого ответа нет — решил автомат`); otvet = sovetAvtomata().spor(m, shag, s, otsenki); }
    m.ritm.mesyats.vidimykh++;
    const itog = reshitSpor(m, s, otvet, igrok, shag);
    // слово сказано при всех: кто назвал взять чужое добро, тому хозяин помнит обиду, чем бы спор ни кончился (ответ автора по И37е, 2)
    obidaOtSlova(m, s, itog.zapis);
    return itog;
  };
  for (const d of m.stol.filter((x) => x.naSobranie).sort((a, b) => schyotKogda(a.polozheno) - schyotKogda(b.polozheno) || a.id - b.id)) {
    if (byudzhet <= 0) break;
    const s = sobratSpor(m, sobytieIzOcheredi(m, d), d);
    // спорить уже некому — дело ждёт стола, как всякое
    if (!s) { delete d.naSobranie; continue; }
    out.spory.push(rassudit(s)); byudzhet--;
  }
  for (const ev of byudzhet > 0 ? sobratSpory(m, ryad(m, "собрание"), schyot, byudzhet) : []) {
    const s = sobratSpor(m, ev);
    // спорить некому — карточка идёт своим чередом
    if (!s) { out.soshlis.push(reshitSamo(m, ev, true)); continue; }
    // сошлись — итог объявляют на собрании: Сенешаль соглашается даром или перерешает, как «против совета» (И37в2)
    if (soshlis(s)) {
      const otvet = sv.soshlis(m, shag, s, otsenkiSeneshalya(m, s.ev)), goden = otvet.kak === "pereshit" && otvet.i !== s.storony[0].o.i && !!ev.card.variants[otvet.i];
      if (otvet.kak === "pereshit" && !goden) igrok.zametki.push(`собрание, «${ev.card.name}»: перерешить можно только на другой вариант карточки — Сенешаль согласился`);
      out.obyavleno++;
      // перерешил — его решение на собрании: идёт в ту же меру споров и вопросов (И37е)
      if (otvet.kak === "pereshit" && goden) { m.ritm.mesyats.vidimykh++; out.spory.push(pereshitSoshlis(m, s, otvet.i, igrok, shag)); byudzhet--; } else out.soshlis.push(soshlisSami(m, s));
      obidaOtSlova(m, s, (out.spory.at(-1)?.spor === s ? out.spory.at(-1)!.zapis : out.soshlis.at(-1)!.zapis));
      continue;
    }
    out.spory.push(rassudit(s)); byudzhet--;
  }
  // о деле, что уже решено на этом же собрании, не спрашивают
  const resheno = new Set([...out.spory.map((x) => x.spor.ev.card.id), ...out.soshlis.map((x) => x.ev.card.id)]);
  for (const r of voprosyPrava(out.repliki).filter((x) => !resheno.has(x.card!))) {
    if (byudzhet <= 0) break;
    const card = cardById(r.card!), v = { kto: r.kto, card, variant: r.variant!, pravo: pravoDef(r.pravo!), otsenki: otsenit(m, sen, card, { card }), ...(r.povod ? { povod: r.povod } : {}) };
    out.voprosy.push(otvetitNaVopros(m, v, sv.voprosPrava(m, shag, v))); byudzhet--;
  }
  // приглашения (ответ автора по сверке И37д, 2): советник зовёт Сенешаля на свадьбу сына при всех — ответ тут же; согласился — дело встаёт в план
  // на декаду и деревню свадьбы
  for (const x of priglasheniya(m, ryad(m, "приглашения"), schyot)) {
    uchest(m, x.ev);
    const r = reshitIgrokom(m, x.ev, igrok, { ...shag, sobranie: true }, false), dolg = m.seneschal.plan.find((p) => p.dekada === 0 && p.iz === r.zapis);
    if (dolg) Object.assign(dolg, { ...(x.den.gde ? { mesto: x.den.gde } : {}), ...(x.den.dekada ? { kDekade: x.den.dekada } : {}) });
    (out.zovut ??= []).push(r);
  }
  // вопрос о руках (И37г1д): ведущий хотел работу, а наряд людей стоит «всё ко мне»
  const ruki = voprosyRuk(m).map((v) => otvetitORukakh(m, v, sv.voprosRuk(m, shag, v)));
  if (ruki.length) out.ruki = ruki;
  const ramka = sv.ramka(m, shag, { repliki: out.repliki, mozhnoSdvinut: mozhnoProsit(m) }), n = pravitRamku(m, ramka, pomnit(m), igrok.zametki);
  if (n) out.ramka = n;
  // рука против лиха (likho.md, 7) — своей записью: что она стоит, считают чаши лиха, жалованье стражи и причины дворов
  const ruka = ramka.ruka ? smenitRuku(m, ramka.ruka) : null;
  if (ruka) out.ruka = ruka;
  // работы по слову Сенешаля — после рамки, своей записью
  const raboty = veletRaboty(m, ramka.raboty ?? [], "sobranie", igrok.zametki);
  if (raboty) out.raboty = raboty;
  out.zhdut = m.stol.filter((d) => d.naSobranie).length;
  return out;
}

// ---------- план (4.2; 22.1, пункт 4) ----------
// Три дела по декадам, кто едет с Сенешалем, кто за главного. Сенешаль в долгой поездке — собрания нет: план — её декады.
function planMesyatsa(m: Marka, igrok: Igrok): KhronikaMesyatsa["plan"] {
  const s = m.seneschal, dolzhen = s.plan.filter((p) => p.dekada === 0), dostupny = delaMesyatsa(m).map((d) => d.id), dela: PlanDela[] = [];
  const vPoezdke = s.poezdka ? Math.min(DEKAD, s.poezdka.ostalos) : 0;
  for (let d = 1; d <= vPoezdke; d++) dela.push({ dekada: d, delo: s.poezdka!.delo, sNim: [...s.sNim] });
  const dekady = Array.from({ length: DEKAD - vPoezdke }, (_, i) => vPoezdke + i + 1);
  if (dekady.length) {
    const otvet = igrok.plan(m, { nMesyatsa: nomerMesyatsa(m.vremya), dolzhen, dekady });
    for (const d of dekady) {
      // «Осмотр работ» с названным местом ставится и при пустой очереди: Сенешаль едет велеть работу (И37г1д)
      const x = otvet.dela.find((y) => y.dekada === d), delo = x && (dostupny.includes(x.delo) || (!!dealDef(x.delo).raboty && !!x.mesto)) ? x.delo : DELO_DOMA;
      if (x && delo !== x.delo) igrok.zametki.push(`план, декада ${d}: дело «${deloName(x.delo)}» в этом месяце не ставится — Сенешаль дома`);
      dela.push({ dekada: d, delo, ...(x?.mesto && delo === x.delo ? { mesto: x.mesto } : {}), ...(x?.sNim?.length ? { sNim: x.sNim.filter((id) => zhiv(chelovek(m, id)) && id !== s.kto) } : {}) });
    }
    const zaGlavnogo = otvet.zaGlavnogo && zhiv(chelovek(m, otvet.zaGlavnogo)) ? otvet.zaGlavnogo : m.ramka.zaGlavnogo ?? seat(m, ZA_GLAVNOGO_PO_UMOLCHANIYU)?.kto;
    if (zaGlavnogo) m.ramka.zaGlavnogo = zaGlavnogo;
  }
  // дело дольше декады (в Ваделу — шесть) занимает и следующие декады месяца: что стояло в плане после него, не состоится
  const dolgoe = dela.find((p) => (dealDef(p.delo).dekad ?? 1) > 1 && !s.poezdka);
  if (dolgoe) for (const p of dela) if (p.dekada > dolgoe.dekada && p.dekada < dolgoe.dekada + dealDef(dolgoe.delo).dekad!) Object.assign(p, { ...dolgoe, dekada: p.dekada });
  // дела, взятые на себя исходами карточек, из долга уходят, когда встали в план
  const vzyaty = new Set<PlanDela>();
  for (const p of dela) { const dolg = dolzhen.find((x) => x.delo === p.delo && !vzyaty.has(x)); if (dolg) { vzyaty.add(dolg); if (dolg.iz) p.iz = dolg.iz; } }
  // дело, что ждали к декаде этого месяца (свадьба), в следующий месяц не переходит
  s.plan = [...dolzhen.filter((x) => !vzyaty.has(x) && !x.kDekade), ...dela];
  const text = dela.map((p) => `декада ${p.dekada} — «${deloName(p.delo)}»${p.mesto ? ` (${mestoName(p.mesto)})` : ""}${p.sNim?.length ? `, с ним ${p.sNim.map((id) => chelovek(m, id).imya).join(", ")}` : ""}`).join("; ");
  const zaGl = m.ramka.zaGlavnogo;
  const n = zapisat(m, {
    chto: { rod: "bez_kartochki", vid: "plan" }, text: `план месяца: ${text}${zaGl ? `; за главного — ${ktoSlovo(m, zaGl)}` : ""}`, reshal: vPoezdke === DEKAD ? { kto: "nikto" } : { kto: "igrok" },
    vidimost: "na_vidu", izZa: dela.map((p) => p.iz).filter((x): x is Ref => !!x).slice(0, 3), izmenilos: [{ stroka: 25, text: `план: ${text}` }],
  });
  return { zapis: n, dela, ...(zaGl ? { zaGlavnogo: zaGl } : {}) };
}
// Что замечено на собрании (13.1): «вид» несёт сам человек — совет сидит перед Сенешалем; громкое, что накопилось в отлучке, доходит по возвращении.
function zamechenoNaSobranii(m: Marka): number[] {
  const bylo = m.zapisi.sledy.length;
  if (!m.seneschal.poezdka) { gromkoe(m); vstrecha(m, m.sovet.map((x) => x.kto).filter((x): x is string => !!x)); }
  return m.zapisi.sledy.slice(bylo).map((x) => x.sled);
}

// ---------- декада: Сенешаль едет на дело ----------
// Где он, кто с ним; место освещено до конца месяца (6.6); спутник видит, как решает Сенешаль, — близость (6.7).
function nachatDekadu(m: Marka, p: PlanDela): GdeSeneshal {
  const s = m.seneschal, def = dealDef(p.delo), gde = gdeDelo(m, p);
  s.delo = p.delo; s.sNim = p.sNim ?? [];
  s.gde = gde.mesta[0] ?? gde.vne.at(-1) ?? "zamok"; s.mesta = [...gde.mesta];
  if ((def.dekad ?? 1) > 1 && !s.poezdka) s.poezdka = { delo: p.delo, ostalos: def.dekad! };
  if (s.poezdka) s.poezdka.ostalos--;
  for (const x of gde.mesta) { m.mesta[x].osveshchenoDo = konetsMesyatsa(m.vremya); m.zapisi.mesta[x] = { ...m.vremya }; }
  for (const id of s.sNim) { const sp = chelovek(m, id); if (sp.blizost !== undefined) sp.blizost = round1(Math.min(10, sp.blizost + B.marka.blizostSNim)); vstretil(m, id, 2); }
  // осмотр: след «место» при деле на месте доходит ясным (13.1). Ядро дела (6.2, пункт 7): книги — точная ведомость; суд — разбор жалоб
  osmotr(m, gde.mesta);
  if (p.delo === "knigi_i_schyot") { vedomostTochno(m); sveritZapasy(m); }
  if (def.yadro && p.delo !== "knigi_i_schyot") prinyatZhaloby(m, ryad(m, "суд"), gde.mesta, true);
  return { mesta: gde.mesta, vne: gde.vne, delo: p.delo };
}

// ---------- окно (раздел 6) ----------
// Что считается созревшим на месте (6.2): дело уровня стола с этим местом; спор — пересечение, которое случилось здесь: его можно рассудить на месте.
// Личное и должностное, которое человек прячет, эпизодом не становится — только следом. Проситель, след и человек силы придут с И37б и И37г.
const zdes = (ev: Sobytie, gde: GdeSeneshal): boolean => !!ev.gde && ((gde.mesta as (DeckPlace | Outside)[]).includes(ev.gde) || (gde.vne as (DeckPlace | Outside)[]).includes(ev.gde));
const vOkno = (ev: Sobytie, gde: GdeSeneshal): boolean => zdes(ev, gde) && !ev.card.skryto && (ev.stol || ev.card.level === "peresechenie");
// Ставка эпизода: что не ждёт и что рядом с целью — выше; при равной — что тяжелее у сборщика.
// Эпизод из следа — свой человек ждёт, помеченное «проверить» — в окно идёт вперёд обычного: его позвал сам Сенешаль.
const stavka = (ev: Sobytie): number => (ev.neZhdyot ? 2 : 0) + (uTseli(ev.card) ? 1 : 0) + (izSledov(ev.card.id) ? 1 : 0);
// Отклик (6.2, пункт 6): человек, что живёт здесь и помнит поступок Сенешаля, показывает это — редко и одной строкой; на один поступок — один раз.
function otklik(m: Marka, gde: GdeSeneshal, rng: Rng): Ref | null {
  if (!rng.chance(B.marka.otklik)) return null;
  const bylo = new Set(m.zhurnal.filter((z) => z.chto.rod === "bez_kartochki" && z.chto.vid === "otklik").map((z) => `${z.izZa[0]}|${Object.values(z.kto).flat()[0]}`));
  const pam = m.pamyat.find((x) => x.kto === m.seneschal.kto && zhiv(chelovek(m, x.u)) && (gde.mesta as string[]).includes(chelovek(m, x.u).gde) && !bylo.has(`${x.s}|${x.u}`));
  if (!pam) return null;
  const p = chelovek(m, pam.u), text = pam.znak === "dobro" ? `${p.polnoe} кланяется издали` : `${p.polnoe} отворачивается при встрече`;
  return zapisat(m, { chto: { rod: "bez_kartochki", vid: "otklik" }, text, kto: { "помнит": [pam.u] }, reshal: { kto: "nikto" }, vidimost: "na_vidu", izZa: [pam.s], gde: m.seneschal.gde });
}

// ---------- отрезок: четыре шага (4.3) ----------
// bylo — сколько следов и записей было до начала декады: что дошло при приезде (осмотр, ядро дела), печатается с первым отрезком.
function otrezok(m: Marka, igrok: Igrok, gde: GdeSeneshal, schyot: { n: number }, pervyyVDekade: boolean, bylo: Schyot, zn: KhronikaZnaniya, plan: PlanDela): KhronikaOtrezka {
  const shag: Shag = { nMesyatsa: nomerMesyatsa(m.vremya), ...m.vremya }, khr: KhronikaOtrezka = {
    kogda: { ...m.vremya }, gde: [...gde.mesta, ...gde.vne], delo: gde.delo as DealId, razygrano: [], stroki: [], sborshchik: [], tikho: false, sledy: [], doshlo: [], davleniya: [],
  };
  gromkoe(m);
  // 1. созревает
  const sbor = sozrevaet(m, ryad(m, "сборщик"), gde, schyot, (ev) => vOkno(ev, gde));
  khr.sborshchik.push(...sbor.zametki);
  // следы, что лежат здесь, сами становятся эпизодами окна (4.3, шаг 2): свой человек хочет что-то сказать; помеченное «проверить»
  for (const ev of epizodyZnaniya(m, gde, schyot)) { uchest(m, ev); sbor.sobytiya.push(ev); }
  // семья волны пришлых подходит к околице — эпизод «У околицы» (И37г2): его кладёт слой дворов; набег с кромки — запись без карточки
  for (const ev of epizodyVolny(m, ryad(m, "волна"), gde, schyot)) { uchest(m, ev); sbor.sobytiya.push(ev); }
  // проситель идёт к Сенешалю сам (И37е): в первый отрезок декады — в окно, если Сенешаль дома в замке или там, где проситель живёт; иначе просьба ляжет на стол
  for (const ev of epizodyPrositeley(m, ryad(m, "просители"), gde, schyot)) { uchest(m, ev); sbor.sobytiya.push(ev); }
  // сена до травы не хватает — ключник несёт это Сенешалю делом (И37е): раз в месяц, в тот отрезок, когда запаса стало мало
  for (const ev of epizodSena(m, ryad(m, "сено"), schyot)) { uchest(m, ev); sbor.sobytiya.push(ev); }
  // служилым сена не досталось, а староста помнит десятнику обиду — следом за делом о сене идёт 63 «Сена служилым не дам» (И37ж)
  for (const ev of epizodSenaSluzhilym(m, ryad(m, "сено служилым"), schyot)) { uchest(m, ev); sbor.sobytiya.push(ev); }
  // принятое приглашение держит место (ответ автора по И37ж, 1): Сенешаль зван и приехал — карточка события приходит в окно первой, и её не вытесняют;
  // сборщик её в этот отрезок не вытянул — её кладут сюда: приглашение сильнее жребия
  const obeshchano = new Set<Sobytie>();
  for (const x of zvanyeKartochki(m, plan).filter((y) => gde.mesta.includes(y.mesto))) {
    let ev = sbor.sobytiya.find((y) => y.card.id === x.card);
    if (!ev && !vypadalaVMesyatse(m, x.card)) {
      // хозяин события — на своей роли, сколько бы раз он в этом месяце ни был главным: мимо счёта главных ролей
      const r = postavit(m, cardById(x.card), ryad(m, `зван/${x.card}`), schyot.n + 1, { mesta: [x.mesto], povtor: true, bezMesyatsev: true, bezRitma: true });
      if ("net" in r) { khr.sborshchik.push(`Сенешаль зван, а «${cardById(x.card).name}» не встала: ${r.net}`); continue; }
      ev = r.ev; ev.n = ++schyot.n; ev.ves = { v: 1, pochemu: ["Сенешаль зван и приехал: приглашение держит место"] };
      uchest(m, ev); sbor.sobytiya.push(ev);
    }
    if (ev && vOkno(ev, gde)) obeshchano.add(ev);
  }
  khr.davleniya = nabegi(m, ryad(m, "набег"));
  // ходы сил этой декады (И37г4): открытый ход — событие: в окно, если Сенешаль там, где его встречают, иначе — тому, на кого он оставил марку; опора — строкой
  if (pervyyVDekade) {
    const khody = khodySil(m, ryad(m, "ходы сил"), schyot);
    sbor.sobytiya.push(...khody.sobytiya); khr.davleniya.push(...khody.skryto); khr.stroki.push(...khody.naVidu);
  }
  // смотр по ледоходу — в момент смотра, последний отрезок декады срока: дорога кончилась, воевода спрашивает за людей и коней
  const smotr = khodSmotra(m, ryad(m, "смотр"), schyot);
  sbor.sobytiya.push(...smotr.sobytiya); khr.davleniya.push(...smotr.skryto); khr.stroki.push(...smotr.naVidu);
  // ядро дела — то, что дело даёт всегда (6.2, пункт 7): в первый отрезок декады
  const yadro = dealDef(gde.delo as DealId).yadro;
  if (pervyyVDekade && yadro) khr.stroki.push(zapisat(m, { chto: { rod: "bez_kartochki", vid: "yadro_dela" }, text: `ядро дела «${deloName(gde.delo as DealId)}»: ${yadro}`, reshal: { kto: "nikto" }, vidimost: "na_vidu", gde: m.seneschal.gde, metki: [gde.delo] }));
  const echo = otklik(m, gde, ryad(m, "отклик"));
  if (echo) khr.stroki.push(echo);
  // обмен — ядро дел у сторон (34): в первый отрезок Сенешаль может просить у стороны; что она кладёт встречным — по доверию
  const storona = pervyyVDekade ? storonaDela(plan) : undefined, obmen = storona ? obmenVopros(m, storona) : null, prosit = obmen ? sovetIgroka(igrok).obmen(m, shag, obmen) : null;
  if (obmen && prosit) {
    const n = obmenyat(m, obmen, prosit);
    if (n) khr.stroki.push(n);
    else igrok.zametki.push(prosit.chto === "zhrets" && !obmen.zhrets ? "обмен: жреца союза просят у соседей, когда жреца нет, а доверие соседей не ниже порога" : "обмен без встречного: авторитета нет — сторона не дала");
  }
  // 2. окно: от нуля до трёх эпизодов; больше трёх — три с самой высокой ставкой, остальное идёт как невыбранное (6.3)
  // воевода на смотре спрашивает самого Сенешаля: этот эпизод в окне первый, и его не выбирают — на него отвечают (ответ автора по сверке И37д, 3)
  const sprosili = (ev: Sobytie): boolean => ev.card.id === KARTOCHKA_SMOTRA && gde.delo === DELO_SMOTR;
  const pervym = (ev: Sobytie): number => (sprosili(ev) ? 2 : obeshchano.has(ev) ? 1 : 0);
  const okno = sbor.sobytiya.filter((ev) => vOkno(ev, gde)).sort((a, b) => pervym(b) - pervym(a) || stavka(b) - stavka(a) || b.ves.v - a.ves.v || a.n - b.n)
    .slice(0, B.marka.oknoDo);
  m.ritm.mesyats.epizodov += okno.length;
  // карточка, где Сенешаль сам слушает или сидит с людьми, в окно не поместилась — её не было: на стол она не ложится, случай придёт в другой раз (И37е, ошибка «д»)
  const neBylo = new Set(sbor.sobytiya.filter((ev) => samNaMeste(ev.card) && !bezNego(ev.card) && !okno.includes(ev)));
  for (const ev of neBylo) neVypala(m, ev);
  if (neBylo.size) khr.sborshchik.push(`в окно не поместилось и не случилось: ${[...neBylo].map((ev) => `«${ev.card.name}»`).join(", ")}`);
  // 3. игрок выбирает один эпизод и решает его
  const obyazan = okno.findIndex(sprosili), sam = () => igrok.epizod(m, shag, okno.map((ev) => ({ ev, otsenki: otsenkiSeneshalya(m, ev) })));
  const vybor = obyazan >= 0 ? obyazan : okno.length ? sam() : null, vzyat = vybor !== null ? okno[vybor] : undefined;
  // на смотре ответили — смотр прошёл: жетон подводится сразу, и что случится после, его не переменит. Ход лёг на стол — подведёт стык декад
  const posleSmotra = (r: Razygrano): Razygrano => {
    const n = r.ev.card.id === KARTOCHKA_SMOTRA && r.itog !== "na_stol" ? itogSmotra(m, ryad(m, "итог смотра")) : undefined;
    if (n) (khr.posle ??= []).push(n); // строка «смотр прошёл» — после ответа Сенешаля, а не перед окном
    return r;
  };
  if (vzyat) { m.ritm.mesyats.vidimykh++; khr.razygrano.push(semiVolny(m, posleSmotra(reshitIgrokom(m, vzyat, igrok, shag, true)), igrok, shag, schyot)); }
  // 4. остальное разыгрывается само: сначала личное, потом должностное, потом пересечения, потом дела стола без Сенешаля
  const PORYADOK = ["lichnoe", "dolzhnostnoe", "peresechenie", "stol"];
  const poUrovnyu = (ev: Sobytie) => (ev.stol ? 3 : Math.max(0, PORYADOK.indexOf(ev.card.level ?? "lichnoe")));
  for (const ev of sbor.sobytiya.filter((x) => x !== vzyat && !neBylo.has(x)).sort((a, b) => poUrovnyu(a) - poUrovnyu(b) || a.n - b.n)) khr.razygrano.push(posleSmotra(reshitSamo(m, ev, okno.includes(ev))));
  // молва доходит туда, где Сенешаль; проситель с жалобой — в окне дела (13.1): по жребию за отрезок
  uslyshat(m, ryad(m, "молва"), [...gde.mesta, ...gde.vne]);
  prinyatZhaloby(m, ryad(m, "жалобы"), gde.mesta, false);
  zn.dogadki.push(...dogadatsya(m).map((d) => d.id));
  khr.sledy = m.sledy.slice(bylo.sledov).map((x) => x.id);
  khr.doshlo = m.zapisi.sledy.slice(bylo.doshlo).map((x) => x.sled);
  khr.tikho = !okno.length && !khr.stroki.length && !khr.doshlo.length;
  return khr;
}
// Одно дело «У околицы» на волну и деревню (ответ автора по И37е, 3): Сенешаль ответил первой семье — следом, тем же делом, отвечает каждой из тех,
// что ждут у той же околицы. Не решил — ждут все: срок дела — конец волны, и тогда уходят все, кто ждал.
function semiVolny(m: Marka, r: Razygrano, igrok: Igrok, shag: Shag, schyot: { n: number }): Razygrano {
  if (r.ev.card.id !== VOLNA_KARTOCHKA || r.itog !== "igrok" || !r.ev.gde) return r;
  for (const g of zhdutOtveta(m, r.ev.gde as DeckPlace)) {
    const x = postavit(m, r.ev.card, ryad(m, `волна/семья/${g.kto}`), schyot.n + 1, { mesta: [g.gde as DeckPlace], roli: { [VOLNA_SLOT]: [g.kto] }, povtor: true });
    if ("net" in x) continue;
    x.ev.n = ++schyot.n; x.ev.ves = { v: 1, pochemu: ["та же волна: следующая семья у околицы"] };
    uchest(m, x.ev);
    (r.semi ??= []).push(reshitIgrokom(m, x.ev, igrok, shag, false));
  }
  return r;
}
interface Schyot { sledov: number; doshlo: number }
const schyotSledov = (m: Marka): Schyot => ({ sledov: m.sledy.length, doshlo: m.zapisi.sledy.length });

// ---------- стык декад (4.4) ----------
// «Выше»: условие подъёма на стол (10.3). Дело, которое не ждёт, приходит сейчас: его решает советник сферы или оставленный за главного (6.4, 6.5).
// Отложенные исходы: чьё условие сошлось. Память и поправки весов гаснут по срокам; слёгший встаёт. Счёт декад у нитей и доставка следов — И37г и И37б.
function stykDekad(m: Marka, igrok: Igrok): { zapisi: Ref[]; sledy: number[]; pogasli: number[] } {
  const out: Ref[] = [], seychas = schyotKogda(m.vremya), { god, mesyats, dekada } = m.vremya, bylo = schyotSledov(m);
  for (const z of m.zhurnal.filter((x) => x.kogda.god === god && x.kogda.mesyats === mesyats && x.kogda.dekada === dekada)) {
    if (z.chto.rod !== "kartochka" || z.reshal.kto !== "chelovek" || z.vidimost === "na_stole" || m.stol.some((d) => d.card === (z.chto.rod === "kartochka" ? z.chto.card : ""))) continue;
    const card = cardById(z.chto.card);
    if (!podnyalos(m, z, card)) continue;
    const ev = sobytieIzOcheredi(m, { id: 0, otkuda: "vyshe", card: card.id, zapis: z.n, polozheno: { ...m.vremya }, zhdyot: true });
    out.push(naStol(m, { ...ev, izZa: [z.n] }, "vyshe", `поднялось на стол: ${card.vyshe ?? "участники не сошлись"}`));
  }
  for (const d of m.stol.filter((x) => !x.zhdyot)) { const n = reshitBezSeneshalya(m, d); if (n) out.push(n); }
  // отложенные исходы — раньше жетонов (И37в2): «на смотре решит воевода» кладёт в опись то, что жетон примерит на этом же стыке
  out.push(...proveritOtlozhennoe(m, ryad(m, "отложенное"), (card, s, roli) => pozvat(m, card, s, roli)));
  // работы (40.3): первая работа очереди каждого места берёт руки; сделана — место получает своё. Раньше жетонов: «тын к лету» примерит новое укрытие
  out.push(...stykRabot(m));
  // выручка в пути, что возвращается среди месяца (54.4): союз вернулся из Ваделы. Раньше жетонов: рост и долги примерят уже новое серебро
  out.push(...vyruchkaVernulas(m));
  // жетоны (32.3): примерка — «под угрозой» с причиной; вышел срок — закрыт или сорван; сорвано чужое слово — простить или взыскать, решает Сенешаль
  const zhetony = stykZhetonov(m, ryad(m, "жетоны")), shag: Shag = { nMesyatsa: nomerMesyatsa(m.vremya), ...m.vremya };
  out.push(...zhetony.zapisi);
  // должник не сдержал слова: простить или взыскать — решает Сенешаль; сорванное условие двигает нить просителя (И37е)
  for (const z of zhetony.dolzhniki) {
    const n = reshitDolzhnika(m, z, sovetIgroka(igrok).dolzhnik(m, shag, z), pomnitSeneshalyu(m));
    if (z.dolzhnik) sorvanoUslovie(m, z.dolzhnik, n);
    out.push(n);
  }
  // жрец союза ездит, пока соседи не рассорились (sily.md, 16): после жетонов — сорванное слово соседям роняет доверие на этом же стыке
  const perestal = zhretsPerestal(m);
  if (perestal) out.push(perestal);
  // нити (4.4; niti.md, 1.3): шаг скрытого слоя — кто проснулся, кто уснул, кто шагнул; карточка ступени разыгрывается сама. Раньше следов: ступень кладёт свой след
  out.push(...stykNitey(m, ryad(m, "нити"), (ev) => reshitSamo(m, ev, false).zapis));
  // следы (4.4, пункт 2): нити кладут следы, знающие болтают, молва шагает, невзятое гаснет; тайны утекают, сведения доходят до сил, своего человека могут заметить
  const sledy = stykSledov(m);
  out.push(...stykUtechek(m, sledy.pogasli));
  // силы (И37г4): дошедшие сведения ложатся на шкалы, досрочный приговор, молва о решениях Сенешаля — деревням и силам
  out.push(...stykSilDekady(m));
  m.pamyat = m.pamyat.filter((x) => {
    const p = chelovek(m, x.u), srok = p.natura ? portretOf(m, x.u).memory.srok : 0;
    return seychas < schyotKogda(cherezMesyatsev(x.kogda, Math.max(1, Math.round(B.marka.pamyatMesyatsev * (1 + B.marka.pamyatSrok * srok)))));
  });
  m.popravki = m.popravki.filter((x) => !x.do || schyotKogda(x.do) > seychas);
  m.kromka.zver = m.kromka.zver.filter((x) => schyotKogda(x.do) > seychas);
  for (const p of Object.values(m.lyudi)) if (p.slyogDo && schyotKogda(p.slyogDo) <= seychas) { delete p.slyogDo; p.zdorovye.off = 0; }
  return { zapisi: out, sledy: m.sledy.slice(bylo.sledov).map((x) => x.id), pogasli: sledy.pogasli.map((x) => x.id) };
}

// ---------- конец месяца (4.5) ----------
// Стол: Сенешаль берёт до marka.stolDel дел, старые первыми; остальное ждёт. В отъезде стола нет. Счётчик ритма подводит месяц.
// Доклады и записи — И37б; жетоны, чей срок вышел, — И37в; дворы и слова деревень — И37г.
// Знание в конце месяца (4.5, пункты 1 и 2): доклады советников — с пристрастием; строка своих ушей — если включена; новые догадки; чьё пристрастие вскрылось;
// пометки «проверить». В отъезде докладов нет: они ждут Сенешаля — первый доклад по возвращении покроет всё, что случилось без него.
function znanieVKontse(m: Marka, igrok: Igrok, khr: KhronikaMesyatsa, shag: Shag, lyudiBylo: Map<string, string>): void {
  const zn = khr.znanie, M = B.marka;
  if (!m.seneschal.poezdka) {
    const d = dolozhit(m);
    zn.doklady = d.doklady; khr.konets.push(d.zapis);
    // свои уши — строка в конце месяца (19.1), выключателем: одна-две строки без события и выбора, в основном смутно; подробности — только в эпизоде
    if (M.ushiStroka) {
      const zhdut = m.ushi.filter((u) => ukhoNaSluzhbe(m, u)).flatMap((u) => uUkha(m, u.kto)).slice(0, M.ushiStrokDo);
      zn.ushi = zhdut.map((s) => dostavit(m, s, { sdvig: -1 }).id);
    }
    // помеченное «проверить», до чего за месяц дело не дошло, — на стол (16.3): общая карточка «По следу»
    for (const o of zhdutProverki(m)) {
      const ev = poSledu(m, o, 0);
      if (ev) khr.konets.push(naStol(m, ev, "sled", "вынесено из записей на стол: помечено «проверить»"));
    }
  }
  zn.dogadki.push(...dogadatsya(m).map((x) => x.id));
  zn.dogadki = [...new Set(zn.dogadki)].filter((id) => m.zapisi.dogadki.some((x) => x.id === id));
  zn.pristrastiya = vskrytPristrastiya(m).map((x) => `${ktoSlovo(m, x.kto)} — ${vskrytoSlovo(x)}`);
  if (!m.seneschal.poezdka) {
    const mozhno = mozhnoProverit(m), vybor = igrok.proverit(m, shag, mozhno);
    zn.pometki = pometit(m, vybor.filter((o) => mozhno.some((x) => x.o === o))).map((o) => ktoSlovo(m, o));
  }
  // что нового о людях: знакомство выросло, открылась черта
  for (const [id, z] of Object.entries(m.zapisi.lyudi)) {
    const bylo = lyudiBylo.get(id) ?? "chuzhoy|0", [stupen, otkryto] = bylo.split("|");
    if (stupen !== z.znakomstvo && !chelovek(m, id).net) zn.lyudi.push(`${ktoSlovo(m, id)} — теперь «${ZNAKOMSTVA.find((x) => x.id === z.znakomstvo)!.name}»`);
    for (const cherta of z.otkryto.slice(Number(otkryto))) zn.lyudi.push(`${ktoSlovo(m, id)} — открылось: «${cherta}»`);
  }
  zn.raskryto = m.zhurnal.filter((z) => z.kogda.god === khr.god && z.kogda.mesyats === khr.mesyats && z.chto.rod === "bez_kartochki" && z.chto.vid === "raskrytie").map((z) => z.n);
  zn.uUshey = m.ushi.reduce((n, u) => n + uUkha(m, u.kto).length, 0);
}
function konets(m: Marka, igrok: Igrok, khr: KhronikaMesyatsa, lyudiBylo: Map<string, string>, schyot: { n: number }): void {
  const shag: Shag = { nMesyatsa: nomerMesyatsa(m.vremya), ...m.vremya, stol: true };
  // сено отдали в последнем отрезке, а дела о нём в этом месяце не было — оно приходит до расхода месяца, и решают его без Сенешаля: без дела сено не кончается (И37е)
  for (const ev of epizodSena(m, ryad(m, "сено/конец"), schyot)) {
    uchest(m, ev);
    khr.dekady.at(-1)?.otrezki.at(-1)?.razygrano.push(reshitSamo(m, ev, false));
    for (const d of m.stol.filter((x) => x.card === ev.card.id && !x.zhdyot)) { const n = reshitBezSeneshalya(m, d); if (n) khr.vKontse.push(n); }
  }
  // места и хозяйство (39.4, 44.2): чего места не получили, недосмотр и беда; потом — одна запись прихода и расхода. Раньше докладов: ключник скажет о новом запасе
  khr.mesta = mestaVKontse(m, ryad(m, "места"));
  khr.khozyaystvo = khozyaystvoMesyatsa(m);
  // кромка: голова месяца и угроза «зверь»; нужда замка — что голод и долг по жалованью сделали с людьми (И37г2). Раньше докладов
  khr.mesta.push(...kromkaVKontse(m, ryad(m, "кромка")));
  const nuzhda = posledstviyaNuzhdy(m, khr.khozyaystvo);
  if (nuzhda) khr.mesta.push(nuzhda);
  znanieVKontse(m, igrok, khr, shag, lyudiBylo);
  if (!m.seneschal.poezdka) {
    // вскрылось: советник ослушался или пошёл против наказа (25.1, 25.2) — что делать с ослушником, решает Сенешаль
    for (const v of vskrytNarusheniya(m, pomnit(m))) {
      khr.vKontse.push(v.s);
      if (v.chto === "oslushalsya") khr.vKontse.push(reshitOslushnika(m, v, sovetIgroka(igrok).oslushnik(m, shag, v), pomnit(m)));
    }
    // просьба человека, которого в марке больше нет, со стола уходит: двор снялся, пока она ждала (И37г4)
    m.stol = m.stol.filter((d) => { const kto = d.card === PROSIT_KARTOCHKA ? zapis(m, d.zapis).kto["проситель"]?.[0] : undefined; return !kto || zhiv(chelovek(m, kto)); });
    // споры-пересечения ждут собрания; остальное — стол: до marka.stolDel дел, старые первыми
    // какие три — выбирает игрок (И37е): файл выборов берёт дела, названные строками «стол:», в их порядке; автомат — старые первыми
    // без слова игрока — сначала дела, у которых срок ближе, а не «старые первыми» (ответ автора по И37е): что не взято, то и гниёт
    const srok = (d: DeloStola): number => (d.do ? schyotKogda(d.do) : Infinity);
    const poSroku = m.stol.filter((d) => !d.naSobranie).sort((a, b) => srok(a) - srok(b) || schyotKogda(a.polozheno) - schyotKogda(b.polozheno) || a.id - b.id);
    const ochered = (igrok.stol ? igrok.stol(m, shag, poSroku).filter((d) => poSroku.includes(d)) : poSroku).slice(0, B.marka.stolDel);
    const doStola = m.zhurnal.length;
    for (const d of ochered) khr.stol.push(semiVolny(m, reshitDeloStola(m, d, igrok, shag), igrok, shag, schyot));
    // развязка нити, которой кончился ответ на просьбу за столом, — на виду: строкой в конце месяца
    khr.vKontse.push(...m.zhurnal.slice(doStola).filter((z) => z.chto.rod === "nit" && z.vidimost === "na_vidu").map((z) => z.n));
  }
  // «оказался прав» (33.1): решил против совета, и вышло хорошо — авторитет возвращается. Вышло хорошо — значит, и кончилось хорошо (И37е):
  // сорванный жетон того же дела — того, о котором карточка, или того, что она положила, — не «прав», каким бы добрым ни был сам вариант
  for (const x of khr.sobranie.spory.filter((y) => y.protivSoveta && !y.bezVesa)) {
    const v = zapis(m, x.zapis).vybor, card = x.spor.ev.card, variant = v?.i !== undefined ? card.variants[v.i] : undefined;
    const imena = [...flatConds(card.usl).filter((c) => c.rod === "zheton" && !!c.zheton).map((c) => c.zheton!), variant?.outcome.zheton, variant?.outcome.zhetonHod?.zheton];
    const vidy = imena.map((n) => (n ? DECK_TOKENS[n] : undefined)).filter((t): t is TokenId => !!t);
    const sorvano = m.zhetony.some((z) => z.sostoyanie === "sorvan" && (z.otkuda === x.zapis || (vidy.includes(z.vid) && z.srok.god === m.vremya.god)));
    if (variant && !sorvano && (deloIdyot(variant) > 0 || iskhodDobryy(variant.outcome))) {
      khr.vKontse.push(zapisat(m, { chto: { rod: "bez_kartochki", vid: "okazalsya_prav" }, text: `оказался прав: «${x.spor.ev.card.name}» — решил против совета, и вышло хорошо`, reshal: { kto: "nikto" }, vidimost: "na_vidu", izZa: [x.zapis] }));
      m.zhurnal.at(-1)!.izmenilos.push(avtoritetHod(m, B.marka.avtPrav, `оказался прав — «${x.spor.ev.card.name}»`, x.zapis));
    }
  }
  // дело, что пролежало на столе дольше срока, решается само и хуже (26)
  khr.vKontse.push(...sgnilo(m, pomnitSeneshalyu(m)));
  // дворы (4.5, пункт 5): причины и слова, кто собирался и ушёл, достаток, волна; после стола — решения месяца уже лежат на весах глав
  khr.dvory = dvoryVKontse(m, ryad(m, "дворы"));
  // предвестие считается последним: удар конца месяца — двор ушёл — тоже удар (И38а)
  khr.znanie.predvestie = predvestie(m, khr.god, khr.mesyats);
  khr.zhdutStola = m.stol.length;
  const b = m.ritm.mesyats;
  const text = `итог месяца: скрытых событий ${b.skrytykh}, эпизодов в окне ${b.epizodov}, выбрано ${b.vybrano}, следов дошло ${b.doshlo}, дел легло на стол ${b.naStole}, ждут стола ${m.stol.length}`;
  khr.konets.push(zapisat(m, { chto: { rod: "bez_kartochki", vid: "itog_mesyatsa" }, text, reshal: { kto: "nikto" }, vidimost: "na_vidu", izmenilos: [{ stroka: 29, text }] }));
  khr.byudzhet = { ...b };
}

// ---------- месяц целиком ----------
// Провести месяц от стыка до конца. После него время стоит на первом отрезке следующего месяца. Хроника — что случилось, для текста и мерок.
export function provestiMesyats(m: Marka, igrok: Igrok): KhronikaMesyatsa {
  m.vremya = { ...m.vremya, dekada: 1, otrezok: 1 };
  const lyudiBylo = new Map(Object.entries(m.zapisi.lyudi).map(([id, z]) => [id, `${z.znakomstvo}|${z.otkryto.length}`]));
  const khr: KhronikaMesyatsa = {
    god: m.vremya.god, mesyats: m.vremya.mesyats, ...stykMesyatsev(m), plan: { zapis: 0, dela: [] }, dekady: [], stol: [], zhdutStola: 0, konets: [],
    byudzhet: { ...m.ritm.mesyats }, tikhiy: !!m.ritm.tikhiy, zametki: [],
    sobranie: { byl: false, repliki: [], spory: [], soshlis: [], obyavleno: 0, voprosy: [], zhdut: 0 }, vKontse: [], avtoritetBylo: m.avtoritet, mesta: [],
    znanie: {
      sobranie: [], doklady: [], ushi: [], dogadki: [], raskryto: [], lyudi: [], pristrastiya: [], pometki: [], uUshey: 0,
      predvestie: { udarov: 0, sPrichinoy: 0, posleSleda: 0, stroki: [] },
    },
  };
  const schyot = { n: 0 };
  khr.sobranie = sovet(m, igrok, schyot);
  khr.plan = planMesyatsa(m, igrok);
  khr.znanie.sobranie = zamechenoNaSobranii(m);
  for (let d = 1; d <= DEKAD; d++) {
    m.vremya = { ...m.vremya, dekada: d, otrezok: 1 };
    const bylo = schyotSledov(m), plan = khr.plan.dela.find((p) => p.dekada === d)!, gde = nachatDekadu(m, plan);
    const dek: KhronikaDekady = { dekada: d, plan, otrezki: [], styk: [], sledy: [], pogasli: [] };
    // «Осмотр работ»: на месте Сенешаль велит работы из списка этого места
    if (plan.delo === "osmotr_rabot" && !m.seneschal.poezdka) {
      const nazvano = sovetIgroka(igrok).osmotr(m, { nMesyatsa: nomerMesyatsa(m.vremya), ...m.vremya }, { mesta: gde.mesta });
      for (const x of nazvano.filter((y) => !naMeste(y, gde.mesta))) igrok.zametki.push(`осмотр работ, декада ${d}: работа «${x.id}» — не на месте дела`);
      const velel = veletRaboty(m, nazvano.filter((x) => naMeste(x, gde.mesta)), "osmotr", igrok.zametki);
      if (velel) dek.osmotr = velel;
    }
    for (let o = 1; o <= OTREZKOV; o++) {
      m.vremya = { ...m.vremya, otrezok: o };
      dek.otrezki.push(otrezok(m, igrok, gde, schyot, o === 1, o === 1 ? bylo : schyotSledov(m), khr.znanie, plan));
    }
    const styk = stykDekad(m, igrok);
    dek.styk = styk.zapisi; dek.sledy = styk.sledy; dek.pogasli = styk.pogasli;
    khr.dekady.push(dek);
  }
  konets(m, igrok, khr, lyudiBylo, schyot);
  khr.zametki = igrok.zametki.splice(0);
  // долгая поездка кончилась — к следующему собранию Сенешаль вернётся; конец этого месяца прошёл без него (6.5)
  if (m.seneschal.poezdka && m.seneschal.poezdka.ostalos <= 0) delete m.seneschal.poezdka;
  // Сенешаль дома к собранию — если он не в долгой поездке
  if (!m.seneschal.poezdka) { m.seneschal.gde = "zamok"; m.seneschal.mesta = ["zamok"]; m.seneschal.sNim = []; delete m.seneschal.delo; }
  m.vremya = cherezMesyatsev({ ...m.vremya, dekada: 1, otrezok: 1 }, 1);
  // новый год — календарь кладёт свои жетоны заново: подать, смотр, рост (31, слой 1). Сразу за концом года: итог последнего месяца уже видит дорожку нового
  if (m.vremya.mesyats === 1) {
    const n = zapisat(m, { chto: { rod: "bez_kartochki", vid: "novyy_god" }, text: `год ${m.vremya.god}: календарь кладёт жетоны года`, reshal: { kto: "nikto" }, vidimost: "na_vidu" });
    m.zhurnal.at(-1)!.izmenilos = kalendarnyeZhetony(m, START.zhetony.map((x) => ({ vid: x.vid, pora: x.srok as Pora })), n).map((x) => ({ stroka: 18, text: `жетон «${x.chto}» лёг на дорожку` }));
  }
  return khr;
}
export const provestiMesyatsy = (m: Marka, igrok: Igrok, skolko: number): KhronikaMesyatsa[] => Array.from({ length: skolko }, () => provestiMesyats(m, igrok));
