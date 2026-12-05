// Кромка — строка описи 17 (задача И37г2; замысел — docs/design/svyazi.md, раздел 43; koncept-3.md, 7; srez.md, раздел 39).
// Натиск — одно слово на марку: на стыке месяцев он идёт на шаг к своей ступени — по поре, приливу и тому, что держит кромку: ямы, огни, дозор, ловчий, головы.
// Набег — событие по натиску против укрытия деревни: без карточки — строкой «зверь задрал корову у тына»; карточками — 17 и 162, их тянет сборщик по натиску.
// Книга головных — запись журнала на каждую голову и долг казны; тын деревни гниёт, как место. Числа — ручки раздела marka.
import type { DeckCard, DeckPlace } from "../../data/deck";
import { STATE_WORDS } from "../../data/conditions";
import { GOD, STRADA } from "../../data/marka/calendar";
import { DEREVNI, DEREVNYA_NAMES, type Derevnya } from "../../data/marka/people";
import { MESTA_ISPYTANIYA, WORKS } from "../../data/marka/places";
import {
  GOLOVA_KARTOCHKI, KROMKA_VYSHKA, KROMKA_YAMY, MESHOK_ZVEREY, NABEG_SLOVA, NATISK_SEZON, SLAVA_POVODY, ZASHCHITY, ZVERI, ZVER_BYOT, type Zashchita,
} from "../../data/marka/davleniya";
import { BALANCE as B } from "../balance";
import type { Rng } from "../rng";
import { clamp } from "../util";
import { DOSTATOK_NAMES, chelovek, cherezMesyatsev, schyotKogda, seat, zdes, zhiv, type Dostatok, type Dvor, type Marka, type Person, type PersonId, type Ref } from "./state";
import { bylo, zapis, zapisat } from "./journal";
import { gdeStoit, poraSeychas, rukiZanyato, zhilyeDvory } from "./derive";
import { pocherk } from "./dokhod";
import { sdvinutStupen } from "./mesta";
import { sledMesta } from "./sledy";
import { slavaHod } from "./storony";
import { ubyl } from "./newcomers";
import { UDAR_PO_ISPYTANIYU } from "./znanie";
import { imyaV, ktoSlovo } from "./events";

type Peremena = { stroka: number; text: string };
export const VID_NABEG = "nabeg", VID_GOLOVA = "golova", VID_TYN = "tyn", VID_ZVER = "zver_byot", METKA_NABEG = "набег", METKA_SKOT = "скот порван";
const natiskSlovo = (n: number): string => STATE_WORDS.natisk[clamp(n, 0, STATE_WORDS.natisk.length - 1)];
const pervyy = (m: Marka): boolean => m.vremya.mesyats === GOD.indexOf(poraSeychas(m)) + 1, posledniy = (m: Marka): boolean => m.vremya.mesyats === GOD.lastIndexOf(poraSeychas(m)) + 1;

// ---------- что держит кромку (43.1) ----------
const naKromke = (m: Marka, chto: string): boolean => m.mesta.kromka.novoe.includes(chto);
// Дозор: десятник на месте, служилых дома и не занятых — не меньше ручки; служилые не «косятся» (35.1: дозор дырявый).
export function dozorEst(m: Marka): boolean {
  const desyatnik = seat(m, "desyatnik")?.kto, sluzhilykh = zdes(m).filter((p) => p.sluzhba === "служилый" && p.zdorovye.state === "ok" && !p.slyogDo).length - rukiZanyato(m, "sluzhilye");
  if (!desyatnik || !zhiv(chelovek(m, desyatnik)) || chelovek(m, desyatnik).slyogDo) return false;
  return sluzhilykh >= B.marka.dozorSluzhilykh && m.storony.sluzhilye !== "kosyatsya";
}
export function lovchiyNaKromke(m: Marka): PersonId | undefined {
  const kto = seat(m, "lovchiy")?.kto;
  return kto && zhiv(chelovek(m, kto)) && !chelovek(m, kto).slyogDo ? kto : undefined;
}
// Что из пяти защит есть сейчас. Головы — битый зверь за последний месяц.
export function zashchity(m: Marka): { id: Zashchita; est: boolean }[] {
  const est: Record<Zashchita, boolean> = {
    yamy: naKromke(m, KROMKA_YAMY), ogni: naKromke(m, KROMKA_VYSHKA), dozor: dozorEst(m), lovchiy: !!lovchiyNaKromke(m),
    golovy: bylo(m, { vid: VID_GOLOVA, posle: cherezMesyatsev(m.vremya, -1) }),
  };
  return ZASHCHITY.map((z) => ({ id: z.id, est: est[z.id] }));
}

