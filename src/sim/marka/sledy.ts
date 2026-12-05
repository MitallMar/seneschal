// Следы (задача И37б; замысел — docs/design/svyazi.md, раздел 13): след не падает Сенешалю в руки сам — он лежит у носителя и ждёт, пока его оттуда возьмут.
// Здесь: пять источников следа (13.6), носитель по каналу (13.1), «дойдёт ли» (13.2), ясность (13.3) и срок (13.4), невзятый след и молва — шаг в декаду,
// искажение и навет (13.5), доставка по каналам. Что Сенешаль делает с дошедшим — записи, догадка, раскрытие — в znanie.ts; доклады — в doklad.ts.
// Каждая строка следа карточки или ступени остаётся в описи и тогда, когда след не лёг: «почему» читает взгляд дизайнера и мерки прогонов.
import type { CardTrace, DeckCard, DeckPlace } from "../../data/deck";
import { CHANNEL_YASNOST, traceYasnost } from "../../data/deck";
import type { Channel } from "../../data/types";
import { stepTraceYasnost, threadDef, type Clarity, type ThreadTrace } from "../../data/threads";
import { CHELYAD } from "../../data/marka/people";
import { PLACE_DEFS } from "../../data/marka/places";
import { EAR_POSTS } from "../../data/marka/ramka";
import { KANAL_SLOVA, MOLVA_PUT, YASNOSTI, type Iskazhenie, type MolvaMesto, type MolvaUzel } from "../../data/marka/znanie";
import { BALANCE as B } from "../balance";
import { Rng } from "../rng";
import { clamp } from "../util";
import {
  DEKAD, MESYATSEV, OTREZKOV, chelovek, cherezOtrezkov, helperOf, schyotKogda, seatOf, zhiv, znakomstvo, type Kogda, type Marka, type Nit, type Person, type PersonId,
  type Ref, type Sled, type SledIstochnik, type Ukho,
} from "./state";
import { zapis } from "./journal";
import { polyus, portretOf } from "./people";
import { isNotable } from "../portrait";
import { poRodu, sTekstom } from "./events";

// ---------- ясность и срок (13.3, 13.4) ----------
const nomer = (y: Clarity): number => YASNOSTI.indexOf(y);
export const neTusklee = (y: Clarity, chem: Clarity): boolean => nomer(y) >= nomer(chem);
// Шаг ясности: громкий след не тускнеет — дело на виду; шагом вверх громким не стать.
export const sdvinutYasnost = (y: Clarity, n: number): Clarity => (y === "gromko" ? y : YASNOSTI[clamp(nomer(y) + n, 0, nomer("yasno"))]);
// У носителя след живёт по ясности: смутный — месяц, заметный — два, ясный — сезон, громкий — до конца года. Свои уши помнят дольше: им есть кому рассказать.
export function srokSleda(m: Marka, y: Clarity, uUkha = false): Kogda {
  const M = B.marka;
  if (y === "gromko") return { god: m.vremya.god, mesyats: MESYATSEV, dekada: DEKAD, otrezok: OTREZKOV };
  const mesyatsev = y === "smutno" ? M.sledSrokSmutno : y === "zametno" ? M.sledSrokZametno : M.sledSrokYasno;
  return cherezOtrezkov(m.vremya, Math.round(mesyatsev * (uUkha ? M.ushiPomnyat : 1) * DEKAD * OTREZKOV));
}

// ---------- кто где ----------
const seychas = (m: Marka): number => schyotKogda(m.vremya);
const vMarke = (m: Marka): boolean => m.seneschal.gde in m.mesta;
// Где человек бывает: замок — у тех, кто в нём живёт или служит; деревня — у дворов; у приезжего — нигде в марке.
export function domOf(m: Marka, id: PersonId): DeckPlace | undefined {
  const p = chelovek(m, id);
  return p.gde === "zamok" || p.gde === "nizhnyaya" || p.gde === "verkhnyaya" ? p.gde : undefined;
}
// Поля следов портрета — только у развёрнутых: ради следа человека не разворачивают.
const sledyPortreta = (m: Marka, id?: PersonId) => (id && chelovek(m, id).natura ? portretOf(m, id).traces : undefined);
// Общительный — заметная общительность или «болтает» о чужих тайнах; молчун — заметная замкнутость или «молчит». По этому же правилу доклад длиннее и короче (doklad.ts).
export const obshchitelen = (m: Marka, p: Person): boolean => !!p.natura && (isNotable(Math.max(0, polyus(p.natura.signs, "obshchitelnost+"))) || portretOf(m, p.id).traces.chuzhie === "boltaet");
export const molchun = (m: Marka, p: Person): boolean =>
  !!p.natura && !obshchitelen(m, p) && (isNotable(Math.max(0, polyus(p.natura.signs, "obshchitelnost-"))) || portretOf(m, p.id).traces.chuzhie === "molchit");
