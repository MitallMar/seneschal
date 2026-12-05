// Нити — строка описи 20 (задача И37г3; замысел — docs/design/niti.md, разделы 1.2–1.3, 1.7–1.8 и 10; svyazi.md, 8.1 и 11.4; srez.md, раздел 40).
// Шаг — декада: на стыке декад скрытый слой проходит нити. Спящая может проснуться по поводу; идущая, что выстояла выдержку, — шагнуть: с шансом, выше при поводе.
// Шаг — карточка: написанная карточка-ступень колоды с хозяином нити в главной роли, а где её нет — немая, собранная из каталога, четырёх родов: решает сам —
// весы хозяина на чашах ступени; решает другой — весы держателя, знающего или своего человека; обстоятельство — условия словаря поводов; развязка — нить
// закрывается одной из развязок каталога. Где решает Сенешаль, нить ждёт ответа на просьбу — карточки 144 «Просит»; не дождалась — это отказ.
// Дни, когда люди в сборе, — праздник, свадьба, поминки — кладутся на стыке месяцев. Нить «уйти» у главы двора ведёт слой дворов (dvory.ts). Числа — ручки раздела marka.
import type { Cond } from "../../data/conditions";
import { flatConds } from "../../data/conditions";
import type { CardLike, DeckCard, DeckPlace } from "../../data/deck";
import { DECK, cardById } from "../../data/deck";
import { STEP_RODS, threadDef, type Chasha, type ThreadEnding, type ThreadStep } from "../../data/threads";
import { GOD } from "../../data/marka/calendar";
import { DEREVNI, DEREVNYA_NAMES, DVOR_LET, type Derevnya } from "../../data/marka/people";
import {
  DERZHATELI, DRUGOY_CHASHI, DRUGOY_ROD, OBSHCHIE_POVODY, POVOD_PORA, POVOD_SLOVA, PRAZDNIKI, PROSBY_ITOG, PROSIT_KARTOCHKA, PROSIT_VARIANTY, PROSYPAETSYA, RAZVYAZKI_DOBRYE,
  RAZVYAZKI_SENESHALYA, RAZVYAZKI_SMERT, RAZVYAZKI_UKHODIT, SBOR_SLOVA, SVADBA_MEZHDU, SVADBY_PORA, type DrugoyRod, type PovodSna, type ProsbaItog,
} from "../../data/marka/niti";
import { BALANCE as B } from "../balance";
import type { Rng } from "../rng";
import { clamp, mean, round2 } from "../util";
import {
  DEKAD, OTREZKOV, chelovek, cherezMesyatsev, dvorById, helperOf, schyotKogda, seat, seatOf, vozrast, vseLyudi, zdes, zhiv, type Kogda, type Marka, type Nit, type Person, type PlanDela,
  type PersonId, type Ref,
} from "./state";
import { zapis, zapisat } from "./journal";
import { datChertu, estCherta, razvernut, rodnya, snyatChertu, vesy } from "./people";
import { estZhrets, poraSeychas, postSlovo } from "./derive";
import { lyuboe, type AskCtx } from "./ask";
import { vkladMetki, type Gira, type VesyCtx } from "./weigh";
import { dvinutNit, nitName, polozhitZheton, serebro, stupenNiti } from "./outcome";
import { dvorUkhodit, ubyl } from "./newcomers";
import { vybrat } from "./gen";
import { postavit, slotyKartochki } from "./cast";
import { izKolody, naSobranii, uchest, vypadalaVMesyatse } from "./collect";
import { imyaV, type Sobytie } from "./events";
import { domOf, polozhit, sledStupeni } from "./sledy";
import { dvorGlavy, dvorVedyotNit, privyazan, prosbaDvora, snyatPrichinu, strokaZhetonaDvora } from "./dvory";
import type { GdeSeneshal } from "./collect";
import { SLOT_GDE, SLOT_PRICHINA, SLOT_PROSBA, SLOT_RYADOM, SLOT_STARSHIY, SLOT_ZHETON } from "../../data/marka/davleniya";
import { DEREVNYA_RODIT } from "./kromka";

