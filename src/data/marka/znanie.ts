// Слова и таблицы слоя знания нового ядра (задача И37б; замысел — docs/design/svyazi.md, разделы 13–18 и 27): путь молвы, искажения, слова доклада,
// пути тайн Сенешаля наружу. Чисел здесь нет: шансы, сроки и пороги — ручки раздела marka в src/sim/balance.ts. Правила — src/sim/marka/ (sledy.ts, znanie.ts, doklad.ts).
import type { Bias, BiasTheme, Channel, ThreadId } from "../types";
import type { DeckCard, DeckPlace, ForceId, Outside } from "../deck";
import type { Clarity } from "../threads";
import type { SvedClarity, SvedPath } from "../forces";

// Карточки, которые кладёт слой знания, а не сборщик: след, лежащий у своего человека, и след, вынесенный из записей, сами становятся эпизодом окна (4.3, шаг 2).
// Срока повтора у них нет: «Свои уши» выпадает каждый раз, когда своему человеку есть что сказать.
export const KARTOCHKI_SLEDA = { ushi: "svoi_ushi", poSledu: "po_sledu" } as const;
export const izSledov = (card: string): boolean => (Object.values(KARTOCHKI_SLEDA) as string[]).includes(card);

// Удары рода «случай» (И38а; ответ автора по И38, 2): карточки, где беду тянет жребий без причины в людях, — предвестие им не нужно. Мерка предвестия считает их
// отдельной строкой — вместе с их отложенными исходами.
export const UDAR_SLUCHAY: string[] = ["kon_zakhromal"];
// Удары рода «счёт», что приходят карточкой срока, а не записью жетона: карточка → жетон, который она срывает по счёту. Смотр считает людей и коней.
export const UDAR_SCHYOT: Record<string, string> = { smotr_po_ledokhodu: "люди к смотру" };
// Вести о ходе силы (И38а): сила выбрала открытый ход — указ или гонец — на стыке месяца, а ляжет он в свою декаду. В ставке об этом говорят раньше.
export const VEST_O_KHODE = "в ставке говорят: в марку собирают гонца — «{ход}»";

// Ясность по порядку: шаг вверх и вниз считается по этому списку. Громкий след не тускнеет и шагом вверх не получается: громко — когда дело само на виду.
export const YASNOSTI: Clarity[] = ["smutno", "zametno", "yasno", "gromko"];
// Как канал назван в записях Сенешаля: «через что дошло».
export const KANAL_SLOVA: Record<Channel, string> = {
  vid: "видно при встрече", molva: "молва", ushi: "свои уши", prisutstvie: "видел сам", doklad: "доклад", vedomost: "книги", zhaloba: "жалоба", mesto: "видно на месте",
};

// ---------- молва (13.5): шаг в декаду ----------
// Откуда молва и куда идёт: своя деревня → корчма и вторая деревня → замок, через челядь → ставка и соседи. Ставочная идёт обратно тем же путём.
// Угодья считаются по деревне, что их ведёт: это решает движок; здесь — путь от узла. Список — этапы: всё, что в одном этапе, молва берёт за один шаг.
export type MolvaMesto = DeckPlace | Outside;
export type MolvaUzel = "nizhnyaya" | "verkhnyaya" | "korchma" | "zamok" | "vne";
export const MOLVA_PUT: Record<MolvaUzel, MolvaMesto[][]> = {
  nizhnyaya: [["korchma", "verkhnyaya"], ["zamok"], ["stavka", "sosed"]],
  verkhnyaya: [["korchma", "nizhnyaya"], ["zamok"], ["stavka", "sosed"]],
  korchma: [["nizhnyaya", "verkhnyaya"], ["zamok"], ["stavka", "sosed"]],
  zamok: [["korchma", "nizhnyaya", "verkhnyaya"], ["stavka", "sosed"]],
  vne: [["zamok"], ["korchma", "nizhnyaya", "verkhnyaya"]],
};
// Искажение молвы: что случилось с вестью на шаге — словами для записей, когда причина раскрыта, и для взгляда дизайнера.
export type Iskazhenie = "pribavil" | "poteryal" | "smenil_litso";
export const ISKAZHENIYA: Record<Iskazhenie, string> = {
  pribavil: "прибавили: беда больше, сумма крупнее", poteryal: "потеряли: без имени и места", smenil_litso: "навет: вину повесили на другого",
};

