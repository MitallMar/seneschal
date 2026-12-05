// Спор на собрании совета (задача И37в; замысел — docs/design/svyazi.md, раздел 24, решено 28.11.2026): карточка-пересечение, которую решают при всех.
// Каждый участник считает варианты по своим весам и называет свой — с двумя главными гирями; ещё до двух советников подают голос: у кого задета сфера
// или есть память к участнику. Сенешаль может рассудить — взять сторону одного; выбрать третий путь; отдать спор совету — «пусть сговорятся сами»;
// отложить на стол. Решение, за которое голосов меньше, чем против, — приказ совету: стоит авторитета. Проигравший проиграл при всех.
// «Сами» — по мыслям спора прототипа (src/sim/council/council.ts): сошлись, договорились, продавил, соперники — по отношениям и силе в споре.
import { cardDecider } from "../../data/deck";
import { SPOR_MANERY } from "../../data/marka/voices";
import { slovoPriVsekh } from "../../data/marka/razmetka";
import { BALANCE as B } from "../balance";
import { Rng } from "../rng";
import { round2 } from "../util";
import { chelovek, otnoshenie, schyotKogda, seatOf, zhiv, type DeloStola, type Marka, type PersonId, type Ref } from "./state";
import { zapis, zapisat } from "./journal";
import { polyus, razvernut } from "./people";
import { isNotable } from "../portrait";
import { dvinutNit, zapomnit } from "./outcome";
import { glavnyeGiri, otsenit, vybratPoVesam, type Gira, type Otsenka } from "./weigh";
import { ispolnit, khozyainPrava, naMeste, naStol, reshitIgrokom, vesyCtx, zapisatSobytie } from "./resolve";
import { sovetnikSfery } from "./cast";
import { potratit } from "./avtoritet";
import { ktoSlovo, poRodu, sTekstom, type Razygrano, type Sobytie } from "./events";
import type { Igrok, Shag } from "./player";
import { VID_PERERESHIL, VID_SPOR_PROIGRAN } from "./roles";

// Сторона спора: кто и какой вариант хочет — с двумя главными гирями. Голос — кто из совета за кого и почему.
export interface StoronaSpora { kto: PersonId; o: Otsenka; giri: Gira[] }
export interface Golos { kto: PersonId; za: PersonId; gira?: Gira }
// delo — спор поднялся из очереди стола: там он и останется, если его отложат.
export interface Spor { ev: Sobytie; storony: StoronaSpora[]; golosa: Golos[]; delo?: DeloStola }
export type SporOtvet = { kak: "rassudit"; za: PersonId } | { kak: "tretiy"; i: number } | { kak: "sami" } | { kak: "otlozhit" };
// Участники сошлись сами (И37в2; ответ автора на вопрос И37в, 4): итог объявляют на собрании; Сенешаль соглашается даром или перерешает — как «против совета».
export type SoshlisOtvet = { kak: "soglasen" } | { kak: "pereshit"; i: number };
export const SPOR_KAK: Record<SporOtvet["kak"] | "pereshit", string> = {
  rassudit: "рассудил", tretiy: "третий путь", sami: "пусть сговорятся сами", otlozhit: "отложил на стол", pereshit: "перерешил",
};
// za и protiv — голоса за решение Сенешаля и против, участники считаются; protivSoveta — решил против совета; bezVesa — и авторитета на это не было.
export interface SporItog {
  spor: Spor; otvet: SporOtvet | { kak: "pereshit"; i: number }; zapis: Ref; r?: Razygrano; za: number; protiv: number; protivSoveta: boolean; bezVesa: boolean; prodavleny: PersonId[]; text: string;
}
const ryad = (m: Marka, ev: Sobytie, sloy: string) => new Rng(`${m.semya}/спор/${m.vremya.god}.${m.vremya.mesyats}/${ev.card.id}/${ev.n}/${sloy}`);
// Слова поводов карточек 147 и 67: по ним «Вечером после совета» и «Согласился на совете» находят проигравшего.
const PROIGRAL = ["на собрании спор решён против советника, при всех", "на собрании совета спор решили против него, при всех"];

