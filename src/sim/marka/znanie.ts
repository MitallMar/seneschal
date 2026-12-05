// Записи Сенешаля, знакомство, догадка, раскрытие и дело по следу (задача И37б; замысел — docs/design/svyazi.md, разделы 14–16).
// След доставляет sledy.ts; здесь — что Сенешаль с ним делает: связывает следы одной цепочки в догадку, раскрывает причину — в пределах одного человека и его нити,
// помечает «проверить» и выносит на стол карточкой 145 «По следу». Сюда же приходит поле исхода «знание»: что стало известно тому, кто решал.
// Ссылок следа на запись журнала игрок не видит: связь двух следов открывает только догадка или раскрытие (14).
import type { CardKnow, DeckPlace, OutcomeFields } from "../../data/deck";
import { cardById } from "../../data/deck";
import type { ThreadId } from "../../data/types";
import { threadDef } from "../../data/threads";
import { THREADS } from "../../data/portrait";
import { FORCES } from "../../data/forces";
import { CHELYAD } from "../../data/marka/people";
import { PROSIT_KARTOCHKA } from "../../data/marka/niti";
import { MESTA_ISPYTANIYA } from "../../data/marka/places";
import { DECK_TOKENS, ZHETONY_ISPYTANIYA, type TokenId } from "../../data/marka/tokens";
import { KARTOCHKI_SLEDA, UDAR_SCHYOT, UDAR_SLUCHAY, type MolvaMesto } from "../../data/marka/znanie";
import { BALANCE as B } from "../balance";
import { Rng } from "../rng";
import {
  MESYATSEV, ZNAKOMSTVA, chelovek, cherezMesyatsev, nitiOf, schyotKogda, seatOf, zhiv, znakomstvo, type Dogadka, type Marka, type Nit, type PersonId, type Ref, type Sled,
  type Zapis, type Znakomstvo,
} from "./state";
import { tsepochka, zaMesyats, zapis, zapisat } from "./journal";
import { portretOf } from "./people";
import { traitVis } from "../portrait";
import { dostavit, neTusklee, polozhit, sdvinutYasnost, ukhoNaSluzhbe, uUkha, uslyshat, zapisO } from "./sledy";
import { postavit } from "./cast";
import { imyaV, ktoSlovo, poRodu, sTekstom, type Sobytie } from "./events";
import type { GdeSeneshal } from "./collect";
import type { IskhodCtx } from "./outcome";

type Peremena = { stroka: number; text: string };
const seychas = (m: Marka): number => schyotKogda(m.vremya);
export const sledPoNomeru = (m: Marka, id: number): Sled => {
  const s = m.sledy.find((x) => x.id === id);
  if (!s) throw new Error(`В описи нет следа ${id}`);
  return s;
};
// Что лежит в записях: дошедшие следы, от новых к старым не сортируются — по порядку доставки.
export const vZapisyakh = (m: Marka): Sled[] => m.zapisi.sledy.map((x) => sledPoNomeru(m, x.sled));
const nitName = (nit: ThreadId): string => THREADS.find((t) => t.id === nit)!.name;
const sMaloy = (text: string): string => (text ? text[0].toLowerCase() + text.slice(1) : text);
const pervayaFraza = (text: string): string => text.replace(/\s*\([^)]*\)/g, "").split(/(?<=[.!?])\s/)[0].replace(/[.!?]$/, "");

// ---------- знакомство (15.1) ----------
// Растёт по делам с человеком: чужой после первой встречи — «в лицо»; после нескольких дел — «знает»; близкого после долгой службы — «знает хорошо».
// ves — сколько дел за раз: эпизод — одно, разговор с подходом, что сработал, и декада в дороге вместе — два. Возвращает новую ступень, если она сменилась.
const STUPENI: Znakomstvo[] = ZNAKOMSTVA.map((z) => z.id);
export function vstretil(m: Marka, id: PersonId, ves = 1): Znakomstvo | undefined {
  if (id === m.seneschal.kto || !zhiv(chelovek(m, id))) return undefined;
  const z = zapisO(m, id), bylo = z.znakomstvo, M = B.marka;
  z.vstrechi = (z.vstrechi ?? 0) + ves;
  if (z.znakomstvo === "chuzhoy") z.znakomstvo = "v_litso";
  if (z.znakomstvo === "v_litso" && z.vstrechi >= M.znaetVstrech) z.znakomstvo = "znaet";
  if (z.znakomstvo === "znaet" && z.vstrechi >= M.znaetKhoroshoVstrech && (chelovek(m, id).blizost ?? 0) >= M.blizostBlizko) z.znakomstvo = "znaet_khorosho";
  return z.znakomstvo === bylo ? undefined : z.znakomstvo;
}
const znaet = (m: Marka, id: PersonId): number => Math.max(0, STUPENI.indexOf(znakomstvo(m, id)) - STUPENI.indexOf("znaet") + 1);

