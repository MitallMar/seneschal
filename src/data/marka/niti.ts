// Нити в движке — данные среза «Один месяц» (задача И37г3; замысел — docs/design/niti.md, 1.3, 1.7 и 1.8; svyazi.md, 8.1 и 11.4; srez.md, раздел 40).
// Сам каталог — src/data/threads.ts: ступени, условия, чаши, развязки. Здесь — то, чего каталог не называет, а движку шага нужно: чаши того, кто решает за другого;
// какие развязки без Сенешаля не случаются и какие из них добрые; что ответ на просьбу (144) делает с нитью; слова строки «Просыпается» — поводами;
// дни, когда люди в сборе. Чисел здесь нет: шансы, сроки и пределы — ручки раздела marka в src/sim/balance.ts.
import type { HolderRole, ThreadId } from "../types";
import type { Chasha, StepDecider } from "../threads";
import type { Pora } from "./calendar";

// ---------- «решает другой»: чьи весы и что на них (svyazi.md, 11.4) ----------
// Каталог называет чаши у четырёх ступеней «решает другой»; у остальных — только «держатель давит», «знающий заговорил», «писарь учит».
// Род решающего — по тому, кто он хозяину нити: держатель давит ради выгоды; знающий может заговорить; свой человек помогает или нет.
// Сенешаль, деревня и другая сторона дела — не человек с весами: там шаг решают условия ступени. Родич («Как работает родня») — тоже: это его дело, а не выбор.
export type DrugoyRod = "derzhatel" | "znayushchiy" | "svoy";
export const DRUGOY_ROD: Partial<Record<StepDecider, DrugoyRod>> = {
  skupshchik: "derzhatel", zaimodavets: "derzhatel", korchmar: "derzhatel", dayushchiy: "derzhatel", zakazchik: "derzhatel", ishchushchiy: "derzhatel", stary_tovarishch: "derzhatel",
  vozhak: "derzhatel", mat_rebyonka: "znayushchiy", donoschitsa: "znayushchiy", muzh: "znayushchiy", svidetel: "znayushchiy", starshiy: "svoy", blizkie: "svoy", master: "svoy",
};
// vverkh и stop — метки словаря портрета; da и net — как это зовётся в записи: «давит» и «ждёт».
export const DRUGOY_CHASHI: Record<DrugoyRod, { name: string; vverkh: Chasha[]; stop: Chasha[]; da: string; net: string }> = {
  derzhatel: { name: "держатель", vverkh: ["dengi", "zhestkost+"], stop: ["sovest", "strakh"], da: "давит", net: "ждёт" },
  znayushchiy: { name: "знающий", vverkh: ["obshchitelnost+", "obida"], stop: ["sovest", "dobro"], da: "заговорил", net: "молчит" },
  svoy: { name: "свой человек", vverkh: ["blizkie", "dobro"], stop: ["pokoy", "obida"], da: "помог", net: "не стал" },
};
// Роли «кто держит», что берутся из лиц лиха, когда держатель у нити не записан.
export const DERZHATELI: HolderRole[] = ["skupshchik", "zaimodavets", "korchmar", "dayushchiy", "vozhak"];