// ---------- сила в споре (24.2) ----------
// Как в прототипе: стаж, дерзость, признан ли главным — и особые манеры черт: «в споре не уступает», «уступает».
export function silaVSpore(m: Marka, id: PersonId): number {
  const M = B.marka, s = seatOf(m, id), n = razvernut(m, id);
  const davno = !s?.s || schyotKogda(m.vremya) - schyotKogda(s.s) >= M.novyyMesyatsev * 9;
  const manera = n.traits.reduce((a, t) => a + (SPOR_MANERY[t.id] ?? 0), 0);
  return round2((davno ? M.sporSilaStazh : 0) + (m.ramka.zaGlavnogo === id ? M.sporSilaGlavnyy : 0) + n.star.derzost * M.sporSilaDerzost + manera * M.sporSilaManera);
}

// ---------- собрать спор (24.1) ----------
// Участники — те, кто решает карточку: люди на её ролях; у спора из очереди стола — они же, по записи журнала. За слёгшего и уехавшего говорит помощник.
function uchastniki(m: Marka, ev: Sobytie): PersonId[] {
  const d = cardDecider(ev.card), poRolyam = d.kto === "roli" ? d.slots.flatMap((s) => ev.roli[s] ?? []) : [];
  const lyudi = ev.reshayut.length ? ev.reshayut : poRolyam.length ? poRolyam : Object.values(ev.roli).flat().filter((id) => !!seatOf(m, id));
  return [...new Set(lyudi.map((id) => naMeste(m, id)).filter((x): x is PersonId => !!x && x !== m.seneschal.kto))];
}
export function sobratSpor(m: Marka, ev: Sobytie, delo?: DeloStola): Spor | null {
  const c = vesyCtx(ev), kto = uchastniki(m, ev);
  if (kto.length < 2) return null;
  const storony: StoronaSpora[] = kto.map((id, i) => { const o = vybratPoVesam(m, id, ev.card, ryad(m, ev, `участник/${i}`), c).vybor; return { kto: id, o, giri: glavnyeGiri(o, 2) }; });
  // голоса: у кого задета сфера — хозяин права на такое дело, советник сферы, советник на роли; и у кого к участнику память — услуга или обида
  const zadety = new Set<PersonId>([khozyainPrava(m, ev)?.kto, sovetnikSfery(m, ev), ...Object.values(ev.roli).flat().filter((id) => !!seatOf(m, id))].filter((x): x is PersonId => !!x));
  const pamyat = (u: PersonId, k: PersonId): number => m.pamyat.filter((x) => x.u === u && x.kto === k).reduce((a, x) => a + (x.znak === "dobro" ? 1 : -1), 0);
  const kandidaty = m.sovet.map((s) => s.kto).filter((id): id is PersonId => !!id && !kto.includes(id) && zhiv(chelovek(m, id)) && !chelovek(m, id).slyogDo)
    .map((id) => ({ id, ves: (zadety.has(id) ? 1 : 0) + Math.max(...kto.map((k) => Math.abs(pamyat(id, k)))) }))
    .filter((x) => x.ves > 0).sort((a, b) => b.ves - a.ves).slice(0, B.marka.sporGolosovDo);
  const golosa: Golos[] = kandidaty.map(({ id }) => {
    const otsenki = otsenit(m, id, ev.card, c);
    const zaKogo = storony.map((s) => ({ s, v: otsenki[s.o.i].tyaga + B.marka.sporPamyat * pamyat(id, s.kto) })).sort((a, b) => b.v - a.v)[0];
    const pam = pamyat(id, zaKogo.s.kto), gira = pam ? { chto: pam > 0 ? "помнит добро" : "помнит обиду", v: round2(B.marka.sporPamyat * pam) } : glavnyeGiri(otsenki[zaKogo.s.o.i], 1)[0];
    return { kto: id, za: zaKogo.s.kto, ...(gira ? { gira } : {}) };
  });
  return { ev, storony, golosa, ...(delo ? { delo } : {}) };
}
// Обида от слова (ответ автора по И37е, 2): при всех названо взять чужое добро — в завязке карточки («у старосты мерин без дела стоит — его и возьмём»)
// или вариантом, который участник назвал своим. Хозяин добра помнит это, чем бы спор ни кончился; сам назвал отдать — обиды нет.
// Если такой вариант и исполнили, обиду кладёт сам исход — второй раз она не ложится. n — запись решения спора.
export function obidaOtSlova(m: Marka, s: Spor, n: Ref): void {
  const z = zapis(m, n), roli = s.ev.roli, slovo = slovoPriVsekh(s.ev.card), bylo = new Set<string>();
  const beryot = (i: number): string | undefined => { const slot = s.ev.card.variants[i]?.chuzhoe; return slot ? roli[slot]?.[0] : undefined; };
  const obida = (khozyain: PersonId | undefined, kto: PersonId | undefined, chto: string): void => {
    if (!khozyain || !kto || khozyain === kto || khozyain === m.seneschal.kto || bylo.has(`${khozyain}|${kto}`)) return;
    // хозяин сам согласен отдать; или вариант исполнили — обиду положил исход
    if (s.storony.some((y) => y.kto === khozyain && beryot(y.o.i) === khozyain) || (z.vybor?.i !== undefined && beryot(z.vybor.i) === khozyain)) return;
    bylo.add(`${khozyain}|${kto}`);
    z.izmenilos.push({ stroka: 10, text: zapomnit(m, khozyain, kto, "obida", chto, n) });
  };
  if (slovo) obida(roli[slovo.chyo]?.[0], roli[slovo.govorit]?.[0], `при всех ${sTekstom(m, slovo.chto, roli)}`);
  for (const x of s.storony) obida(beryot(x.o.i), x.kto, `при всех ${poRodu(m, x.kto, "хотел", "хотела")} взять его добро — «${sTekstom(m, x.o.variant.text, roli)}»`);
}
// Все ли хотят одного: тогда спора нет — сошлись.
export const soshlis = (s: Spor): boolean => s.storony.every((x) => x.o.i === s.storony[0].o.i);
// Голоса за вариант и против него: участники считаются.
function schyotGolosov(s: Spor, i: number): { za: number; protiv: number } {
  const zaStoronu = (kto: PersonId): boolean => s.storony.find((x) => x.kto === kto)!.o.i === i;
  const za = s.storony.filter((x) => x.o.i === i).length + s.golosa.filter((g) => zaStoronu(g.za)).length;
  return { za, protiv: s.storony.length + s.golosa.length - za };
}