// ---------- натиск (43.1) ----------
// К какой ступени натиск идёт сейчас и почему: пора — пик по первому снегу и под весну, спад летом; прилив — ступень за каждые marka.natiskPrilivLet лет;
// защита — много защит снимают ступень, мало — прибавляют.
// rastit и padaet — что тянет натиск вверх и вниз, словами: пора — в ту сторону, куда она тянет; прилив; чего у кромки нет и что есть.
export function tselNatiska(m: Marka): { tsel: number; rastit: string[]; padaet: string[]; pora: string } {
  const M = B.marka, pora = poraSeychas(m), z = zashchity(m), skolko = z.filter((x) => x.est).length;
  const sezon = NATISK_SEZON.find((s) => s.pora === pora && (!s.mesyats || (s.mesyats === "pervyy" ? pervyy(m) : posledniy(m))))!;
  const poPore = M.natiskObychno + (sezon.kak === "pik" ? M.natiskPik : sezon.kak === "spad" ? -M.natiskSpad : 0), priliv = Math.floor((m.vremya.god - 1) / M.natiskPrilivLet);
  const popravka = skolko >= M.natiskZashchitMnogo ? -1 : skolko <= M.natiskZashchitMalo ? 1 : 0;
  const rastit = [...(sezon.kak === "pik" ? [sezon.slovo] : []), ...(priliv > 0 ? ["прилив растёт"] : [])], padaet = sezon.kak === "spad" ? [sezon.slovo] : [];
  if (popravka < 0) padaet.push(...z.filter((x) => x.est).map((x) => ZASHCHITY.find((y) => y.id === x.id)!.est));
  if (popravka > 0) rastit.push(...z.filter((x) => !x.est && x.id !== "golovy").map((x) => ZASHCHITY.find((y) => y.id === x.id)!.net));
  return { tsel: clamp(poPore + priliv + popravka, 0, STATE_WORDS.natisk.length - 1), rastit, padaet, pora: sezon.slovo };
}
// Стык месяцев: натиск — на шаг к своей ступени; в первый месяц года тын деревень гниёт. s — запись стыка: на неё ложатся следы. Возвращает строки заставки.
export function stykKromki(m: Marka, rng: Rng, s: Ref): Peremena[] {
  const k = m.kromka, x = tselNatiska(m), bylo_ = k.natisk, out: Peremena[] = [];
  if (x.tsel !== bylo_) k.natisk = bylo_ + Math.sign(x.tsel - bylo_);
  const kuda = k.natisk > bylo_ ? "натиск растёт" : k.natisk < bylo_ ? "натиск падает" : "", pochemu = k.natisk > bylo_ ? x.rastit : x.padaet;
  out.push({ stroka: 17, text: `Кромка: ${kuda ? `${kuda} — ` : ""}«${natiskSlovo(k.natisk)}»${kuda ? `: ${(pochemu.length ? pochemu : [x.pora]).join("; ")}` : ""}.` });
  if (m.vremya.mesyats === 1) out.push(...tynGniyot(m, rng.fork("тын"), s));
  return out;
}
// Тын гниёт (43.2): раз в год, после зимы. Подгнивший, что не починили за год, падает: укрытия у деревни нет; ямы остаются на тропах и ждут нового тына.
// У старосты без огонька тын гниёт вернее, с огоньком — реже: те же ручки, что у недосмотра мест.
function tynGniyot(m: Marka, rng: Rng, s: Ref): Peremena[] {
  const M = B.marka, k = m.kromka, out: Peremena[] = [];
  for (const d of DEREVNI) {
    if (k.ukrytie[d] !== "tyn" && k.ukrytie[d] !== "tyn_i_yamy") { if (k.tynGniyot) k.tynGniyot = k.tynGniyot.filter((x) => x !== d); continue; }
    if (k.tynGniyot?.includes(d)) {
      k.ukrytie[d] = "net"; k.tynGniyot = k.tynGniyot.filter((x) => x !== d);
      sledMesta(m, d, "тын сгнил и лёг", s);
      out.push({ stroka: 17, text: `Тын у ${DEREVNYA_RODIT[d]} сгнил и лёг: укрытия нет.` });
      continue;
    }
    const kak = pocherk(m, seat(m, "starosta", d)?.kto, d).kak, shans = M.tynGniyotGod * (kak === "bez_ogonka" ? M.nedosmotrBez : kak === "s_ogonkom" ? M.nedosmotrSOgonkom : 1);
    if (!rng.fork(d).chance(shans)) continue;
    (k.tynGniyot ??= []).push(d);
    sledMesta(m, d, "тын подгнил", s);
    out.push({ stroka: 17, text: `Тын у ${DEREVNYA_RODIT[d]} подгнил: без починки не простоит и года.` });
  }
  if (k.tynGniyot && !k.tynGniyot.length) delete k.tynGniyot;
  return out;
}
export const DEREVNYA_RODIT: Record<Derevnya, string> = { nizhnyaya: "нижней деревни", verkhnyaya: "верхней деревни" };