// ---------- развязки (niti.md, 1.8; svyazi.md, 11.4) ----------
// Развязки, что без Сенешаля не случаются, — суд, выкуп, укрыть, перевести, удержать: развязка без карточки их не берёт; к ним ведут написанные карточки и «Просит».
export const RAZVYAZKI_SENESHALYA: Partial<Record<ThreadId, string[]>> = {
  dengi: ["На крючке у Сенешаля"], dolg: ["Сенешаль выкупил"], pyanstvo: ["Снят"], posuly: ["Суд", "Покрыть"], draka: ["Суд"], proshloe: ["Укрыть", "Выдать", "Откупить"],
  soglyadatay: ["Выгнать", "Перекупить", "Кормить ложью"], sabotazh: ["Уступка", "Наказ и выговор"], nedosmotr: ["Перевели", "Сняли"], metka: ["Взят в замок", "Укрыт"],
  uyti: ["Удержали", "Отпустили с миром"], rodnya: ["Выгнать", "Терпеть"], nadel: ["Отказали"], svoe_delo: ["Под руку марки"], obet: ["Разрешён"], rebyonok: ["В замке"],
};
// Добрые концы: к ним тянут совесть и правило хозяина; остальные — худые. У нити без добрых концов («уйти», «соглядатай») выбирать не из чего.
export const RAZVYAZKI_DOBRYE: Partial<Record<ThreadId, string[]>> = {
  dengi: ["Покаяние"], dolg: ["Отдал"], azart: ["Завязал", "Отыгрался"], pyanstvo: ["Завязал"], posuly: ["Бросил сам"], draka: ["Мировая"], lyubov: ["Сватовство"], krov: ["Признал"],
  proshloe: ["Признан", "Остался"], mest: ["Мировая", "Отступился"], sabotazh: ["Он был прав"], khvor: ["Выходили", "Отошёл от дел"], vina: ["Повинился"], nedosmotr: ["Взялся"],
  metka: ["Записан"], podsidet: ["Отступился", "Занял"], rodnya: ["Выучился", "Род окреп"], son: ["Почёт", "Замолчал"], nadel: ["Поднял"], svadba: ["Сыграли"],
  gramota: ["Помощник писаря"], propavshiy: ["Нашёлся", "Ждёт"], svoy_dvor: ["Новый двор"], obet: ["Исполнил"], rebyonok: ["Подручный"], svoe_delo: ["Своё место"],
  dobroe_imya: ["Набольший", "Опора деревни"], vernulsya: ["Двор вернулся", "Вернулся другим"],
};
// Развязки, где хозяин нити уходит из марки, — по слову каталога. Остальные «ушёл двор или человек» каталога условны («может выгнать») и остаются словами записи.
export const RAZVYAZKI_UKHODIT: Partial<Record<ThreadId, string[]>> = {
  dengi: ["Бегство"], dolg: ["Сбежал"], lyubov: ["Побег"], proshloe: ["Ушёл", "Ушёл назад"], soglyadatay: ["Ушёл к заказчику"], vina: ["Бежал"], uyti: ["Ушёл", "Ушёл до весны"],
  sabotazh: ["Разрыв"], gramota: ["Ушёл"], propavshiy: ["Ушёл искать"], vernulsya: ["Не прижился"],
};
// Развязки, где хозяин нити умирает.
export const RAZVYAZKI_SMERT: Partial<Record<ThreadId, string[]>> = { khvor: ["Умер"] };

// ---------- «Просит» (144): что ответ Сенешаля делает с нитью ----------
// vverkh — шаг на следующую ступень; razvyazka — нить закрывается названной развязкой; spit — засыпает; stoit — стоит, срок на ступени начинается заново.
// «Дать с условием» — как «дать», но там, где «дать» закрывает нить, она засыпает до срока жетона. Просьба, на которую за срок не ответили, — отказ: «отказ или безразличие».
export type ProsbaItog = { kak: "vverkh" | "spit" | "stoit" } | { kak: "razvyazka"; name: string };
// otlozhit — что делает отсрочка, если не «нить стоит»: уходящий ждать не станет — отсрочка толкает нить «уйти» дальше, как отказ (ответ автора по сверке И37д, 1).
export const PROSBY_ITOG: Partial<Record<ThreadId, { dat: ProsbaItog; otkaz: ProsbaItog; otlozhit?: ProsbaItog }>> = {
  uyti: { dat: { kak: "razvyazka", name: "Удержали" }, otkaz: { kak: "vverkh" }, otlozhit: { kak: "vverkh" } },
  dolg: { dat: { kak: "razvyazka", name: "Сенешаль выкупил" }, otkaz: { kak: "vverkh" } },
  nadel: { dat: { kak: "vverkh" }, otkaz: { kak: "razvyazka", name: "Отказали" } },
  svoe_delo: { dat: { kak: "vverkh" }, otkaz: { kak: "spit" } },
  svoy_dvor: { dat: { kak: "vverkh" }, otkaz: { kak: "stoit" } },
  vernulsya: { dat: { kak: "vverkh" }, otkaz: { kak: "razvyazka", name: "Не прижился" } },
  rodnya: { dat: { kak: "vverkh" }, otkaz: { kak: "spit" } },
};
// Варианты 144 по порядку карточки: дать, дать с условием, отложить, отказать, спросить.
export const PROSIT_KARTOCHKA = "prosit";
export const PROSIT_VARIANTY = ["dat", "uslovie", "otlozhit", "otkaz", "sprosit"] as const;