export const boltaet = (m: Marka, id: PersonId): boolean => sledyPortreta(m, id)?.chuzhie === "boltaet";
const osveshcheno = (m: Marka, mesto?: MolvaMesto): boolean => {
  const osv = mesto && mesto in m.mesta ? m.mesta[mesto as DeckPlace].osveshchenoDo : undefined;
  return !!osv && schyotKogda(osv) >= seychas(m);
};

// ---------- свои уши: место службы — что слышно (27.1) ----------
const chelyad = (p: Person): boolean => p.gde === "zamok" && CHELYAD.some((c) => c.name === p.sluzhba);
const priezzhiy = (m: Marka, p: Person): boolean => !!p.sila || !!p.storona || m.gosti.some((g) => g.kto === p.id);
export const ukhoNaSluzhbe = (m: Marka, u: Ukho): boolean => { const p = chelovek(m, u.kto); return zhiv(p) && !p.slyogDo && !m.seneschal.sNim.includes(u.kto); };
// Кто из своих людей слышит дело: писарская — дела писаря, кухня и кладовые — ключника и челяди, конюшня — десятника, покои — гостей и совета в замке,
// ворота — приезжих и людей сил. Свой человек, которого Сенешаль взял с собой, в эту декаду не слышит (6.7). Сам о себе своему человеку следа нет.
export function ukhoDlya(m: Marka, mesto: MolvaMesto | undefined, lyudi: PersonId[]): Ukho | undefined {
  const posty = lyudi.map((id) => (seatOf(m, id) ?? helperOf(m, id))?.post), kto = lyudi.map((id) => chelovek(m, id));
  const slyshit = (u: Ukho): number => {
    const def = EAR_POSTS.find((e) => e.id === u.gde)!;
    if (def.mesto !== mesto || lyudi.includes(u.kto) || !ukhoNaSluzhbe(m, u)) return 0;
    if (def.posty.some((p) => posty.includes(p))) return 3;
    if (u.gde === "kukhnya" && kto.some(chelyad)) return 2;
    if (u.gde === "vorota" && kto.some((p) => priezzhiy(m, p))) return 2;
    if (u.gde === "pokoi" && kto.some((p) => priezzhiy(m, p) || !!seatOf(m, p.id))) return 1;
    return 0;
  };
  return m.ushi.map((u) => ({ u, v: slyshit(u) })).filter((x) => x.v > 0).sort((a, b) => b.v - a.v)[0]?.u;
}
export const prismotrZa = (m: Marka, za?: PersonId): Ukho | undefined => m.ushi.find((u) => !!za && u.smotrit?.za === za && ukhoNaSluzhbe(m, u));

// ---------- молва: откуда и куда (13.5) ----------
// Узел пути: деревня, корчма, замок; угодья — деревня, что их ведёт; за пределами марки — «вне».
export function uzelMolvy(m: Marka, mesto: MolvaMesto | undefined): MolvaUzel {
  if (!mesto || !(mesto in m.mesta)) return "vne";
  if (mesto === "nizhnyaya" || mesto === "verkhnyaya" || mesto === "korchma" || mesto === "zamok") return mesto;
  const def = PLACE_DEFS.find((p) => p.id === mesto), poVedushchemu = def?.vedyot.find((k) => k.derevnya)?.derevnya;
  const poMasteru = m.mesta[mesto as DeckPlace].vedut.map((id) => domOf(m, id)).find((x) => x === "nizhnyaya" || x === "verkhnyaya");
  return (poMasteru as MolvaUzel | undefined) ?? poVedushchemu ?? "verkhnyaya";
}
const gdeMolva = (s: Sled): MolvaMesto[] => s.gde ?? (s.nositel.mesto ? [s.nositel.mesto] : []);
// Молва о решении самого Сенешаля (И37г4) — не для него: он это знает. Её читают деревня и силы (sily.ts).
export const molvaNa = (m: Marka, mesto: MolvaMesto): Sled[] => m.sledy.filter((s) => s.kanal === "molva" && !s.pogas && !s.doshyol && !s.reshenie && s.istochnik !== "reshenie" && gdeMolva(s).includes(mesto));