// ---------- проигравший (24.2) ----------
// Уязвлён при всех: помнит обиду; гордый, честолюбивый или вспыльчивый — его нить «тихий саботаж» встаёт на «Продавили» (дальше — 147 или 67).
// vse — приказ без веса: продавлены все проигравшие, каков бы ни был нрав.
const nravnyy = (m: Marka, kto: PersonId): boolean => {
  const signs = razvernut(m, kto).signs;
  return isNotable(Math.max(0, polyus(signs, "gordost+"))) || isNotable(Math.max(0, polyus(signs, "chestolyubie+"))) || isNotable(Math.max(0, polyus(signs, "terpenie-")));
};
function proigral(m: Marka, kto: PersonId, pobedil: PersonId | undefined, komu: PersonId, s: Ref, vse: boolean): { prodavlen: boolean; stroki: { stroka: number; text: string }[] } {
  const nrav = nravnyy(m, kto);
  const stroki = [{ stroka: 10, text: zapomnit(m, kto, komu, "obida", "спор решён против него при всех", s) }];
  // запись «проиграл спор»: по ней карточки 147 и 67 находят проигравшего и того, кто выиграл
  zapisat(m, {
    chto: { rod: "bez_kartochki", vid: VID_SPOR_PROIGRAN }, text: `${ktoSlovo(m, kto)} ${poRodu(m, kto, "проиграл", "проиграла")} спор при всех`,
    kto: { "советник": [kto], ...(pobedil ? { "соперник": [pobedil] } : {}) }, reshal: { kto: "chelovek", id: kto }, vidimost: "na_vidu", izZa: [s], metki: PROIGRAL,
  });
  if (!nrav && !vse) return { prodavlen: false, stroki };
  stroki.push({ stroka: 20, text: dvinutNit(m, kto, { nit: "sabotazh", step: "продавили" }, s) });
  return { prodavlen: true, stroki };
}

