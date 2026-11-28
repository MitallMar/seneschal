// Год дорожки — двенадцать месяцев и семь пор календаря (задача И36; замысел — docs/design/svyazi.md, 31; koncept-3.md, 5.1).
// Пора — слово календаря из CARD_WHEN: ею назван срок карточки и жетона. Сколько месяцев длится пора, документы не называют:
// раскладка ниже — предложение разметки (вопрос автору в srez.md, «Как сделано (И36)»). Чисел здесь нет: год записан списком месяцев.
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
export const STRADA: Pora[] = ["sev", "mezhen", "zhatva"];
// Скот в стойле и ест сено: от санного пути до травы. Трава — с сева; новь — хлеб нового урожая — с жатвы (svyazi.md, 44.1).
export const STOYLO: Pora[] = ["sanny_put", "zima", "ledokhod"];
export const NOV: Pora = "zhatva";
