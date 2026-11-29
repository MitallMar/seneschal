// Авторитет — строка описи 19 (задача И37в; замысел — docs/design/svyazi.md, раздел 33, решено 28.11.2026): вера людей, что слово Сенешаля сбудется.
// Растёт только за слово — закрытый жетон, «оказался прав»; падает за сорванное слово и публичное унижение; тратится на то, чего не купишь серебром:
// решение против совета, наказ, просьба без встречного. Каждая прибавка и трата идёт в ведомость — с причиной и записью журнала. Сверх потолка сгорает.
// Опора, «суд лично» и «обычай соблюдён» прототипа сюда не идут (33.2). Числа — ручки раздела marka в src/sim/balance.ts.
import { BALANCE as B } from "../balance";
import { clamp } from "../util";
import type { Marka, Ref, StrokaVedomosti } from "./state";

const znak = (v: number): string => `${v >= 0 ? "+" : "−"}${Math.abs(v)}`;
// Сдвинуть авторитет: v — прибавка или потеря; строка — в ведомость. Возвращает перемену по строке описи 19 — её несёт запись журнала.
export function avtoritetHod(m: Marka, v: number, chto: string, s?: Ref): { stroka: number; text: string } {
  const bylo = m.avtoritet, stalo = clamp(bylo + v, 0, B.marka.avtoritetPotolok), sgorelo = Math.max(0, bylo + v - B.marka.avtoritetPotolok);
  m.avtoritet = stalo;
  const stroka: StrokaVedomosti = { kogda: { ...m.vremya }, v: stalo - bylo, chto, ...(s ? { s } : {}), ...(sgorelo ? { sgorelo } : {}) };
  (m.vedomost ??= []).push(stroka);
  return { stroka: 19, text: `авторитет ${znak(v)} — ${chto}: стало ${stalo}${sgorelo ? `; сверх потолка сгорело ${sgorelo}` : ""}` };
}
// Потратить авторитет: хватает — списан; не хватает — трата «без веса»: что это значит, решает тот, кто тратит (приказ против совета — все проигравшие продавлены).
export function potratit(m: Marka, tsena: number, chto: string, s?: Ref): { khvatilo: boolean; stroka: number; text: string } {
  if (tsena <= 0) return { khvatilo: true, stroka: 19, text: `${chto}: даром` };
  if (m.avtoritet >= tsena) return { khvatilo: true, ...avtoritetHod(m, -tsena, chto, s) };
  (m.vedomost ??= []).push({ kogda: { ...m.vremya }, v: 0, chto, ...(s ? { s } : {}), bezVesa: true });
  return { khvatilo: false, stroka: 19, text: `авторитета нет — ${chto}: слово без веса` };
}
// Ведомость месяца: строки этого месяца по порядку.
export const vedomostMesyatsa = (m: Marka, god: number, mesyats: number): StrokaVedomosti[] => (m.vedomost ?? []).filter((x) => x.kogda.god === god && x.kogda.mesyats === mesyats);
export const strokaVedomosti = (x: StrokaVedomosti): string => (x.bezVesa ? `без веса — ${x.chto}` : `${znak(x.v)} — ${x.chto}${x.sgorelo ? ` (сгорело ${x.sgorelo})` : ""}`);
