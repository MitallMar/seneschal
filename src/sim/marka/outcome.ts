// Исход → состояние (задача И37а; замысел — docs/design/svyazi.md, раздел 10): поля исхода карточки меняют строки описи, и каждая перемена пишется в журнал.
// Отложенный исход — запись с условием и сроком (10.2): она ждёт в описи, а когда условие сошлось, кладёт событие. «Дальше» — карточка ждёт своего повода с весом
// выше обычного, нить открывается или шагает (10.3). Слова исходов читаются по таблицам src/data/marka/iskhody.ts; числа — ручки раздела marka.
import type { C3Post, CardBranch, CardDeferred, CardOutcome, DeckCard, DeckPlace, OutcomeFields, Outside } from "../../data/deck";
import { C3_POSTS, DEALS, DECK_PLACES, KON_ZANYATYY, cardById, roleWord } from "../../data/deck";
import type { Hold, PoleKey, ThreadId, Want } from "../../data/types";
import { flatConds } from "../../data/conditions";
import { threadDef } from "../../data/threads";
import { THREADS } from "../../data/portrait";
import { GOD, PORA_SLOVA, srokIzSlov, type Pora } from "../../data/marka/calendar";
import { DEREVNI, type Derevnya } from "../../data/marka/people";
import { PLACE_STEPS } from "../../data/marka/places";
import type { SideId } from "../../data/marka/sides";
import { DECK_TOKENS, tokenDef, type TokenId, type TokenState } from "../../data/marka/tokens";
import { SLOT_ZHETON } from "../../data/marka/davleniya";
import { DEFER_TERMS, FAME_WORDS, GROUP_SIDES, STOCK_LATER, STOCK_WORDS } from "../../data/marka/iskhody";
import { HEALTH_TRAITS } from "../../data/health";
import { BALANCE as B } from "../balance";
import type { Rng } from "../rng";
import { clamp, round1 } from "../util";
import { isNotable } from "../portrait";
import {
  DOSTATOK_NAMES, MESYATSEV, UKRYTIYA, chelovek, cherezDekad, cherezMesyatsev, dvorById, paraKey, schyotKogda, seatOf, type Dostatok, type Kogda, type Marka, type Otlozheno,
  type Person, type PersonId, type Ref, type Reshal, type Zapis, type Zheton,
} from "./state";
import { zapis, zapisat } from "./journal";
import { datChertu, polyus, portretOf, razvernut } from "./people";
import { mesyatsevDoSroka, nuzhda, nuzhdaSeychas, poDokladu, tsena, zhetonLezhit } from "./derive";
import { kandidatNaMesto } from "./roles";
import { lyuboe, povod, type AskCtx } from "./ask";
import { dvorUkhodit, genSeychas, poselitDvor, ubyl, zavesti } from "./newcomers";
import { otsenit, type PodkhodItog } from "./weigh";
import { imyaV, sTekstom } from "./events";
import { sledMesta, sledStupeni } from "./sledy";
import { kryuchok, udar, uznat } from "./znanie";
import { SIDE_NAMES, doverie, shkalaSily, slavaHod } from "./storony";
import { avtoritetHod } from "./avtoritet";
import { konKSmotru, primeritSeychas, sorvatZheton, zakrytZheton } from "./zhetony";
import { rabotaIskhoda, rabotaZhetona, zanyatRuki } from "./mesta";
import { myodNaTorgu, utochnitSpryatannoe, vkladVPodat } from "./khozyaystvo";
import { dvinutLikho } from "./likho";

// О ком и где исход: карточка, люди на ролях, место и деревня события, кто решал; khozyain — у кого нить и кому карточка даёт черту; podkhod — приём в разговоре (9.4).
// sdelal — у отложенного исхода: кто решал тогда, когда исход отложили, — добро и обиду помнят ему, хотя сейчас не решает никто (И37б: 145, «Открыть при людях»).
export interface IskhodCtx {
  card: DeckCard; roli: Record<string, PersonId[]>; gde?: DeckPlace | Outside; derevnya?: Derevnya; reshal: Reshal; glavnyy?: PersonId; rng: Rng;
  podkhod?: { kto: PersonId; itog: PodkhodItog }; sdelal?: PersonId;
  slova?: Record<string, string>;   // слоты текста события, что не роли: по ним зовётся жетон просителя (И37е)
}
type Peremena = { stroka: number; text: string };
const monet = (n: number): string => `${n} мон.`;
const shagSlovo = (v: number): string => (v > 0 ? "вверх" : "вниз");

// Кто назван в поле исхода: слот в скобках, слот словом, «Сенешаль» или должность совета. Пусто — это не человек: группа или слова.
export function ktoIz(m: Marka, slovo: string, ctx: Pick<IskhodCtx, "roli">): PersonId[] {
  const slot = slovo.replace(/^\{|\}$/g, "");
  if (ctx.roli[slot]) return ctx.roli[slot];
  if (slot === "Сенешаль") return [m.seneschal.kto];
  const post = (Object.entries(C3_POSTS) as [C3Post, string][]).find(([, name]) => name === slot)?.[0];
  return post ? m.sovet.filter((s) => s.post === post && s.kto).map((s) => s.kto!) : [];
}
const zhivye = (m: Marka, ids: PersonId[]): Person[] => ids.map((id) => chelovek(m, id)).filter((p) => !p.net);
// Кто сделал: тот, кто решал; у игрока — Сенешаль.
const delatel = (m: Marka, ctx: IskhodCtx): PersonId | undefined => (ctx.reshal.kto === "igrok" ? m.seneschal.kto : ctx.reshal.kto === "chelovek" ? ctx.reshal.id : ctx.sdelal);
// У кого нить и кому черта: хозяин нити или главная роль; у черты — первый из двора или пришлых, о ком карточка.
const izDvora = (m: Marka, ctx: IskhodCtx): PersonId | undefined => {
  for (const w of ctx.card.who) if (w.slot && ctx.roli[w.slot] && ["dvor", "prishlye"].includes(roleWord(w.slot).rod)) return ctx.roli[w.slot][0];
  return ctx.glavnyy;
};