// ---------- положить след (13.1–13.3) ----------
// zapis — запись журнала, о которой след; o — о ком; mesto — где случилось; lyudi — кто был в деле: по ним ищут своего человека, советника сферы, просителя.
// naverno — без жребия: перемена на месте, исход «знание»; nositel — носитель назван: знающий, что болтает, или советник, что узнал сам.
// rovno — ясность названа точно: исход «знание» — ясный след, как сказала карточка; место и натура человека её не двигают.
export interface NovyySled {
  zapis: Ref; kanal?: Channel; yasnost: Clarity; text: string; istochnik: SledIstochnik; o?: PersonId; mesto?: MolvaMesto; lyudi?: PersonId[];
  nit?: Sled["nit"]; cherta?: string; naverno?: boolean; nositel?: PersonId; likho?: boolean; rovno?: boolean;
}
interface Leglo { kanal: Channel; nositel: Sled["nositel"]; yasnost: Clarity; gde?: MolvaMesto[]; srazu?: boolean; uUkha?: boolean }
// Советник сферы для доклада: кто из дела сидит в совете; нет — тот, чей помощник в деле; нет — кто ведёт место. О себе советник не докладывает (17).
function dokladchik(m: Marka, s: NovyySled): PersonId | undefined {
  const lyudi = s.lyudi ?? [], mesto = s.mesto && s.mesto in m.mesta ? m.mesta[s.mesto as DeckPlace] : undefined;
  // надзор (25.3): кто смотрит за делами человека, тот и несёт следы из его сферы в свой доклад — со своим пристрастием
  const nadzor = s.o ? m.ramka.nadzor.find((x) => x.za === s.o)?.kto : undefined;
  if (nadzor && zhiv(chelovek(m, nadzor))) return nadzor;
  const sovetniki = [...lyudi.filter((id) => !!seatOf(m, id)), ...lyudi.map((id) => helperOf(m, id)?.kto), ...(mesto?.vedut.filter((id) => !!seatOf(m, id)) ?? [])];
  return sovetniki.find((id): id is PersonId => !!id && id !== s.o && zhiv(chelovek(m, id)));
}
// Примерить след к каналу: у кого он ляжет и насколько ясным — или почему не ляжет.
function primerit(m: Marka, rng: Rng, s: NovyySled, kanal: Channel): Leglo | { net: string } {
  const M = B.marka, lyudi = s.lyudi ?? [], ruka = m.likho.ruka;
  let nositel: Sled["nositel"], yasnost = s.yasnost, gde: MolvaMesto[] | undefined, srazu = false, uUkha = false, shans = 1;
  // велели присмотреть — следы о человеке идут своему человеку ясными, каким бы каналом ни шли (146)
  const smotrit = kanal !== "prisutstvie" && kanal !== "mesto" ? prismotrZa(m, s.o) : undefined;
  if (smotrit) return { kanal: "ushi", nositel: { kto: smotrit.kto }, yasnost: s.yasnost === "gromko" ? "gromko" : "yasno", uUkha: true };
  switch (kanal) {
    case "vid": {
      const kto = s.nositel ?? s.o ?? lyudi[0];
      if (!kto) return { net: "не о ком: видно только при встрече с человеком" };
      nositel = { kto }; shans = M.sledVid; break;
    }
    case "prisutstvie": {
      // только если Сенешаль в этот отрезок там же; не был — след пропал
      const tam = !!s.mesto && (m.seneschal.mesta.includes(s.mesto as DeckPlace) || m.seneschal.gde === s.mesto);
      if (!tam) return { net: "Сенешаля там не было" };
      nositel = { mesto: s.mesto }; srazu = true; break;
    }
    case "ushi": {
      const mesto = s.mesto ?? (s.o ? domOf(m, s.o) : undefined), u = s.nositel ? m.ushi.find((x) => x.kto === s.nositel) : ukhoDlya(m, mesto, s.o ? [...new Set([...lyudi, s.o])] : lyudi);
      if (!u) return { net: "рядом нет своего человека" };
      nositel = { kto: u.kto }; shans = M.sledUshi; uUkha = true;
      // свой человек видел сам — на шаг яснее; мальчишка-истопник видит смутно
      if (u.yasnost === "yasno" && !s.rovno) yasnost = sdvinutYasnost(yasnost, 1);
      break;
    }
    case "doklad": {
      const kto = s.nositel ?? dokladchik(m, s);
      if (!kto) return { net: "советника сферы нет: о себе не докладывают" };
      nositel = { kto }; shans = M.sledDoklad; break;
    }
    case "vedomost": {
      const kto = m.sovet.find((x) => x.post === "pisar")?.kto;
      if (!kto) return { net: "книги вести некому" };
      nositel = { kto }; shans = M.sledVedomost; break;
    }
    case "zhaloba": {
      // проситель — тот из дела, кого задели: не тот, о ком след, и не советник
      const kto = s.nositel ?? lyudi.find((id) => id !== s.o && !seatOf(m, id) && zhiv(chelovek(m, id)));
      if (!kto) return { net: "жаловаться некому" };
      nositel = { kto }; shans = M.sledZhaloba; break;
    }
    case "molva": {
      const mesto = s.mesto ?? (s.nositel ? domOf(m, s.nositel) : undefined) ?? (s.o ? domOf(m, s.o) : undefined);
      if (!mesto) return { net: "молве негде родиться" };
      nositel = { mesto }; gde = [uzelMolvy(m, mesto) === "vne" ? mesto : (uzelMolvy(m, mesto) as MolvaMesto)]; shans = M.sledMolva; break;
    }
    default: {
      if (!s.mesto || !(s.mesto in m.mesta)) return { net: "места нет" };
      nositel = { mesto: s.mesto }; shans = M.sledMesto;
    }
  }
  if (!s.naverno && !srazu) {
    // тень человека и сферы, освещённое место, рука против лиха, замкнулся после не того подхода (13.2)
    const tr = sledyPortreta(m, s.o), ten = (tr?.ten ?? 0) + (s.o && seatOf(m, s.o) ? tr?.tenSfery ?? 0 : 0);
    // тень: плюс — человек на виду, следов о нём больше; минус — скрытен, меньше (cherty-dannye.md, 1.8)
    shans *= Math.max(0, 1 + M.sledTen * ten);
    if (osveshcheno(m, s.mesto)) shans *= M.sledOsveshcheno;
    if (kanal === "molva" || kanal === "zhaloba") shans *= ruka === "volnitsa" ? M.sledVolnitsa : ruka === "strogost" ? M.sledStrogost : ruka === "tvyordaya" ? M.sledTvyordaya : 1;
    const zamknulsya = s.o ? m.zapisi.lyudi[s.o]?.zamknulsyaDo : undefined;
    if (zamknulsya && schyotKogda(zamknulsya) > seychas(m)) shans *= M.sledZamknulsya;
    if (!rng.chance(shans)) return { net: kanal === "molva" || kanal === "zhaloba" ? "люди промолчали" : "не заметили" };
  }
  // ясность: освещённое место — яснее; у человека с путаными следами — смутнее; следы лиха у честного ярче, у нечестного тусклее (13.2, 13.3)
  const svoya = Math.round(sledyPortreta(m, s.o)?.yasnost ?? 0);
  if (!s.rovno) yasnost = sdvinutYasnost(yasnost, (osveshcheno(m, s.mesto) ? 1 : 0) + Math.sign(svoya));
  if (s.likho && !s.rovno) {
    const sfera = dokladchik(m, { ...s, o: undefined }), p = sfera && chelovek(m, sfera).natura ? portretOf(m, sfera) : undefined;
    if (p && p.likhoYasnost > 0) yasnost = sdvinutYasnost(yasnost, 1); else if (p && p.likho > 0) yasnost = sdvinutYasnost(yasnost, -1);
  }
  // громкое дело на виду: в марке его видят все и сразу
  if (yasnost === "gromko") srazu = srazu || vMarke(m);
  if (kanal === "mesto" && (m.seneschal.mesta as MolvaMesto[]).includes(s.mesto!)) srazu = true;
  return { kanal, nositel, yasnost, ...(gde ? { gde } : {}), srazu, uUkha };
}
// Положить след: по первому из каналов, где он лёг; не лёг ни по одному — остаётся в описи погасшим, с причиной.
export function polozhit(m: Marka, s: NovyySled, kanaly: Channel[] = s.kanal ? [s.kanal] : []): Sled {
  const id = ++m.schyot.sledy, rng = new Rng(`${m.semya}/след/${id}`), obshchee = {
    id, zapis: s.zapis, text: s.text, ...(s.o ? { o: s.o } : {}), kogda: { ...m.vremya }, istochnik: s.istochnik, ...(s.nit ? { nit: s.nit } : {}), ...(s.cherta ? { cherta: s.cherta } : {}),
  };
  // без канала дело само на виду — идёт по всей марке: громкая молва
  const proby = (kanaly.length ? kanaly : (["molva"] as Channel[])).map((kanal) => ({ kanal, r: primerit(m, rng, s, kanal) }));
  const leglo = proby.find((x): x is { kanal: Channel; r: Leglo } => !("net" in x.r))?.r;
  let sled: Sled;
  if (!leglo) {
    const pervaya = proby[0];
    sled = { ...obshchee, kanal: pervaya.kanal, yasnost: s.yasnost, nositel: {}, do: { ...m.vremya }, pogas: true, pochemu: (pervaya.r as { net: string }).net, konets: { ...m.vremya } };
  } else {
    sled = { ...obshchee, kanal: leglo.kanal, yasnost: leglo.yasnost, nositel: leglo.nositel, do: srokSleda(m, leglo.yasnost, leglo.uUkha), ...(leglo.gde ? { gde: leglo.gde } : {}) };
  }
  m.sledy.push(sled);
  // у записи журнала — следы, что она оставила: несостоявшийся след лежит только в описи, с причиной
  if (leglo) zapis(m, s.zapis).sledy.push(id);
  if (leglo?.srazu) dostavit(m, sled);
  return sled;
}

