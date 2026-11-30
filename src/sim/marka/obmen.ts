// Обмен со встречным требованием (задача И37в; замысел — docs/design/svyazi.md, раздел 34, решено 28.11.2026): попросил у стороны — она кладёт встречное на дорожку.
// Вне карточек обмен идёт ядром дел у сторон: «Объезд деревни» — с деревней объезда, «К соседям» — с соседями по Талице. Просить можно сена или хлеба в долг.
// Размер встречного — по доверию: заодно — меньше взятого, ладят — вровень, терпят — больше; косятся — не дают. Без встречного — за авторитет;
// при «заодно» — даром, но доверие тает: шаг мелкого счёта вниз (И37в2; ответ автора на вопрос И37в, 7).
// Жрец союза (И37г1з; sily.md, 16): у соседей можно просить, чтобы жрец из Станового ездил к нам, — пока жреца в марке нет, а доверие соседей не ниже порога
// marka.zhretsSoyuzaDoverie. Встречное — жетон по желаниям соседей. Ездит, пока доверие держится: упало ниже порога — перестал, запись и след.
import type { DealId } from "../../data/deck";
import { TRUST_STEPS, type SideId, type Trust } from "../../data/marka/sides";
import { tokenDef, type TokenId } from "../../data/marka/tokens";
import { GOD, type Pora } from "../../data/marka/calendar";
import { BALANCE as B } from "../balance";
import { Rng } from "../rng";
import type { Marka, PlanDela, Ref, Zheton } from "./state";
import { zapisat } from "./journal";
import { SIDE_NAMES, doverie as doverieHod } from "./storony";
import { potratit } from "./avtoritet";
import { estZhrets } from "./derive";
import { sledMesta } from "./sledy";
import { UDAR_PO_ISPYTANIYU } from "./znanie";