// ---------- память поступка и отношения (строки 9, 10, 14) ----------
// Память: человек помнит, кто и что сделал. О Сенешале — двигает верность; о другом — отношения двоих.
export function zapomnit(m: Marka, u: PersonId, kto: PersonId, znak: "dobro" | "obida", chto: string, s: Ref, ves = 1): string {
  if (u === kto) return "";
  const p = chelovek(m, u), v = (znak === "dobro" ? 1 : -1) * ves;
  m.pamyat.push({ u, kto, chto, znak, ves, s, kogda: { ...m.vremya } });
  if (kto === m.seneschal.kto) {
    if (p.natura) {
      const mem = portretOf(m, u).memory, usil = Math.max(0, 1 + (znak === "dobro" ? mem.dobro : mem.obida) / 2);
      p.vernost = round1(clamp((p.vernost ?? B.marka.vernostStart) + v * B.marka.pamyatVernost * usil, 0, 10));
    }
  } else {
    const key = paraKey(u, kto);
    m.otnosheniya[key] = clamp((m.otnosheniya[key] ?? 0) + v * B.marka.pamyatOtnosheniya, -10, 10);
  }
  return `${p.imya} помнит ${znak === "dobro" ? "добро" : "обиду"}`;
}
function otnosheniya(m: Marka, o: OutcomeFields, ctx: IskhodCtx, s: Ref): Peremena[] {
  const out: Peremena[] = [], sdelal = delatel(m, ctx), sobesednik = ctx.podkhod?.kto;
  let oSobesednike = false;
  for (const r of o.otnosheniya ?? []) {
    const lyudi = zhivye(m, ktoIz(m, r.kto, ctx));
    if (lyudi.length) {
      for (const p of lyudi) {
        // обидел не сам себя: у участников спора обида — на второго участника
        // «к кому» названо — добро или обида между двумя людьми карточки, а не тому, кто решал
        // обида «к кому» не ложится, когда обиженный решал сам: староста не ревнует к тому, кого сам отметил (И39б)
        if (r.k && r.v < 0 && p.id === sdelal) continue;
        const kKomu = r.k ? ktoIz(m, r.k, ctx).find((id) => id !== p.id) : undefined;
        const kto = r.k ? kKomu : sdelal && sdelal !== p.id ? sdelal : Object.values(ctx.roli).flat().find((id) => id !== p.id && ctx.card.reshaet?.kto === "roli" && ctx.card.reshaet.slots.some((x) => ctx.roli[x]?.includes(id)));
        if (!kto) { out.push({ stroka: 9, text: `${p.imya}: ${r.v > 0 ? (p.zh ? "довольна" : "доволен") : "в обиде"}` }); continue; }
        let znak: "dobro" | "obida" = r.v > 0 ? "dobro" : "obida";
        // удачный подход: человек согласен и помнит добро, а не обиду (9.4)
        if (p.id === sobesednik) { oSobesednike = true; if (ctx.podkhod!.itog === "rabotaet") znak = "dobro"; }
        out.push({ stroka: 10, text: zapomnit(m, p.id, kto, znak, ctx.card.name, s) });
      }
      continue;
    }
    const side = GROUP_SIDES[r.kto];
    const sides: SideId[] = side === "svoya" ? (ctx.derevnya ? [ctx.derevnya] : []) : side ?? [];
    if (!sides.length) { out.push({ stroka: 9, text: `${r.kto}: ${r.v > 0 ? "довольны" : "в обиде"}` }); continue; }
    // стороны пока нет (храм без жреца) — доверию двигаться некуда: остаётся строка журнала
    for (const id of sides) { const t = doverie(m, id, r.v); out.push(t ? { stroka: 14, text: `${SIDE_NAMES[id]}: ${t}` } : { stroka: 9, text: `${r.kto}: ${r.v > 0 ? "довольны" : "в обиде"}` }); }
  }
  // подход к собеседнику, которого исход не называет: сработал — добро, не действует — обида
  if (sobesednik && sdelal && ctx.podkhod!.itog !== "obychno" && (!oSobesednike || ctx.podkhod!.itog === "ne_deystvuet")) {
    out.push({ stroka: 10, text: zapomnit(m, sobesednik, sdelal, ctx.podkhod!.itog === "rabotaet" ? "dobro" : "obida", `${ctx.card.name}: разговор`, s) });
  }
  return out.filter((x) => x.text);
}