// ---------- догадка (15.2) ----------
// Об одном ли два следа: одна нить человека — или цепочки причин их записей сходятся; запись «старт партии» общей причиной не считается (svyazi.md, 5).
const klyuchi = (m: Marka, s: Sled): string[] => {
  const tsep = s.zapis > 1 ? tsepochka(m, s.zapis).filter((z) => z.n > 1).map((z) => `z${z.n}`) : [];
  return [...(s.nit ? [`n|${s.nit.u}|${s.nit.nit}`] : []), ...tsep];
};
function tsepochki(m: Marka, sledy: Sled[]): Sled[][] {
  const gruppy: { k: Set<string>; s: Sled[] }[] = [];
  for (const s of sledy) {
    const k = new Set(klyuchi(m, s)), svoi = gruppy.filter((g) => [...k].some((x) => g.k.has(x)));
    const g = svoi[0] ?? { k: new Set<string>(), s: [] };
    if (!svoi.length) gruppy.push(g);
    for (const x of svoi.slice(1)) { for (const y of x.k) g.k.add(y); g.s.push(...x.s); gruppy.splice(gruppy.indexOf(x), 1); }
    for (const x of k) g.k.add(x);
    g.s.push(s);
  }
  return gruppy.map((g) => g.s);
}
// О ком цепочка: о ком больше следов; при равенстве — о ком след яснее. Навет в цепочке может перевесить: догадка честна, но стоит на ложном следе.
function oKom(sledy: Sled[]): PersonId | undefined {
  const schyot = new Map<PersonId, number>();
  for (const s of sledy) if (s.o && s.iskazhenie?.chto !== "poteryal") schyot.set(s.o, (schyot.get(s.o) ?? 0) + (neTusklee(s.yasnost, "yasno") ? 3 : 2));
  return [...schyot].sort((a, b) => b[1] - a[1])[0]?.[0];
}
const nitCepochki = (m: Marka, sledy: Sled[]): Nit | undefined => {
  const k = sledy.find((s) => s.nit)?.nit;
  return k ? m.niti.find((n) => n.u === k.u && n.nit === k.nit) : undefined;
};
// Скрытое ли дело: нить человека или запись, которую Сенешаль не видел и о которой ему не доложили. О деле на виду и о доложенном догадка не нужна — это весть.
const dolozheno = (m: Marka, z: Ref): boolean => m.sledy.some((x) => x.istochnik === "doklad" && x.zapis === z && !x.pogas);
const skrytoe = (m: Marka, sledy: Sled[]): boolean => sledy.some((s) => !!s.nit || (s.zapis > 1 && zapis(m, s.zapis).vidimost === "skryto" && !dolozheno(m, s.zapis)));
// Слова догадки — по тому, насколько она близка к правде (niti.md, 1.5): «что-то не так» → «похоже — деньги» → что на самом деле и кто держит.
function slovaDogadki(m: Marka, o: PersonId, stupen: number, sledy: Sled[]): string {
  const kto = ktoSlovo(m, o), n = nitCepochki(m, sledy), koren = sledy.map((s) => s.zapis).filter((x) => x > 1).sort((a, b) => a - b)[0];
  if (stupen <= 1) return `${kto}: что-то не так`;
  if (n) {
    const derzhit = n.derzhit && zhiv(chelovek(m, n.derzhit)) ? `; держит — ${ktoSlovo(m, n.derzhit)}` : "";
    return stupen === 2 ? `${kto}: похоже — ${nitName(n.nit)}` : `${kto}: ${sMaloy(pervayaFraza(threadDef(n.nit).steps[n.stupen].text))}${derzhit}`;
  }
  const z = koren ? zapis(m, koren) : undefined, card = z?.chto.rod === "kartochka" ? cardById(z.chto.card) : undefined;
  if (!card) return `${kto}: что-то не так`;
  return stupen === 2 || !z?.vybor ? `${kto}: похоже, дело в «${card.name}»` : `${kto}: «${card.name}» — «${z.vybor.variant}»`;
}
// Сложить догадки из того, что дошло: два-три следа одной цепочки о человеке, которого Сенешаль знает; кого знает хорошо — хватает одного ясного следа.
// Раскрытое в догадку не идёт. Возвращает новые и подросшие догадки.
export function dogadatsya(m: Marka): Dogadka[] {
  const M = B.marka, out: Dogadka[] = [];
  const sledy = vZapisyakh(m).filter((s) => !s.raskryt && !m.zapisi.raskryto.includes(s.zapis) && s.istochnik !== "doklad");
  for (const g of tsepochki(m, sledy)) {
    const o = oKom(g), zn = o ? znaet(m, o) : 0, yasnyy = g.some((s) => neTusklee(s.yasnost, "yasno"));
    if (!o || o === m.seneschal.kto || !zn || !skrytoe(m, g) || !(g.length >= M.dogadkaSledov || (zn >= 2 && yasnyy))) continue;
    const stupen = Math.min(3, zn + (yasnyy ? 1 : 0) + (g.length > M.dogadkaSledov ? 1 : 0)), ids = g.map((s) => s.id);
    const naLozhnom = g.some((s) => s.iskazhenie?.chto === "smenil_litso" && s.o === o);
    const est = m.zapisi.dogadki.find((d) => !d.zaKem && d.sledy.some((id) => ids.includes(id)));
    if (est && est.o === o && (est.stupen ?? 1) >= stupen && ids.every((id) => est.sledy.includes(id))) continue;
    const text = slovaDogadki(m, o, stupen, g);
    if (est) {
      Object.assign(est, { o, sledy: ids, text, stupen: Math.max(stupen, est.o === o ? est.stupen ?? 1 : 1) });
      if (naLozhnom) est.naLozhnom = true; else delete est.naLozhnom;
      out.push(est);
    } else {
      const d: Dogadka = { id: ++m.schyot.dogadki, o, sledy: ids, text, kogda: { ...m.vremya }, stupen, ...(naLozhnom ? { naLozhnom: true as const } : {}) };
      m.zapisi.dogadki.push(d);
      out.push(d);
    }
  }
  return out;
}
// Догадка «за ним кто-то стоит»: ссылка раскрытой цепочки наружу — к силе, лицу лиха, чужой нити — открывается не целиком (16.2).
function zaKemTo(m: Marka, o: PersonId, s: Ref, sled?: number): Dogadka | undefined {
  if (o === m.seneschal.kto || m.zapisi.dogadki.some((d) => d.o === o && d.zaKem)) return undefined;
  const d: Dogadka = { id: ++m.schyot.dogadki, o, sledy: sled ? [sled] : [], text: `за ${imyaV(m, o, "t")} кто-то стоит`, kogda: { ...m.vremya }, stupen: 1, zaKem: s };
  m.zapisi.dogadki.push(d);
  return d;
}

