// Год дорожки — двенадцать месяцев и семь пор календаря (задача И36; замысел — docs/design/svyazi.md, 31; koncept-3.md, 5.1).
// Пора — слово календаря из CARD_WHEN: ею назван срок карточки и жетона. Раскладка года решена автором 28.11.2026 (srez.md, 12, ответ 1):
// ледоход — месяц, сев — месяц, межень — два, жатва — два, торг — месяц, санный путь — два, зима — три. Чисел здесь нет: год записан списком месяцев.
import type { CardWhen } from "../deck";

export type Pora = Exclude<CardWhen, "lyuboy">;
// Месяцы года по порядку: первый — ледоход. Пора длится столько месяцев, сколько раз названа подряд.
export const GOD: Pora[] = ["ledokhod", "sev", "mezhen", "mezhen", "zhatva", "zhatva", "torg", "sanny_put", "sanny_put", "zima", "zima", "zima"];
// Что стоит на дорожке года по календарю (svyazi.md, 31, слой 1), словами документа.
export const KALENDAR: Record<Pora, string[]> = {
  ledokhod: ["смотр"],
  sev: ["сев", "волна пришлых"],
  mezhen: ["покосы"],
  zhatva: ["жатва"],
  torg: ["подать", "рост", "соль и железо", "сход", "волна пришлых"],
  sanny_put: ["выездной суд", "приговор года", "съезд у его светлости"],
  zima: ["зверь", "огни", "сено до ледохода"],
};
// Страда — руки заняты своим полем (svyazi.md, 40.4): сев, покос, жатва.
// Пора словом — как её пишут дорожка жетонов и журнал.
export const PORA_SLOVA: Record<Pora, string> = { ledokhod: "ледоход", sev: "сев", mezhen: "межень", zhatva: "жатва", torg: "осенний торг", sanny_put: "санный путь", zima: "зима" };
export const STRADA: Pora[] = ["sev", "mezhen", "zhatva"];
// Скот в стойле и ест сено: от санного пути до травы. Трава — с сева; новь — хлеб нового урожая — с жатвы (svyazi.md, 44.1).
export const STOYLO: Pora[] = ["sanny_put", "zima", "ledokhod"];
export const NOV: Pora = "zhatva";

// ---------- срок жетона — по его слову (svyazi.md, 31; решено 28.11.2026, задача И36а) ----------
// «К поре» («жрец к покосу», «тын к лету») — первый месяц поры; «до поры» («сруб под крышу до снега») — месяц перед ней; без предлога — последний месяц поры.
export type SrokKak = "k" | "do" | "v";
export const SROK_KAK: Record<SrokKak, string> = { k: "к поре — первый месяц поры", do: "до поры — месяц перед ней", v: "без предлога — последний месяц поры" };
// Месяц года, в который выходит срок, и сдвиг года: «до ледохода» — последний месяц года перед ним.
export function srokMesyats(pora: Pora, kak: SrokKak = "v"): { mesyats: number; god: 0 | -1 } {
  const pervyy = GOD.indexOf(pora) + 1;
  if (kak === "k") return { mesyats: pervyy, god: 0 };
  if (kak === "v") return { mesyats: GOD.lastIndexOf(pora) + 1, god: 0 };
  return pervyy > 1 ? { mesyats: pervyy - 1, god: 0 } : { mesyats: GOD.length, god: -1 };
}
// Слова срока, как их пишут карточки и список жетонов, → пора: «к покосу» и «к лету» — межень, «до снега» — санный путь, «к осени» — торг.
export const SROK_SLOVA: Record<string, Pora> = {
  "смотру": "ledokhod", "ледоходу": "ledokhod", "ледохода": "ledokhod", "севу": "sev", "сева": "sev", "покосу": "mezhen", "покоса": "mezhen", "лету": "mezhen", "лета": "mezhen",
  "нови": "zhatva", "жатве": "zhatva", "жатвы": "zhatva", "торгу": "torg", "торга": "torg", "осени": "torg", "снега": "sanny_put", "снегу": "sanny_put", "зиме": "zima", "зимы": "zima",
};
// Срок из слов: предлог даёт «к» или «до», слово за ним — пору; «с покоса» (И37ж) — когда пора прошла: её последний месяц.
// Слов срока нет — null: срок у жетона назван полем или его нет.
export function srokIzSlov(text: string): { pora: Pora; kak: SrokKak } | null {
  for (const m of text.toLowerCase().matchAll(/(?:^|[\s«(])(к|до|с)\s+(?:первому\s+)?([а-яё]+)/g)) {
    const pora = SROK_SLOVA[m[2]];
    if (pora) return { pora, kak: m[1] === "к" ? "k" : m[1] === "до" ? "do" : "v" };
  }
  return null;
}
