// Выбор по весам (задача И37а; замысел — docs/design/svyazi.md, раздел 9): человек оценивает каждый вариант карточки, и выбирается вариант с наибольшей тягой.
// Тяга — среднее по меткам «кому по душе», минус удержки, которые против варианта («держит»), плюс наказ и немного случая. В журнал идут две-три главные гири.
// Из совета прототипа взята мысль (9.7): оценка всех вариантов, среднее по меткам, наказ как прибавка, случай от черты, помета «неожиданно». Числа — ручки раздела marka.
import type { CardLike, CardVariant, DeckCard, DeckPlace } from "../../data/deck";
import type { Approach, Hold, PoleKey, Sign, Want } from "../../data/types";
import { SIGNS } from "../../data/natura";
import { APPROACHES, HOLDS, WANTS } from "../../data/portrait";
import { EAR_POSTS, NAKAZY, type NakazDef } from "../../data/marka/ramka";
import { zapasKuda } from "../../data/marka/iskhody";
import { BALANCE as B } from "../balance";
import type { Rng } from "../rng";
import { round2 } from "../util";
import { chelovek, helperOf, schyotKogda, seatOf, znakomstvo, type Marka, type PersonId } from "./state";
import { estCherta, polyus, portretOf, razvernut, vesy } from "./people";

// Гиря — что и на сколько тянет вариант: плюс — за, минус — против.
export interface Gira { chto: string; v: number }
// Оценка варианта: тяга со случаем и без, гири от тяжёлой к лёгкой, что держит.
export interface Otsenka { i: number; variant: CardVariant; tyaga: number; bezSluchaya: number; giri: Gira[] }
// Где и о чём выбор: место события — для присмотра и наказа «на кромке»; карточка — для наказов по ролям.
// roli — кто на ролях события: по ним видно вариант-разговор, где собеседник — сам решающий.
export interface VesyCtx { mesto?: DeckPlace; card?: DeckCard; roli?: Record<string, PersonId[]> }

const WANT_IDS = WANTS.map((w) => w.id as string), HOLD_IDS = HOLDS.map((h) => h.id as string);
const wantName = (id: Want): string => WANTS.find((w) => w.id === id)!.name;
const holdName = (id: Hold): string => HOLDS.find((h) => h.id === id)!.name;
// Имя полюса, на котором человек стоит: метка «порядок» у вольного — гиря «вольность» со знаком минус.
function poleName(pole: PoleKey, v: number): string {
  const sign = SIGNS.find((s) => s.id === (pole.slice(0, -1) as Sign))!, plus = pole.endsWith("+") === v >= 0;
  return (plus ? sign.plus : sign.minus).toLowerCase();
}

// Под присмотром ли человек сейчас (9.3): место события освещено делом Сенешаля; рядом служит свой человек Сенешаля, чьё место — дела его должности;
// или за ним поставлен надзор (25.3). Свой человек, которого Сенешаль взял с собой, в эту декаду не смотрит (6.7).
export function podPrismotrom(m: Marka, id: PersonId, mesto?: DeckPlace): boolean {
  const osv = mesto ? m.mesta[mesto].osveshchenoDo : undefined;
  if (osv && schyotKogda(osv) >= schyotKogda(m.vremya)) return true;
  if (m.ramka.nadzor.some((n) => n.za === id)) return true;
  const post = (seatOf(m, id) ?? helperOf(m, id))?.post;
  return !!post && m.ushi.some((u) => !m.seneschal.sNim.includes(u.kto) && !chelovek(m, u.kto).net && !!EAR_POSTS.find((e) => e.id === u.gde)?.posty.includes(post));
}
// Удержка человека сейчас, в единицах портрета: ноль — как у всех. Верность — та, что у человека на счету (она растёт и падает от поступков Сенешаля);
// страх под присмотром выше.
export function uderzhka(m: Marka, id: PersonId, h: Hold, ctx: VesyCtx = {}): number {
  const p = chelovek(m, id), v = vesy(m, id).holds[h];
  if (h === "vernost" && p.vernost !== undefined) return round2(v - portretOf(m, id).holds.vernost + (p.vernost - B.marka.vernostStart));
  return h === "strakh" && podPrismotrom(m, id, ctx.mesto) ? v + B.marka.prismotrStrakh : v;
}
// Вклад метки «кому по душе» (9.1): полюс признака — признак ÷ 2,5 (делитель портрета, ручка natura.portrait.divisor); желание и удержка — их величина; «основа» — у Сенешаля его черта, у остальных — вполсилы от терпения и порядка.
export function vkladMetki(m: Marka, id: PersonId, like: CardLike, ctx: VesyCtx): Gira {
  const signs = razvernut(m, id).signs;
  if (like === "osnova") {
    if (id === m.seneschal.kto) return { chto: "основа", v: estCherta(chelovek(m, id), "krepkaya_osnova") ? 1 : 0 };
    return { chto: "основа", v: (B.marka.osnovaDolya * (signs.terpenie + signs.poryadok)) / B.natura.portrait.divisor };
  }
  if (WANT_IDS.includes(like)) return { chto: wantName(like as Want), v: vesy(m, id).wants[like as Want] };
  if (HOLD_IDS.includes(like)) return { chto: holdName(like as Hold), v: uderzhka(m, id, like as Hold, ctx) };
  const v = polyus(signs, like as PoleKey) / B.natura.portrait.divisor;
  return { chto: poleName(like as PoleKey, v), v };
}