// ---------- раскрытие (16.2) ----------
// Через проверку, признание или свидетеля открывается причина: нить человека — что было, кто держит, кто знает — и записи журнала назад по «из-за чего»,
// в пределах одного человека. Навет вскрывается: видно, о ком дело на самом деле. Раскрытие — событие: запись журнала, на которую потом ссылаются.
// nit — какую нить открывать, если карточка её называет. Возвращает запись раскрытия и слова, или null — открывать нечего.
export function raskryt(m: Marka, o: PersonId, izZa: Ref, nit?: ThreadId): { zapis: Ref; text: string } | null {
  const vse = vZapisyakh(m), oNyom = vse.filter((s) => s.o === o && !s.raskryt);
  const navety = oNyom.filter((s) => s.iskazhenie?.chto === "smenil_litso"), chestnye = oNyom.filter((s) => !navety.includes(s)), svoiNiti = nitiOf(m, o);
  const vDele = (z: Zapis): boolean => Object.values(z.kto).flat().includes(o) || (z.reshal.kto === "chelovek" && z.reshal.id === o);
  // что открывать: скрытые записи, о которых следы; нити — названная карточкой, нити следов и та, чья ступень — карточка такой записи
  const korni = [...new Set(chestnye.map((s) => s.zapis))].filter((x) => x > 1 && zapis(m, x).vidimost === "skryto" && vDele(zapis(m, x)));
  const imena = new Set<ThreadId>(nit && svoiNiti.some((x) => x.nit === nit) ? [nit] : []);
  for (const s of chestnye) if (s.nit?.u === o) imena.add(s.nit.nit);
  for (const k of korni) { const z = zapis(m, k), t = z.chto.rod === "kartochka" ? cardById(z.chto.card).thread?.nit : undefined; if (t && svoiNiti.some((x) => x.nit === t)) imena.add(t); }
  // следов о нём нет вовсе — причина одна: нить, что идёт
  if (!imena.size && !korni.length && !navety.length) { const idyot = svoiNiti.find((x) => x.idyot); if (idyot) imena.add(idyot.nit); }
  const niti = svoiNiti.filter((x) => imena.has(x.nit));
  for (const n of niti) if (n.otkuda.s && n.otkuda.s > 1) korni.push(n.otkuda.s);
  const tsep = [...new Map(korni.flatMap((k) => tsepochka(m, k)).filter((z) => z.n > 1).map((z) => [z.n, z])).values()].sort((a, b) => a.n - b.n), svoi = tsep.filter(vDele);
  if (!niti.length && !svoi.length && !navety.length) return null;
  const kto = ktoSlovo(m, o), chasti: string[] = [];
  for (const n of niti) {
    const znayut = n.znayut.filter((id) => id !== m.seneschal.kto && id !== n.derzhit && zhiv(chelovek(m, id))).map((id) => ktoSlovo(m, id));
    const derzhit = n.derzhit && zhiv(chelovek(m, n.derzhit)) ? `; держит — ${ktoSlovo(m, n.derzhit)}` : "";
    chasti.push(`${sMaloy(pervayaFraza(threadDef(n.nit).steps[n.stupen].text))}${derzhit}${znayut.length ? `; знают — ${znayut.join(", ")}` : ""}`);
    if (!n.znayut.includes(m.seneschal.kto)) n.znayut.push(m.seneschal.kto);
  }
  for (const z of svoi) if (z.chto.rod === "kartochka" && z.vybor) chasti.push(`«${cardById(z.chto.card).name}» — «${z.vybor.variant}»`);
  for (const s of navety) chasti.push(`молва лгала: ${s.iskazhenie!.detal}`);
  const text = `${kto}: ${chasti.join("; ") || "скрывать нечего"}`, koren = korni[0];
  const rn = zapisat(m, {
    chto: { rod: "bez_kartochki", vid: "raskrytie" }, text: `раскрыто — ${text}`, kto: { "раскрыт": [o] }, reshal: { kto: "nikto" }, vidimost: "na_vidu",
    izZa: [...new Set([izZa, ...(koren ? [koren] : [])])].filter((x) => x > 1).slice(0, 3), metki: ["раскрыто", "узнали"], izmenilos: [{ stroka: 23, text: `раскрыто — ${text}` }],
  });
  m.zapisi.raskryto = [...new Set([...m.zapisi.raskryto, rn, ...svoi.map((z) => z.n)])];
  // следы этой причины раскрыты: искажение видно; навет возвращается к тому, о ком дело на самом деле
  for (const s of vse) {
    const eyo = (!!s.nit && s.nit.u === o && imena.has(s.nit.nit)) || svoi.some((z) => z.n === s.zapis) || navety.includes(s);
    if (!eyo) continue;
    s.raskryt = true;
    if (s.iskazhenie?.nastoyashchiy) s.o = s.iskazhenie.nastoyashchiy;
  }
  m.zapisi.dogadki = m.zapisi.dogadki.filter((d) => !!d.zaKem || !d.sledy.some((id) => sledPoNomeru(m, id).raskryt));
  // скрытые черты, что стоят за нитью, открыты; человека Сенешаль теперь знает хорошо (15.1)
  const z = zapisO(m, o), p = chelovek(m, o);
  if (p.natura) for (const t of p.natura.traits) if (traitVis(t) === "skrytaya" && t.threads?.some((x) => imena.has(x.nit)) && !z.otkryto.includes(t.name)) z.otkryto.push(t.name);
  if (niti.length || svoi.length) z.znakomstvo = "znaet_khorosho";
  // ссылка наружу — новой догадкой: держатель из людей силы или лиц лиха, чужие записи цепочки
  for (const n of niti) {
    const derzhit = n.derzhit ? chelovek(m, n.derzhit) : undefined;
    if (derzhit && zhiv(derzhit) && (derzhit.sila || m.likho.litsa.some((l) => l.kto === derzhit.id))) zaKemTo(m, derzhit.id, rn);
  }
  const chuzhaya = tsep.find((x) => !svoi.includes(x) && Object.values(x.kto).flat().some((id) => id !== o && id !== m.seneschal.kto));
  if (chuzhaya) zaKemTo(m, Object.values(chuzhaya.kto).flat().find((id) => id !== o && id !== m.seneschal.kto)!, rn);
  return { zapis: rn, text };
}