// ---------- доставка: след дошёл до Сенешаля (13.1) ----------
// Что известно о человеке сверх знакомства: строка в записях заводится, когда появляется что записать.
export function zapisO(m: Marka, id: PersonId): Marka["zapisi"]["lyudi"][PersonId] {
  return (m.zapisi.lyudi[id] ??= { znakomstvo: "chuzhoy", otkryto: [] });
}
// otKogo — через кого дошло: по умолчанию — носитель; sdvig — шаг ясности при доставке: осмотр и угощение — яснее, пересказ — смутнее.
// След, пролежавший дольше половины срока, — на шаг смутнее (13.3). Ясный след черты открывает её: скрытую черту знакомство не открывает (15.1).
export function dostavit(m: Marka, sled: Sled, kak: { otKogo?: PersonId; sdvig?: number } = {}): Sled {
  if (sled.doshyol || sled.pogas) return sled;
  const vsego = schyotKogda(sled.do) - schyotKogda(sled.kogda), prolezhal = seychas(m) - schyotKogda(sled.kogda);
  sled.yasnost = sdvinutYasnost(sled.yasnost, (kak.sdvig ?? 0) - (vsego > 0 && prolezhal * 2 > vsego ? 1 : 0));
  sled.doshyol = { ...m.vremya };
  const otKogo = kak.otKogo ?? sled.nositel.kto;
  m.zapisi.sledy.push({ sled: sled.id, ...(otKogo && otKogo !== sled.o ? { otKogo } : {}), kogda: { ...m.vremya } });
  m.ritm.mesyats.doshlo++;
  if (sled.cherta && sled.o && sled.istochnik === "cherta" && neTusklee(sled.yasnost, "yasno")) {
    const z = zapisO(m, sled.o);
    if (!z.otkryto.includes(sled.cherta)) z.otkryto.push(sled.cherta);
  }
  return sled;
}
const zhdut = (m: Marka, da: (s: Sled) => boolean): Sled[] => m.sledy.filter((s) => !s.pogas && !s.doshyol && s.istochnik !== "reshenie" && da(s));
// Встреча: эпизод с человеком и собрание совета — «вид» несёт сам человек.
export const vstrecha = (m: Marka, lyudi: PersonId[]): Sled[] => zhdut(m, (s) => s.kanal === "vid" && !!s.nositel.kto && lyudi.includes(s.nositel.kto)).map((s) => dostavit(m, s));
// Осмотр: след на месте при деле на месте — ясно (13.1; 6.6: смутный след на месте при осмотре становится заметным).
export const osmotr = (m: Marka, mesta: DeckPlace[]): Sled[] =>
  zhdut(m, (s) => s.kanal === "mesto" && !!s.nositel.mesto && (mesta as MolvaMesto[]).includes(s.nositel.mesto)).map((s) => dostavit(m, s, { sdvig: 1 }));