// ---------- решить спор ----------
// «Пусть сговорятся сами»: ладят — договариваются о лучшем для обоих; иначе продавливает тот, кто сильнее в споре; враги — ещё и ссорятся сильнее.
function sami(m: Marka, s: Spor, rng: Rng): { zapis: Ref; text: string; prodavleny: PersonId[] } {
  const ev = s.ev, [a, b] = [...s.storony].sort((x, y) => silaVSpore(m, y.kto) - silaVSpore(m, x.kto)), r = otnoshenie(m, a.kto, b.kto), c = vesyCtx(ev);
  const prodavleny: PersonId[] = [];
  let o = a.o, kak: string;
  if (soshlis(s)) kak = "сошлись";
  else if (r >= B.marka.sporLadyat) {
    const oa = otsenit(m, a.kto, ev.card, c), ob = otsenit(m, b.kto, ev.card, c);
    o = oa.map((x, i) => ({ x, v: x.tyaga + ob[i].tyaga })).sort((x, y) => y.v - x.v)[0].x;
    kak = "ладят — договорились о том, что лучше обоим";
  } else kak = `${r <= -B.marka.vrazhda ? "соперники — " : ""}${poRodu(m, a.kto, "продавил", "продавила")} ${ktoSlovo(m, a.kto)}`;
  const reshal = { kto: "chelovek" as const, id: a.kto }, n = zapisatSobytie(m, ev, reshal, "skryto", { o }, `спор отдан совету: ${kak}`);
  ispolnit(m, ev, o.i, reshal, n, rng);
  m.ritm.mesyats.skrytykh++;
  if (!soshlis(s) && r < B.marka.sporLadyat) {
    const z = zapis(m, n);
    for (const x of s.storony.filter((y) => y.o.i !== o.i)) {
      z.izmenilos.push({ stroka: 10, text: zapomnit(m, x.kto, a.kto, "obida", "продавил в споре", n) });
      // соперники: проигравший не простит — «Продавили» встаёт у него и без Сенешаля
      if (r <= -B.marka.vrazhda) { z.izmenilos.push({ stroka: 20, text: dvinutNit(m, x.kto, { nit: "sabotazh", step: "продавили" }, n) }); prodavleny.push(x.kto); }
    }
  }
  return { zapis: n, text: kak, prodavleny };
}
export function reshitSpor(m: Marka, s: Spor, otvet: SporOtvet, igrok: Igrok, shag: Shag): SporItog {
  const ev = s.ev, pusto = { za: 0, protiv: 0, protivSoveta: false, bezVesa: false, prodavleny: [] as PersonId[] };
  const snyat = () => { if (s.delo) m.stol = m.stol.filter((x) => x !== s.delo); };
  if (otvet.kak === "otlozhit") {
    const n = s.delo ? s.delo.zapis : naStol(m, ev, "spor", `отложено на собрании: ${s.storony.map((x) => `${ktoSlovo(m, x.kto)} — «${sTekstom(m, x.o.variant.text, ev.roli)}»`).join("; ")}`);
    // отложенный спор ждёт уже стола: второй раз на собрание его не выносят
    for (const d of m.stol) if (d.zapis === n) delete d.naSobranie;
    return { spor: s, otvet, zapis: n, ...pusto, text: "отложено на стол: пока лежит, каждый действует в своём праве" };
  }
  snyat();
  if (otvet.kak === "sami") { const r = sami(m, s, ryad(m, ev, "сами")); return { spor: s, otvet, zapis: r.zapis, ...pusto, prodavleny: r.prodavleny, text: r.text }; }
  const pobedil = otvet.kak === "rassudit" ? s.storony.find((x) => x.kto === otvet.za) ?? s.storony[0] : undefined, i = pobedil ? pobedil.o.i : otvet.kak === "tretiy" ? otvet.i : 0;
  const { za, protiv } = schyotGolosov(s, i);
  // против совета — только когда Сенешаль взял сторону, а голосов за неё меньше; третий путь и суд при равных голосах — бесплатно (30, решение 1)
  const protivSoveta = !!pobedil && za < protiv;
  const chto = pobedil ? `рассудил — прав ${ktoSlovo(m, pobedil.kto)}` : "третий путь — вариант, которого не хотел ни один";
  const r = reshitIgrokom(m, ev, igrok, shag, false, [], { i, text: `на собрании: ${chto}` }), z = zapis(m, r.zapis);
  let bezVesa = false;
  if (protivSoveta) {
    const tsena = potratit(m, B.marka.avtProtivSoveta, `решил против совета — «${ev.card.name}»`, r.zapis);
    bezVesa = !tsena.khvatilo;
    z.izmenilos.push(tsena);
    z.metki.push("против совета");
  }
  const prodavleny: PersonId[] = [];
  if (pobedil) {
    z.izmenilos.push({ stroka: 10, text: zapomnit(m, pobedil.kto, m.seneschal.kto, "dobro", "рассудил в его пользу", r.zapis) });
    for (const x of s.storony.filter((y) => y.o.i !== i)) {
      const p = proigral(m, x.kto, pobedil.kto, m.seneschal.kto, r.zapis, bezVesa);
      z.izmenilos.push(...p.stroki);
      if (p.prodavlen) prodavleny.push(x.kto);
    }
  } else z.izmenilos.push({ stroka: 10, text: `${s.storony.map((x) => chelovek(m, x.kto).imya).join(" и ")}: оба немного недовольны, ни один не продавлен` });
  const text = `${chto}${protivSoveta ? bezVesa ? "; против совета — авторитета нет, слово без веса" : "; против совета" : ""}`;
  return { spor: s, otvet, zapis: r.zapis, r, za, protiv, protivSoveta, bezVesa, prodavleny, text };
}
// Участники сошлись сами: спора нет — итог объявляют на собрании строкой «на виду». Сенешаль согласен — они делают, как решили: даром.
const soshlisKto = (m: Marka, s: Spor): string => s.storony.map((x) => chelovek(m, x.kto).imya).join(" и ");
export function soshlisSami(m: Marka, s: Spor): Razygrano {
  const ev = s.ev, o = s.storony[0].o, reshal = { kto: "chelovek" as const, id: s.storony[0].kto };
  const n = zapisatSobytie(m, ev, reshal, "na_vidu", { o }, `на собрании: ${soshlisKto(m, s)} сошлись — Сенешаль согласен`);
  ispolnit(m, ev, o.i, reshal, n, ryad(m, ev, "исход"));
  m.ritm.mesyats.vidimykh++;
  return { ev, itog: "sami", zapis: n, vOkne: true, vybran: false };
}
// Сенешаль перерешил то, на чём сошлись участники: это решение против совета — стоит авторитета; авторитета нет — слово без веса. Все участники проиграли при всех.
export function pereshitSoshlis(m: Marka, s: Spor, i: number, igrok: Igrok, shag: Shag): SporItog {
  const ev = s.ev, bylo = sTekstom(m, s.storony[0].o.variant.text, ev.roli);
  const r = reshitIgrokom(m, ev, igrok, shag, false, [], { i, text: `на собрании: ${soshlisKto(m, s)} сошлись на «${bylo}» — Сенешаль перерешил` }), z = zapis(m, r.zapis);
  const tsena = potratit(m, B.marka.avtProtivSoveta, `перерешил против совета — «${ev.card.name}»`, r.zapis), bezVesa = !tsena.khvatilo, prodavleny: PersonId[] = [];
  z.izmenilos.push(tsena);
  z.metki.push("против совета", "перерешил");
  // поправка сверху, а не проигрыш сопернику (И37в3): обиду помнят гордые, честолюбивые и вспыльчивые — и все, если слово без веса; остальные принимают: «хозяин решил».
  // Но для каждого участника это тоже «спор решён против него, при всех» (И37е): запись несёт обе меты — по ней его находят и 67 «Согласился на совете»,
  // и 147 «Вечером после совета»; соперника в записи нет — участники были заодно.
  for (const x of s.storony) {
    zapisat(m, {
      chto: { rod: "bez_kartochki", vid: VID_PERERESHIL }, text: `Сенешаль перерешил при всех: ${ktoSlovo(m, x.kto)} ${poRodu(m, x.kto, "хотел", "хотела")} «${bylo}»`,
      kto: { "советник": [x.kto] }, reshal: { kto: "chelovek", id: x.kto }, vidimost: "na_vidu", izZa: [r.zapis], metki: PROIGRAL,
    });
    if (!nravnyy(m, x.kto) && !bezVesa) { z.izmenilos.push({ stroka: 10, text: `${chelovek(m, x.kto).imya}: принимает — «хозяин решил»` }); continue; }
    z.izmenilos.push({ stroka: 10, text: zapomnit(m, x.kto, m.seneschal.kto, "obida", "перерешил при всех", r.zapis) }, { stroka: 20, text: dvinutNit(m, x.kto, { nit: "sabotazh", step: "продавили" }, r.zapis) });
    prodavleny.push(x.kto);
  }
  const { za, protiv } = schyotGolosov(s, i), text = `перерешил: участники сошлись на «${bylo}»; против совета${bezVesa ? " — авторитета нет, слово без веса" : ""}`;
  return { spor: s, otvet: { kak: "pereshit", i }, zapis: r.zapis, r, za, protiv, protivSoveta: true, bezVesa, prodavleny, text };
}
// Третий путь — вариант, которого не назвал ни один участник.
export const tretiPuti = (s: Spor): number[] => s.ev.card.variants.map((_, i) => i).filter((i) => !s.storony.some((x) => x.o.i === i));
