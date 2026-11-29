// Обмен со встречным требованием (задача И37в; замысел — docs/design/svyazi.md, раздел 34, решено 28.11.2026): попросил у стороны — она кладёт встречное на дорожку.
// Вне карточек обмен идёт ядром дел у сторон: «Объезд деревни» — с деревней объезда, «К соседям» — с соседями по Талице. Просить можно сена или хлеба в долг.
// Размер встречного — по доверию: заодно — меньше взятого, ладят — вровень, терпят — больше; косятся — не дают. Без встречного — за авторитет;
// при «заодно» — даром, но доверие тает: шаг мелкого счёта вниз (И37в2; ответ автора на вопрос И37в, 7).
import type { DealId } from "../../data/deck";
import { TRUST_STEPS, type SideId, type Trust } from "../../data/marka/sides";
import { tokenDef, type TokenId } from "../../data/marka/tokens";
import { GOD, type Pora } from "../../data/marka/calendar";
import { BALANCE as B } from "../balance";
import type { Marka, PlanDela, Ref, Zheton } from "./state";
import { zapisat } from "./journal";
import { SIDE_NAMES, doverie as doverieHod } from "./storony";
import { potratit } from "./avtoritet";

export type ObmenChto = "seno" | "khleb";
export const OBMEN_CHTO: Record<ObmenChto, { name: string; mera: string }> = { seno: { name: "сено", mera: "воз." }, khleb: { name: "хлеб", mera: "пуд." } };
// skolko — сколько сторона даёт; vstrechnoe — сколько вернуть; bezVstrechnogo — цена в авторитете, если взять без встречного.
export interface ObmenVopros { storona: SideId; doverie: Trust; skolko: number; vstrechnoe: number; bezVstrechnogo: number }
export interface ObmenOtvet { chto: ObmenChto; bezVstrechnogo?: boolean }
// С кем говорит Сенешаль в этом деле: у объезда — с деревней объезда, у соседей — с соседями. В других делах ядра обмена нет.
export function storonaDela(p: Pick<PlanDela, "delo" | "mesto">): SideId | undefined {
  const delo: DealId = p.delo;
  if (delo === "obezd_derevni") return p.mesto === "verkhnyaya" ? "verkhnyaya" : "nizhnyaya";
  return delo === "k_sosedyam" ? "sosedi" : undefined;
}
// О чём можно просить: null — стороны нет или она косится: не дают и за авторитет.
export function obmenVopros(m: Marka, storona: SideId): ObmenVopros | null {
  const doverie = m.storony[storona], M = B.marka;
  if (!doverie || doverie === "kosyatsya") return null;
  const dolya = doverie === "zaodno" ? M.obmenZaodno : doverie === "terpyat" ? M.obmenTerpyat : 1;
  return { storona, doverie, skolko: M.obmenVozov, vstrechnoe: Math.round(M.obmenVozov * dolya), bezVstrechnogo: doverie === "zaodno" ? 0 : doverie === "terpyat" ? M.obmenBezTerpyat : M.obmenBezLadyat };
}
// Что сторона кладёт встречным: деревня — долг к осени, тем же добром; соседи — подмогу на покосе.
const VSTRECHNOE: Partial<Record<SideId, TokenId>> = { nizhnyaya: "dolg_derevne", verkhnyaya: "dolg_derevne", sosedi: "podmoga_sosedu" };
// Обмен состоялся: запас растёт; встречное — жетон на дорожку, а без встречного — трата авторитета. Авторитета нет — сторона не даёт: null.
export function obmenyat(m: Marka, v: ObmenVopros, otvet: ObmenOtvet): Ref | null {
  const chto = OBMEN_CHTO[otvet.chto], kto = SIDE_NAMES[v.storona], doverie = TRUST_STEPS.find((x) => x.id === v.doverie)!.name;
  const n = zapisat(m, {
    chto: { rod: "bez_kartochki", vid: "obmen" }, text: `обмен: ${kto} (${doverie}) — ${chto.name} в долг, ${v.skolko} ${chto.mera}`, reshal: { kto: "igrok" }, vidimost: "na_vidu",
    gde: m.seneschal.gde, metki: ["обмен", v.storona],
  }), per = m.zhurnal.at(-1)!.izmenilos;
  if (otvet.bezVstrechnogo) {
    const tsena = potratit(m, v.bezVstrechnogo, `просьба без встречного — ${kto}`, n);
    if (!tsena.khvatilo) { m.zhurnal.pop(); return null; }
    // «заодно» — даром: цена меняет вид — каждая такая просьба — шаг мелкого счёта доверия вниз
    const taet = v.bezVstrechnogo <= 0 ? doverieHod(m, v.storona, -1) : null;
    per.push(taet ? { stroka: 14, text: `без встречного, по-свойски — ${kto}: ${taet}` } : tsena);
    m.zhurnal.at(-1)!.metki.push("без встречного");
  } else {
    const vid = VSTRECHNOE[v.storona] ?? "dolg_derevne", def = tokenDef(vid), dolg = vid === "dolg_derevne", pora: Pora = dolg ? "torg" : "mezhen";
    // пора срока в этом году уже прошла — срок на будущий год
    const god = GOD.lastIndexOf(pora) + 1 >= m.vremya.mesyats ? m.vremya.god : m.vremya.god + 1;
    const z: Zheton = {
      id: ++m.schyot.zhetony, vid, chto: def.name, komu: { storona: v.storona }, polozhil: "igrok", slovo: def.slovo, zakryt: def.zakryt, sryv: def.sryv, sostoyanie: "lezhit", otkuda: n,
      srok: { god, pora, ...(def.srokKak ? { kak: def.srokKak } : {}) }, ...(dolg ? { nado: { [otvet.chto]: v.vstrechnoe } } : {}),
    };
    m.zhetony.push(z);
    per.push({ stroka: 18, text: `встречное: жетон «${def.name}» — ${dolg ? `вернуть ${v.vstrechnoe} ${chto.mera} к торгу` : "руки на покос в межень"}` });
  }
  m.khozyaystvo[otvet.chto] += v.skolko;
  per.push({ stroka: 26, text: `${chto.name}: +${v.skolko} ${chto.mera}` });
  return n;
}