// ---------- пометка «проверить» и дело по следу (14, 16.3) ----------
// Что можно пометить: догадку о человеке и ясный след о нём — пока причина не раскрыта.
export function mozhnoProverit(m: Marka): { o: PersonId; pochemu: string }[] {
  const out = new Map<PersonId, string>();
  for (const d of m.zapisi.dogadki) if (d.o && zhiv(chelovek(m, d.o))) out.set(d.o, `догадка: ${d.text}`);
  const yasnyy = (s: Sled): boolean => !s.raskryt && neTusklee(s.yasnost, "yasno") && s.istochnik !== "doklad";
  for (const s of vZapisyakh(m)) if (s.o && s.o !== m.seneschal.kto && !out.has(s.o) && yasnyy(s) && zhiv(chelovek(m, s.o))) out.set(s.o, `ясный след: ${s.text}`);
  return [...out].map(([o, pochemu]) => ({ o, pochemu }));
}
// Пометить: это не действие, а заметка — она сработает при планировании: эпизод «По следу» там, где Сенешаль и этот человек, или дело на столе.
export function pometit(m: Marka, lyudi: PersonId[]): PersonId[] {
  const out: PersonId[] = [];
  for (const o of lyudi) {
    let est = false;
    for (const d of m.zapisi.dogadki) if (d.o === o) { d.proverit = true; est = true; }
    for (const x of m.zapisi.sledy) if (sledPoNomeru(m, x.sled).o === o && neTusklee(sledPoNomeru(m, x.sled).yasnost, "yasno")) { x.proverit = true; est = true; }
    if (est) out.push(o);
  }
  return out;
}
export const pomechennye = (m: Marka): PersonId[] => [...new Set([
  ...m.zapisi.dogadki.filter((d) => d.proverit && d.o).map((d) => d.o!), ...m.zapisi.sledy.filter((x) => x.proverit).map((x) => sledPoNomeru(m, x.sled).o).filter((x): x is PersonId => !!x),
])].filter((id) => zhiv(chelovek(m, id)));
export function snyatPometki(m: Marka, o: PersonId): void {
  for (const d of m.zapisi.dogadki) if (d.o === o) delete d.proverit;
  for (const x of m.zapisi.sledy) if (sledPoNomeru(m, x.sled).o === o) delete x.proverit;
}
const vEtomMesyatse = (m: Marka, card: string, kto: PersonId): boolean =>
  zaMesyats(m, m.vremya.god, m.vremya.mesyats).some((z) => z.chto.rod === "kartochka" && z.chto.card === card && Object.values(z.kto).flat().includes(kto));
// Карточка «По следу» о помеченном человеке: gde — где её поставить; не названо — где придётся. null — не легла: человека нет, записей о нём не осталось.
export function poSledu(m: Marka, o: PersonId, n: number, mesta?: DeckPlace[]): Sobytie | null {
  const r = postavit(m, cardById(KARTOCHKI_SLEDA.poSledu), new Rng(`${m.semya}/по следу/${o}/${seychas(m)}`), n, { ...(mesta ? { mesta } : {}), roli: { "тот, о ком след": [o] }, povtor: true });
  return "net" in r ? null : r.ev;
}
// Помеченные, о ком в этом месяце дела «По следу» ещё не было.
const naStole = (m: Marka, o: PersonId): boolean => m.stol.some((d) => d.otkuda === "sled" && Object.values(zapis(m, d.zapis).kto).flat().includes(o));
export const zhdutProverki = (m: Marka): PersonId[] => pomechennye(m).filter((o) => !vEtomMesyatse(m, KARTOCHKI_SLEDA.poSledu, o) && !naStole(m, o));