// ---------- хозяйство (строка 26) ----------
const izKazny = (m: Marka, ctx: IskhodCtx): boolean => ctx.reshal.kto !== "chelovek" || m.sovet.some((s) => s.kto === (ctx.reshal as { id: PersonId }).id || s.pomoshchniki.includes((ctx.reshal as { id: PersonId }).id));
// Слово о том, что будет позже («полоса не сеяна»), запас сейчас не трогает: кладёт отложенный исход к своей поре — тогда запас сдвинется на шаг.
function zapas(m: Marka, chto: "khleb" | "seno", slovo: string, ctx: IskhodCtx, s: Ref): Peremena {
  const dir = STOCK_WORDS[slovo] ?? 0, name = chto === "khleb" ? "хлеб" : "сено", pozzhe = STOCK_LATER[slovo];
  if (pozzhe) {
    let k = cherezMesyatsev({ ...m.vremya, dekada: 1, otrezok: 1 }, 1);
    while (GOD[k.mesyats - 1] !== pozzhe.pora) k = cherezMesyatsev(k, 1);
    m.otlozheno.push({ id: ++m.schyot.otlozheno, s, card: ctx.card.id, variant: 0, i: 0, roli: ctx.roli, ...(ctx.gde ? { gde: ctx.gde } : {}), s_kogda: k, do: k, zapas: { chto, v: pozzhe.v, text: pozzhe.text } });
    return { stroka: 21, text: `отложено: ${pozzhe.text} — ${poraSlovo(pozzhe.pora)}` };
  }
  if (!dir) return { stroka: 26, text: `${name}: «${slovo}»` };
  return sdvinutZapas(m, chto, dir, slovo);
}
function sdvinutZapas(m: Marka, chto: "khleb" | "seno", dir: 1 | -1, slovo: string): Peremena {
  const name = chto === "khleb" ? "хлеб" : "сено", mera = chto === "khleb" ? "пуд." : "воз.";
  const shag = Math.max(1, Math.round(nuzhda(m, chto) * B.marka.zapasShag)), bylo = m.khozyaystvo[chto];
  m.khozyaystvo[chto] = Math.max(0, bylo + dir * shag);
  return { stroka: 26, text: `${name}: «${slovo}» — ${dir > 0 ? "+" : "−"}${Math.abs(m.khozyaystvo[chto] - bylo)} ${mera}` };
}
// Дело о сене до травы (178; ответы автора по И37е): сколько не хватает — по докладу, до ближайшей травы.
// Купить — у соседей и втридорога: перед травой сено дороже всего; на что серебра нет, то не куплено. Занять у деревни — столько же вернуть с покоса: жетон.
// Коней на выгон — сено ест одна скотина. Солома и ветки — сена не прибавляется: чего не хватит в конце месяца, то скот недоест и дотянет до травы тощим.
const ZHETON_SENA = "долг деревне — с покоса";
function senoDoTravy(m: Marka, kak: NonNullable<CardOutcome["senoDelo"]>, ctx: IskhodCtx, s: Ref): Peremena[] {
  const kh = m.khozyaystvo, M = B.marka, nado = Math.max(1, Math.ceil(nuzhdaSeychas(m, "seno") - poDokladu(m, "seno")));
  if (kak === "kupit") {
    const zaVoz = tsena("seno") * M.senoVtridoroga, n = Math.min(Math.max(M.senoKupitMin, nado), zaVoz > 0 ? Math.floor(kh.serebro / zaVoz) : nado), trata = round1(n * zaVoz);
    kh.seno += n; kh.serebro = round1(kh.serebro - trata);
    utochnitSpryatannoe(m);
    return [{ stroka: 26, text: n > 0 ? `сено: куплено у соседей ${n} воз. за ${monet(trata)} — втридорога` : "сено: купить не на что — казна пуста" }];
  }
  if (kak === "zanyat") {
    kh.seno += nado;
    return [{ stroka: 26, text: `сено: занято у деревни — +${nado} воз.; вернуть с покоса` }, ...polozhitZheton(m, ZHETON_SENA, ctx, s, undefined, { seno: nado })];
  }
  kh.skot = { ...kh.skot, ...(kak === "vygon" ? { vygon: true as const } : { soloma: true as const }) };
  return [{ stroka: 26, text: kak === "vygon" ? "кони на выгоне до срока: сено — одной скотине" : "скот на соломе и ветках: сена не прибавилось" }];
}
export function serebro(m: Marka, v: number, rng: Rng): Peremena {
  const M = B.marka, bolshaya = v <= -2;
  const n = bolshaya ? rng.int(M.bolshayaTrataOt, M.bolshayaTrataDo) : rng.int(M.trataOt, M.trataDo), bylo = m.khozyaystvo.serebro;
  m.khozyaystvo.serebro = Math.max(0, bylo + (v > 0 ? n : -n));
  utochnitSpryatannoe(m);
  const stalo = m.khozyaystvo.serebro - bylo;
  return { stroka: 26, text: v > 0 ? `серебро: приход ${monet(stalo)}` : `серебро: ${bolshaya ? "большая трата" : "трата"} ${monet(-stalo)}${-stalo < n ? " — казна пуста" : ""}` };
}
function spryatannoe(m: Marka, o: NonNullable<CardOutcome["spryatannoe"]>, ctx: IskhodCtx, s: Ref): Peremena {
  const kem = ktoIz(m, o.kto, ctx)[0] ?? ctx.glavnyy ?? delatel(m, ctx), kh = m.khozyaystvo, shag = Math.max(1, Math.round(nuzhda(m, "khleb") * B.marka.zapasShag));
  const ego = kh.spryatano.filter((x) => x.kem === kem && x.chto === "khleb");
  const snyat = () => { const n = ego.reduce((a, x) => a + x.skolko, 0); kh.spryatano = kh.spryatano.filter((x) => !ego.includes(x)); return n; };
  if (!kem) return { stroka: 26, text: "спрятанное: некому прятать" };
  const imya = chelovek(m, kem).imya;
  // открыть, пустить в паёк или продать можно только то, что спрятано
  if (o.chto !== "rastyot" && o.chto !== "spisano" && !ego.some((x) => x.skolko > 0)) return { stroka: 26, text: `спрятанного у ${imyaV(m, kem, "r")} нет: запас по докладу и по правде один` };
  switch (o.chto) {
    case "rastyot": kh.spryatano.push({ chto: "khleb", skolko: Math.min(shag, kh.khleb), kem, s }); return { stroka: 26, text: `${imya} прячет хлеб «на чёрный день»: по докладу его меньше, чем по правде` };
    case "otkryto": return { stroka: 26, text: `спрятанное открыто: ${snyat()} пуд. хлеба вернулись в доклад` };
    case "v_payok": { const n = snyat(); kh.khleb = Math.max(0, kh.khleb - n); return { stroka: 26, text: `спрятанное пущено в паёк: ${n} пуд.` }; }
    case "nedostacha": { const n = snyat() || shag; kh.khleb = Math.max(0, kh.khleb - n); kh.spryatano.push({ chto: "khleb", skolko: 0, kem, khudoe: true, s }); return { stroka: 26, text: `спрятанное продано: недостача ${n} пуд.` }; }
    default: kh.khleb = Math.max(0, kh.khleb - shag); kh.spryatano.push({ chto: "khleb", skolko: 0, kem, khudoe: true, s }); return { stroka: 26, text: `${imya} списал недостачу: ${shag} пуд. хлеба` };
  }
}

// ---------- дворы (строка 4): уходит или садится тот двор, что на роли ----------
function dvory(m: Marka, v: number, ctx: IskhodCtx, s: Ref): Peremena[] {
  const out: Peremena[] = [], lyudi = zhivye(m, Object.values(ctx.roli).flat());
  if (v < 0) {
    const naRoli = lyudi.filter((p) => p.dvor && !m.sovet.some((s) => s.kto === dvorById(m, p.dvor!).glava)).map((p) => dvorById(m, p.dvor!));
    const sobirayutsya = m.dvory.filter((d) => d.slovo === "sobiraetsya" && !d.pust && (!ctx.derevnya || d.derevnya === ctx.derevnya));
    const ochered = [...new Set([...naRoli, ...sobirayutsya])].filter((d) => !d.pust);
    for (const d of ochered.slice(0, -v)) {
      const glava = d.glava ? chelovek(m, d.glava).polnoe : "двор";
      dvorUkhodit(m, d);
      out.push({ stroka: 4, text: `двор ушёл: ${glava}, ${d.derevnya === "nizhnyaya" ? "нижняя" : "верхняя"} деревня` });
      sledMesta(m, d.derevnya, `пустой двор с заколоченной дверью: ${glava}`, s);
    }
    if (!out.length) out.push({ stroka: 4, text: "двор −1: уйти некому — на ролях нет двора" });
    return out;
  }
  const derevnya = ctx.derevnya ?? (ctx.gde === "verkhnyaya" ? "verkhnyaya" : "nizhnyaya"), bezDvora = lyudi.filter((p) => !p.dvor && p.id !== m.seneschal.kto && !p.sila && !seatOfLike(m, p));
  for (let i = 0; i < v; i++) {
    const d = poselitDvor(m, derevnya, bezDvora[i]);
    out.push({ stroka: 4, text: `двор сел на землю: ${chelovek(m, d.glava!).polnoe}, ${derevnya === "nizhnyaya" ? "нижняя" : "верхняя"} деревня, на льготе` });
  }
  return out;
}
const seatOfLike = (m: Marka, p: Person): boolean => m.sovet.some((s) => s.kto === p.id || s.pomoshchniki.includes(p.id)) || p.gde === "zamok";