// ---------- наказ (25.2): вариант по наказу — прибавка, вариант против — держит «правило» ----------
const POLYA: Record<string, (v: CardVariant, card?: DeckCard) => boolean> = {
  khleb_vniz: (v) => !!v.outcome.khleb && zapasKuda(v.outcome.khleb) < 0,
  seno_vniz: (v) => !!v.outcome.seno && zapasKuda(v.outcome.seno) < 0,
  trata: (v) => v.outcome.serebro === -1,
  bolshaya_trata: (v) => v.outcome.serebro === -2,
  dvor_minus: (v) => (v.outcome.dvory ?? 0) < 0,
  doverie_sosedey_vniz: (v) => v.outcome.doverie === -1,
  zheton_ugroza: (v) => v.outcome.zhetonHod?.chto === "ugroza",
  zheton_sorvan: (v) => v.outcome.zhetonHod?.chto === "sorvan",
  likho_vverkh: (v) => v.outcome.likho === 1,
  shkaly_palaty_vniz: (v) => !!v.outcome.shkala?.some((s) => (s.scale === "raspolozhenie" && s.v < 0) || (s.scale === "podozrenie" && s.v > 0)),
  beglye_sverkh_prava: (v, card) => (v.outcome.dvory ?? 0) > 0 && !!card?.who.some((w) => w.slot === "беглый" || w.slot === "беглые"),
};
export function protivNakaza(n: NakazDef, v: CardVariant, ctx: VesyCtx = {}): boolean {
  const p = n.protiv, tut = !p.gde || p.gde === ctx.mesto;
  if (p.slova?.some((w) => v.words.includes(w)) && tut) return true;
  if (p.derzhit?.some((h) => (v.derzhit as Hold[] | undefined)?.includes(h))) return true;
  if (p.nit && v.outcome.nit?.nit === p.nit && !v.outcome.nit.kak) return true;
  return !!p.polya?.some((pole) => POLYA[pole](v, ctx.card));
}
export const poNakazu = (n: NakazDef, v: CardVariant): boolean => n.za.some((w) => v.words.includes(w));

