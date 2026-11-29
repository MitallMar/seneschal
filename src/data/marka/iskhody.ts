// Слова исходов колоды → что движок меняет в состоянии (задача И37а; замысел — docs/design/svyazi.md, 10.1–10.2).
// Колода пишет часть исходов словами: хлеб и сено, сторону в «отношениях», срок отложенного исхода, сторону славы. Здесь — как эти слова читает движок.
// Таблицы закрытые: тест сверяет их с колодой — слово, которого здесь нет, не пройдёт. Чисел нет: шаг запаса и сроки в декадах — ручки раздела marka.
import type { Pora } from "./calendar";
import type { FameId, SideId } from "./sides";

// ---------- хлеб и сено словами: сдвиг запаса замка на шаг (10.1) ----------
// +1 — запаса больше, −1 — меньше, 0 — запас замка сейчас не меняется: слово о чужом сене или о том, что будет позже (STOCK_LATER).
export const STOCK_WORDS: Record<string, 1 | 0 | -1> = {
  // хлеб
  "доля зерна — вдове": -1, "полоса не сеяна": 0, "семена в долг до сева": -1, "помол медленнее": 0, "десятый сноп — храму": -1, "мельник берёт мукой": -1,
  "хлеба впритык до ледохода": -1, "хлеба хватит": 1, "хлеба меньше": -1,
  // сено
  "покос стоит месяц": -1, "сена меньше": -1, "сено вернут натрое — по решению выездного суда": 1, "сено своё": 1, "сено ушло": -1, "клин потерян": -1, "клин вернулся": 1,
  "сено дозору": -1, "сено палаты продано соседу": 0, "сено — на коней воеводы": -1, "сена впритык": -1, "сено есть": 1, "сена хватает": 1, "в замке сена впритык": -1,
  "сено взято": 0, "сено будет": 1, "сена в марке впритык": -1,
};
// Слово о том, что будет позже (ответ автора на вопрос И37а, 4): запас меняется отложенным исходом — в ближайшую такую пору, на шаг.
export const STOCK_LATER: Record<string, { pora: Pora; v: 1 | -1; text: string }> = {
  "полоса не сеяна": { pora: "zhatva", v: -1, text: "полоса не сеяна: нови меньше" },
};
// Куда слово ведёт запас — сейчас или позже: по нему наказ «беречь хлеб» узнаёт вариант против себя.
export const zapasKuda = (slovo: string): 1 | 0 | -1 => STOCK_LATER[slovo]?.v ?? STOCK_WORDS[slovo] ?? 0;

// ---------- «отношения» со словом вместо слота: сторона обмена или никто (10.1: группа — доверие стороны) ----------
// svoya — деревня, где случилось событие; обе — обе деревни. null — не сторона: исход остаётся строкой журнала.
export type GroupSide = SideId[] | "svoya" | null;
export const GROUP_SIDES: Record<string, GroupSide> = {
  "деревня": "svoya", "своя деревня": "svoya", "деревни": ["nizhnyaya", "verkhnyaya"], "дворы": ["nizhnyaya", "verkhnyaya"], "верхние": ["verkhnyaya"], "нижние": ["nizhnyaya"],
  "сосед": ["sosedi"], "соседи": ["sosedi"], "деревня соседа": ["sosedi"], "Ратибор": ["sosedi"], "Каменный Лог": ["sosedi"],
  "служилые": ["sluzhilye"], "лесные": ["lesnye"], "храм": ["khram"], "кредиторы": ["zaimodavets"],
  "старожилы": null, "вернувшаяся родня": null, "соседи по дворам": null, "туллы": null, "её мать": null, "род невесты": null, "обозники": null, "позванный": null,
  "старосты": null, "другой староста": null, "человек": null, "родня осуждённого": null, "родители": null, "подросток": null, "старики": null, "меченые": null,
  "челядь": null, "совет": null, "вдовы": null,
};

// ---------- срок отложенного исхода словами (10.2) ----------
// dekad — через сколько декад, от и до; pora — в ближайшую такую пору. Слов срока нет — исход ждёт своего условия до ручки marka.otlozhenoZhdyotMesyatsev.
export interface DeferTerm { dekad?: [number, number]; pora?: Pora }
export const DEFER_TERMS: Record<string, DeferTerm> = {
  "через декаду": { dekad: [1, 1] }, "через месяц": { dekad: [3, 3] }, "через месяц-два": { dekad: [3, 6] }, "через сезон": { dekad: [9, 9] }, "полгода": { dekad: [18, 18] },
  "через год": { dekad: [36, 36] }, "не скоро": { dekad: [9, 18] }, "позже": { dekad: [3, 9] },
  "весной": { pora: "ledokhod" }, "осенью": { pora: "torg" }, "до осени": { pora: "torg" }, "как решит выездной суд": { pora: "sanny_put" }, "к покосу": { pora: "mezhen" },
  "до пятой зимы": { pora: "zima" }, "до десятой зимы": { pora: "zima" },
};

