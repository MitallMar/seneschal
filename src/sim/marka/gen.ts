// Общее для генератора старта (задача И36): как заводится человек — номер, зерно, имя, здоровье, метка — и мелкие помощники выбора.
// Случайность — только Rng от семени партии; у каждого слоя свой ряд, чтобы новый слой не сдвигал прежних людей.
import type { Circle } from "../../data/deck";
import type { Let, Zhivyot } from "../../data/marka/people";
import { BALANCE as B } from "../balance";
import { Rng } from "../rng";
import { makeName, newNameBook, type NameBook, type NameGroup } from "../names";
import { birthHealth, type Family } from "../health";
import { originById } from "../natura";
import type { Dom, DvorId, Marka, Person, PersonId, Yadro } from "./state";

// g.r(слой) — свой ряд случайности слоя; krug — имена совета и ближнего круга: в них не больше двух имён одного склада (imena.md).
export interface Gen { m: Marka; book: NameBook; krug: string[]; r: (sloy: string) => Rng }
export const novyyGen = (m: Marka): Gen => ({ m, book: newNameBook(), krug: [], r: (sloy) => new Rng(`${m.semya}/${sloy}`) });

export const izRamki = (rng: Rng, [a, b]: Let): number => rng.int(a, b);
// Поровну: сын или дочь, отец или мать.
export const monetka = (rng: Rng): boolean => rng.int(0, 1) === 1;
// Выбор по весам; нулевой вес — не выпадает. Пусто или все веса нулевые — undefined.
export function vybrat<T>(rng: Rng, items: T[], ves: (x: T) => number): T | undefined {
  const ws = items.map(ves), total = ws.reduce((s, v) => s + v, 0);
  if (!items.length || total <= 0) return undefined;
  let r = rng.next() * total;
  for (let i = 0; i < items.length; i++) { r -= ws[i]; if (r < 0) return items[i]; }
  return items[items.length - 1];
}

export interface NovyyChelovek {
  vozrast: number; gde: Zhivyot; origin: string; krug?: Circle; zh?: boolean; dvor?: DvorId; dom?: Dom; otets?: PersonId; mat?: PersonId; suprug?: PersonId;
  imya?: string; yadro?: Yadro; semya?: Family; vKrugu?: boolean; sluzhba?: string;
}
// Завести человека: у каждого с начала партии — зерно, имя, возраст, происхождение, здоровье, круг (строка описи 6). Натуры пока нет: она разворачивается по зерну.
export function novyy(g: Gen, a: NovyyChelovek): Person {
  const m = g.m, id = `ch${++m.schyot.lyudi}`, zerno = `${m.semya}/${id}`, rng = new Rng(`${zerno}/рождение`);
  const zh = !!a.zh, otets = a.otets ? m.lyudi[a.otets] : undefined, muzh = zh && a.suprug ? m.lyudi[a.suprug] : undefined;
  const named = a.imya ? { name: a.imya, full: a.imya } : makeName(rng, g.book, {
    group: originById(a.origin).names[0] as NameGroup, female: zh, place: a.gde, generation: Math.floor(a.vozrast / B.marka.pokolenieLet),
    father: otets?.imya, husband: muzh?.imya, circle: a.vKrugu ? g.krug : undefined,
  });
  if (a.vKrugu) g.krug.push(named.name);
  const p: Person = {
    id, zerno, imya: named.name, polnoe: named.full, rodilsya: 1 - a.vozrast, gde: a.gde, origin: a.origin, krug: a.krug ?? "ostalnye",
    zdorovye: birthHealth(rng.fork("здоровье"), a.semya),
  };
  if (zh) p.zh = true;
  if (a.dvor) p.dvor = a.dvor;
  if (a.dom) p.dom = a.dom;
  if (a.otets) p.otets = a.otets;
  if (a.mat) p.mat = a.mat;
  if (a.suprug) { p.suprug = a.suprug; m.lyudi[a.suprug].suprug = id; }
  if (a.yadro) p.yadro = a.yadro;
  if (a.sluzhba) p.sluzhba = a.sluzhba;
  // метка прилива: у полукровки лесной крови — почти наверняка (cherty-dannye.md, раздел 10), у остальных — редкость
  if (a.origin === "polukrovka" || rng.fork("метка").chance(B.marka.metkaShans)) p.metka = true;
  m.lyudi[id] = p;
  return p;
}