// ---------- пробуждение (niti.md, 1.3) ----------
// Слова строки «Просыпается» каталога → что движок может проверить. Чего он проверить не может («годовщина», «новая насмешка»), остаётся общим поводам.
export type PovodSna = "vesna" | "sanny_put" | "torg" | "zima" | "mezhen" | "prazdnik" | "skhod" | "beda" | "smotr" | "priezzhie" | "nuzhda" | "derzhatel" | "uderzhka" | "likho";
export const PROSYPAETSYA: { slova: string[]; povod: PovodSna }[] = [
  { slova: ["весна"], povod: "vesna" }, { slova: ["санный путь"], povod: "sanny_put" }, { slova: ["торг"], povod: "torg" }, { slova: ["зима"], povod: "zima" },
  { slova: ["межень", "покос"], povod: "mezhen" }, { slova: ["праздник", "свадьб"], povod: "prazdnik" }, { slova: ["сход"], povod: "skhod" },
  { slova: ["беда", "страшный год"], povod: "beda" }, { slova: ["смотр"], povod: "smotr" }, { slova: ["приезж", "проезж", "обоз"], povod: "priezzhie" },
];
// Общие поводы — у всякой нити: нужда, вернулся держатель, упала удержка, лихо поднялось.
export const OBSHCHIE_POVODY: PovodSna[] = ["nuzhda", "derzhatel", "uderzhka", "likho"];
export const POVOD_SLOVA: Record<PovodSna, string> = {
  vesna: "весна", sanny_put: "санный путь", torg: "осенний торг", zima: "зима", mezhen: "межень и покосы", prazdnik: "праздник", skhod: "сход", beda: "беда",
  smotr: "смотр", priezzhie: "приезжие", nuzhda: "нужда", derzhatel: "держатель рядом", uderzhka: "упала удержка", likho: "лихо поднялось",
};
// Пора повода: какая пора года его даёт.
export const POVOD_PORA: Partial<Record<PovodSna, Pora[]>> = { vesna: ["ledokhod", "sev"], sanny_put: ["sanny_put"], torg: ["torg"], zima: ["zima"], mezhen: ["mezhen"], smotr: ["ledokhod"] };

// ---------- дни, когда люди в сборе (svyazi.md, 8.1; koloda.md, 148) ----------
// Свадьбы играют осенью и по первому санному пути (lore2, tablicy/sobytiya.md); праздник храма — с торгом под стеной (lore2, temy/cerkvi.md): он есть, когда в марке жрец;
// гулянье по первому снегу — из списка праздников каталога нитей (niti.md, 2.4: «праздники — свадьба, торг, санный путь»). Сход на торгу кладёт мир (mir.ts).
export const SVADBY_PORA: Pora[] = ["torg", "sanny_put"];
export const PRAZDNIKI: { pora: Pora; name: string; zhrets?: true }[] = [
  { pora: "torg", name: "праздник храма — с торгом под стеной", zhrets: true },
  { pora: "sanny_put", name: "гулянье по первому санному пути" },
];
export const SBOR_SLOVA = { prazdnik: "праздник", svadba: "свадьба", pominki: "поминки", skhod: "сход" } as const;
// Слова свадьбы между деревнями марки — ключ повода 160 «Чаша за союз».
export const SVADBA_MEZHDU = "свадьба между деревнями марки";
// Слово условия «Сенешаль на свадьбе» (160): день свадьбы идёт — её декада, если она назначена, — и Сенешаль в деревне, где её играют.
export const NA_SVADBE = "на свадьбе";
// Запись журнала о том, что случилось зимой до начала партии (сценарий старта, поле «зимой»): её метки — ключи поводов.
export const VID_ZIMOY = "zimoy";