// ---------- книга головных (43.4) ----------
// Голова: запись журнала — кто бил, какой зверь, где; головные — тому, кто бил. Казна платит сеном и солью или пишет в долг: долг казны зачтут в подать.
export function golova(m: Marka, kto: PersonId | undefined, gde: DeckPlace, rng: Rng, izZa?: Ref): Ref {
  const M = B.marka, vytyanut = rng.pick(MESHOK_ZVEREY), zver = ZVERI.find((z) => z.id === vytyanut)!, monet = M[zver.ruchka], vDolg = rng.chance(M.kaznaVDolg);
  if (vDolg) m.kromka.dolgKazny += monet;
  const bil = kto ? ktoSlovo(m, kto) : "служилые дозора", komu = kto ? "" : " — в общий котёл";
  const text = `голова в книгу головных: ${bil} — ${zver.name}; головные ${String(monet).replace(".", ",")} мон.${komu}: казна ${vDolg ? "записала в долг" : "отдала сеном и солью"}`;
  return zapisat(m, {
    chto: { rod: "bez_kartochki", vid: VID_GOLOVA }, text, ...(kto ? { kto: { "бил": [kto] } } : {}), reshal: { kto: "nikto" }, vidimost: "na_vidu", gde, metki: ["голова", zver.id],
    izZa: izZa && izZa > 1 ? [izZa] : [], izmenilos: [{ stroka: 17, text: vDolg ? `книга головных: ${zver.name} — долг казны ${String(m.kromka.dolgKazny).replace(".", ",")} мон.` : `книга головных: ${zver.name} — головные отданы` }],
  });
}
// Сколько голов в книге за год и всего — для сводки.
export const golovZaGod = (m: Marka, god: number): number => m.zhurnal.filter((z) => z.chto.rod === "bez_kartochki" && z.chto.vid === VID_GOLOVA && z.kogda.god === god).length;
// Карточка кромки дала голову: вариант, названный в данных, или вырытые ямы — «зверь в яме: голова в книгу головных, при любом варианте» (162).
export function golovaPoKartochke(m: Marka, card: DeckCard, variant: number, reshal: PersonId | undefined, gde: DeckPlace | undefined, s: Ref, rng: Rng): Ref | null {
  const def = GOLOVA_KARTOCHKI[card.id];
  if (!def || !(def.varianty.includes(variant) || (def.yamy && naKromke(m, KROMKA_YAMY)))) return null;
  return golova(m, reshal ?? lovchiyNaKromke(m), gde ?? "kromka", rng, s);
}

