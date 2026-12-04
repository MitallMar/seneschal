// Стороны, шкалы сил и слава марки — строки описи 14, 15 и 31 (замысел — docs/design/svyazi.md, 35 и 42): как их двигают исходы карточек, жетоны и обмен.
// Вынесено из outcome.ts (И37в): доверие стороны читают и исходы, и жетоны, и обмен.
import { FORCES } from "../../data/forces";
import type { ForceId } from "../../data/deck";
import { FAME, TRUST_STEPS, type FameId, type SideId } from "../../data/marka/sides";
import { BALANCE as B } from "../balance";
import { clamp } from "../util";
import type { Marka } from "./state";

const shagSlovo = (v: number): string => (v > 0 ? "вверх" : "вниз");
// Доверие стороны (35; ответ автора на вопрос И37а, 7): обычный исход — шаг мелкого счёта под ступенью; ступень сдвигается, когда счёт в одну сторону дошёл до
// marka.doverieShagov. srazu — «на два» и срыв большого слова: ступень двигается сразу, на v шагов; do_ — исход называет ступень. Стороны пока нет (храм без жреца) — ничего.
export function doverie(m: Marka, side: SideId, v: number, kak: { srazu?: boolean; do_?: string } = {}): string | null {
  const cur = m.storony[side];
  if (!cur) return null;
  const i = TRUST_STEPS.findIndex((x) => x.id === cur), poSlovu = kak.do_ ? TRUST_STEPS.findIndex((x) => x.name === kak.do_) : -1, kray = TRUST_STEPS.length - 1;
  let j = i, schyot = 0;
  if (poSlovu >= 0) j = poSlovu;
  else if (kak.srazu) j = clamp(i + v, 0, kray);
  else {
    schyot = (m.doverieSchyot[side] ?? 0) + Math.sign(v);
    if (Math.abs(schyot) >= B.marka.doverieShagov) { j = clamp(i + Math.sign(schyot), 0, kray); schyot = 0; }
    else if (i === (v > 0 ? kray : 0)) schyot = 0;
  }
  m.doverieSchyot[side] = schyot;
  if (j !== i) { m.storony[side] = TRUST_STEPS[j].id; return `доверие — «${TRUST_STEPS[j].name}»`; }
  if (schyot) return `доверие ${shagSlovo(v)}: шаг ${Math.abs(schyot)} из ${B.marka.doverieShagov} до ступени «${TRUST_STEPS[clamp(i + Math.sign(schyot), 0, kray)].name}»`;
  return v ? `доверие ${shagSlovo(v)} — ${i === (v > 0 ? kray : 0) ? "дальше некуда" : `«${TRUST_STEPS[i].name}», счёт сошёл на нет`}` : null;
}
export const SIDE_NAMES: Record<SideId, string> = {
  nizhnyaya: "нижняя деревня", verkhnyaya: "верхняя деревня", sluzhilye: "служилые", lesnye: "лесные", zaimodavets: "заимодавец", sosedi: "соседи", khram: "храм", palata: "палата",
};
// Шкала силы словом (sily.md, 3.2): под словом лежит счёт поводов — ступень меняется, когда поводов в одну сторону набралось marka.silaPovodov.
// v — сколько поводов «вверх» или «вниз». srazu — ступень двигается сразу, на v шагов: сорванный жетон, недоимка в книгу, вскрывшаяся ложь, слово приговора;
// do_ — повод называет ступень. Ступени расположения записаны от лучшей к худшей: «вверх» — к началу списка; у остальных шкал — к концу.
export const shkalaName = (sila: ForceId, scale: string): string => FORCES.find((f) => f.id === sila)!.scales.find((x) => x.id === scale)!.name;
export function shkalaSily(m: Marka, sila: ForceId, scale: string, v: number, kak: { srazu?: boolean; do_?: string } = {}): string {
  const st = m.sily[sila], steps = FORCES.find((f) => f.id === sila)!.scales.find((x) => x.id === scale)!.steps.map((x) => x.name), cur = steps.indexOf(st.shkaly[scale]);
  const kray = steps.length - 1, znak = scale === "raspolozhenie" ? -1 : 1, name = shkalaName(sila, scale), poSlovu = kak.do_ ? steps.indexOf(kak.do_) : -1, porog = B.marka.silaPovodov;
  let j = cur, schyot = 0;
  if (poSlovu >= 0) j = poSlovu;
  else if (kak.srazu) j = clamp(cur + znak * v, 0, kray);
  else {
    schyot = (st.schyot?.[scale] ?? 0) + v;
    const dalshe = (): number => j + znak * Math.sign(schyot), mozhno = (): boolean => dalshe() >= 0 && dalshe() <= kray;
    while (Math.abs(schyot) >= porog && mozhno()) { j = dalshe(); schyot -= Math.sign(schyot) * porog; }
    // дальше края шкале идти некуда: счёт в эту сторону не копится
    if (schyot && !mozhno()) schyot = 0;
  }
  (st.povod ??= {})[scale] = { ...m.vremya };
  (st.schyot ??= {})[scale] = schyot;
  st.shkaly[scale] = steps[j];
  if (j !== cur) return `${name} ${shagSlovo(v)}: «${steps[j]}»`;
  if (schyot) return `${name} ${shagSlovo(v)}: повод ${Math.abs(schyot)} из ${porog} до «${steps[clamp(j + znak * Math.sign(schyot), 0, kray)]}»`;
  const uKraya = j + znak * Math.sign(v) < 0 || j + znak * Math.sign(v) > kray;
  return `${name} ${shagSlovo(v)} — «${steps[j]}», ${uKraya ? "дальше некуда" : "счёт поводов сошёл на нет"}`;
}
// Слава марки: одна из четырёх сторон славы — на шаг, от −2 «худо» до +2 «добро».
export const slavaSlovo = (id: FameId, dobrym: boolean): string => { const f = FAME.find((x) => x.id === id)!; return dobrym ? f.dobrym : f.khudym; };
export function slavaHod(m: Marka, id: FameId, v: number, slovo?: string): string {
  m.slava[id] = clamp(m.slava[id] + v, -2, 2);
  return `слава марки ${shagSlovo(v)} — «${slavaSlovo(id, m.slava[id] >= 0)}»${slovo ? `: «${slovo}»` : ""}`;
}