// ---------- нити (строка 20) ----------
const norm = (s: string) => s.toLowerCase().trim();
export const nitName = (nit: ThreadId): string => THREADS.find((t) => t.id === nit)!.name;
export function stupenNiti(nit: ThreadId, step: string): number {
  const x = norm(step);
  return threadDef(nit).steps.findIndex((s) => { const n = norm(s.name); return n === x || n.startsWith(x) || x.includes(n); });
}
// Открыть или двинуть нить у человека: ступень по имени; без имени — шаг вверх; «спит», «стоит», «вниз» — как сказано.
export function dvinutNit(m: Marka, u: PersonId, o: { nit: ThreadId; step?: string; kak?: "spit" | "stoit" | "vniz" }, s: Ref): string {
  const def = { name: nitName(o.nit), steps: threadDef(o.nit).steps }, imya = imyaV(m, u, "r"), est = m.niti.find((n) => n.u === u && n.nit === o.nit), poslednyaya = def.steps.length - 1;
  const kuda = o.step ? stupenNiti(o.nit, o.step) : -1;
  if (!est) {
    if (o.kak) return `нить «${def.name}» у ${imya}: её нет — ${o.kak === "spit" ? "спать" : "стоять"} нечему`;
    const stupen = Math.max(0, kuda);
    m.niti.push({ u, nit: o.nit, stupen, idyot: true, dekad: 0, znayut: [], otkuda: { chto: "sobytie", s } });
    return `нить «${def.name}» открыта у ${imya}: «${def.steps[stupen].name}»`;
  }
  if (o.kak === "spit") { est.idyot = false; return `нить «${def.name}» у ${imya} спит`; }
  if (o.kak === "stoit") { est.dekad = 0; return `нить «${def.name}» у ${imya} стоит`; }
  est.stupen = o.kak === "vniz" ? Math.max(0, est.stupen - 1) : kuda >= 0 ? kuda : Math.min(poslednyaya, est.stupen + 1);
  est.idyot = true; est.dekad = 0; est.shag = { ...m.vremya }; delete est.bezPovoda; delete est.uderzhali; delete est.kryuchok; delete est.prosil;
  return `нить «${def.name}» у ${imya}: «${def.steps[est.stupen].name}»`;
}

// ---------- жетоны (строка 18) ----------
// Год срока: пора ещё впереди — этот год, уже прошла — следующий.
function godSroka(m: Marka, pora: Pora): number {
  return GOD.lastIndexOf(pora) + 1 >= m.vremya.mesyats ? m.vremya.god : m.vremya.god + 1;
}
const ZHETON_PROSITELYA: TokenId = "dolg_seneshalyu";
// vid — жетон кладёт не карточка, а слой дворов: вид назван прямо (слово Сенешаля уходящему двору, И37е). Жетон просителя (144) зовётся строкой его просьбы —
// слотом {жетон} события: «долг вдовы — к торгу», «сруб под крышу до снега», — а не общим «условие просителю».
// nado — что вернуть к сроку: возы сена, занятые у деревни до покоса (178, И37ж).
type KomuZheton = Pick<IskhodCtx, "derevnya" | "reshal" | "glavnyy" | "slova">;
export function polozhitZheton(m: Marka, imya: string, ctx: KomuZheton, s: Ref, vid: TokenId | null | undefined = DECK_TOKENS[imya], nado?: Zheton["nado"]): Peremena[] {
  if (!vid) return [{ stroka: 18, text: `жетон «${imya}»: вида в списке жетонов нет` }];
  const name = (vid === ZHETON_PROSITELYA ? ctx.slova?.[SLOT_ZHETON] : undefined) ?? imya;
  const def = tokenDef(vid), poSlovam = srokIzSlov(name), cherezSezon = GOD[(m.vremya.mesyats - 1 + 3) % MESYATSEV];
  const pora = poSlovam?.pora ?? (def.srok && def.srok !== "lyuboy" ? def.srok : cherezSezon), kak = poSlovam?.kak ?? def.srokKak;
  const komu = def.komu.find((k) => "storona" in k && k.storona === ctx.derevnya) ?? def.komu[0];
  const z: Zheton = {
    id: ++m.schyot.zhetony, vid, chto: name, komu, polozhil: ctx.reshal.kto === "igrok" ? "igrok" : "chuzhoe", slovo: def.slovo,
    ...(def.slovo === "chuzhoe" && ctx.glavnyy ? { dolzhnik: ctx.glavnyy } : {}),
    srok: { god: godSroka(m, pora), pora, ...(kak ? { kak } : {}) }, zakryt: def.zakryt, sryv: def.sryv, sostoyanie: "lezhit", otkuda: s, ...(nado ? { nado } : {}),
  };
  m.zhetony.push(z);
  // жетон со сроком ставит работу в очередь места (40.3, путь 3): «тын к лету», «ямы до снега»
  const rabota = rabotaZhetona(m, vid, name, z.id, ctx.derevnya, s);
  return [{ stroka: 18, text: `жетон «${name}» лёг на дорожку: срок — ${poraSlovo(pora)}, год ${z.srok.god}` }, ...(rabota ? [rabota] : [])];
}
export const poraSlovo = (p: Pora): string => PORA_SLOVA[p];
const KHOD_ZHETONA: Record<string, { sostoyanie: TokenState; text: string }> = {
  sorvan: { sostoyanie: "sorvan", text: "сорван" }, sdvinut: { sostoyanie: "sdvinut", text: "сдвинут" }, ugroza: { sostoyanie: "ugroza", text: "под угрозой" },
  tsel: { sostoyanie: "lezhit", text: "цел" }, zakryt: { sostoyanie: "zakryt", text: "закрыт" },
};
function khodZhetona(m: Marka, o: NonNullable<CardOutcome["zhetonHod"]>, ctx: IskhodCtx, s: Ref): Peremena[] {
  // жетон — тот, что зовётся как в карточке; нет такого — последний этого вида: указов на дорожке бывает несколько (И37г4)
  const vid = DECK_TOKENS[o.zheton], lezhat = m.zhetony.filter(zhetonLezhit), kak = KHOD_ZHETONA[o.chto];
  const z = lezhat.filter((x) => x.chto === o.zheton).at(-1) ?? lezhat.filter((x) => !!vid && x.vid === vid).at(-1);
  if (!z) return [{ stroka: 18, text: `жетон «${o.zheton}»: на дорожке его нет` }];
  // закрыт и сорван исходом карточки — то же слово Сенешаля: авторитет, доверие, слава (33.1); закрыт раньше месяца срока — досрочно
  if (o.chto === "zakryt") return zakrytZheton(m, z, s, { dosrochno: mesyatsevDoSroka(m, z) > 0 });
  if (o.chto === "sorvan") return sorvatZheton(m, z, s);
  z.sostoyanie = kak.sostoyanie;
  if (o.chto === "ugroza") z.prichina = ctx.card.name; else delete z.prichina;
  if (o.chto === "sdvinut") z.sdvigali = true;
  if (o.chto === "tsel" || o.chto === "ugroza") z.poKartochke = o.chto;
  return [{ stroka: 18, text: `жетон «${z.chto}» — ${kak.text}` }];
}

