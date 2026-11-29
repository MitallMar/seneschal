// Мир — погода месяца и вести на стыке месяцев (задача И37г1; замысел — docs/design/svyazi.md, 4.1, пункт 2; строка описи 27; srez.md, раздел 29).
// По мыслям генератора мира прототипа (src/sim/world/): погода года решает урожай, беда стоит передышки, весть держится несколько месяцев и уходит.
// Погода месяца — одна, по поре; её слова — ключ повода: условие карточки «первый лёд» или «мороз» находит именно её. Данные — src/data/marka/potoki.ts.
import { GOD, NOV, type Pora } from "../../data/marka/calendar";
import { POGODA, SKHOD_PORA, VESTI, type Chasto, type Pogoda, type Vest } from "../../data/marka/potoki";
import { BALANCE as B } from "../balance";
import type { Rng } from "../rng";
import { DEKAD, MESYATSEV, OTREZKOV, cherezMesyatsev, schyotKogda, type Fakt, type Kogda, type Marka } from "./state";
import { poraSeychas } from "./derive";

type Peremena = { stroka: number; text: string };
const pervyyMesyats = (pora: Pora): number => GOD.indexOf(pora) + 1, posledniyMesyats = (pora: Pora): number => GOD.lastIndexOf(pora) + 1;
const konetsMesyatsa = (k: Kogda): Kogda => ({ god: k.god, mesyats: k.mesyats, dekada: DEKAD, otrezok: OTREZKOV });
const mesyatsevMezhdu = (a: Kogda, b: Kogda): number => (b.god - a.god) * MESYATSEV + b.mesyats - a.mesyats;
const VES: Record<Chasto, "pogodaObychno" | "pogodaByvaet" | "pogodaRedko"> = { obychno: "pogodaObychno", byvaet: "pogodaByvaet", redko: "pogodaRedko" };
// Выбор по весам: вес — целое число из ручек.
function poVesam<T>(rng: Rng, list: T[], ves: (x: T) => number): T | undefined {
  const vsego = list.reduce((a, x) => a + Math.max(0, ves(x)), 0);
  let r = rng.next() * vsego;
  for (const x of list) { r -= Math.max(0, ves(x)); if (r < 0) return x; }
  return list.at(-1);
}
// Погода нынешнего месяца — запись данных по словам факта.
export const pogodaSeychas = (m: Marka): Pogoda | undefined => POGODA.find((p) => m.mir.pogoda.some((f) => f.text === p.text));
// Когда хлеб с пашни ложится в запас: первый месяц жатвы — к нему погода года решает урожай.
export const MESYATS_NOVI = pervyyMesyats(NOV);

// Стык месяцев: что ушло, какая погода встала, какие дни и вести пришли. Возвращает строки заставки.
export function stykMira(m: Marka, rng: Rng): Peremena[] {
  const mir = m.mir, seychas = schyotKogda(m.vremya), pora = poraSeychas(m), mesyats = m.vremya.mesyats, out: Peremena[] = [];
  const zhivo = (f: Fakt): boolean => !f.do || schyotKogda(f.do) >= seychas;
  mir.vesti = mir.vesti.filter(zhivo); mir.ukazy = mir.ukazy.filter(zhivo); mir.bedy = mir.bedy.filter(zhivo);
  mir.dni = mir.dni.filter((d) => d.kogda.god === m.vremya.god && d.kogda.mesyats === mesyats);
  // новый год — счёт урожая с нуля; покос прошлого лета забыт
  if (mesyats === 1) { mir.schyotUrozhaya = 0; delete mir.pokos; }
  // погода месяца: по поре, а у поры из двух месяцев — и по месяцу
  const mozhet = POGODA.filter((p) => p.pora === pora && (!p.mesyats || mesyats === (p.mesyats === "pervyy" ? pervyyMesyats(pora) : posledniyMesyats(pora))));
  const pogoda = poVesam(rng.fork("погода"), mozhet, (p) => B.marka[VES[p.chasto]]);
  mir.pogoda = pogoda ? [{ text: pogoda.text, kogda: { ...m.vremya }, do: konetsMesyatsa(m.vremya) }] : [];
  if (pogoda) {
    // хлеб — до жатвы: что погода сделала с полем; сено — погода первого месяца межени, когда косят
    if (pogoda.khleb && mesyats <= MESYATS_NOVI) mir.schyotUrozhaya = (mir.schyotUrozhaya ?? 0) + pogoda.khleb;
    if (pogoda.seno && mesyats === pervyyMesyats("mezhen")) mir.pokos = pogoda.seno;
    out.push({ stroka: 27, text: `Погода: ${pogoda.text}.` });
  }
  // дни, когда люди в сборе, по календарю: сход на осеннем торгу — в обеих деревнях
  if (pora === SKHOD_PORA && mesyats === pervyyMesyats(pora)) mir.dni.push({ chto: "skhod", kogda: { ...m.vremya } });
  const vest = novayaVest(m, rng.fork("вести"));
  if (vest) out.push({ stroka: 27, text: `${vest.rod === "ukaz" ? "Указ" : "Вести"}: ${vest.text}.` });
  const idut = [...mir.vesti, ...mir.ukazy].filter((f) => f.text !== vest?.text && f.text);
  if (idut.length) out.push({ stroka: 27, text: `Всё ещё говорят: ${idut.map((f) => f.text).join("; ")}.` });
  return out;
}
// Новая весть: жребий раз в месяц; та же весть — не раньше срока повтора; после худой — передышка.
function novayaVest(m: Marka, rng: Rng): Vest | undefined {
  const M = B.marka, mir = m.mir, pora = poraSeychas(m);
  if (!rng.chance(M.vestShans)) return undefined;
  const peredyshka = !!mir.peredyshkaDo && schyotKogda(mir.peredyshkaDo) > schyotKogda(m.vremya), idut = new Set([...mir.vesti, ...mir.ukazy].map((f) => f.text));
  const mozhet = VESTI.filter((v) => (v.pory === "vsegda" || v.pory.includes(pora)) && !idut.has(v.text) && !(v.khudaya && peredyshka)
    && (!mir.vestiByli?.[v.id] || mesyatsevMezhdu(mir.vestiByli[v.id], m.vremya) >= M.vestPovtorMesyatsev));
  if (!mozhet.length) return undefined;
  const vest = rng.pick(mozhet), fakt: Fakt = { text: vest.text, kogda: { ...m.vremya }, do: konetsMesyatsa(cherezMesyatsev(m.vremya, M.vestMesyatsev - 1)) };
  (vest.rod === "ukaz" ? mir.ukazy : mir.vesti).push(fakt);
  (mir.vestiByli ??= {})[vest.id] = { ...m.vremya };
  if (vest.khudaya) mir.peredyshkaDo = cherezMesyatsev({ ...m.vremya, dekada: 1, otrezok: 1 }, M.vestPeredyshka + 1);
  return vest;
}
// Урожай года решается к жатве: счёт погоды в плюсе — добрый, в минусе — худой, иначе обычный. Держится до следующей жатвы.
export function reshitUrozhay(m: Marka): Peremena | null {
  const schyot = m.mir.schyotUrozhaya ?? 0;
  if (schyot > 0) m.mir.urozhay = "dobryy"; else if (schyot < 0) m.mir.urozhay = "khudoy"; else delete m.mir.urozhay;
  return m.mir.urozhay ? { stroka: 27, text: m.mir.urozhay === "dobryy" ? "урожай года — добрый" : "урожай года — худой: недород" } : null;
}