// ---------- набег (43.3) ----------
const UKRYTIE_NABEG: Record<Marka["kromka"]["ukrytie"][Derevnya], "nabegBezUkrytiya" | "nabegTynIYamy" | "nabegOstrog" | null> = {
  net: "nabegBezUkrytiya", tyn: null, tyn_i_yamy: "nabegTynIYamy", ostrog: "nabegOstrog",
};
const NATISK_NABEG = [null, "nabegUKromki", "nabegUSyol", "nabegStaya"] as const;
// Шанс набега на деревню за отрезок: натиск против укрытия; нижняя — дальше от кромки; зверь, сдвинутый к деревне исходом карточки, — чаще (43.3).
export function shansNabega(m: Marka, d: Derevnya): number {
  const M = B.marka, poNatisku = NATISK_NABEG[clamp(m.kromka.natisk, 0, NATISK_NABEG.length - 1)], ukr = UKRYTIE_NABEG[m.kromka.ukrytie[d]];
  if (!poNatisku) return 0;
  const sdvinut = m.kromka.zver.some((z) => z.derevnya === d && schyotKogda(z.do) > schyotKogda(m.vremya));
  return M[poNatisku] * (ukr ? M[ukr] : 1) * (d === "nizhnyaya" ? M.nabegNizhnyaya : 1) * (sdvinut ? M.nabegZverSdvinut : 1);
}
const DOSTATKI: Dostatok[] = ["krepkiy", "seredniy", "bednyy"];
// Достаток двора на ступень вниз; null — ниже некуда.
export function obednel(d: Dvor): string | null {
  const i = DOSTATKI.indexOf(d.dostatok);
  if (i >= DOSTATKI.length - 1) return null;
  d.dostatok = DOSTATKI[i + 1];
  return DOSTATOK_NAMES[d.dostatok];
}
// Набег на деревню: зверь в яме или отбит — голова в книгу; иначе скот порван у дворов на краю, без укрытия — у большего числа дворов, и бывает человек.
function nabeg(m: Marka, d: Derevnya, rng: Rng): Ref[] {
  const M = B.marka, ukr = m.kromka.ukrytie[d], yamy = naKromke(m, KROMKA_YAMY), lovchiy = lovchiyNaKromke(m), dozor = dozorEst(m), gde = DEREVNYA_NAMES[d];
  const zapisNabega = (text: string, metki: string[], kto: PersonId[] = []): Ref => zapisat(m, {
    chto: { rod: "bez_kartochki", vid: VID_NABEG }, text, reshal: { kto: "nikto" }, vidimost: "na_vidu", gde: d, metki: [METKA_NABEG, ...metki], ...(kto.length ? { kto: { "двор": kto } } : {}),
  });
  if (yamy && rng.chance(M.nabegYama)) {
    const n = zapisNabega(`набег: ${NABEG_SLOVA.yama} — ${gde}`, ["отбит"]);
    sledMesta(m, d, NABEG_SLOVA.yama, n);
    zapis(m, n).izmenilos.push({ stroka: 31, text: slavaHod(m, SLAVA_POVODY.otbili.storona, SLAVA_POVODY.otbili.v, SLAVA_POVODY.otbili.slovo) });
    return [n, golova(m, lovchiy, d, rng.fork("голова"), n)];
  }
  if ((dozor || lovchiy) && rng.chance(M.nabegOtbili * (ukr === "net" ? M.nabegOtbiliBezTyna : 1))) {
    const n = zapisNabega(`набег: ${NABEG_SLOVA.otbili} — ${gde}`, ["отбит"]);
    sledMesta(m, d, NABEG_SLOVA.otbili, n);
    return [n, golova(m, dozor ? undefined : lovchiy, d, rng.fork("голова"), n)];
  }
  // скот порван: сперва у дворов на краю
  const skolko = ukr === "net" ? M.nabegDvorovBezUkrytiya : M.nabegDvorov;
  const dvory = rng.shuffle(zhilyeDvory(m, d)).sort((a, b) => Number(gdeStoit(m, b) === "na_krayu") - Number(gdeStoit(m, a) === "na_krayu")).slice(0, skolko);
  const n = zapisNabega("", ["беда", "зверь", METKA_SKOT], dvory.map((x) => x.glava).filter((x): x is PersonId => !!x)), z = zapis(m, n);
  z.text = `набег: ${ukr === "net" ? NABEG_SLOVA.bezTyna : NABEG_SLOVA.skot} — ${gde}${dvory.length ? `: ${dvory.map((x) => (x.glava ? chelovek(m, x.glava).polnoe : "двор")).join(", ")}` : ""}`;
  for (const x of dvory) { const t = obednel(x), imya = x.glava ? imyaV(m, x.glava, "r") : x.id; z.izmenilos.push({ stroka: 4, text: t ? `двор ${imya}: достаток — ${t}` : `двор ${imya}: скот порван — беднее некуда` }); }
  // без укрытия зверь добирается и до людей: чаще рана, изредка смерть
  if (ukr === "net" && dvory.length && rng.chance(M.nabegChelovek)) {
    const vzroslyy = (p: Person): boolean => zhiv(p) && m.vremya.god - p.rodilsya >= M.rabotnikOt && !m.sovet.some((s) => s.kto === p.id);
    const lyudi = dvory[0].lyudi.map((id) => chelovek(m, id)).filter(vzroslyy), p = lyudi.length ? rng.pick(lyudi) : undefined;
    if (p && rng.chance(M.pogibIzredka)) { ubyl(m, p.id, "umer"); p.zdorovye.cause = "рана"; z.izmenilos.push({ stroka: 6, text: `${NABEG_SLOVA.chelovek}: ${p.polnoe} — ${p.zh ? "погибла" : "погиб"}` }); }
    else if (p) {
      p.zdorovye.log.push({ season: 0, age: m.vremya.god - p.rodilsya, kind: "wound", text: "набег" });
      z.izmenilos.push({ stroka: 6, text: `${NABEG_SLOVA.chelovek}: ${p.polnoe} — ${p.zh ? "ранена" : "ранен"}` });
    }
  }
  sledMesta(m, d, ukr === "net" ? NABEG_SLOVA.bezTyna : NABEG_SLOVA.skot, n);
  z.izmenilos.push({ stroka: 31, text: slavaHod(m, SLAVA_POVODY.nabeg.storona, SLAVA_POVODY.nabeg.v, SLAVA_POVODY.nabeg.slovo) });
  return [n];
}
// Отрезок: набег с кромки (4.3, шаг 1) — жребий на каждую деревню; не больше одного набега за отрезок.
export function nabegi(m: Marka, rng: Rng): Ref[] {
  for (const d of [...DEREVNI].reverse()) if (rng.fork(d).chance(shansNabega(m, d))) return nabeg(m, d, rng.fork(`${d}/исход`));
  return [];
}
// Двор недавно потерял скот в набеге: причина «зверь» у него тяжёлая, пока набег помнят.
export const nabegPomnyat = (m: Marka, glava: PersonId): boolean =>
  bylo(m, { vid: VID_NABEG, metka: METKA_SKOT, kto: glava, posle: cherezMesyatsev(m.vremya, -B.marka.nabegPomnyatMesyatsev) });