// ---------- доклад с пристрастием (17) ----------
// Тяжесть дела словом советника — по порядку: пристрастие сдвигает слово на шаг. Доброе дело — отдельным словом.
export const TYAZHEST: string[] = ["пустяк", "убыток", "беда", "большая беда"];
export const K_DOBRU = "к добру";
// Что пристрастие делает со строкой доклада (cherty-dannye.md, 1.5): для взгляда дизайнера и для записей, когда пристрастие вскрылось.
export const PRISTRASTIE_DELAET: Record<Exclude<Bias, "bez">, string> = {
  sgushchaet: "беду и убыток называет на шаг больше", preumenshaet: "называет на шаг меньше, мелочь опускает", priukrashivaet: "своё дело — лучше, чужую заслугу — себе",
  pryachet: "строку, где решил против наказа или себе в пользу, опускает", vygorazhivaet: "своих не называет, вину смягчает",
  chernit: "вину соперника прибавляет или переносит на него", znameniya: "причину объясняет приметой",
};
// Дело темы пристрастия (И37б2, И37б3): тему дела ставят руками, как тему карточки, — вывод по вариантам затягивал бы в тему новые карточки наугад.
// Кромка — тема карточки «кромка и зверь». Запасы — метка «zapasy» у карточки: дело, где на кону сам запас — закром, стог, паёк, недостача, чёрный день —
// или чужая рука к запасу. Где хлеб или сено — только цена варианта, дело — о том, о чём спор; межи и покосы — спор о земле.
export const TEMA_DELA: Record<BiasTheme, (card: DeckCard) => boolean> = {
  kromka: (card) => card.theme === "kromka",
  zapasy: (card) => !!card.tags?.includes("zapasy"),
};
// Приметы — тому, кто видит знамения: одна на строку, по жребию.
export const PRIMETY: string[] = [
  "сова кричала на тыне", "лёд пошёл в новолуние", "колокол гудел сам", "хлеб в печи треснул", "ворон сел на конёк", "собаки выли на реку",
];

// ---------- тайны Сенешаля наружу (18; sily.md, 7.2–7.4) ----------
// Нить знающего — путь наружу: пьяный язык в ставке, жалоба мстящего, ушедший, отписка соглядатая.
export const UTECHKA_NITI: Partial<Record<ThreadId, SvedPath>> = { pyanstvo: "pyanyy_yazyk", mest: "zhaloby", uyti: "ushedshie", soglyadatay: "agenty" };
// Путь без нити — язык: что знающий болтает, уходит той же дорогой, что молва.
export const UTECHKA_YAZYK: SvedPath = "pyanyy_yazyk";
// Куда путь несёт и насколько ясно: агент пишет заказчику — в палату; жалоба идёт воеводе; пьяный язык и ушедших слушает Ратша — его окно — люди и их слабости.
// pismom — путь письмом: зимой с марки послать не с кем, путь спит до санного пути (sily.md, 7.2). vPalatu — дорога в Ваделу: месяцами, а не декадами.
export const UTECHKA_PUTI: Partial<Record<SvedPath, { sila: ForceId; yasnost: SvedClarity; pismom?: true; vPalatu?: true }>> = {
  agenty: { sila: "svetlost", yasnost: "yasno", pismom: true, vPalatu: true },
  zhaloby: { sila: "svetlost", yasnost: "zametno" },
  pyanyy_yazyk: { sila: "ratsha", yasnost: "smutno" },
  ushedshie: { sila: "ratsha", yasnost: "zametno" },
};