// ---------- человек: здоровье, достаток, весы, круг, уход (строки 4, 6–8) ----------
function zdorovye(m: Marka, o: NonNullable<CardOutcome["zdorovye"]>, ctx: IskhodCtx): Peremena {
  const p = zhivye(m, [...ktoIz(m, o.kto, ctx), ...(o.ili ? ktoIz(m, o.ili, ctx) : [])])[0];
  if (!p) return { stroka: 6, text: `здоровье: ${o.kto} — ${o.chto === "ranen" ? "ранен" : o.chto === "slyog" ? "слёг" : "погиб"}` };
  const pogib = o.chto === "pogib" || (o.izredka === "pogib" && ctx.rng.chance(B.marka.pogibIzredka));
  if (pogib) { ubyl(m, p.id, "umer"); p.zdorovye.cause = "рана"; return { stroka: 6, text: `${p.polnoe} погиб${p.zh ? "ла" : ""}` }; }
  if (o.chto === "ranen") {
    if (o.trait && HEALTH_TRAITS.some((t) => t.id === o.trait) && !p.zdorovye.traits.includes(o.trait)) p.zdorovye.traits.push(o.trait);
    p.zdorovye.log.push({ season: 0, age: m.vremya.god - p.rodilsya, kind: "wound", text: ctx.card.name, ...(o.trait ? { trait: o.trait } : {}) });
    return { stroka: 6, text: `${p.polnoe} ранен${p.zh ? "а" : ""}` };
  }
  p.slyogDo = cherezDekad(m.vremya, B.marka.slyogDekad); p.zdorovye.off = 1;
  return { stroka: 6, text: `${p.polnoe} слёг${p.zh ? "ла" : ""}` };
}
const DOSTATKI: Dostatok[] = ["krepkiy", "seredniy", "bednyy"];
function chelovekPole(m: Marka, o: NonNullable<CardOutcome["chelovek"]>, ctx: IskhodCtx, s: Ref): Peremena {
  const p = zhivye(m, ktoIz(m, o.kto, ctx))[0];
  if (!p) return { stroka: 7, text: `человек: ${o.kto} — на роли никого` };
  const popravit = () => {
    const chto: Want | Hold | undefined = o.want ?? o.hold;
    if (chto && o.v) m.popravki.push({ u: p.id, chto, v: o.v, prichina: ctx.card.name, s, do: cherezMesyatsev(m.vremya, B.marka.popravkaMesyatsev) });
  };
  if (o.chto === "ukhod") { ubyl(m, p.id, "ushyol"); return { stroka: 6, text: `${p.polnoe} уш${p.zh ? "ла" : "ёл"} из марки` }; }
  if (o.chto === "krug" && o.kuda) { p.krug = o.kuda; razvernut(m, p.id); return { stroka: 6, text: `${p.imya} — в круге «${o.kuda === "blizhnie" ? "ближние" : o.kuda === "vidnye" ? "видные" : "остальные"}»` }; }
  if (o.chto === "cherta" && o.trait) {
    if (o.esli && !isNotable(Math.max(0, polyus(razvernut(m, p.id).signs, o.esli as PoleKey)))) return { stroka: 7, text: `${p.imya}: черта не пристала — натура не та` };
    const t = datChertu(m, p.id, o.trait);
    popravit();
    return { stroka: 7, text: `${p.imya}: черта «${t.name}»` };
  }
  popravit();
  return { stroka: 8, text: `${p.imya}: ${o.want ? "желание" : "удержка"} «${o.want ?? o.hold}» ${shagSlovo(o.v ?? 1)}` };
}

// ---------- второй помощник (69; svyazi.md, 28) ----------
// Кандидата движок берёт без оглядки на его черты — выбор за Сенешалем (srez.md, 24, ответ 1): старший воспитанник Сенешаля, взрослый родич советника из его двора
// или сын старосты. Нет такого в марке — приходит новый человек. На место он встаёт до того, как развернётся: неразвёрнутого правило редкости возьмёт само.
function vtoroyPomoshchnik(m: Marka, o: NonNullable<CardOutcome["pomoshchnik"]>, ctx: IskhodCtx): Peremena {
  const sovetnik = zhivye(m, ktoIz(m, o.komu, ctx)).map((p) => p.id).find((id) => !!seatOf(m, id)) ?? ctx.glavnyy, mesto = sovetnik ? seatOf(m, sovetnik) : undefined;
  if (!mesto || !mesto.pomoshchniki.includes(null)) return { stroka: 11, text: "второй помощник: свободного места нет" };
  // тот же поиск, что ставит людей на роль «кандидаты» (roles.ts): на место встаёт тот, кого карточка показала
  const khozyain = chelovek(m, mesto.kto!), kandidat = kandidatNaMesto(m, o.iz, khozyain.id);
  const p = kandidat ?? zavesti(genSeychas(m), { vozrast: B.marka.priezzhiyOt, gde: khozyain.gde, origin: khozyain.origin, krug: "vidnye" });
  mesto.pomoshchniki[mesto.pomoshchniki.indexOf(null)] = p.id;
  p.krug = "blizhnie";
  if (o.iz === "rodich") p.chey = khozyain.id;
  razvernut(m, p.id);
  return { stroka: 11, text: `второй помощник: ${p.polnoe} — при ${imyaV(m, khozyain.id, "p")}${kandidat ? "" : " (пришёл в марку)"}` };
}