// Громкое дело доходит само, когда Сенешаль в марке: по возвращении — всё, что накопилось.
export const gromkoe = (m: Marka): Sled[] => (vMarke(m) ? zhdut(m, (s) => s.yasnost === "gromko" && (s.kanal === "molva" || s.kanal === "mesto")).map((s) => dostavit(m, s)) : []);
// Молва доходит туда, где Сенешаль: за отрезок — по жребию. Посидел с людьми (148) — не больше marka.posidetSledovDo самых свежих следов молвы места,
// при равной свежести — яснее; за угощением — на шаг яснее. Остальная молва лежит дальше: дойдёт позже обычным путём или погаснет.
export function uslyshat(m: Marka, rng: Rng, mesta: MolvaMesto[], kak: { posidel?: boolean; sdvig?: number } = {}): Sled[] {
  const lezhit = zhdut(m, (s) => s.kanal === "molva" && gdeMolva(s).some((x) => mesta.includes(x)));
  const svezhie = [...lezhit].sort((a, b) => schyotKogda(b.kogda) - schyotKogda(a.kogda) || nomer(b.yasnost) - nomer(a.yasnost) || a.id - b.id).slice(0, B.marka.posidetSledovDo);
  return lezhit.filter((s) => (kak.posidel ? svezhie.includes(s) : rng.chance(B.marka.molvaSlyshit))).map((s) => dostavit(m, s, { sdvig: kak.sdvig ?? 0 }));
}
// Жалоба ждёт у просителя: на суде и сходе разбирают все; в окне дела проситель доходит по жребию — там, где живёт (13.1; 6.2).
export function prinyatZhaloby(m: Marka, rng: Rng, mesta: DeckPlace[], vse: boolean): Sled[] {
  const zdes = (s: Sled): boolean => { const dom = s.nositel.kto ? domOf(m, s.nositel.kto) : undefined; return mesta.includes("zamok") || (!!dom && mesta.includes(dom)); };
  return zhdut(m, (s) => s.kanal === "zhaloba" && zdes(s)).filter(() => vse || rng.chance(B.marka.zhalobaDoydyot)).map((s) => dostavit(m, s));
}
// Точная ведомость — делом «Книги и счёт»: что лежит в книгах, доходит ясным.
export const vedomostTochno = (m: Marka): Sled[] => zhdut(m, (s) => s.kanal === "vedomost").map((s) => { s.yasnost = sdvinutYasnost(s.yasnost, nomer("yasno")); return dostavit(m, s); });
// Что лежит у своего человека.
export const uUkha = (m: Marka, kto: PersonId): Sled[] => zhdut(m, (s) => s.kanal === "ushi" && s.nositel.kto === kto);
// Невзятый эпизод-след (13.5): общительный свой человек передаёт его другому своему — дойдёт позже и пересказом, на шаг смутнее; молчун держит при себе.
export function peredat(m: Marka, kto: PersonId): Sled[] {
  const drugoy = m.ushi.find((u) => u.kto !== kto && ukhoNaSluzhbe(m, u));
  if (!drugoy || !obshchitelen(m, chelovek(m, kto))) return [];
  return uUkha(m, kto).filter((s) => !s.pereskaz).map((s) => {
    s.nositel = { kto: drugoy.kto }; s.pereskaz = true; s.yasnost = sdvinutYasnost(s.yasnost, -1);
    return s;
  });
}