export type ObmenDobro = "seno" | "khleb";
export type ObmenChto = ObmenDobro | "zhrets";
export const OBMEN_CHTO: Record<ObmenDobro, { name: string; mera: string }> = { seno: { name: "сено", mera: "воз." }, khleb: { name: "хлеб", mera: "пуд." } };
export const METKA_ZHRETS_SOYUZA = "жрец союза", VID_ZHRETS_PERESTAL = "zhrets_perestal";
// skolko — сколько сторона даёт; vstrechnoe — сколько вернуть; bezVstrechnogo — цена в авторитете, если взять без встречного.
// zhrets — у соседей можно просить жреца союза: каким жетоном они ответят.
export interface ObmenVopros { storona: SideId; doverie: Trust; skolko: number; vstrechnoe: number; bezVstrechnogo: number; zhrets?: { vstrechnoe: TokenId } }
export interface ObmenOtvet { chto: ObmenChto; bezVstrechnogo?: boolean }
// Чего соседи хотят за жреца (sily.md, 16, «встречные требования»): руки на гать, подмога на покосе, закрыть глаза на покос «под руку» — что из них в этом году,
// тянется по семени партии и году.
const ZA_ZHRETSA: TokenId[] = ["lyudi_na_gat", "podmoga_sosedu", "zakryt_glaza"];
const stupen = (d: Trust): number => TRUST_STEPS.findIndex((x) => x.id === d);
// Держится ли жрец союза на таком доверии соседей: не ниже порога.
export const zhretsDerzhitsya = (m: Marka): boolean => !!m.storony.sosedi && stupen(m.storony.sosedi) >= B.marka.zhretsSoyuzaDoverie;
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
  const zhrets = storona === "sosedi" && !estZhrets(m) && zhretsDerzhitsya(m) ? { zhrets: { vstrechnoe: new Rng(`${m.semya}/жрец союза/${m.vremya.god}`).pick(ZA_ZHRETSA) } } : {};
  return {
    storona, doverie, skolko: M.obmenVozov, vstrechnoe: Math.round(M.obmenVozov * dolya), bezVstrechnogo: doverie === "zaodno" ? 0 : doverie === "terpyat" ? M.obmenBezTerpyat : M.obmenBezLadyat,
    ...zhrets,
  };
}
// Встречное словами — для записи журнала.
const VSTRECHNOE_SLOVA: Partial<Record<TokenId, string>> = { podmoga_sosedu: "руки на покос в межень", lyudi_na_gat: "руки на гать к лету", zakryt_glaza: "не трогать покос «под руку» до межени" };
// Жетон встречного на дорожку: пора срока в этом году уже прошла — срок на будущий год.
function polozhitVstrechnoe(m: Marka, vid: TokenId, storona: SideId, otkuda: Ref, pora: Pora, nado?: Zheton["nado"]): Zheton {
  const def = tokenDef(vid), god = GOD.lastIndexOf(pora) + 1 >= m.vremya.mesyats ? m.vremya.god : m.vremya.god + 1;
  const z: Zheton = {
    id: ++m.schyot.zhetony, vid, chto: def.name, komu: { storona }, polozhil: "igrok", slovo: def.slovo, zakryt: def.zakryt, sryv: def.sryv, sostoyanie: "lezhit", otkuda,
    srok: { god, pora, ...(def.srokKak ? { kak: def.srokKak } : {}) }, ...(nado ? { nado } : {}),
  };
  m.zhetony.push(z);
  return z;
}
// Что сторона кладёт встречным: деревня — долг к осени, тем же добром; соседи — подмогу на покосе.
const VSTRECHNOE: Partial<Record<SideId, TokenId>> = { nizhnyaya: "dolg_derevne", verkhnyaya: "dolg_derevne", sosedi: "podmoga_sosedu" };
// Обмен состоялся: запас растёт; встречное — жетон на дорожку, а без встречного — трата авторитета. Авторитета нет — сторона не даёт: null.
export function obmenyat(m: Marka, v: ObmenVopros, otvet: ObmenOtvet): Ref | null {
  const zhrets = otvet.chto === "zhrets", chto = zhrets ? { name: "жрец союза", mera: "" } : OBMEN_CHTO[otvet.chto as ObmenDobro];
  const kto = SIDE_NAMES[v.storona], doverie = TRUST_STEPS.find((x) => x.id === v.doverie)!.name;
  if (zhrets && !v.zhrets) return null;
  const n = zapisat(m, {
    chto: { rod: "bez_kartochki", vid: "obmen" }, text: zhrets ? `обмен: ${kto} (${doverie}) — жрец союза ездит к нам` : `обмен: ${kto} (${doverie}) — ${chto.name} в долг, ${v.skolko} ${chto.mera}`,
    reshal: { kto: "igrok" }, vidimost: "na_vidu", gde: m.seneschal.gde, metki: ["обмен", v.storona, ...(zhrets ? [METKA_ZHRETS_SOYUZA] : [])],
  }), per = m.zhurnal.at(-1)!.izmenilos;
  if (otvet.bezVstrechnogo) {
    const tsena = potratit(m, v.bezVstrechnogo, `просьба без встречного — ${kto}`, n);
    if (!tsena.khvatilo) { m.zhurnal.pop(); return null; }
    // «заодно» — даром: цена меняет вид — каждая такая просьба — шаг мелкого счёта доверия вниз
    const taet = v.bezVstrechnogo <= 0 ? doverieHod(m, v.storona, -1) : null;
    per.push(taet ? { stroka: 14, text: `без встречного, по-свойски — ${kto}: ${taet}` } : tsena);
    m.zhurnal.at(-1)!.metki.push("без встречного");
  } else {
    const vid = zhrets ? v.zhrets!.vstrechnoe : VSTRECHNOE[v.storona] ?? "dolg_derevne", def = tokenDef(vid), dolg = vid === "dolg_derevne";
    polozhitVstrechnoe(m, vid, v.storona, n, dolg ? "torg" : "mezhen", dolg ? { [otvet.chto]: v.vstrechnoe } : undefined);
    per.push({ stroka: 18, text: `встречное: жетон «${def.name}» — ${dolg ? `вернуть ${v.vstrechnoe} ${chto.mera} к торгу` : VSTRECHNOE_SLOVA[vid] ?? def.zakrytText}` });
  }
  if (zhrets) {
    // жрец ездит: условие «есть жрец» засчитано, храм становится стороной (sides.ts); след — на месте, в часовне
    m.sosedi.zhretsEzdit = { s: n };
    m.storony.khram ??= "terpyat";
    per.push({ stroka: 15, text: "жрец союза ездит к нам: в часовне служат по праздникам" }, { stroka: 14, text: `храм — сторона: «${TRUST_STEPS.find((x) => x.id === m.storony.khram)!.name}»` });
    sledMesta(m, "chasovnya", "жрец в часовне по праздникам", n);
    return n;
  }
  m.khozyaystvo[otvet.chto as ObmenDobro] += v.skolko;
  per.push({ stroka: 26, text: `${chto.name}: +${v.skolko} ${chto.mera}` });
  return n;
}
// Жрец союза держится на доверии соседей: упало ниже порога — перестал ездить. Запись на виду и след на месте; без своего жреца храм снова не сторона,
// условие испытания «есть жрец» снова не засчитано. null — жрец не ездил или ездит дальше.
export function zhretsPerestal(m: Marka): Ref | null {
  const ezdit = m.sosedi.zhretsEzdit;
  if (!ezdit || zhretsDerzhitsya(m)) return null;
  const doverie = TRUST_STEPS.find((x) => x.id === m.storony.sosedi)?.name ?? "нет";
  delete m.sosedi.zhretsEzdit;
  const svoy = !!m.sovet.find((s) => s.post === "zhrets")?.kto;
  const n = zapisat(m, {
    chto: { rod: "bez_kartochki", vid: VID_ZHRETS_PERESTAL }, text: `жрец союза перестал ездить: соседи — «${doverie}»`, reshal: { kto: "nikto" }, vidimost: "na_vidu", gde: "chasovnya",
    izZa: [ezdit.s], metki: [METKA_ZHRETS_SOYUZA, ...(svoy ? [] : [UDAR_PO_ISPYTANIYU])], izmenilos: [{ stroka: 15, text: "жрец союза больше не ездит" }],
  });
  if (!svoy) {
    m.storony.khram = null; delete m.doverieSchyot.khram;
    m.zhurnal.at(-1)!.izmenilos.push({ stroka: 14, text: "храм без жреца: стороны нет" });
  }
  sledMesta(m, "chasovnya", "часовня без службы: жрец союза больше не ездит", n);
  return n;
}