// ---------- применить поля исхода ----------
// Возвращает перемены по строкам описи — их несёт запись журнала s.
export function primenit(m: Marka, o: OutcomeFields, ctx: IskhodCtx, s: Ref): Peremena[] {
  const out: Peremena[] = [], M = B.marka, serebroBylo = m.khozyaystvo.serebro;
  // серебро — казна владения: ею распоряжаются Сенешаль, совет и помощники; у остальных трата — из своего двора
  if (o.serebro) out.push(izKazny(m, ctx) ? serebro(m, o.serebro, ctx.rng) : { stroka: 4, text: o.serebro > 0 ? "прибыток — своему двору" : "трата — из своего двора" });
  // вклад в подать: серебро, что вариант потратил, мёд сборщице вперёд или смолотое зерно — в опись; жетон подати примеряется сразу (правило коня)
  // «из своего» — кошель Сенешаля, а не казна владения: сколько в нём есть, столько и уходит
  const izKoshelya = o.koshel ? Math.min(m.koshel, o.koshel <= -2 ? ctx.rng.int(M.bolshayaTrataOt, M.bolshayaTrataDo) : ctx.rng.int(M.trataOt, M.trataDo)) : 0;
  if (o.koshel) { m.koshel = round1(m.koshel - izKoshelya); out.push({ stroka: 32, text: izKoshelya > 0 ? `кошель Сенешаля: из своего ${monet(izKoshelya)}; осталось ${monet(m.koshel)}` : "кошель Сенешаля пуст: платить из своего нечем" }); }
  if (o.myod) out.push(...myodNaTorgu(m, o.myod, s), ...primeritSeychas(m, "podat"), ...primeritSeychas(m, "rost_zaimodavtsu"));
  if (o.podat) out.push(...vkladVPodat(m, o.podat, Math.max(0, serebroBylo - m.khozyaystvo.serebro) + izKoshelya, s), ...primeritSeychas(m, "podat"));
  if (o.khleb) out.push(zapas(m, "khleb", o.khleb, ctx, s));
  if (o.seno) out.push(zapas(m, "seno", o.seno, ctx, s));
  if (o.senoDelo) out.push(...senoDoTravy(m, o.senoDelo, ctx, s));
  if (o.dvory) out.push(...dvory(m, o.dvory, ctx, s));
  if (o.slovo) {
    if (o.slovo === "zalog") out.push({ stroka: 19, text: "слово Сенешаля дано под залог" });
    else out.push(avtoritetHod(m, o.slovo, `${ctx.card.name}: слово Сенешаля ${o.slovo > 0 ? "крепнет" : "слабеет"}`, s));
  }
  out.push(...otnosheniya(m, o, ctx, s));
  if (o.likho) {
    const stalo = dvinutLikho(m, o.likho);
    out.push({ stroka: 16, text: `лихо ${o.likho > 0 ? "растёт" : "падает"}${stalo ? ` — «${stalo}»` : ""}` });
  }
  if (o.nit) {
    const u = (o.nit.u ? ktoIz(m, o.nit.u, ctx)[0] : undefined) ?? ctx.glavnyy;
    // не тот подход — нить встаёт на названную ступень, а не засыпает (147.1; ответ автора по И37ж, 3)
    const khod = o.nit.neTot && ctx.podkhod?.itog === "ne_deystvuet" ? { nit: o.nit.nit, step: o.nit.neTot } : o.nit;
    out.push({ stroka: 20, text: u ? dvinutNit(m, u, khod, s) : `нить «${nitName(o.nit.nit)}»: не у кого` });
    // нить встала на ступень — ступень кладёт свой след (13.6, источник 2); спящая не кладёт
    const n = u ? m.niti.find((x) => x.u === u && x.nit === o.nit!.nit) : undefined;
    if (n && !khod.kak) sledStupeni(m, n, s);
  }
  if (o.trait) { const u = izDvora(m, ctx); if (u) out.push({ stroka: 7, text: `${chelovek(m, u).imya}: черта «${datChertu(m, u, o.trait).name}»` }); }
  if (o.delo) { m.seneschal.plan.push({ dekada: 0, delo: o.delo, iz: s }); out.push({ stroka: 25, text: `дело Сенешаля в план: «${DEALS.find((d) => d.id === o.delo)?.name ?? o.delo}»` }); }
  if (o.zheton) out.push(...polozhitZheton(m, o.zheton, ctx, s));
  if (o.zhetonHod) out.push(...khodZhetona(m, o.zhetonHod, ctx, s));
  if (o.kon) out.push(...konKSmotru(m, o.kon, s));
  for (const sh of o.shkala ?? []) out.push({ stroka: 15, text: shkalaSily(m, sh.sila, sh.scale, sh.v) });
  if (o.doverie || o.doverieDo) { const t = doverie(m, "sosedi", o.doverie ?? 0, { do_: o.doverieDo }); out.push({ stroka: 14, text: `соседи: ${t ?? "доверие прежнее"}` }); }
  if (o.mesto) out.push(stupenMesta(m, o.mesto.mesto, o.mesto.v, undefined, true, s));
  if (o.ukrytie) {
    const d = o.ukrytie.derevnya === "derevnya" ? ctx.derevnya ?? [...DEREVNI].sort((a, b) => ukr(m, a) - ukr(m, b))[0] : o.ukrytie.derevnya;
    // укрытие замка — ступень места «замок»: гнилой тын — «запущено», острог — верх и условие испытания (ответ автора на вопрос И37а, 6)
    if (d === "zamok") out.push(stupenMesta(m, "zamok", o.ukrytie.v, "укрытие замка", false, s));
    else { const j = clamp(ukr(m, d) + o.ukrytie.v, 0, UKRYTIYA.length - 1); m.kromka.ukrytie[d] = UKRYTIYA[j].id; out.push({ stroka: 17, text: `укрытие, ${SIDE_NAMES[d]}: ${UKRYTIYA[j].name}` }); }
  }
  // руки заняты до срока — уходят из свободных рук деревни, служилых или челяди (40.4); работа сделана или нет — место получает своё или работа ждёт в очереди (40.3)
  if (o.ruki) out.push(zanyatRuki(m, o.ruki, ctx.derevnya, s));
  if (o.rabota) out.push(...rabotaIskhoda(m, o.rabota, ctx.derevnya, { stupen: !!o.mesto, ukrytie: !!o.ukrytie }, s));
  if (o.znanie) out.push(...uznat(m, o.znanie, ctx, s));
  if (o.slava) {
    // сторона славы — по слову исхода или по его смыслу; слово, что в славу не входит («здесь строго»), остаётся строкой летописи (42)
    const id = o.slava.slovo ? FAME_WORDS[o.slava.slovo] : o.slava.storona;
    if (!id) out.push({ stroka: 21, text: `в округе говорят: «${o.slava.slovo ?? "о марке"}» — в славу не входит` });
    else {
      out.push({ stroka: 31, text: slavaHod(m, id, o.slava.v, o.slava.slovo) });
    }
  }
  if (o.chelovek) out.push(chelovekPole(m, o.chelovek, ctx, s));
  if (o.zdorovye) out.push(zdorovye(m, o.zdorovye, ctx));
  if (o.dostatok) {
    const p = zhivye(m, ktoIz(m, o.dostatok.kto, ctx))[0] ?? (izDvora(m, ctx) ? chelovek(m, izDvora(m, ctx)!) : undefined);
    // достаток на ступень: вниз — беда двора, вверх — добро дошло до двора; список идёт от крепкого к бедному
    // пал конь служилого: он пеший до покупки — конных к смотру меньше, и жетон примеряет это сам (И37в2)
    if (o.dostatok.peshiy && p?.kon) { delete p.kon; out.push({ stroka: 6, text: `${p.imya}: конь пал — ${p.zh ? "пешая" : "пеший"}` }, ...primeritSeychas(m, "lyudi_k_smotru")); }
    if (p?.dvor) { const d = dvorById(m, p.dvor); d.dostatok = DOSTATKI[clamp(DOSTATKI.indexOf(d.dostatok) - o.dostatok.v, 0, DOSTATKI.length - 1)]; out.push({ stroka: 4, text: `двор ${imyaV(m, p.id, "r")}: достаток — ${DOSTATOK_NAMES[d.dostatok]}` }); }
  }
  if (o.dolya) { m.mesta[o.dolya.mesto].dolya = o.dolya.chto; out.push({ stroka: 3, text: `место «${o.dolya.mesto}»: ${o.dolya.chto === "svoyo" ? "целиком своё" : "пополам с соседом"}` }); }
  if (o.nabeg) {
    const d = o.nabeg.derevnya === "derevnya" ? ctx.derevnya ?? "verkhnyaya" : o.nabeg.derevnya;
    m.kromka.zver.push({ derevnya: d, do: cherezDekad(m.vremya, M.nabegDekad), s });
    out.push({ stroka: 17, text: `зверь сдвинулся к деревне: ${SIDE_NAMES[d]}` });
  }
  if (o.svedenie) { m.sily[o.svedenie.sila].svedeniya.push({ fakt: o.svedenie.o, kogda: { ...m.vremya }, s }); out.push({ stroka: 15, text: `сила знает правду: ${o.svedenie.o}` }); }
  if (o.spryatannoe) out.push(spryatannoe(m, o.spryatannoe, ctx, s));
  if (o.tayna) {
    const znayut = [m.seneschal.kto, ...(o.tayna.znaet ?? []).flatMap((k) => ktoIz(m, k, ctx))], est = m.tayny.find((t) => t.id === o.tayna!.id);
    if (est) est.znayut = [...new Set([...est.znayut, ...znayut])]; else m.tayny.push({ id: o.tayna.id, znayut: [...new Set(znayut)], s });
    out.push({ stroka: 24, text: `тайна Сенешаля: ${o.tayna.id}` });
    // крючок: нить человека засыпает, он служит из страха (niti.md, 1.7)
    const naKryuchke = o.tayna.id === "kryuchok" ? ctx.glavnyy : undefined, spit = naKryuchke ? kryuchok(m, naKryuchke) : null;
    if (spit) out.push(spit);
  }
  if (o.pomoshchnik) out.push(vtoroyPomoshchnik(m, o.pomoshchnik, ctx));
  if (o.ramka) {
    const r = o.ramka;
    if (r.nadzor) {
      const kto = ktoIz(m, r.nadzor.kto, ctx)[0], za = ktoIz(m, r.nadzor.za, ctx)[0];
      if (kto && za) { m.ramka.nadzor = [...m.ramka.nadzor.filter((x) => x.za !== za), { kto, za, s }].slice(-2); out.push({ stroka: 12, text: `надзор: ${chelovek(m, kto).imya} смотрит за ${imyaV(m, za, "t")}` }); }
    }
    // милость — позвать к своему столу (25.4): до двух человек; позванный помнит добро — верность крепче
    // стол — Сенешаля: без него дело решил хозяин права (И39а) — он отметил человека при людях от себя, и добро помнят ему
    if (r.milost) {
      const kto = zhivye(m, ktoIz(m, r.milost, ctx))[0], sam = delatel(m, ctx);
      if (kto && ctx.reshal.kto !== "igrok") {
        if (sam) out.push({ stroka: 10, text: zapomnit(m, kto.id, sam, "dobro", `${ctx.card.name}: ${kto.zh ? "отмечена" : "отмечен"} при людях`, s) });
      } else if (kto) {
        m.ramka.uStola = [...m.ramka.uStola.filter((x) => x !== kto.id), kto.id].slice(-B.marka.uStolaDo);
        out.push({ stroka: 12, text: `милость: ${kto.imya} ${kto.zh ? "позвана" : "позван"} к столу Сенешаля` }, { stroka: 10, text: zapomnit(m, kto.id, m.seneschal.kto, "dobro", `${ctx.card.name}: позван к столу`, s) });
      }
    }
    if (r.pravo && r.stupen) { m.ramka.prava[r.pravo] = r.stupen; out.push({ stroka: 12, text: `право «${r.pravo}» — ${r.stupen === "sam" ? "сам" : r.stupen === "krupnoe" ? "крупное — ко мне" : "всё ко мне"}` }); }
    else if (r.stupen) out.push({ stroka: 12, text: `рамка: ${r.komu ?? "советнику"} отдано, как исполнять` });
  }
  if (o.znayut) {
    const u = ctx.glavnyy, kto = ktoIz(m, o.znayut.kto, ctx)[0], n = u ? m.niti.find((x) => x.u === u && x.nit === o.znayut!.nit) : undefined;
    if (n && kto) {
      n.znayut = o.znayut.v > 0 ? [...new Set([...n.znayut, kto])] : n.znayut.filter((x) => x !== kto);
      if (o.znayut.derzhit) n.derzhit = kto;
      out.push({ stroka: 20, text: `о нити «${nitName(n.nit)}» ${o.znayut.v > 0 ? "узнал" : "забыл"}${chelovek(m, kto).zh ? "а" : ""} ${chelovek(m, kto).imya}` });
    }
  }
  if (o.podChuzhoyRukoy) out.push({ stroka: 25, text: "акт идёт дальше под чужой рукой" });
  return out;
}
// Ступень места на шаг. doVerkha: false — исход до верхней ступени не поднимает: «укрытие замка» из исхода (сторож на стене, служилый на зиму) чинит и держит замок,
// а острог — верх ступени и условие испытания — ставит работа.
function stupenMesta(m: Marka, id: DeckPlace, v: number, chto?: string, doVerkha = true, s?: Ref): Peremena {
  const mesto = m.mesta[id], i = PLACE_STEPS.findIndex((x) => x.id === mesto.stupen), kray = PLACE_STEPS.length - (doVerkha ? 1 : 2), j = v > 0 ? Math.max(i, Math.min(i + v, kray)) : Math.max(0, i + v);
  mesto.stupen = PLACE_STEPS[j].id;
  const name = DECK_PLACES.find((p) => p.id === id)!.name;
  // перемена на месте — след «место» (13.6, источник 5): ступень видна сразу
  if (s && j !== i) sledMesta(m, id, `${name}: ${PLACE_STEPS[j].name}`, s);
  return { stroka: 3, text: `${chto ? `${chto} ${shagSlovo(v)}: ` : ""}место «${name}» — ${PLACE_STEPS[j].name}${j === i ? ", ступень прежняя" : ""}` };
}
const ukr = (m: Marka, d: Derevnya): number => UKRYTIYA.findIndex((x) => x.id === m.kromka.ukrytie[d]);