// ---------- пять источников (13.6) ----------
// 1. Строки следов карточки: текст задаёт карточка, движок подставляет людей и место. Каналов несколько — видно по любому: берётся первый, где след лёг.
// Оговорка «кроме …» у строки — вариант, названный в ней, следа не кладёт. o — о ком карточка: главная роль, иначе тот, кто решал.
export interface DeloSleda { card: DeckCard; roli: Record<string, PersonId[]>; gde?: MolvaMesto; glavnyy?: PersonId }
// Строка с «pri» ложится только при названных вариантах: след — от того, что случилось (И37е). variant — номер выбранного варианта с нуля.
const kromeVarianta = (t: CardTrace, variant?: string): boolean => !!variant && !!t.note?.startsWith("кроме") && t.note.toLowerCase().includes(variant.toLowerCase());
const nePriVariante = (t: CardTrace, i?: number): boolean => !!t.pri && i !== undefined && !t.pri.includes(i + 1);
export function sledyKartochki(m: Marka, ev: DeloSleda, zapisN: Ref, reshal?: PersonId, i?: number): Sled[] {
  const variant = i !== undefined ? ev.card.variants[i]?.text : undefined;
  const lyudi = [...new Set(Object.values(ev.roli).flat())], o = ev.glavnyy ?? reshal, likho = !!ev.card.tags?.includes("likho");
  // карточка-ступень нити: её следы — о той же нити, что и следы ступени: в догадке они сойдутся в одну цепочку
  const nit = ev.card.thread?.nit, oNiti = o && nit && m.niti.some((n) => n.u === o && n.nit === nit) ? { nit: { u: o, nit } } : {};
  return ev.card.traces.filter((t) => !t.zametka && !kromeVarianta(t, variant) && !nePriVariante(t, i)).map((t) => polozhit(m, {
    zapis: zapisN, yasnost: traceYasnost(t), text: sTekstom(m, t.text, ev.roli), istochnik: "kartochka", ...(o ? { o } : {}), ...(ev.gde ? { mesto: ev.gde } : {}), lyudi, likho,
    naverno: !t.gde.length, ...oNiti,
  }, t.gde));
}
// 3. Черты участников: поступок человека с шансом оставляет строку следа его черты — «кладовые полны, обновок нет». Явную черту знакомого Сенешаль и так знает.
export function sledCherty(m: Marka, kto: PersonId, zapisN: Ref, mesto?: MolvaMesto): Sled | undefined {
  const p = chelovek(m, kto), rng = new Rng(`${m.semya}/след черты/${zapisN}/${kto}`);
  if (!p.natura || kto === m.seneschal.kto || !rng.chance(B.marka.chertaSled)) return undefined;
  const znaet = ["znaet", "znaet_khorosho"].includes(znakomstvo(m, kto));
  const stroki = portretOf(m, kto).traces.lines.filter((l) => l.gde.length && !(znaet && l.vis === "yavnaya") && !m.zapisi.lyudi[kto]?.otkryto.includes(l.from));
  if (!stroki.length) return undefined;
  const l = rng.pick(stroki), gde = /корчм/.test(l.text) ? "korchma" : mesto ?? domOf(m, kto);
  return polozhit(m, { zapis: zapisN, yasnost: CHANNEL_YASNOST[l.gde[0]], text: l.text, istochnik: "cherta", o: kto, ...(gde ? { mesto: gde } : {}), lyudi: [kto], cherta: l.from }, l.gde);
}
// Текст строки каталога нитей без оговорки в скобках («смутно; „Глаз-алмаз“ видит ясно»): оговорка — для движка, а не для записей. Пусто — словом канала.
const slovaStupeni = (t: ThreadTrace): string => t.text.split(/\s*\(/)[0].trim() || (t.gde ? KANAL_SLOVA[t.gde] : "дело на виду");
// Где видно то, о чём строка: каталог называет корчму — значит, в корчме; иначе — там, где человек живёт.
const mestoStupeni = (m: Marka, n: Nit, t: ThreadTrace): MolvaMesto | undefined => (/корчм/.test(t.text) ? "korchma" : domOf(m, n.u));
// Строки следа ступени, у которых есть канал. Строка без канала — «дело само выходит на стол»: это карточка-ступень («Просит», развязка), а не след.
const stupenSledy = (n: Nit): ThreadTrace[] => threadDef(n.nit).steps[n.stupen]?.traces.filter((t) => !t.zametka && !!t.gde) ?? [];
// 2. Строки следа ступени нити: работают и тогда, когда нить стоит; спящая нить новых следов не кладёт (13.4). У нити из предыстории своей записи нет — след ссылается на старт.
export function sledStupeni(m: Marka, n: Nit, zapisN?: Ref): Sled | undefined {
  // та же строка второй раз не ложится, пока прежняя лежит или уже дошла: «присматривается к старой кузне» — один след, а не по одному в декаду
  const uzhe = (t: ThreadTrace): boolean => m.sledy.some((x) => x.nit?.u === n.u && x.nit.nit === n.nit && x.text === slovaStupeni(t) && (!x.pogas || !!x.doshyol));
  const def = threadDef(n.nit), stroki = stupenSledy(n).filter((t) => !uzhe(t));
  if (!n.idyot || !stroki.length || chelovek(m, n.u).net) return undefined;
  const t = new Rng(`${m.semya}/след нити/${n.u}/${n.nit}/${seychas(m)}`).pick(stroki), derzhit = n.derzhit && zhiv(chelovek(m, n.derzhit)) ? [n.derzhit] : [];
  return polozhit(m, {
    zapis: zapisN ?? n.otkuda.s ?? 1, yasnost: stepTraceYasnost(def, n.stupen, t), text: slovaStupeni(t), istochnik: "nit", o: n.u, mesto: mestoStupeni(m, n, t), lyudi: [n.u, ...derzhit],
    nit: { u: n.u, nit: n.nit },
  }, [t.gde!]);
}
// 4. Держатель или знающий болтает: кто чужих тайн не держит, пускает молву о нити — там, где живёт сам.
function boltayut(m: Marka, n: Nit): Sled[] {
  const stroki = stupenSledy(n);
  if (!n.idyot || !stroki.length || chelovek(m, n.u).net) return [];
  const znayut = [...new Set([...n.znayut, ...(n.derzhit ? [n.derzhit] : [])])].filter((id) => id !== n.u && id !== m.seneschal.kto && zhiv(chelovek(m, id)) && boltaet(m, id));
  return znayut.filter((id) => new Rng(`${m.semya}/болтает/${id}/${n.u}/${n.nit}/${seychas(m)}`).chance(B.marka.boltaetDekada)).map((id) => {
    const t = stroki.find((x) => x.gde === "molva") ?? stroki[0];
    return polozhit(m, {
      zapis: n.otkuda.s ?? 1, kanal: "molva", yasnost: "smutno", text: `${slovaStupeni(t)} — ${chelovek(m, id).imya} ${poRodu(m, id, "хвастал", "хвастала")}`, istochnik: "boltaet", o: n.u,
      nositel: id, lyudi: [n.u, id], nit: { u: n.u, nit: n.nit }, naverno: true,
    });
  });
}
// 5. Перемена на месте — ступень, пустой двор: след «место». Крупное видно сразу — на столе и в заставке.
export const sledMesta = (m: Marka, mesto: DeckPlace, text: string, zapisN: Ref): Sled =>
  polozhit(m, { zapis: zapisN, kanal: "mesto", yasnost: "gromko", text, istochnik: "mesto", mesto, naverno: true });

// Запись, с которой нить человека заговорила о себе (И38а): причина дела, что из неё вырастет. Давление кладёт след о нити своей записью — двор заговорил
// об уходе; нет такого следа — запись, что нить открыла. Нить из предыстории записи не имеет.
export function zapisPoNiti(m: Marka, u: PersonId, nit: Nit["nit"]): Ref | undefined {
  const sled = m.sledy.filter((s) => s.istochnik === "davlenie" && s.nit?.u === u && s.nit.nit === nit).at(-1);
  const n = sled?.zapis ?? m.niti.find((x) => x.u === u && x.nit === nit)?.otkuda.s;
  return n && n > 1 ? n : undefined;
}

// ---------- стык декад (4.4, пункт 2): нити кладут следы, знающие болтают, молва шагает, невзятое гаснет ----------
// Навет: на кого молва вешает вину. Сперва — на другого из того же дела; нет такого — на видного из места, где молва родилась: чужого и меченого — охотнее.
function kozyol(m: Marka, s: Sled, rng: Rng): PersonId | undefined {
  const izDela = Object.values(zapis(m, s.zapis).kto).flat().filter((id) => id !== s.o && id !== m.seneschal.kto && zhiv(chelovek(m, id)));
  if (izDela.length) return rng.pick(izDela);
  const uzel = uzelMolvy(m, s.nositel.mesto), mestnye = Object.values(m.lyudi).filter((p) => zhiv(p) && p.id !== s.o && p.id !== m.seneschal.kto && p.krug !== "ostalnye" && p.gde === uzel);
  const chuzhie = mestnye.filter((p) => p.metka || (!p.otets && !p.mat && !seatOf(m, p.id)));
  return (chuzhie.length ? rng.pick(chuzhie) : mestnye.length ? rng.pick(mestnye) : undefined)?.id;
}
// Шаг молвы: следующий этап пути; на шаге она может прибавить, потерять имя или сменить лицо. Искажение хранится у следа неверной деталью (13.5).
function shagMolvy(m: Marka, s: Sled): void {
  const put = MOLVA_PUT[uzelMolvy(m, s.nositel.mesto)], uzhe = gdeMolva(s), etap = put.find((mesta) => mesta.some((x) => !uzhe.includes(x)));
  if (!etap) return;
  s.gde = [...new Set([...uzhe, ...etap])];
  const rng = new Rng(`${m.semya}/молва/${s.id}/${seychas(m)}`);
  // что Сенешаль уже услышал, лежит в его записях как услышано: дальше молва идёт, но его след не меняется
  if (s.doshyol || s.iskazhenie || s.yasnost === "gromko" || !rng.chance(B.marka.molvaIskazhenie)) return;
  const navet = !!s.o && rng.chance(B.marka.molvaNavet), drugoy = navet ? kozyol(m, s, rng) : undefined;
  const chto: Iskazhenie = drugoy ? "smenil_litso" : s.o && rng.int(0, 1) === 1 ? "poteryal" : "pribavil";
  if (chto === "smenil_litso" && drugoy) {
    s.iskazhenie = { chto, detal: `говорят на ${chelovek(m, drugoy).polnoe}, а дело — ${chelovek(m, s.o!).polnoe}`, nastoyashchiy: s.o! };
    s.o = drugoy;
  } else s.iskazhenie = { chto, detal: chto === "poteryal" ? "имя и место по дороге потерялись" : "по дороге беда выросла" };
}
// Что случилось со следами на стыке декады: какие легли, какие погасли невзятыми. Жалоба, которую так и не приняли, идёт выше — её читает utechki.ts.
export function stykSledov(m: Marka): { leglo: Sled[]; pogasli: Sled[] } {
  const leglo: Sled[] = [];
  for (const n of [...m.niti]) {
    if (n.idyot && new Rng(`${m.semya}/нить кладёт след/${n.u}/${n.nit}/${seychas(m)}`).chance(B.marka.nitSledDekada)) { const s = sledStupeni(m, n); if (s) leglo.push(s); }
    leglo.push(...boltayut(m, n));
  }
  for (const s of m.sledy) if (s.kanal === "molva" && !s.pogas && schyotKogda(s.kogda) < seychas(m)) shagMolvy(m, s);
  const pogasli = m.sledy.filter((s) => !s.pogas && !s.doshyol && schyotKogda(s.do) <= seychas(m));
  for (const s of pogasli) { s.pogas = true; s.pochemu = "не взяли за срок"; s.konets = { ...m.vremya }; }
  for (const u of m.ushi) if (u.smotrit && schyotKogda(u.smotrit.do) <= seychas(m)) delete u.smotrit;
  return { leglo, pogasli };
}
