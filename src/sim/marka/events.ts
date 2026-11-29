// Событие и хроника месяца (задача И37а; замысел — docs/design/svyazi.md, 4.3 и 5): общие типы движка месяца.
// Созревшее событие — карточка, у которой уже есть место, люди на ролях и уровень, а решения ещё нет. Хроника — что движок отдаёт наружу за месяц:
// по ней печатается «месяц текстом» и считаются мерки; в описи она не хранится — всё, что случилось, лежит в журнале причин.
import type { DealId, DeckCard, DeckPlace, Outside } from "../../data/deck";
import { DECK_PLACES, OUTSIDE, cardDecider } from "../../data/deck";
import type { Approach } from "../../data/types";
import type { Derevnya } from "../../data/marka/people";
import type { Gira, SlovoVarianta } from "./weigh";
import { chelovek, seatOf, type Kogda, type Marka, type Person, type PersonId, type PlanDela, type Ref, type Ritm } from "./state";
import { postSlovo } from "./derive";

// kto решает: слоты карточки — люди на них; «стол» — Сенешаль; glavnyy — главная роль: о ком карточка, если повод роль не назвал.
// ves — почему сборщик положил это: вес и что его подняло. pozvana — запись, чья строка «дальше» позвала карточку. okno — событие добрано под окно дела.
export interface Sobytie {
  n: number; card: DeckCard; gde?: DeckPlace | Outside; derevnya?: Derevnya; roli: Record<string, PersonId[]>; glavnyy?: PersonId; reshayut: PersonId[];
  stol: boolean; neZhdyot: boolean; izZa: Ref[]; ves: { v: number; pochemu: string[] }; pozvana?: Ref; okno?: true; delo?: number;
}
// Что стало с событием на отрезке: решил игрок; решили сами; легло в очередь стола; участники не сошлись — на стол; прошло мимо — за пределами марки Сенешаль не взял.
export type Itog = "igrok" | "sami" | "na_stol" | "ne_soshlis" | "mimo";
export interface Razygrano { ev: Sobytie; itog: Itog; zapis: Ref; vOkne: boolean; vybran: boolean; slova?: { i: number; slovo: SlovoVarianta; tyaga: number }[]; podkhod?: Approach }
// Отрезок: где Сенешаль и чем занят; что показало окно; что разыгралось; строки без выбора (ядро дела, отклик) — записями журнала; заметки сборщика.
export interface KhronikaOtrezka {
  kogda: Kogda; gde: (DeckPlace | Outside)[]; delo: DealId; razygrano: Razygrano[]; stroki: Ref[]; sborshchik: string[]; tikho: boolean;
}
export interface KhronikaDekady { dekada: number; plan: PlanDela; otrezki: KhronikaOtrezka[]; styk: Ref[] }
export interface KhronikaMesyatsa {
  god: number; mesyats: number; styk: Ref[]; plan: { zapis: Ref; dela: PlanDela[]; zaGlavnogo?: PersonId }; dekady: KhronikaDekady[];
  stol: Razygrano[]; zhdutStola: number; konets: Ref[]; byudzhet: Ritm["mesyats"]; tikhiy: boolean; zametki: string[];
}

// ---------- слова для текста и журнала ----------
export const mestoName = (gde?: DeckPlace | Outside): string => (gde ? (DECK_PLACES.find((p) => p.id === gde)?.name ?? OUTSIDE[gde as Outside]) : "марка");
// Как человека назвать в строке: должность и имя у набольшего, служба и имя у остальных.
export function ktoSlovo(m: Marka, id: PersonId): string {
  const p: Person = chelovek(m, id), s = seatOf(m, id);
  if (id === m.seneschal.kto) return `Сенешаль ${p.imya}`;
  if (s) return `${postSlovo(m, s)} ${p.imya}`;
  // у людей лора служба уже несёт имя («барон Ратибор»), а воевода зовётся по должности
  if (p.sluzhba && (p.sluzhba.includes(p.imya) || p.sluzhba === p.polnoe)) return p.sluzhba;
  return p.sluzhba ? `${p.sluzhba} ${p.polnoe}` : p.polnoe;
}
// Завязка и варианты со слотами: «{староста}» → имя человека на роли; слот без человека остаётся словом.
// Вставка по роду человека на слоте (И39б): «[ребёнок:сын|дочь]» — первая форма у мужчины и когда на слоте никого нет, вторая — у женщины.
export const VSTAVKA_PO_RODU = /\[([^\]:|]+):([^\]|]*)\|([^\]]*)\]/g;
export function sTekstom(m: Marka, text: string, roli: Record<string, PersonId[]>): string {
  return text
    .replace(VSTAVKA_PO_RODU, (_, slot: string, muzh: string, zhen: string) => (roli[slot]?.length && chelovek(m, roli[slot][0]).zh ? zhen : muzh))
    .replace(/\{([^}]+)\}/g, (_, slot: string) => (roli[slot]?.length ? roli[slot].map((id) => chelovek(m, id).imya).join(" и ") : slot));
}
export const reshaetStol = (card: DeckCard): boolean => cardDecider(card).kto === "seneschal";
export const giriText = (giri: Gira[]): string => giri.map((g) => `${g.chto} ${g.v > 0 ? "+" : "−"}${Math.abs(g.v).toFixed(1).replace(".", ",")}`).join(", ");