// ---------- конец месяца: голова месяца и угроза «зверь» ----------
// Пока зверь не тих, ловчий и дозор берут переродка — с шансом; при ямах — вернее. Зверь у сёл — разоряет то, что стоит у леса (39.2: борти).
export function kromkaVKontse(m: Marka, rng: Rng): Ref[] {
  const M = B.marka, out: Ref[] = [], lovchiy = lovchiyNaKromke(m), dozor = dozorEst(m);
  if (m.kromka.natisk >= 1 && (lovchiy || dozor) && rng.fork("голова месяца").chance(M.golovaMesyats * (naKromke(m, KROMKA_YAMY) ? M.golovaYamy : 1))) {
    out.push(golova(m, lovchiy, "kromka", rng.fork("голова")));
  }
  // борти живут, пока тепло: зимой разорять нечего
  if (m.kromka.natisk >= STATE_WORDS.natisk.indexOf("зверь у сёл") && STRADA.includes(poraSeychas(m))) {
    for (const x of ZVER_BYOT) {
      const mesto = m.mesta[x.mesto];
      if (mesto.stupen === "brosheno" || !WORKS.some((w) => w.mesto === x.mesto && (!!w.dayot.stupen || !!w.dayot.derzhit)) || !rng.fork(`зверь/${x.mesto}`).chance(M.ugrozaZver)) continue;
      const n = zapisat(m, {
        chto: { rod: "bez_kartochki", vid: VID_ZVER }, text: `беда: ${x.slovo}`, reshal: { kto: "nikto" }, vidimost: "na_vidu", gde: x.mesto,
        metki: ["беда", "зверь", ...(MESTA_ISPYTANIYA.includes(x.mesto) ? [UDAR_PO_ISPYTANIYU] : [])],
      }), t = sdvinutStupen(m, x.mesto, -1, n);
      if (t) zapis(m, n).izmenilos.push({ stroka: 3, text: t });
      out.push(n);
    }
  }
  return out;
}
