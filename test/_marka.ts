// Общее для тестов нового ядра (src/sim/marka/): старт по семени и отпечаток описи.
// Старт дорог (сотни людей), поэтому для тестов, которые опись только читают, он берётся один раз на семя: nachalo(семя).
// Тест, который опись меняет, берёт свою: startMarka(семя). Копировать опись нельзя: черты в натуре — те же объекты, что в мешке.
import { createHash } from "node:crypto";
import { startMarka } from "../src/sim/marka/start";
import type { Marka } from "../src/sim/marka/state";

export const SEMENA = ["ледоход", "замок", "лес", "герцог", "test", "брод", "опушка", "мельница", "кромка", "вадела", "талица", "смотр"];
const cache = new Map<string, Marka>();
export function nachalo(semya: string): Marka {
  if (!cache.has(semya)) cache.set(semya, startMarka(semya));
  return cache.get(semya)!;
}
// Опись одной строкой: натура — именами натуры и черт, а не их данными, чтобы правка текста черты не меняла отпечаток.
export const dump = (m: Marka): string => JSON.stringify(m, (key, v) => (key === "natura" && v ? { ...v, nature: v.nature.id, traits: v.traits.map((t: { id: string }) => t.id) } : v));
export const digest = (text: string): string => createHash("sha256").update(text).digest("hex").slice(0, 16);