// ---------- отложенный исход (10.2) ----------
// Срок словами → до какого момента; слов нет — ждёт условия marka.otlozhenoZhdyotMesyatsev месяцев.
function srokOtlozhennogo(m: Marka, d: CardDeferred, rng: Rng): { s: Kogda; do: Kogda } {
  const t = d.srok ? DEFER_TERMS[d.srok] : undefined, seychas = { ...m.vremya };
  if (t?.dekad) { const kogda = cherezDekad(seychas, rng.int(t.dekad[0], t.dekad[1])); return { s: kogda, do: d.esli.length ? cherezMesyatsev(kogda, B.marka.otlozhenoZhdyotMesyatsev) : kogda }; }
  if (t?.pora) {
    let k = cherezMesyatsev({ ...seychas, dekada: 1, otrezok: 1 }, 1);
    while (GOD[k.mesyats - 1] !== t.pora) k = cherezMesyatsev(k, 1);
    return { s: k, do: d.esli.length ? cherezMesyatsev(k, B.marka.otlozhenoZhdyotMesyatsev) : k };
  }
  return { s: seychas, do: cherezMesyatsev(seychas, B.marka.otlozhenoZhdyotMesyatsev) };
}
// Положить отложенные исходы варианта: записи с условием и сроком.
export function otlozhit(m: Marka, card: DeckCard, variant: number, ctx: IskhodCtx, s: Ref): Peremena[] {
  const out: Peremena[] = [];
  for (const [i, d] of (card.variants[variant].outcome.otlozhen ?? []).entries()) {
    const srok = srokOtlozhennogo(m, d, ctx.rng), reshal = delatel(m, ctx);
    m.otlozheno.push({
      id: ++m.schyot.otlozheno, s, card: card.id, variant, i, roli: ctx.roli, ...(ctx.gde ? { gde: ctx.gde } : {}), ...(reshal ? { reshal } : {}), ...(ctx.glavnyy ? { glavnyy: ctx.glavnyy } : {}),
      s_kogda: srok.s, do: srok.do,
    });
    out.push({ stroka: 21, text: `отложено: ${sTekstom(m, d.text, ctx.roli)}${d.srok ? ` — ${d.srok}` : ""}` });
  }
  return out;
}
const opredelenie = (o: Otlozheno): CardDeferred => (o.zapas ? { esli: [], text: o.zapas.text } : cardById(o.card).variants[o.variant].outcome.otlozhen![o.i]);
// Ветвь развилки: «по натуре» — выбирает тот, о ком условие, по меткам ветвей; «по случаю» — жребий.
function vybratVetv(m: Marka, o: Otlozheno, d: CardDeferred, rng: Rng): { vetv: CardBranch; kto?: PersonId } {
  // ветвь с условием возможна только при своём состоянии: «конь пал — занятый» — когда к смотру занят конь у соседа (И37в3)
  const zanyat = (m.khozyaystvo.koniKSmotru ?? []).some((x) => x.chto === KON_ZANYATYY && x.v > 0);
  const vetvi = d.vetvi!.filter((b) => b.tolko !== "kon_zanyat" || zanyat), rol = flatConds(d.esli).find((c) => c.rol && o.roli[c.rol])?.rol;
  const kto = (rol ? o.roli[rol][0] : undefined) ?? o.glavnyy ?? (o.reshal && o.reshal !== m.seneschal.kto ? o.reshal : undefined);
  if (vetvi.some((b) => b.po) && kto && !chelovek(m, kto).net) {
    const card: DeckCard = { ...cardById(o.card), variants: vetvi.map((b) => ({ text: b.text, words: [], likes: b.po ?? [], outcome: { text: b.text } })) };
    const luchshaya = otsenit(m, kto, card).map((x) => ({ ...x, tyaga: x.tyaga + rng.gauss() * B.marka.sluchayBaza })).reduce((a, b) => (b.tyaga > a.tyaga ? b : a));
    return { vetv: vetvi[luchshaya.i], kto };
  }
  return { vetv: rng.pick(vetvi) };
}
// Проверить отложенные исходы: чьё условие сошлось и срок пришёл — кладёт событие без карточки; чей срок вышел — гаснет. Зовётся на стыке декад.
// kakie — какие исходы смотреть: на стыке декад — все, кроме тех, что ждут смотра (naSmotre); их и дорогу к смотру проверяет сам смотр (sily.ts, khodSmotra).
export const zhdyotSmotra = (o: Otlozheno): boolean => !o.zapas && !!cardById(o.card).variants[o.variant].outcome.otlozhen?.[o.i]?.naSmotre;
type Pozvat = (card: string, s: Ref, roli: Record<string, PersonId[]>) => void;
export function proveritOtlozhennoe(m: Marka, rng: Rng, pozvat: Pozvat, kakie: (o: Otlozheno) => boolean = (o) => !zhdyotSmotra(o)): Ref[] {
  const out: Ref[] = [], seychas = schyotKogda(m.vremya);
  // жребий, что ждал смотра и не дождался: смотра в срок не было — гаснет
  m.otlozheno = m.otlozheno.filter((o) => !zhdyotSmotra(o) || schyotKogda(o.do) > seychas || kakie(o));
  for (const o of m.otlozheno.filter(kakie)) {
    if (schyotKogda(o.s_kogda) > seychas) continue;
    const d = opredelenie(o), card = cardById(o.card), mesto = o.gde && o.gde in m.mesta ? (o.gde as DeckPlace) : undefined;
    const ask: AskCtx = { card: o.card, zapis: o.s, roli: o.roli, mesto, sluchay: true, kto: o.glavnyy ?? (o.reshal && o.reshal !== m.seneschal.kto ? o.reshal : undefined) };
    const soshlos = povod(m, d.esli, ask);
    if (!soshlos && schyotKogda(o.do) > seychas) continue;
    m.otlozheno = m.otlozheno.filter((x) => x !== o);
    if (!soshlos) continue;
    const r = rng.fork(`отложено/${o.id}`), razvilka = d.vetvi ? vybratVetv(m, o, d, r) : undefined, vetv = razvilka?.vetv;
    const reshal: Reshal = razvilka?.kto ? { kto: "chelovek", id: razvilka.kto } : { kto: "nikto" };
    const n = zapisat(m, {
      chto: { rod: "bez_kartochki", vid: "otlozhennoe" }, text: sTekstom(m, vetv ? `${card.name}: ${d.text} — ${vetv.text}` : `${card.name}: ${d.text}`, o.roli), kto: o.roli, reshal,
      vidimost: zapis(m, o.s).vidimost === "skryto" ? "skryto" : "na_vidu", izZa: [o.s], ...(o.gde ? { gde: o.gde } : {}), metki: [d.text, ...(vetv ? [vetv.text] : [])],
    });
    const ctx: IskhodCtx = {
      card, roli: o.roli, ...(o.gde ? { gde: o.gde } : {}), ...(mesto === "nizhnyaya" || mesto === "verkhnyaya" ? { derevnya: mesto } : {}), reshal, rng: r,
      ...(o.glavnyy ? { glavnyy: o.glavnyy } : {}), ...(o.reshal && !chelovek(m, o.reshal).net ? { sdelal: o.reshal } : {}),
    };
    const pole = vetv ? vetv.pole : d.pole;
    if (pole) zapis(m, n).izmenilos.push(...primenit(m, pole, ctx, n));
    const bit = pole ? udar(pole) : undefined;
    if (bit) zapis(m, n).metki.push(bit);
    if (o.zapas) zapis(m, n).izmenilos.push(sdvinutZapas(m, o.zapas.chto, o.zapas.v, o.zapas.text));
    const dalshe = vetv?.card ?? d.card;
    if (dalshe) pozvat(dalshe, n, o.roli);
    out.push(n);
  }
  return out;
}

// ---------- «выше» и «дальше» (10.3) ----------
// «Выше»: условие подъёма на стол — хватает любого. Проверяется на стыке декад по записи события.
export const podnyalos = (m: Marka, z: Zapis, card: DeckCard): boolean =>
  !!card.vysheUsl?.length && lyuboe(m, card.vysheUsl, { card: card.id, zapis: z.n, roli: z.kto, mesto: z.gde && z.gde in m.mesta ? (z.gde as DeckPlace) : undefined });
// «Дальше»: на карточку — она ждёт своего повода с весом выше обычного; на нить — нить открывается у хозяина, если её у него ещё нет.
// Нить со ступенью исход двигает сам (поле nit); строка «дальше» без ступени только открывает.
export function dalshe(m: Marka, card: DeckCard, ctx: IskhodCtx, s: Ref, pozvat: (card: string, s: Ref, roli: Record<string, PersonId[]>) => void): void {
  for (const d of card.dalshe) {
    if (d.zametka || d.budet) continue;
    if (d.card) pozvat(d.card, s, ctx.roli);
  }
}