// ---------- эпизоды из следов (4.3, шаг 2; 6.2, пункт 4) ----------
// След, что лежит на месте или у здешних людей, сам становится эпизодом окна. «Свои уши» — когда Сенешаль занят делом в замке, а своему человеку есть что сказать:
// с шансом за отрезок, один эпизод — у кого следов больше. «По следу» — когда помеченный человек живёт там, где сейчас Сенешаль.
export function epizodyZnaniya(m: Marka, gde: GdeSeneshal, schyot: { n: number }): Sobytie[] {
  const out: Sobytie[] = [];
  if (gde.mesta.includes("zamok")) {
    // свой человек подходит раз в декаду: не выслушали — в эту декаду он больше не подойдёт
    const podkhodil = (kto: PersonId): boolean => zaMesyats(m, m.vremya.god, m.vremya.mesyats).some((z) => z.kogda.dekada === m.vremya.dekada && z.chto.rod === "kartochka"
      && z.chto.card === KARTOCHKI_SLEDA.ushi && Object.values(z.kto).flat().includes(kto));
    const svoi = m.ushi.filter((u) => ukhoNaSluzhbe(m, u) && uUkha(m, u.kto).length > 0 && !podkhodil(u.kto)).sort((a, b) => uUkha(m, b.kto).length - uUkha(m, a.kto).length);
    if (svoi.length && new Rng(`${m.semya}/свои уши/${seychas(m)}`).chance(B.marka.ushiEpizod)) {
      const r = postavit(m, cardById(KARTOCHKI_SLEDA.ushi), new Rng(`${m.semya}/свои уши/роль/${seychas(m)}`), schyot.n + 1, { mesta: ["zamok"], roli: { "свой человек": [svoi[0].kto] }, povtor: true });
      if (!("net" in r)) { r.ev.n = ++schyot.n; r.ev.ves = { v: 1, pochemu: ["у своего человека лежит след"] }; out.push(r.ev); }
    }
  }
  for (const o of zhdutProverki(m)) {
    const dom = chelovek(m, o).gde;
    if (!(gde.mesta as string[]).includes(dom)) continue;
    const ev = poSledu(m, o, schyot.n + 1, gde.mesta);
    if (ev) { ev.n = ++schyot.n; ev.ves = { v: 1, pochemu: ["пометка «проверить»"] }; out.push(ev); }
  }
  return out;
}