// ---------- оценка ----------
// Оценить варианты карточки за человека, без случая. Удержка держит вариант: у человека с обычной удержкой снимает marka.derzhitBaza, у крепкой — больше, у слабой — почти ничего.
export function otsenit(m: Marka, id: PersonId, card: DeckCard, ctx: VesyCtx = {}): Otsenka[] {
  const c: VesyCtx = { ...ctx, card }, nakazy = m.ramka.nakazy.filter((x) => x.komu === id).map((x) => NAKAZY.find((n) => n.id === x.nakaz)!);
  return card.variants.map((variant, i) => {
    const metki = variant.likes.map((like) => vkladMetki(m, id, like, c)), n = Math.max(1, metki.length);
    const giri: Gira[] = metki.map((g) => ({ chto: g.chto, v: g.v / n }));
    for (const h of variant.derzhit ?? []) giri.push({ chto: `держит ${holdName(h)}`, v: -Math.max(0, B.marka.derzhitBaza + uderzhka(m, id, h, c)) });
    // запрет Сенешаля на это дело — ответ «не делай» на вопрос права (24.3): сделать против — вариант держит «правило»
    if (m.ramka.zaprety?.some((x) => x.kto === id && x.card === card.id && x.variant === i)) giri.push({ chto: "держит правило: запрет Сенешаля", v: -Math.max(0, B.marka.derzhitBaza + uderzhka(m, id, "pravilo", c)) });
    for (const nakaz of nakazy) {
      const pravilo = uderzhka(m, id, "pravilo", c);
      if (protivNakaza(nakaz, variant, c)) giri.push({ chto: `держит правило: наказ «${nakaz.name}»`, v: -Math.max(0, B.marka.derzhitBaza + pravilo) });
      else if (poNakazu(nakaz, variant)) giri.push({ chto: `наказ «${nakaz.name}»`, v: B.marka.nakazPribavka * Math.max(0, 1 + (pravilo + uderzhka(m, id, "vernost", c)) / 2) });
    }
    const tyaga = round2(giri.reduce((s, g) => s + g.v, 0));
    return { i, variant, tyaga, bezSluchaya: tyaga, giri: giri.map((g) => ({ chto: g.chto, v: round2(g.v) })).filter((g) => g.v !== 0).sort((a, b) => Math.abs(b.v) - Math.abs(a.v)) };
  });
}
const luchshiy = (list: Otsenka[], po: (o: Otsenka) => number): Otsenka => list.reduce((a, b) => (po(b) > po(a) ? b : a));
// Выбрать за человека: к тяге каждого варианта — немного случая, по полю «случай» портрета: у терпеливого меньше, у вспыльчивого больше (9.1).
// «Неожиданно» — выбрал не то, что выбрал бы без случая (9.7). sluchay — сколько случая: по умолчанию — от портрета.
export function vybratPoVesam(m: Marka, id: PersonId, card: DeckCard, rng: Rng, ctx: VesyCtx = {}, sluchay?: number): { otsenki: Otsenka[]; vybor: Otsenka; neozhidanno: boolean } {
  const otsenki = otsenit(m, id, card, ctx);
  if (!otsenki.length) throw new Error(`У карточки ${card.id} нет вариантов: выбирать не из чего`);
  const shum = sluchay ?? Math.max(0, B.marka.sluchayBaza + B.marka.sluchayCherta * portretOf(m, id).sluchay);
  for (const o of otsenki) {
    const s = round2(rng.gauss() * shum);
    o.tyaga = round2(o.bezSluchaya + s);
    if (s) o.giri.push({ chto: "случай", v: s });
  }
  // слова Сенешаля не его слова (И37е): вариант «только Сенешаль» и разговор с самим собой («Пообещать долю» писарю — писарем) советник не берёт
  const neEgo = (o: Otsenka): boolean => id !== m.seneschal.kto && (!!o.variant.tolkoSeneshal || (!!o.variant.razgovor && !!ctx.roli?.[o.variant.razgovor]?.includes(id)));
  const svoi = otsenki.filter((o) => !neEgo(o)), iz = svoi.length ? svoi : otsenki;
  const vybor = luchshiy(iz, (o) => o.tyaga);
  return { otsenki, vybor, neozhidanno: vybor !== luchshiy(iz, (o) => o.bezSluchaya) };
}
// Главные гири выбранного варианта — «что перевесило»: две-три самые тяжёлые.
export const glavnyeGiri = (o: Otsenka, n = 3): Gira[] => [...o.giri].sort((a, b) => Math.abs(b.v) - Math.abs(a.v)).slice(0, n);

// ---------- Сенешаль: слово у варианта (9.5; koncept-3.md, 13.2) ----------
export type SlovoVarianta = "po_dushe" | "vsyo_ravno" | "protiv_dushi" | "kruto_protiv";
export const SLOVA_VARIANTA: Record<SlovoVarianta, string> = { po_dushe: "по душе", vsyo_ravno: "всё равно", protiv_dushi: "против души", kruto_protiv: "круто против" };
export function slovoVarianta(tyaga: number): SlovoVarianta {
  const M = B.marka;
  return tyaga >= M.poDushe ? "po_dushe" : tyaga >= M.protivDushi ? "vsyo_ravno" : tyaga >= M.krutoProtiv ? "protiv_dushi" : "kruto_protiv";
}
// На сколько выбор двигает тяготу: против души — растёт, круто против — сильнее, по душе — отпускает; вариант, который карточка называет тяжёлым, прибавляет сверх того.
export function tyagotaZa(slovo: SlovoVarianta, variant: CardVariant): number {
  const M = B.marka, zaSlovo = slovo === "kruto_protiv" ? M.tyagotaKruto : slovo === "protiv_dushi" ? M.tyagotaProtiv : slovo === "po_dushe" ? -M.tyagotaPoDushe : 0;
  return zaSlovo + (variant.outcome.tyagota ? M.tyagotaKartochki : 0);
}

// ---------- подход — приём внутри варианта-разговора (9.4) ----------
export type PodkhodItog = "rabotaet" | "obychno" | "ne_deystvuet";
export const podkhodItog = (m: Marka, sobesednik: PersonId, podkhod: Approach): PodkhodItog => {
  const a = portretOf(m, sobesednik).approach;
  return a.da.includes(podkhod) ? "rabotaet" : a.net.includes(podkhod) ? "ne_deystvuet" : "obychno";
};
// Что Сенешаль знает о подходе к человеку: кого знает — тому известны подходы, что действуют; чужому и знакомому в лицо — вслепую, из общего списка.
export const izvestnyePodkhody = (m: Marka, sobesednik: PersonId): Approach[] =>
  (["znaet", "znaet_khorosho"].includes(znakomstvo(m, sobesednik)) ? portretOf(m, sobesednik).approach.da : []);
export const VSE_PODKHODY: Approach[] = APPROACHES.map((a) => a.id);
export const podkhodName = (id: Approach): string => APPROACHES.find((a) => a.id === id)!.name;