type Peremena = { stroka: number; text: string };
export const METKA_SHAG = "шаг нити", METKA_RAZVYAZKA = "развязка", METKA_SON = "нить уснула", METKA_PROSNULAS = "нить проснулась", METKA_PROSBA = "просьба";
export const VID_DEN = "den_sbora", VID_SVADBA = "svadba";
const NIT_UYTI = "uyti" as const, NIT_SVADBA = "svadba" as const, RAZVYAZKA_SYGRALI = "Сыграли";
const DEKADA_SLOVA = ["", "первая", "вторая", "третья"];
const POSAZHENNYY_OTETS = "posazhennyy_otets";
const stupenDef = (n: Nit): ThreadStep => threadDef(n.nit).steps[n.stupen];
const poslednyaya = (n: Nit): number => threadDef(n.nit).steps.length - 1;
const vMesyatse = (a: Kogda, b: Kogda): boolean => a.god === b.god && a.mesyats === b.mesyats;
const derevnyaOf = (m: Marka, id: PersonId): Derevnya | undefined => { const g = chelovek(m, id).gde; return g === "nizhnyaya" || g === "verkhnyaya" ? g : undefined; };
const idut = (m: Marka, u: PersonId): number => m.niti.filter((n) => n.u === u && n.idyot).length;
const mesyatsNazad = (m: Marka): Kogda => cherezMesyatsev({ ...m.vremya, dekada: 1, otrezok: 1 }, -1);
// Первая мысль строки каталога — для записи: «нужда растёт — долг, любовь, стройка; скупщик просит больше.» → «нужда растёт».
const kratko = (text?: string): string => (text ?? "").replace(/\.$/, "").split(/[;—(]/)[0].trim() || "пора";

// ---------- условия ступени (11.4) ----------
// О ком спрашивают строки «вверх, стоп, вниз»: о хозяине нити — там, где он живёт. Хватает любого условия строки.
const ctxNiti = (m: Marka, n: Nit, sluchay = false): AskCtx => {
  const derevnya = derevnyaOf(m, n.u), mesto = domOf(m, n.u);
  return { kto: n.u, nit: n.nit, ...(derevnya ? { derevnya } : {}), ...(mesto ? { mesto } : {}), sluchay };
};
const soshlos = (m: Marka, n: Nit, usl: Cond[] | undefined, sluchay = false): boolean => !!usl?.length && lyuboe(m, usl, ctxNiti(m, n, sluchay));
// Повод ступени: сошлось хоть одно условие строки «вверх».
export const povodStupeni = (m: Marka, n: Nit): boolean => soshlos(m, n, stupenDef(n)?.usl?.vverkh);
// Ступень просьбы: строка таблицы «что просит» карточки 144 для этой нити на этой ступени — там решает Сенешаль.
export function prosba(n: Nit) {
  const row = cardById(PROSIT_KARTOCHKA).prosby?.find((r) => r.nit === n.nit && stupenNiti(n.nit, r.step) === n.stupen);
  return row && PROSBY_ITOG[n.nit] ? row : undefined;
}

// ---------- весы: решает сам и решает другой (11.4) ----------
// Что лежит на чаше у человека: полюс, желание, удержка — как у вариантов карточек; память обиды или добра — есть она или нет.
function naChashe(m: Marka, kto: PersonId, metki: Chasha[], c: VesyCtx): Gira[] {
  return metki.map((x) => {
    if (x === "obida" || x === "dobro") return { chto: x === "obida" ? "помнит обиду" : "помнит добро", v: m.pamyat.some((p) => p.u === kto && p.znak === x) ? 1 : 0 };
    return vkladMetki(m, kto, x as CardLike, c);
  });
}
// Кто решает за хозяина нити: держатель или знающий, записанный у нити; лицо лиха с той же ролью; староста, писарь, родня. Сенешаль, деревня и другая сторона
// дела — не человек с весами: там шаг решают условия ступени.
export function reshayushchiy(m: Marka, n: Nit, st: ThreadStep = stupenDef(n)): { kto: PersonId; rod: DrugoyRod } | undefined {
  const goden = (id?: PersonId | null): id is PersonId => !!id && id !== n.u && id !== m.seneschal.kto && zhiv(chelovek(m, id));
  for (const k of st.kto ?? []) {
    const rod = DRUGOY_ROD[k], d = derevnyaOf(m, n.u);
    if (!rod) continue;
    const kto = k === "starshiy" ? (d ? seat(m, "starosta", d)?.kto : helperOf(m, n.u)?.kto) : k === "master" ? seat(m, "pisar")?.kto
      : k === "blizkie" ? rodnya(m, n.u).map((x) => x.kto).find(goden) : [n.derzhit, ...n.znayut, ...m.likho.litsa.filter((l) => l.rol === k).map((l) => l.kto)].find(goden);
    if (goden(kto)) return { kto, rod };
  }
  return undefined;
}
type Kuda = "vverkh" | "stoit" | "vniz" | "spit";
const KUDA_SLOVA: Record<Kuda, string> = { vverkh: "вверх", stoit: "стоит", vniz: "вниз", spit: "засыпает" };
interface Reshenie { kuda: Kuda; slovo: string; reshal?: PersonId; giri: Gira[] }
// Немая карточка ступени: куда шагнёт нить. Сошедшееся условие «вверх» или «стоп» ложится на весы единицей; у обстоятельства весов нет — только условия.
function reshit(m: Marka, n: Nit, rng: Rng): Reshenie {
  const M = B.marka, st = stupenDef(n), sluchay = rng.fork("случай").chance(M.sluchayShans), mesto = domOf(m, n.u);
  const vverkh = soshlos(m, n, st.usl?.vverkh, sluchay), stop = soshlos(m, n, st.usl?.stop, sluchay), vniz = !!st.down?.est && soshlos(m, n, st.usl?.vniz, sluchay);
  const zasypaet = /засыпает|спит/.test(st.stop ?? "");
  const naVesakh = (kto: PersonId, ch: { vverkh?: Chasha[]; stop?: Chasha[] }, da: string, net: string): Reshenie => {
    razvernut(m, kto);
    const c: VesyCtx = mesto ? { mesto } : {}, za = naChashe(m, kto, ch.vverkh ?? [], c), protiv = naChashe(m, kto, ch.stop ?? [], c);
    const s = round2(rng.fork("весы").gauss() * M.nitSluchay), sredn = (g: Gira[]): number => (g.length ? mean(g.map((x) => x.v)) : 0);
    const schyot = round2(sredn(za) - sredn(protiv) + (vverkh ? 1 : 0) - (stop ? 1 : 0) + s);
    const giri: Gira[] = [
      ...za.map((g) => ({ chto: g.chto, v: round2(g.v / za.length) })), ...protiv.map((g) => ({ chto: `держит ${g.chto}`, v: round2(-g.v / protiv.length) })),
      ...(vverkh ? [{ chto: `повод: ${kratko(st.up)}`, v: 1 }] : []), ...(stop ? [{ chto: `стоп: ${kratko(st.stop)}`, v: -1 }] : []), ...(s ? [{ chto: "случай", v: s }] : []),
    ].filter((g) => g.v !== 0);
    if (schyot > 0) return { kuda: "vverkh", slovo: da, reshal: kto, giri };
    if (st.down?.est && (vniz || -schyot >= M.nitVnizPri)) return { kuda: "vniz", slovo: `${net}: ${kratko(st.down.text)}`, reshal: kto, giri };
    return { kuda: zasypaet && stop ? "spit" : "stoit", slovo: net, reshal: kto, giri };
  };
  if (st.rod[0] === "sam") return naVesakh(n.u, st.chashi ?? {}, "решился", "удержался");
  const drugoy = st.rod.includes("drugoy") ? reshayushchiy(m, n, st) : undefined;
  if (drugoy) { const d = DRUGOY_CHASHI[drugoy.rod]; return naVesakh(drugoy.kto, d, `${d.name} ${d.da}`, `${d.name} ${d.net}`); }
  if (stop) return { kuda: zasypaet ? "spit" : "stoit", slovo: `стоп — ${kratko(st.stop)}`, giri: [] };
  if (vniz) return { kuda: "vniz", slovo: kratko(st.down!.text), giri: [] };
  if (vverkh || !st.usl?.vverkh?.length) return { kuda: "vverkh", slovo: kratko(st.up), giri: [] };
  return { kuda: "stoit", slovo: "повода нет", giri: [] };
}

// ---------- ступень: что она приносит (niti.md, 1.2) ----------
// Нить встала на ступень: черты ступени приходят и уходят; держатель — из лиц лиха, если у нити его нет; ступень, что выходит на стол, слышна всей марке;
// строка следа ступени ложится по своему каналу.
function vstat(m: Marka, n: Nit, s: Ref): void {
  const st = stupenDef(n), z = zapis(m, s), p = chelovek(m, n.u);
  for (const id of st.traits?.come ?? []) if (!estCherta(p, id)) z.izmenilos.push({ stroka: 7, text: `${p.imya}: черта «${datChertu(m, n.u, id).name}»` });
  for (const id of st.traits?.go ?? []) if (estCherta(p, id)) { snyatChertu(m, n.u, id); z.izmenilos.push({ stroka: 7, text: `${p.imya}: черта ушла — ${id}` }); }
  const roli = (st.holder?.roles ?? []).filter((r) => DERZHATELI.includes(r));
  if (roli.length && !(n.derzhit && zhiv(chelovek(m, n.derzhit)))) {
    const d = m.likho.litsa.find((l) => roli.includes(l.rol) && l.kto !== n.u && zhiv(chelovek(m, l.kto)))?.kto;
    if (d) { n.derzhit = d; if (!n.znayut.includes(d)) n.znayut.push(d); z.izmenilos.push({ stroka: 20, text: `держит ${chelovek(m, d).imya}` }); }
  }
  const gromko = st.stol ? st.traces.find((t) => !t.gde && !t.zametka) : undefined, mesto = domOf(m, n.u);
  if (gromko) {
    // у молвы есть содержание: что случилось — имя ступени — и о чём речь; о ком молва, строка следа называет сама (И37е)
    const text = `${st.name.toLowerCase()}: ${kratko(st.text).toLowerCase()}`;
    polozhit(m, { zapis: s, kanal: "molva", yasnost: "gromko", text, istochnik: "nit", o: n.u, ...(mesto ? { mesto } : {}), lyudi: [n.u], nit: { u: n.u, nit: n.nit }, naverno: true });
  }
  sledStupeni(m, n, s);
}
function usnut(m: Marka, n: Nit, pochemu: string, s?: Ref): Ref {
  n.idyot = false; delete n.bezPovoda; delete n.uderzhali;
  const text = `нить «${nitName(n.nit)}» у ${imyaV(m, n.u, "r")} спит: ${pochemu}`;
  if (s) { zapis(m, s).izmenilos.push({ stroka: 20, text }); return s; }
  return zapisat(m, {
    chto: { rod: "nit", nit: n.nit, stupen: n.stupen }, text: `${chelovek(m, n.u).polnoe}: нить «${nitName(n.nit)}» уснула на «${stupenDef(n).name}» — ${pochemu}`, kto: { "хозяин": [n.u] },
    reshal: { kto: "nikto" }, vidimost: "skryto", metki: [METKA_SON, n.nit], izmenilos: [{ stroka: 20, text }],
  });
}
// Куда нить шагнула — в опись, на запись s. Удержки перевесили marka.nitUderzhali раз подряд — нить засыпает (1.3).
export function primenitShag(m: Marka, n: Nit, kuda: Kuda, s: Ref): void {
  const def = threadDef(n.nit), z = zapis(m, s), imya = imyaV(m, n.u, "r"), name = nitName(n.nit);
  n.shag = { ...m.vremya };
  if (kuda === "vverkh" || kuda === "vniz") {
    n.stupen = kuda === "vverkh" ? Math.min(def.steps.length - 1, n.stupen + 1) : Math.max(0, n.stupen - 1);
    n.dekad = 0; n.idyot = true; delete n.bezPovoda; delete n.uderzhali; delete n.prosil;
    z.izmenilos.push({ stroka: 20, text: `нить «${name}» у ${imya}: ${kuda === "vniz" ? "назад, на " : ""}«${def.steps[n.stupen].name}»` });
    if (kuda === "vverkh") vstat(m, n, s);
  } else if (kuda === "spit") usnut(m, n, "сошлось «стоп»", s);
  else {
    // удержки перевесили — счёт идёт, только когда решал человек: у обстоятельства весов нет
    if (z.reshal.kto === "chelovek") n.uderzhali = (n.uderzhali ?? 0) + 1;
    if ((n.uderzhali ?? 0) >= B.marka.nitUderzhali) usnut(m, n, "удержки перевесили не раз", s);
    else z.izmenilos.push({ stroka: 20, text: `нить «${name}» у ${imya} стоит` });
  }
}
// Немой шаг: запись скрыта — в журнал идёт название ступени и что решило шаг; следы — строки следа ступени.
function shagnut(m: Marka, n: Nit, rng: Rng): Ref {
  const st = stupenDef(n), p = chelovek(m, n.u), r = reshit(m, n, rng), mesto = domOf(m, n.u);
  const giri = [...r.giri].sort((a, b) => Math.abs(b.v) - Math.abs(a.v)).slice(0, 4);
  const s = zapisat(m, {
    chto: { rod: "nit", nit: n.nit, stupen: n.stupen }, text: `${p.polnoe}: нить «${nitName(n.nit)}», «${st.name}» — ${r.slovo}`,
    kto: { "хозяин": [n.u], ...(r.reshal && r.reshal !== n.u ? { "решает": [r.reshal] } : {}) }, reshal: r.reshal ? { kto: "chelovek", id: r.reshal } : { kto: "nikto" },
    vidimost: "skryto", ...(mesto ? { gde: mesto } : {}), izZa: n.otkuda.s && n.otkuda.s > 1 ? [n.otkuda.s] : [], metki: [METKA_SHAG, n.nit],
    ...(giri.length ? { vybor: { variant: KUDA_SLOVA[r.kuda], giri } } : {}),
  });
  primenitShag(m, n, r.kuda, s);
  m.ritm.mesyats.skrytykh++;
  return s;
}

// ---------- развязка (niti.md, 1.8) ----------
// Развязки нити: у ветви — свои; без ветви — общие.
const razvyazki = (n: Nit): ThreadEnding[] => { const all = threadDef(n.nit).endings, svoi = all.filter((e) => e.branch === n.vetv); return n.vetv && svoi.length ? svoi : all.filter((e) => !e.branch); };
// Какой конец без карточки: развязки, что без Сенешаля не случаются, не берутся; добрый или худой — жребий по знаку нити, совести и правилу хозяина.
function vybratRazvyazku(m: Marka, n: Nit, rng: Rng): ThreadEnding {
  const M = B.marka, vse = razvyazki(n), bezS = vse.filter((e) => !RAZVYAZKI_SENESHALYA[n.nit]?.includes(e.name)), pool = bezS.length ? bezS : vse;
  const dobrye = pool.filter((e) => RAZVYAZKI_DOBRYE[n.nit]?.includes(e.name)), khudye = pool.filter((e) => !dobrye.includes(e));
  if (!dobrye.length || !khudye.length) return rng.pick(pool);
  const znak = threadDef(n.nit).sign, baza = znak === "dobraya" ? M.razvyazkaDobraya : znak === "porochnaya" ? M.razvyazkaPorochnaya : M.razvyazkaNikakaya;
  razvernut(m, n.u);
  const v = vesy(m, n.u).holds, shans = clamp(baza + M.razvyazkaSovest * (v.sovest + v.pravilo), 0, 1);
  return rng.pick(rng.chance(shans) ? dobrye : khudye);
}
// Закрыть нить развязкой: черты приходят и уходят; открывается следующая нить — у того же человека; хозяин уходит или умирает, где каталог говорит это прямо.
// Запись — на виду: развязка громкая (1.5). nazvana — развязку назвал ответ на просьбу или карточка.
export function razvyazat(m: Marka, n: Nit, rng: Rng, nazvana?: string, izZa?: Ref): Ref {
  const def = threadDef(n.nit), p = chelovek(m, n.u), e = (nazvana ? razvyazki(n).find((x) => x.name === nazvana) : undefined) ?? vybratRazvyazku(m, n, rng), mesto = domOf(m, n.u);
  const s = zapisat(m, {
    chto: { rod: "nit", nit: n.nit, stupen: n.stupen }, text: `${p.polnoe} — «${nitName(n.nit)}»: ${e.name.toLowerCase()}`, kto: { "хозяин": [n.u] }, reshal: { kto: "nikto" },
    vidimost: "na_vidu", ...(mesto ? { gde: mesto } : {}), izZa: [izZa, n.otkuda.s].filter((x): x is Ref => !!x && x > 1).slice(0, 2), metki: [METKA_RAZVYAZKA, n.nit, e.name],
    izmenilos: [{ stroka: 20, text: `нить «${nitName(n.nit)}» у ${imyaV(m, p.id, "r")} закрыта: «${e.name}» — ${e.text}` }],
  }), z = zapis(m, s);
  m.niti = m.niti.filter((x) => x !== n);
  for (const id of e.come ?? []) if (!estCherta(p, id)) z.izmenilos.push({ stroka: 7, text: `${p.imya}: черта «${datChertu(m, n.u, id).name}»` });
  for (const id of e.go ?? []) if (estCherta(p, id)) { snyatChertu(m, n.u, id); z.izmenilos.push({ stroka: 7, text: `${p.imya}: черта ушла — ${id}` }); }
  // переход (1.6): первая из названных нитей, что открывается у того же человека
  const dalshe = (e.next ?? []).find((x) => x !== n.nit && !def.to.find((l) => l.nit === x)?.uDrugogo && !m.niti.some((y) => y.u === n.u && y.nit === x));
  const ukhodit = !!RAZVYAZKI_UKHODIT[n.nit]?.includes(e.name), umer = !!RAZVYAZKI_SMERT[n.nit]?.includes(e.name);
  if (dalshe && !ukhodit && !umer && idut(m, n.u) < B.marka.nitIdutDo) {
    z.izmenilos.push({ stroka: 20, text: dvinutNit(m, n.u, { nit: dalshe }, s) });
    const novaya = m.niti.find((x) => x.u === n.u && x.nit === dalshe);
    if (novaya) { novaya.otkuda = { chto: "nit", id: n.nit, s }; delete novaya.shag; }
  }
  if (umer) { ubyl(m, n.u, "umer"); z.izmenilos.push({ stroka: 6, text: `${p.polnoe} ${p.zh ? "умерла" : "умер"}` }); }
  else if (ukhodit) {
    const d = p.dvor ? dvorById(m, p.dvor) : undefined;
    if (d && d.glava === n.u && !d.pust && !privyazan(m, d)) { dvorUkhodit(m, d); z.izmenilos.push({ stroka: 4, text: `двор ушёл: ${p.polnoe}, ${DEREVNYA_NAMES[d.derevnya]}; изба пуста` }); z.metki.push("двор ушёл"); }
    else { ubyl(m, n.u, "ushyol"); z.izmenilos.push({ stroka: 6, text: `${p.polnoe} ${p.zh ? "ушла" : "ушёл"} из марки` }); }
  }
  m.ritm.mesyats.vidimykh++;
  return s;
}

// ---------- «Просит» (144): ответ Сенешаля двигает нить ----------
// Возвращает запись развязки, если ответ закрыл нить: она на виду, и часы печатают её рядом с ответом.
function ispolnitProsbu(m: Marka, n: Nit, itog: ProsbaItog, rng: Rng, s: Ref): Ref | undefined {
  if (itog.kak === "razvyazka") return razvyazat(m, n, rng, itog.name, s);
  if (itog.kak === "stoit") { n.dekad = 0; n.shag = { ...m.vremya }; zapis(m, s).izmenilos.push({ stroka: 20, text: `нить «${nitName(n.nit)}» у ${imyaV(m, n.u, "r")} стоит` }); return undefined; }
  primenitShag(m, n, itog.kak, s);
  return undefined;
}
// Что стало с нитью после «Просит»: зовётся сразу за исходом карточки, на ту же запись. «Дать» — цена по таблице и добрый ход нити; «дать с условием» — как «дать»,
// а где «дать» закрывает нить, она засыпает до срока жетона; «отложить» — нить стоит; «отказать» — нить шагает к худому; «спросить» — нить не трогает.
// Глава двора на нити «уйти» (ответ автора по сверке И37д, 1): его просьба — причина ухода; «дать» снимает её до срока — тем, чего она стоит, а не серебром
// и не авторитетом; отсрочка толкает нить дальше, как отказ.
export function poslePrositelya(m: Marka, ev: Pick<Sobytie, "card" | "roli" | "slova">, variant: number, s: Ref, rng: Rng): void {
  if (ev.card.id !== PROSIT_KARTOCHKA) return;
  const kto = ev.roli["проситель"]?.[0], n = kto ? m.niti.find((x) => x.u === kto && !!prosba(x)) : undefined, kak = PROSIT_VARIANTY[variant];
  // проситель, что ушёл из марки, пока просьба ждала стола, ответа не услышит
  if (!n || !kak || kak === "sprosit" || !zhiv(chelovek(m, n.u))) return;
  const row = prosba(n)!, itog = PROSBY_ITOG[n.nit]!, z = zapis(m, s);
  const dvor = n.nit === NIT_UYTI ? dvorGlavy(m, n.u) : undefined, pd = dvor ? prosbaDvora(m, dvor, ev.slova?.[SLOT_PRICHINA]) : undefined;
  z.metki.push(METKA_PROSBA, n.nit);
  z.izmenilos.push({ stroka: 20, text: `просьба: ${pd?.chto ?? row.prosit}` });
  if (kak === "otlozhit") { if (itog.otlozhit) ispolnitProsbu(m, n, itog.otlozhit, rng, s); else n.dekad = 0; return; }
  if (kak === "otkaz") { ispolnitProsbu(m, n, itog.otkaz, rng, s); return; }
  if (dvor && pd) {
    const dano = snyatPrichinu(m, dvor, pd, s, kak === "uslovie", (zheton, vid, derevnya) => polozhitZheton(m, zheton, { derevnya, reshal: { kto: "igrok" } }, s, vid));
    z.izmenilos.push(...dano.peremeny);
    // дать было нечего — причина осталась: нить стоит, глава придёт снова
    if (!dano.snyata) { n.dekad = 0; return; }
  } else if (kak === "dat" && row.pole?.serebro) z.izmenilos.push(serebro(m, row.pole.serebro, rng.fork("цена")));
  if (kak === "uslovie" && itog.dat.kak === "razvyazka") { usnut(m, n, `дал слово: ${ev.slova?.[SLOT_ZHETON] ?? row.zheton}`, s); return; }
  ispolnitProsbu(m, n, itog.dat, rng, s);
}
// Условие сорвано (144, «дать с условием»): должник не сдержал слова. У «уйти» это толкает нить дальше — на «Уходит», если двор к тому дню не успокоился
// (ответ автора по сверке И37д, 1). Остальные нити просыпаются там, где уснули.
export function sorvanoUslovie(m: Marka, dolzhnik: PersonId, s: Ref): void {
  const n = m.niti.find((x) => x.u === dolzhnik && !x.idyot && !!PROSBY_ITOG[x.nit]), z = zapis(m, s);
  if (!n || !zhiv(chelovek(m, dolzhnik))) return;
  const dvor = n.nit === NIT_UYTI ? dvorGlavy(m, dolzhnik) : undefined;
  if (n.nit === NIT_UYTI && dvor?.slovo !== "derzhitsya") {
    n.idyot = true; n.dekad = 0; n.stupen = Math.max(n.stupen, stupenNiti(NIT_UYTI, "просит"));
    primenitShag(m, n, "vverkh", s);
    return;
  }
  if (n.nit !== NIT_UYTI) { n.idyot = true; n.dekad = 0; z.izmenilos.push({ stroka: 20, text: `нить «${nitName(n.nit)}» у ${imyaV(m, n.u, "r")} проснулась: условие сорвано` }); }
}

// ---------- написанная ступень: карточка колоды с хозяином нити в главной роли ----------
// Карточки-ступени этой нити на этой ступени, в которых хозяин ещё не был. Эпизоды дел, карточки собрания и дела за пределами марки шаг нити не кладёт:
// им нужен Сенешаль — их тянет сборщик.
export function kartochkiStupeni(m: Marka, n: Nit): DeckCard[] {
  const step = stupenDef(n).name.toLowerCase();
  return DECK.filter((c) => {
    const t = c.thread;
    if (!t || t.nit !== n.nit || !t.step || t.start || !step.startsWith(t.step.toLowerCase()) || (t.vetv && t.vetv !== n.vetv)) return false;
    // одна карточка — не больше раза за месяц (И37е): выпала в этом месяце с другим — шаг нити её не кладёт
    return izKolody(c) && c.variants.length > 0 && c.kind !== "epizod" && !c.outside && !naSobranii(c) && !vypadalaVMesyatse(m, c.id) && !(m.ritm.vypadalo[c.id] ?? []).some((x) => x.kto === n.u);
  });
}
// razygrat — как событие разыгрывается само (resolve.ts): его даёт тот, кто ведёт часы.
export type Razygrat = (ev: Sobytie) => Ref;
function polozhitKartochku(m: Marka, n: Nit, card: DeckCard, rng: Rng, nomer: number, razygrat: Razygrat): Ref | null {
  const slot = flatConds(card.usl).find((c) => c.rod === "nit" && !!c.rol)?.rol ?? slotyKartochki(card)[0]?.slot;
  if (!slot) return null;
  const r = postavit(m, card, rng.fork("постановка"), nomer, { roli: { [slot]: [n.u] }, bezMesyatsev: true, tolko: [n.u] });
  if ("net" in r) return null;
  r.ev.ves = { v: 1, pochemu: ["шаг нити: карточка ступени"] };
  uchest(m, r.ev);
  const s = razygrat(r.ev);
  if (m.niti.includes(n)) n.shag = { ...m.vremya };
  return s;
}

// Проситель идёт к Сенешалю сам (svyazi.md, 6.2 и 11.4; ответ автора по сверке И37д, 1): нить стоит на ступени просьбы — в первый отрезок декады хозяин нити
// приходит с карточкой 144. Сенешаль дома в замке или там, где проситель живёт, — «Просит» встаёт в окно; иначе ложится на стол: права на такое дело нет
// ни у кого. За декаду — один, кто ждёт дольше — первым; пока одна просьба лежит на столе, следующий проситель ждёт. С одной просьбой ходят дважды: второй
// раз — через месяц, если Сенешаль только расспросил или отложил. Нить «уйти» у главы двора — тоже проситель: его просьба — причина ухода. Сборщик 144 не тянет.
const naStole = (m: Marka, u: PersonId): boolean => m.stol.some((d) => d.card === PROSIT_KARTOCHKA && !!zapis(m, d.zapis).kto["проситель"]?.includes(u));
const DOMA: DeckPlace[] = ["zamok", ...DEREVNI];
// Слова просьбы и строка жетона — слоты текста карточки: у главы двора — по причине ухода, у остальных — по нити.
function slovaProsby(m: Marka, n: Nit): Record<string, string> {
  const row = prosba(n)!, dvor = n.nit === NIT_UYTI ? dvorGlavy(m, n.u) : undefined, pd = dvor ? prosbaDvora(m, dvor) : undefined;
  if (dvor && pd) return { [SLOT_PROSBA]: pd.prosit, [SLOT_ZHETON]: strokaZhetonaDvora(m, dvor, pd), [SLOT_PRICHINA]: pd.prichina };
  return { [SLOT_PROSBA]: row.slovami, [SLOT_ZHETON]: row.zheton };
}
export function epizodyPrositeley(m: Marka, rng: Rng, gde: GdeSeneshal, schyot: { n: number }): Sobytie[] {
  const card = cardById(PROSIT_KARTOCHKA), seychas = schyotKogda(m.vremya), mesyats = DEKAD * OTREZKOV;
  const nedavno = (u: PersonId): boolean => (m.ritm.vypadalo[card.id] ?? []).some((x) => x.kto === u && seychas - schyotKogda(x.kogda) < mesyats);
  const mozhno = (n: Nit): boolean => (n.prosil ?? 0) === 0 || (n.prosil === 1 && !nedavno(n.u));
  if (m.vremya.otrezok !== 1 || m.stol.some((d) => d.card === PROSIT_KARTOCHKA)) return [];
  // глава двора, что собрался уйти, идёт первым: дворы — счёт испытания
  const dvorovyy = (n: Nit): number => Number(n.nit === NIT_UYTI && !!dvorGlavy(m, n.u));
  const zhdut = m.niti.filter((n) => n.idyot && zhiv(chelovek(m, n.u)) && !!prosba(n) && mozhno(n) && !naStole(m, n.u)).sort((a, b) => dvorovyy(b) - dvorovyy(a) || b.dekad - a.dekad);
  for (const n of zhdut) {
    // в окно — только дома у Сенешаля или дома у просителя: в другом месте марки проситель его не ищет
    const dom = chelovek(m, n.u).gde as DeckPlace, mesta = DOMA.filter((x) => x === "zamok" || x === dom);
    const r = postavit(m, card, rng.fork(`просит/${n.u}`), schyot.n + 1, { mesta, vne: gde.vne, roli: { "проситель": [n.u] }, povtor: true, bezMesyatsev: true, tolko: [n.u] });
    if ("net" in r) continue;
    r.ev.n = ++schyot.n; r.ev.ves = { v: 1, pochemu: ["нить на ступени просьбы: проситель идёт к Сенешалю"] };
    // свидетель (И37ж): в деревне рядом стоит её староста, в замке и на дороге — никто; проситель сам староста — свидетеля тоже нет
    const tam = r.ev.gde === "nizhnyaya" || r.ev.gde === "verkhnyaya" ? r.ev.gde : undefined;
    const starosta = tam ? m.sovet.find((x) => x.post === "starosta" && x.derevnya === tam && !!x.kto && x.kto !== n.u && zhiv(chelovek(m, x.kto)))?.kto : undefined;
    if (starosta) r.ev.roli[SLOT_STARSHIY] = [starosta]; else delete r.ev.roli[SLOT_STARSHIY];
    r.ev.slova = { ...r.ev.slova, ...slovaProsby(m, n), ...(starosta ? {} : { [SLOT_RYADOM]: "", ...(tam ? { [SLOT_GDE]: "на улице" } : {}) }) };
    n.prosil = (n.prosil ?? 0) + 1;
    return [r.ev];
  }
  return [];
}

// ---------- сон и пробуждение (niti.md, 1.3) ----------
const dniSeychas = (m: Marka) => m.mir.dni.filter((d) => vMesyatse(d.kogda, m.vremya));

// ---------- приглашение на собрании (ответ автора по сверке И37д, 2) ----------
// Свадьба назначена на этот месяц, а отец жениха сидит в совете: 159 «Посаженный отец» он приносит на собрание — зовёт Сенешаля при всех, и тот отвечает тут же.
// Отец не советник — карточка придёт своим чередом, в деревне. den — день свадьбы: где и в какую декаду Сенешаля ждут.
export function priglasheniya(m: Marka, rng: Rng, schyot: { n: number }): { ev: Sobytie; den: { gde?: DeckPlace; dekada?: number } }[] {
  const card = cardById(POSAZHENNYY_OTETS), out: { ev: Sobytie; den: { gde?: DeckPlace; dekada?: number } }[] = [];
  for (const d of dniSeychas(m).filter((x) => x.chto === "svadba" && !x.s && !!x.para)) {
    const zhenikh = chelovek(m, d.para!.zhenikh), otets = zhenikh.otets, dom = derevnyaOf(m, zhenikh.id);
    if (!zhiv(zhenikh) || !otets || !zhiv(chelovek(m, otets)) || !seatOf(m, otets) || !dom || (m.ritm.vypadalo[card.id] ?? []).some((x) => x.kto === zhenikh.id)) continue;
    const r = postavit(m, card, rng.fork(`зовут/${zhenikh.id}`), schyot.n + 1, { mesta: [dom], roli: { "жених": [zhenikh.id], "отец": [otets] }, povtor: true, bezMesyatsev: true, tolko: [zhenikh.id] });
    if ("net" in r) continue;
    r.ev.n = ++schyot.n; r.ev.gde = "zamok"; r.ev.ves = { v: 1, pochemu: ["свадьба назначена, отец жениха — в совете: зовёт на собрании"] };
    out.push({ ev: r.ev, den: { ...(d.gde ? { gde: d.gde } : {}), ...(d.dekada ? { dekada: d.dekada } : {}) } });
  }
  return out;
}
// Принятое приглашение — обещание и цель поездки (ответ автора по И37ж, 1): дело декады встало в план из приглашения, на которое Сенешаль согласился, —
// карточки события, куда он зван, держат место в окне. Сейчас это свадьба: 159 «Посаженный отец» зовёт на 160 «Чаша за союз».
const ZVAN_NA: Record<string, string[]> = { [POSAZHENNYY_OTETS]: ["chasha_za_soyuz"] };
// mesto — где событие идёт в эту декаду: деревня назначенной свадьбы; дня в эту декаду нет — Сенешаля сейчас никуда не ждут.
export function zvanyeKartochki(m: Marka, plan: PlanDela): { card: string; mesto: DeckPlace }[] {
  const z = plan.iz ? zapis(m, plan.iz) : undefined, den = dniSeychas(m).find((d) => d.chto === "svadba" && !d.s && !!d.para && !!d.gde && (d.dekada ?? m.vremya.dekada) === m.vremya.dekada);
  return z?.chto.rod === "kartochka" && den ? (ZVAN_NA[z.chto.card] ?? []).map((card) => ({ card, mesto: den.gde! })) : [];
}
// Повод проснуться: слова строки «Просыпается» каталога, что движок умеет проверить, и общие поводы — нужда, держатель рядом, упала удержка, лихо поднялось.
export function povodProsnutsya(m: Marka, n: Nit): PovodSna | null {
  const p = chelovek(m, n.u), pora = poraSeychas(m), wakes = threadDef(n.nit).wakes.toLowerCase(), d = p.dvor ? dvorById(m, p.dvor) : undefined;
  const nedavno = (k: Kogda): boolean => schyotKogda(k) >= schyotKogda(mesyatsNazad(m));
  const est = (x: PovodSna): boolean => {
    if (POVOD_PORA[x]) return POVOD_PORA[x]!.includes(pora);
    if (x === "prazdnik") return dniSeychas(m).some((y) => y.chto !== "skhod");
    if (x === "skhod") return dniSeychas(m).some((y) => y.chto === "skhod");
    if (x === "beda") return m.mir.bedy.length > 0 || m.zhurnal.some((z) => nedavno(z.kogda) && z.metki.includes("беда"));
    if (x === "priezzhie") return m.gosti.some((g) => g.rod === "proezzhiy") || m.mir.proezzhie.length > 0;
    if (x === "nuzhda") return !!d && (d.dolgi.length > 0 || (d.dostatok === "bednyy" && m.mir.urozhay === "khudoy"));
    if (x === "derzhatel") return !!n.derzhit && zhiv(chelovek(m, n.derzhit)) && (m.gosti.some((g) => g.kto === n.derzhit) || (m.likho.stupen > 0 && m.likho.litsa.some((l) => l.kto === n.derzhit)));
    if (x === "uderzhka") return !!m.seneschal.poezdka || m.pamyat.some((y) => y.u === n.u && y.kto === m.seneschal.kto && y.znak === "obida" && nedavno(y.kogda));
    return m.likho.stupen > 0 && m.zhurnal.some((z) => nedavno(z.kogda) && z.chto.rod === "bez_kartochki" && z.chto.vid === "likho" && /ступень сменилась/.test(z.text ?? ""));
  };
  const svoi = PROSYPAETSYA.filter((x) => x.slova.some((w) => wakes.includes(w))).map((x) => x.povod);
  return [...svoi, ...OBSHCHIE_POVODY].find(est) ?? null;
}

// ---------- стык декад: шаг скрытого слоя (svyazi.md, 4.4; niti.md, 1.3) ----------
// Что случилось с нитями: записи — кто проснулся, кто уснул, кто шагнул и как, какие нити закрылись. Счёт декад на ступени идёт у всех нитей живых людей.
export function stykNitey(m: Marka, rng: Rng, razygrat: Razygrat): Ref[] {
  const M = B.marka, out: Ref[] = sygratNaznachennye(m, rng), zhivye = m.niti.filter((n) => zhiv(chelovek(m, n.u)));
  for (const n of zhivye) n.dekad++;
  // пробуждение: спящая, у которой есть повод; под крючком Сенешаля нить сама не просыпается; у человека идёт не больше меры;
  // пока стоит то, что её усыпило («стоп — нить засыпает»), она спит
  for (const n of zhivye.filter((x) => !x.idyot && !x.kryuchok && !dvorVedyotNit(m, x))) {
    const povod = povodProsnutsya(m, n), st = stupenDef(n);
    if (/засыпает|спит/.test(st.stop ?? "") && soshlos(m, n, st.usl?.stop)) continue;
    if (!povod || idut(m, n.u) >= M.nitIdutDo || !rng.fork(`сон/${n.u}/${n.nit}`).chance(M.nitProsnyotsya)) continue;
    n.idyot = true; n.dekad = 0; delete n.bezPovoda; delete n.uderzhali;
    const text = `нить «${nitName(n.nit)}» у ${imyaV(m, n.u, "r")} проснулась: ${POVOD_SLOVA[povod]}`;
    out.push(zapisat(m, {
      chto: { rod: "nit", nit: n.nit, stupen: n.stupen }, text: `${chelovek(m, n.u).polnoe}: нить «${nitName(n.nit)}» проснулась на «${stupenDef(n).name}» — ${POVOD_SLOVA[povod]}`,
      kto: { "хозяин": [n.u] }, reshal: { kto: "nikto" }, vidimost: "skryto", metki: [METKA_PROSNULAS, n.nit], izmenilos: [{ stroka: 20, text }],
    }));
  }
  // кто готов шагнуть: выдержка на ступени; на человека — одна ступень в месяц; просьба ждёт ответа Сенешаля; жребий — выше при поводе, по чертам хозяина
  const gotovy: Nit[] = [];
  for (const n of m.niti.filter((x) => x.idyot && zhiv(chelovek(m, x.u)) && !dvorVedyotNit(m, x) && !(x.nit === NIT_SVADBA && naznachena(m, x.u)))) {
    const st = stupenDef(n), last = n.stupen >= poslednyaya(n), p = chelovek(m, n.u), start = threadDef(n.nit).start;
    if (st.holder && n.derzhit && !zhiv(chelovek(m, n.derzhit))) { out.push(usnut(m, n, "держатель ушёл")); continue; }
    const estUsloviya = !!st.usl?.vverkh?.length, povod = last || !!prosba(n) || povodStupeni(m, n);
    if (estUsloviya && !povod) n.bezPovoda = (n.bezPovoda ?? 0) + 1; else delete n.bezPovoda;
    if ((n.bezPovoda ?? 0) >= M.nitSonDekad) { out.push(usnut(m, n, "повода давно нет")); continue; }
    // просьба ждёт ответа: пока она лежит на столе или срок ожидания не вышел
    if (n.dekad < (last ? 1 : M.nitVyderzhka) || (prosba(n) && (n.dekad < M.nitDolgoDekad || naStole(m, n.u)))) continue;
    if (!last && m.niti.some((x) => x.u === n.u && !!x.shag && vMesyatse(x.shag, m.vremya))) continue;
    // обстоятельство (11.4): без повода не шагает; сошлось «стоп» — стоит без записи, а где каталог говорит «засыпает» — засыпает. Весов тут нет:
    // без повода шагает только тот, кто решает сам, а «стоп» ложится на весы, когда решает человек
    const bezVesov = !last && !prosba(n) && st.rod[0] !== "sam" && !(st.rod.includes("drugoy") && reshayushchiy(m, n, st));
    if (bezVesov && soshlos(m, n, st.usl?.stop)) { if (/засыпает|спит/.test(st.stop ?? "")) out.push(usnut(m, n, `стоп — ${kratko(st.stop)}`)); continue; }
    if (bezVesov && estUsloviya && !povod) continue;
    const cherty = (start.pushes.some((id) => estCherta(p, id)) ? M.nitTolkaet : 1) * (start.brakes.some((id) => estCherta(p, id)) ? M.nitTormozit : 1);
    if (last || rng.fork(`шаг/${n.u}/${n.nit}`).chance(clamp((povod ? M.nitShagPovod : M.nitShag) * cherty, 0, 1))) gotovy.push(n);
  }
  // ритм (1.4): на марку — не больше меры шагов за декаду; ближние шагают чаще; один человек — один шаг
  const ochered = rng.fork("очередь"), shagnuli = new Set<PersonId>();
  let pool = gotovy, shagov = 0;
  while (pool.length && shagov < M.nitShagovDekada) {
    const n = vybrat(ochered, pool, (x) => (chelovek(m, x.u).krug === "blizhnie" ? M.nitBlizhnie : 1))!;
    pool = pool.filter((x) => x !== n);
    if (shagnuli.has(n.u) || !m.niti.includes(n)) continue;
    shagnuli.add(n.u); shagov++;
    const r = rng.fork(`немая/${n.u}/${n.nit}`);
    if (n.stupen >= poslednyaya(n)) { out.push(razvyazat(m, n, r)); continue; }
    // просьба, на которую Сенешаль за срок не ответил, — отказ: «отказ или безразличие»
    if (prosba(n)) {
      const s = zapisat(m, {
        chto: { rod: "nit", nit: n.nit, stupen: n.stupen }, text: `${chelovek(m, n.u).polnoe}: нить «${nitName(n.nit)}», «${stupenDef(n).name}» — ответа не дождался`, kto: { "хозяин": [n.u] },
        reshal: { kto: "nikto" }, vidimost: "skryto", metki: [METKA_SHAG, METKA_PROSBA, n.nit],
      });
      const razvyazka = ispolnitProsbu(m, n, PROSBY_ITOG[n.nit]!.otkaz, r, s);
      out.push(s, ...(razvyazka ? [razvyazka] : [])); continue;
    }
    const card = kartochkiStupeni(m, n)[0], poKartochke = card ? polozhitKartochku(m, n, card, r, 100 + shagov, razygrat) : null;
    out.push(poKartochke ?? shagnut(m, n, r));
  }
  return out;
}

// ---------- дни, когда люди в сборе (svyazi.md, 8.1) ----------
const pervyyMesyats = (m: Marka): boolean => m.vremya.mesyats === GOD.indexOf(poraSeychas(m)) + 1;
// Жених и невеста без карточки: взрослый неженатый сын двора и дочь на выданье из другого двора. Занятых службой и местом свадьба не трогает.
function para(m: Marka, d: Derevnya, rng: Rng): { zhenikh: Person; nevesta: Person } | undefined {
  const svoboden = (p: Person): boolean => zhiv(p) && !!p.dvor && p.dom === "ditya" && !p.suprug && !p.sluzhba && !p.pri && !seatOf(m, p.id) && !helperOf(m, p.id) && !m.ushi.some((u) => u.kto === p.id)
    && vozrast(m, p) >= DVOR_LET.zhenaOt && vozrast(m, p) <= DVOR_LET.vzroslyeDetiDo && (p.gde === "nizhnyaya" || p.gde === "verkhnyaya");
  const zhenikhi = zdes(m).filter((p) => svoboden(p) && !p.zh && p.gde === d), zhenikh = zhenikhi.length ? rng.pick(zhenikhi) : undefined;
  const nevesty = zhenikh ? zdes(m).filter((p) => svoboden(p) && !!p.zh && p.dvor !== zhenikh.dvor && p.otets !== zhenikh.otets) : [];
  return zhenikh && nevesty.length ? { zhenikh, nevesta: rng.pick(nevesty) } : undefined;
}
// Сыграть свадьбу: невеста переходит во двор жениха, дворы теперь в свойстве; жених и невеста из разных деревень — свадьба между деревнями марки.
function sygrat(m: Marka, zhenikh: Person, nevesta: Person, gde: Derevnya): { zapis: Ref; text: string; mezhdu: boolean } {
  const otkuda = dvorById(m, nevesta.dvor!), kuda = dvorById(m, zhenikh.dvor!), mezhdu = nevesta.gde !== zhenikh.gde;
  const text = `свадьба: ${zhenikh.polnoe} и ${nevesta.polnoe} — ${DEREVNYA_NAMES[gde]}${mezhdu ? `, невеста из ${DEREVNYA_RODIT[otkuda.derevnya]}` : ""}`;
  const zapisN = zapisat(m, {
    chto: { rod: "bez_kartochki", vid: VID_SVADBA }, text, kto: { "жених": [zhenikh.id], "невеста": [nevesta.id] }, reshal: { kto: "nikto" }, vidimost: "na_vidu", gde,
    metki: ["свадьба", ...(mezhdu ? [SVADBA_MEZHDU] : [])], izmenilos: [{ stroka: 6, text: `${nevesta.imya} перешла во двор ${imyaV(m, zhenikh.id, "r")}: дворы теперь в свойстве` }],
  });
  zhenikh.suprug = nevesta.id; nevesta.suprug = zhenikh.id;
  otkuda.lyudi = otkuda.lyudi.filter((id) => id !== nevesta.id); kuda.lyudi.push(nevesta.id);
  nevesta.dvor = kuda.id; nevesta.gde = zhenikh.gde; nevesta.dom = "rodich";
  return { zapis: zapisN, text, mezhdu };
}
// Свадьба без карточки: день свадьбы — в деревне жениха.
function tikhayaSvadba(m: Marka, d: Derevnya, rng: Rng): { zapis: Ref; text: string } | undefined {
  const x = para(m, d, rng);
  if (!x) return undefined;
  const r = sygrat(m, x.zhenikh, x.nevesta, d);
  m.mir.dni.push({ chto: "svadba", kogda: { ...m.vremya }, gde: d, s: r.zapis, ...(r.mezhdu ? { text: SVADBA_MEZHDU } : {}) });
  return { zapis: r.zapis, text: r.text };
}
// Назначенная свадьба (сценарий старта; И37е): день стоит в описи с декадой и парой. Пока день впереди, нить жениха ждёт на своей ступени.
const naznachena = (m: Marka, u: PersonId) => dniSeychas(m).find((d) => d.chto === "svadba" && !d.s && d.para?.zhenikh === u);
const derevnyaDnya = (gde?: DeckPlace): Derevnya | undefined => (gde === "nizhnyaya" || gde === "verkhnyaya" ? gde : undefined);
// Стык декад: свадьбу, чья декада кончилась, сыграли — невеста в доме жениха, нить жениха закрыта «Сыграли». Кто из двоих не дожил или ушёл — свадьбы нет, день снят.
function sygratNaznachennye(m: Marka, rng: Rng): Ref[] {
  const out: Ref[] = [];
  for (const d of dniSeychas(m).filter((x) => x.chto === "svadba" && !x.s && !!x.para && (x.dekada ?? DEKAD) <= m.vremya.dekada)) {
    const zhenikh = chelovek(m, d.para!.zhenikh), nevesta = chelovek(m, d.para!.nevesta), gde = derevnyaDnya(d.gde) ?? derevnyaOf(m, zhenikh.id);
    if (!zhiv(zhenikh) || !zhiv(nevesta) || !zhenikh.dvor || !nevesta.dvor || !gde) { m.mir.dni = m.mir.dni.filter((x) => x !== d); continue; }
    const r = sygrat(m, zhenikh, nevesta, gde);
    d.s = r.zapis;
    out.push(r.zapis);
    const n = m.niti.find((x) => x.u === zhenikh.id && x.nit === NIT_SVADBA);
    if (n) out.push(razvyazat(m, n, rng.fork(`свадьба/${zhenikh.id}`), RAZVYAZKA_SYGRALI, r.zapis));
  }
  return out;
}
// Стык месяцев: дни месяца, когда люди в сборе. Праздник — по календарю; свадьба — у нити на «Сговоре» в свадебную пору и без карточки, жребием на деревню;
// поминки — по тем, кто умер в прошлом месяце. Прошлые дни из описи уходят. Возвращает строку заставки.
export function stykDney(m: Marka, rng: Rng): Peremena[] {
  const pora = poraSeychas(m), slova: string[] = [];
  m.mir.dni = m.mir.dni.filter((d) => vMesyatse(d.kogda, m.vremya));
  for (const p of PRAZDNIKI) {
    if (p.pora !== pora || !pervyyMesyats(m) || (p.zhrets && !estZhrets(m))) continue;
    m.mir.dni.push({ chto: "prazdnik", kogda: { ...m.vremya }, text: p.name });
    slova.push(p.name);
  }
  // назначенная свадьба (сценарий старта): в заставке — когда, где и кто
  for (const d of m.mir.dni.filter((x) => x.chto === "svadba" && !x.s && !!x.para)) {
    const zhenikh = chelovek(m, d.para!.zhenikh), nevesta = chelovek(m, d.para!.nevesta), mesto = zhenikh.otets ? seatOf(m, zhenikh.otets) : undefined, gde = derevnyaDnya(d.gde);
    const otets = mesto ? `; отец жениха — ${postSlovo(m, mesto)} ${chelovek(m, zhenikh.otets!).imya}` : "";
    slova.push(`свадьба — ${DEKADA_SLOVA[d.dekada ?? DEKAD]} декада${gde ? `, ${DEREVNYA_NAMES[gde]}` : ""}: жених — ${zhenikh.polnoe}, невеста — ${nevesta.polnoe}${otets}`);
  }
  if (SVADBY_PORA.includes(pora)) {
    for (const n of m.niti.filter((x) => x.nit === NIT_SVADBA && x.idyot && zhiv(chelovek(m, x.u)) && x.stupen === stupenNiti(NIT_SVADBA, "сговор") && !naznachena(m, x.u))) {
      const d = derevnyaOf(m, n.u);
      m.mir.dni.push({ chto: "svadba", kogda: { ...m.vremya }, ...(d ? { gde: d } : {}) });
      slova.push(`свадьба — ${chelovek(m, n.u).polnoe} выдаёт своих`);
    }
    for (const d of DEREVNI) {
      const r = rng.fork(`свадьба/${d}`), x = r.chance(B.marka.svadbaTikhaya) ? tikhayaSvadba(m, d, r) : undefined;
      if (x) slova.push(x.text);
    }
  }
  const umerli = vseLyudi(m).filter((p) => p.net?.chto === "umer" && vMesyatse(p.net.kogda, mesyatsNazad(m)) && vozrast(m, p) >= B.marka.rabotnikOt && (p.gde === "zamok" || p.gde === "nizhnyaya" || p.gde === "verkhnyaya"));
  for (const gde of [...new Set(umerli.map((p) => p.gde))]) {
    const kto = umerli.filter((p) => p.gde === gde).map((p) => p.polnoe);
    m.mir.dni.push({ chto: "pominki", kogda: { ...m.vremya }, gde: gde as Derevnya | "zamok", text: `поминки: ${kto.join(", ")}` });
    slova.push(`${SBOR_SLOVA.pominki} — ${kto.join(", ")}`);
  }
  return slova.length ? [{ stroka: 27, text: `Люди в сборе: ${slova.join("; ")}.` }] : [];
}

// ---------- сводка для взгляда дизайнера ----------
export function nitiDizayneru(m: Marka, god: number, mesyats: number): string[] {
  const zaMesyats = m.zhurnal.filter((z) => z.kogda.god === god && z.kogda.mesyats === mesyats && z.chto.rod === "nit"), skolko = (metka: string): number => zaMesyats.filter((z) => z.metki.includes(metka)).length;
  const svoi = m.niti.filter((n) => zhiv(chelovek(m, n.u)) && !dvorVedyotNit(m, n)), dvorovye = m.niti.filter((n) => zhiv(chelovek(m, n.u)) && dvorVedyotNit(m, n));
  const out = [
    "", "НИТИ", `  нитей — ${svoi.length}, идёт ${svoi.filter((n) => n.idyot).length}; «уйти» у глав дворов ведёт слой дворов — ${dvorovye.length}, идёт ${dvorovye.filter((n) => n.idyot).length}`,
    `  за месяц: шагов ${skolko(METKA_SHAG)}, развязок ${skolko(METKA_RAZVYAZKA)}, уснуло ${skolko(METKA_SON)}, проснулось ${skolko(METKA_PROSNULAS)}`,
  ];
  for (const n of svoi.filter((x) => x.idyot)) {
    const st = stupenDef(n), zhdyot = prosba(n) ? "ждёт ответа Сенешаля" : povodStupeni(m, n) ? "повод есть" : "повода нет";
    const rody = st.rod.map((r) => STEP_RODS.find((x) => x.id === r)!.name).join(" и ");
    out.push(`  ${chelovek(m, n.u).polnoe}: «${nitName(n.nit)}» — «${st.name}» (${rody}), декад на ступени ${n.dekad}; ${zhdyot}`);
  }
  return out;
}