// ---------- поле исхода «знание» (svyazi.md, 13 и 16; koloda.md, 9.1) ----------
// Свой человек, которому велели присмотреть: совестливый за своими — челядью и воспитанниками замка — следить не станет (146, «исполнение»).
const zaSvoimi = (m: Marka, ukho: PersonId, za: PersonId): boolean => {
  const p = chelovek(m, za), svoy = p.gde === "zamok" && (CHELYAD.some((c) => c.name === p.sluzhba) || p.sluzhba === chelovek(m, ukho).sluzhba);
  return svoy && portretOf(m, ukho).holds.sovest >= 1;
};
// Вести сил «по последним вестям»: что говорят в ставке — шкалы словом, как есть сейчас (14, раздел «силы»).
function vestiSil(m: Marka): Peremena {
  const slova: string[] = [];
  for (const f of FORCES) for (const [scale, stupen] of Object.entries(m.sily[f.id].shkaly)) {
    m.zapisi.sily[scale] = { stupen, kogda: { ...m.vremya }, otkuda: "молва ставки" };
    slova.push(`${f.scales.find((x) => x.id === scale)?.name ?? scale} — «${stupen}»`);
  }
  return { stroka: 23, text: `по последним вестям: ${slova.join("; ")}` };
}
// Что стало известно. Решал игрок — след доходит до Сенешаля сразу, ясным; раскрытие открывает причину. Решал другой — узнал он: ясный след лежит у него
// и пойдёт в доклад — с его пристрастием; канал «доклад» назван — пришёл и сказал сам. «Может открыться» решает подход, а без него — жребий и поле «разговор» черт.
export function uznat(m: Marka, z: CardKnow, ctx: IskhodCtx, s: Ref): Peremena[] {
  const M = B.marka, igrok = ctx.reshal.kto === "igrok", sam = ctx.reshal.kto === "chelovek" ? ctx.reshal.id : undefined;
  const o = z.o ? ctx.roli[z.o]?.[0] : undefined, chto = sTekstom(m, z.chto, ctx.roli), lyudi = [...new Set(Object.values(ctx.roli).flat())];
  const nit = (): Sled["nit"] => {
    const n = o ? nitiOf(m, o).find((x) => x.nit === ctx.card.thread?.nit) ?? nitiOf(m, o).find((x) => x.idyot) : undefined;
    return n ? { u: n.u, nit: n.nit } : undefined;
  };
  const otkrylos = (): boolean => {
    if (!z.mozhet) return true;
    if (ctx.podkhod && ctx.podkhod.kto === o && ctx.podkhod.itog !== "obychno") return ctx.podkhod.itog === "rabotaet";
    const razgovor = o && chelovek(m, o).natura ? portretOf(m, o).traces.razgovor : 0;
    return ctx.rng.chance(M.znanieMozhet * Math.max(0, 1 + razgovor / 2));
  };
  const neOtkrylos = (): Peremena[] => {
    if (!(o && ctx.podkhod?.kto === o && ctx.podkhod.itog === "ne_deystvuet")) return [{ stroka: 23, text: "ничего не открылось" }];
    zapisO(m, o).zamknulsyaDo = cherezMesyatsev(m.vremya, M.zamknulsyaMesyatsev);
    return [{ stroka: 23, text: `${chelovek(m, o).imya} ${poRodu(m, o, "замкнулся", "замкнулась")}: следов о ${poRodu(m, o, "нём", "ней")} теперь меньше` }];
  };
  if (!igrok) {
    if (!sam || !otkrylos()) return [{ stroka: 23, text: `стало известно: ${chto}` }];
    const nositel = seatOf(m, sam) ? sam : m.sovet.find((x) => x.pomoshchniki.includes(sam))?.kto ?? sam;
    const sled = polozhit(m, { zapis: s, kanal: "doklad", yasnost: "yasno", text: chto, istochnik: "znanie", ...(o ? { o } : {}), nositel, lyudi, naverno: true, rovno: true, ...(nit() ? { nit: nit() } : {}) });
    if (z.kanal === "doklad" && vMarke(m)) { dostavit(m, sled, { otKogo: sam }); return [{ stroka: 23, text: `${ktoSlovo(m, sam)} ${poRodu(m, sam, "пришёл и сказал", "пришла и сказала")}: ${chto}` }]; }
    return [{ stroka: 22, text: `${ktoSlovo(m, sam)} знает: ${chto} — понесёт в доклад` }];
  }
  if (z.kak === "raskrytie") {
    if (!o) return [{ stroka: 23, text: `раскрывать некого: ${chto}` }];
    if (!otkrylos()) return neOtkrylos();
    const r = raskryt(m, o, s, ctx.card.thread?.nit);
    if (z.naruzhu) zaKemTo(m, o, s);
    return [{ stroka: 23, text: r ? `раскрыто — ${r.text}` : `${chelovek(m, o).imya}: скрывать нечего` }];
  }
  // свой человек говорит: что видел сам — ясно, что слышал от других — смутно; велели присмотреть — месяц смотрит за тем, о ком принёс след
  const ukho = ctx.roli["свой человек"]?.[0];
  if (z.kanal === "ushi" && !z.o && ukho) {
    const sledy = uUkha(m, ukho).map((x) => dostavit(m, x, { otKogo: ukho })), u = m.ushi.find((x) => x.kto === ukho), za = sledy.map((x) => x.o).find((x) => !!x && x !== ukho);
    const out: Peremena[] = [{ stroka: 23, text: sledy.length ? `${chelovek(m, ukho).imya} ${poRodu(m, ukho, "рассказал", "рассказала")}: следов — ${sledy.length}` : `${chelovek(m, ukho).imya}: сказать нечего` }];
    if (z.prismotr && u && za) {
      if (zaSvoimi(m, ukho, za)) out.push({ stroka: 13, text: `${chelovek(m, ukho).imya} за своими следить не ${poRodu(m, ukho, "стал", "стала")}: совесть не велит` });
      else { u.smotrit = { za, do: cherezMesyatsev(m.vremya, M.prismotrMesyatsev), s }; out.push({ stroka: 13, text: `${chelovek(m, ukho).imya} присматривает за ${imyaV(m, za, "t")}` }); }
    }
    return out;
  }
  // молва места — самое свежее, со всеми искажениями (148: не больше marka.posidetSledovDo следов); из ставки и с дороги — ещё и вести сил
  if (z.kanal === "molva" && !z.o) {
    const mesta: MolvaMesto[] = [...m.seneschal.mesta, ...(vMarke(m) ? [] : [m.seneschal.gde, "stavka" as const])];
    const sledy = uslyshat(m, ctx.rng, mesta, { posidel: true, sdvig: z.yasnee ? 1 : 0 });
    return [{ stroka: 23, text: sledy.length ? `молва дошла: следов — ${sledy.length}` : "молвы здесь нет" }, ...(z.naruzhu ? [vestiSil(m)] : [])];
  }
  if (z.proyasnyaet && o) {
    const sledy = vZapisyakh(m).filter((x) => x.o === o && !neTusklee(x.yasnost, "yasno"));
    for (const x of sledy) x.yasnost = sdvinutYasnost(x.yasnost, 2);
    zapis(m, s).metki.push("узнали");
    return [{ stroka: 23, text: `следы о ${imyaV(m, o, "p")} стали ясными: ${sledy.length}; ${poRodu(m, o, "он", "она")} знает, что под подозрением` }];
  }
  if (!otkrylos()) return neOtkrylos();
  const svoy = z.kanal === "ushi" ? m.ushi.find((u) => ukhoNaSluzhbe(m, u))?.kto : undefined;
  const sled = polozhit(m, {
    zapis: s, kanal: z.kanal === "ushi" && !svoy ? "prisutstvie" : z.kanal ?? "prisutstvie", yasnost: "yasno", text: chto, istochnik: "znanie", ...(o ? { o } : {}), mesto: m.seneschal.gde, lyudi,
    naverno: true, rovno: true, ...(svoy ? { nositel: svoy } : {}), ...(nit() ? { nit: nit() } : {}),
  });
  if (sled.pogas) { delete sled.pogas; delete sled.pochemu; delete sled.konets; }
  dostavit(m, sled);
  if (z.naruzhu && o) zaKemTo(m, o, s, sled.id);
  return [{ stroka: 23, text: `стало известно: ${chto}` }];
}
const vMarke = (m: Marka): boolean => m.seneschal.gde in m.mesta;
// Крючок (145, «Знать и молчать»; niti.md, 1.7): нить человека, о которой Сенешаль знает, засыпает — он служит из страха.
export function kryuchok(m: Marka, o: PersonId): Peremena | null {
  const izvestnye = vZapisyakh(m).filter((s) => s.o === o && s.nit).map((s) => s.nit!.nit), n = nitiOf(m, o).find((x) => x.idyot && izvestnye.includes(x.nit)) ?? nitiOf(m, o).find((x) => x.idyot);
  if (!n) return null;
  n.idyot = false; n.kryuchok = true;
  if (!n.znayut.includes(m.seneschal.kto)) n.znayut.push(m.seneschal.kto);
  return { stroka: 20, text: `нить «${nitName(n.nit)}» у ${imyaV(m, o, "r")} спит: крючок` };
}