// ---------- слава марки: слово исхода → сторона славы (svyazi.md, 42; ответ автора на вопрос И37а, 5) ----------
// Исход называет славу словом («здесь выдают») — сторона по таблице; не называет — сторона по смыслу исхода стоит у него самого (поле storona в колоде).
// null — слово в славу не входит: «здесь строго» — рука против лиха, исход остаётся строкой летописи.
export const FAME_WORDS: Record<string, FameId | null> = {
  "здесь строго": null, "здесь выдают": "prinimayut", "здесь не выдают": "prinimayut", "здесь не принимают": "prinimayut", "здесь принимают": "prinimayut",
};

// ---------- руки заняты до срока (10.1; svyazi.md, 40.4; задача И37г1) ----------
// Чьи руки: деревни события, служилых или челяди замка; null — не руки, а человек или конь: исход остаётся строкой журнала.
// skolko — сколько, словом: «немного» — двое-трое, «десяток» — артель, «деревня» — мужики деревни; числа — ручки marka.rukiNemnogo, rukiDesyatok, rukiDerevnya.
export type RukiChyi = "derevnya" | "sluzhilye" | "chelyad";
export type RukiSkolko = "nemnogo" | "desyatok" | "derevnya";
const ruki = (chyi: RukiChyi, skolko: RukiSkolko) => ({ chyi, skolko });
export const RUKI_KTO: Record<string, { chyi: RukiChyi; skolko: RukiSkolko } | null> = {
  "{мужик}": null, "мерин старосты": null, "писарь": null,
  "двое из челяди": ruki("chelyad", "nemnogo"),
  "двое служилых": ruki("sluzhilye", "nemnogo"), "дозор на берегу": ruki("sluzhilye", "nemnogo"), "люди десятника": ruki("sluzhilye", "desyatok"),
  "служилые десятника": ruki("sluzhilye", "desyatok"), "служилые": ruki("sluzhilye", "desyatok"), "четверо служилых": ruki("sluzhilye", "desyatok"),
  "четверо служилых и десятник": ruki("sluzhilye", "desyatok"),
  "руки": ruki("derevnya", "nemnogo"), "руки на сруб": ruki("derevnya", "nemnogo"), "мужики на ямах": ruki("derevnya", "nemnogo"), "люди на вышках": ruki("derevnya", "nemnogo"),
  "люди при ставском обозе": ruki("derevnya", "nemnogo"),
  "люди и кони": ruki("derevnya", "desyatok"), "руки и кони": ruki("derevnya", "desyatok"), "мужики на гати": ruki("derevnya", "desyatok"), "мужики с рогатинами": ruki("derevnya", "desyatok"),
  "деревня": ruki("derevnya", "derevnya"), "мужики деревни": ruki("derevnya", "derevnya"), "люди марки": ruki("derevnya", "derevnya"),
};
// До какого срока: dekad — на столько декад; pora — до начала этой поры; otrezok — до конца отрезка: «на ночь», «на день» — руки вернутся раньше, чем их хватятся.
export interface RukiSrok { dekad?: number; pora?: Pora; otrezok?: true }
export const RUKI_DO: Record<string, RukiSrok> = {
  "на ночь": { otrezok: true }, "на день": { otrezok: true }, "пока служилых везут к смотру": { dekad: 1 }, "на неделю дольше": { dekad: 1 },
  "две декады": { dekad: 2 }, "две недели": { dekad: 2 }, "на месяц": { dekad: 3 }, "месяц": { dekad: 3 },
  "до сева": { pora: "sev" }, "в сев": { pora: "mezhen" }, "до торга": { pora: "torg" }, "до смотра": { dekad: 1 },
};

// ---------- работа сделана или нет (10.1; svyazi.md, 40.3) ----------
// Слово исхода → работа из списка работ (WORKS в places.ts); null — не работа места, а дело человека: строка журнала.
export const RABOTA_SLOVA: Record<string, string | null> = {
  "ямы": "yamy_na_tropakh", "тын": "tyn_derevni", "тын у деревни": "tyn_derevni", "сруб избы для пришлых": "srub_izby", "жернов": "zhernov",
  "дело сферы": null, "книги набело": null, "перенести кострище": null, "дрова": null, "выдача семян": null,
};