// ---------- предвестие (19.1): только счёт ----------
// Удар по испытанию или по Сенешалю — по полям исхода: двор ушёл, жетон испытания сорван или под угрозой, острог или храм вниз; слово слабеет, подозрение палаты растёт.
export const UDAR_PO_ISPYTANIYU = "удар по испытанию", UDAR_PO_SENESHALYU = "удар по Сенешалю";
export function udar(o: OutcomeFields): string | undefined {
  const zheton = o.zhetonHod && ZHETONY_ISPYTANIYA.includes(DECK_TOKENS[o.zhetonHod.zheton] as TokenId) ? o.zhetonHod.chto : undefined;
  const mesto = (o.mesto && MESTA_ISPYTANIYA.includes(o.mesto.mesto) ? o.mesto.v : 0) + (o.ukrytie?.derevnya === "zamok" ? o.ukrytie.v : 0);
  if ((o.dvory ?? 0) < 0 || zheton === "sorvan" || zheton === "ugroza" || mesto < 0 || (o.kon?.v ?? 0) < 0) return UDAR_PO_ISPYTANIYU;
  return o.slovo === -1 || o.shkala?.some((x) => (x.scale === "podozrenie" && x.v > 0) || (x.scale === "raspolozhenie" && x.v < 0)) ? UDAR_PO_SENESHALYU : undefined;
}
// Род удара (И38а; ответ автора по И38, 2). «Случай» — жребий без причины в людях: карточка из списка UDAR_SLUCHAY или её отложенный исход; предвестие ему
// не нужно. «Счёт» — удар записью жетона: срок вышел, а на уплату или к смотру не хватило; его предупреждение — помета жетона «впритык» или «под угрозой»,
// что была на виду раньше. «Люди и место» — всё прочее: здесь причина должна оставить след у носителя заранее.
export type RodUdara = "sluchay" | "schyot" | "lyudi";
export const RODY_UDARA: { id: RodUdara; name: string }[] = [{ id: "lyudi", name: "люди и место" }, { id: "schyot", name: "счёт" }, { id: "sluchay", name: "случай" }];
const VID_UKHOD = "dvor_ushyol", NIT_UKHODA: ThreadId = "uyti";
const kartochkaZapisi = (z: Zapis): string | undefined => (z.chto.rod === "kartochka" ? z.chto.card : undefined);
function rodUdara(m: Marka, z: Zapis, tsep: Zapis[]): RodUdara {
  if ((z.chto.rod === "bez_kartochki" && z.chto.vid === "zheton") || UDAR_SCHYOT[kartochkaZapisi(z) ?? ""]) return "schyot";
  const card = kartochkaZapisi(z) ?? (z.chto.rod === "bez_kartochki" && z.chto.vid === "otlozhennoe" ? tsep.map(kartochkaZapisi).find((x) => !!x) : undefined);
  return card && UDAR_SLUCHAY.includes(card) ? "sluchay" : "lyudi";
}
// Помета жетона, что была на виду раньше удара: «впритык» или «под угрозой» — своей записью жетона или строкой исхода карточки. Возвращает первую такую запись.
const POMETY = [" впритык", " под угрозой", " — впритык", " — под угрозой"];
function pometaZhetona(m: Marka, z: Zapis): Zapis | undefined {
  const chto = UDAR_SCHYOT[kartochkaZapisi(z) ?? ""] ?? z.metki[1], oNyom = (t?: string): boolean => !!t && POMETY.some((p) => t.includes(`жетон «${chto}»${p}`));
  return m.zhurnal.find((x) => x.n < z.n && schyotKogda(x.kogda) < schyotKogda(z.kogda) && x.vidimost === "na_vidu" && (oNyom(x.text) || x.izmenilos.some((y) => oNyom(y.text))));
}
// Какая доля ударов месяца пришла после хотя бы одного дошедшего следа причины: следа записи из цепочки «из-за чего» или нити человека из дела.
// У каждого удара — род; lyog — след причины лёг у носителя раньше удара (дошёл ли — другой вопрос); sled — дошёл до Сенешаля раньше удара;
// sam — удар есть решение самого Сенешаля: карточка была перед ним. У «счёта» — pometa: помета жетона была на виду раньше, и за сколько месяцев до удара.
// Молва о решении Сенешаля следом причины не считается: ему её не доставляют.
// prosil — с тем же делом человек сам приходил к Сенешалю («Просит»): предупреждён в лицо, следа не нужно.
// naVidu — причина сама была на виду раньше удара: запись цепочки, видная всем, — погода и натиск в заставке месяца, недород, беда.
export interface StrokaPredvestiya { zapis: Ref; chto: string; rod: RodUdara; prichin: number; lyog?: number; sled?: number; sam?: true; prosil?: true; naVidu?: true; pometa?: { zaMesyatsev: number } }
export interface Predvestie { udarov: number; sPrichinoy: number; posleSleda: number; stroki: StrokaPredvestiya[] }
export function predvestie(m: Marka, god: number, mesyats: number): Predvestie {
  const stroki = zaMesyats(m, god, mesyats).filter((z) => z.metki.includes(UDAR_PO_ISPYTANIYU) || z.metki.includes(UDAR_PO_SENESHALYU)).map((z): StrokaPredvestiya => {
    const tsep = tsepochka(m, z.n).filter((x) => x.n !== z.n && x.n > 1), prichiny = tsep.map((x) => x.n), lyudi = Object.values(z.kto).flat(), rod = rodUdara(m, z, tsep);
    // причина без записи журнала — нить из предыстории: карточка удара — её ступень
    // двор ушёл без карточки — развязка нити «уйти» его главы
    const nit = z.chto.rod === "kartochka" ? cardById(z.chto.card).thread?.nit : z.chto.rod === "bez_kartochki" && z.chto.vid === VID_UKHOD ? NIT_UKHODA : undefined, sNityu = !!nit && m.niti.some((n) => lyudi.includes(n.u) && n.nit === nit);
    // след о нити человека лежит на общей записи слоя (сводка дворов месяца — «собирается уйти»): он о причине, только если нить — человека из дела
    const oZapisi = (s: Sled): boolean => prichiny.includes(s.zapis) && (!s.nit || !lyudi.length || lyudi.includes(s.nit.u));
    const oPrichine = (s: Sled): boolean => s.istochnik !== "reshenie" && schyotKogda(s.kogda) < schyotKogda(z.kogda) && (oZapisi(s) || (!!s.nit && lyudi.includes(s.nit.u) && s.nit.nit === nit));
    const lyog = m.sledy.find((s) => oPrichine(s) && (!!s.nositel.kto || !!s.nositel.mesto));
    const sled = m.sledy.find((s) => !!s.doshyol && schyotKogda(s.doshyol) < schyotKogda(z.kogda) && (oZapisi(s) || (!!s.nit && lyudi.includes(s.nit.u) && s.nit.nit === nit)));
    // с тем же человек сам приходил к Сенешалю: «Просит» была перед ним раньше удара
    const prosil = !!nit && m.zhurnal.some((x) => x.n < z.n && kartochkaZapisi(x) === PROSIT_KARTOCHKA && x.reshal.kto === "igrok" && !!x.kto["проситель"]?.some((id) => m.niti.some((n) => n.u === id && n.nit === nit && lyudi.includes(id))));
    const sam = z.reshal.kto === "igrok" || (z.chto.rod === "bez_kartochki" && z.chto.vid === "otlozhennoe" && z.izZa.length > 0 && zapis(m, z.izZa[0]).reshal.kto === "igrok");
    const pometa = rod === "schyot" ? pometaZhetona(m, z) : undefined;
    // заставку месяца читают раньше, чем месяц идёт: она «раньше» и для первого отрезка
    const naVidu = tsep.some((x) => x.vidimost === "na_vidu" && (schyotKogda(x.kogda) < schyotKogda(z.kogda) || (x.chto.rod === "bez_kartochki" && x.chto.vid === "styk_mesyatsev")));
    return {
      zapis: z.n, chto: z.metki.includes(UDAR_PO_ISPYTANIYU) ? UDAR_PO_ISPYTANIYU : UDAR_PO_SENESHALYU, rod, prichin: prichiny.length + (sNityu ? 1 : 0),
      ...(lyog ? { lyog: lyog.id } : {}), ...(sled ? { sled: sled.id } : {}), ...(sam ? { sam: true as const } : {}), ...(prosil ? { prosil: true as const } : {}), ...(naVidu ? { naVidu: true as const } : {}),
      ...(pometa ? { pometa: { zaMesyatsev: (z.kogda.god - pometa.kogda.god) * MESYATSEV + z.kogda.mesyats - pometa.kogda.mesyats } } : {}),
    };
  });
  return { udarov: stroki.length, sPrichinoy: stroki.filter((x) => x.prichin > 0).length, posleSleda: stroki.filter((x) => x.sled !== undefined || x.prosil).length, stroki };
}
