// Давления и дворы — данные среза «Один месяц» (задача И37г2; замысел — docs/design/svyazi.md, разделы 42–43; likho.md; naselenie.md; srez.md, раздел 39).
// Кромка: когда зверь голоден и что держит натиск; какой зверь идёт в книгу головных. Лихо: что его растит и что сбивает (likho.md, 3), что слышно на ступени,
// рука Сенешаля. Дворы: причины ухода и на какую чашу главы они ложатся, где стоит двор, волны пришлых, фон рождений и смертей.
// Чисел здесь нет: шансы, веса и сроки — ручки раздела marka в src/sim/balance.ts; здесь — слова и то, что чему отвечает.
import type { Channel, Hold, Want } from "../types";
import type { DeckPlace } from "../deck";
import type { Pora } from "./calendar";
import type { FameId } from "./sides";

// ---------- кромка: натиск по поре (43.1) ----------
// По лору (lore2, kraya/kromka.md) зверь давит сильнее всего по первому снегу и под весну; летом он сыт. kak — что пора делает с натиском:
// «pik» — выше обычного, «spad» — ниже, «obychno» — зимний и осенний обычай. mesyats — правило только первого или последнего месяца поры.
export type NatiskPora = "pik" | "obychno" | "spad";
export const NATISK_SEZON: { pora: Pora; mesyats?: "pervyy" | "posledniy"; kak: NatiskPora; slovo: string }[] = [
  { pora: "ledokhod", kak: "obychno", slovo: "зверь после зимы тощ и зол" },
  { pora: "sev", kak: "spad", slovo: "зверь ушёл за травой" },
  { pora: "mezhen", kak: "spad", slovo: "лето: зверь сыт" },
  { pora: "zhatva", kak: "spad", slovo: "лето: зверь сыт" },
  { pora: "torg", kak: "obychno", slovo: "осень: зверь тянется к жилью" },
  { pora: "sanny_put", mesyats: "pervyy", kak: "pik", slovo: "первый снег" },
  { pora: "sanny_put", kak: "obychno", slovo: "санный путь" },
  { pora: "zima", mesyats: "posledniy", kak: "pik", slovo: "под весну: зверь голоден" },
  { pora: "zima", kak: "obychno", slovo: "зима" },
];
// Что держит натиск (43.1): есть — натиск падает, нет — растёт. Головы — битый зверь прошлого месяца.
export type Zashchita = "yamy" | "ogni" | "dozor" | "lovchiy" | "golovy";
export const ZASHCHITY: { id: Zashchita; est: string; net: string }[] = [
  { id: "yamy", est: "ямы на тропах", net: "ям нет" },
  { id: "ogni", est: "вышка с огнями", net: "огни не горят" },
  { id: "dozor", est: "служилые в дозоре", net: "дозора нет" },
  { id: "lovchiy", est: "ловчий на кромке", net: "ловчего на кромке нет" },
  { id: "golovy", est: "головы битого зверя", net: "зверя не били" },
];
// Что работа ставит на кромке — по этим словам натиск узнаёт ямы и вышку (поле novoe у работ, src/data/marka/places.ts).
export const KROMKA_YAMY = "ямы", KROMKA_VYSHKA = "вышка";
// Зверь-переродок в книге головных (43.4; lore2, kraya/polosa.md, «Головные деньги»): волк или кабан — монета, медведь — три.
export type GolovnyeRuchka = "golovaVolk" | "golovaMedved";
export const ZVERI: { id: string; name: string; ruchka: GolovnyeRuchka }[] = [
  { id: "volk", name: "волк", ruchka: "golovaVolk" }, { id: "kaban", name: "кабан", ruchka: "golovaVolk" }, { id: "medved", name: "медведь", ruchka: "golovaMedved" },
];
// Мешок зверей: из него тянется, чья голова легла в книгу; волк — чаще всего, медведь — редко.
export const MESHOK_ZVEREY: string[] = ["volk", "volk", "volk", "kaban", "kaban", "medved"];
// Набег без карточки (43.3): строка летописи и след «место».
export const NABEG_SLOVA = {
  skot: "зверь задрал корову у тына", bezTyna: "зверь прошёл по дворам: скот порван", yama: "зверь в яме у тропы", otbili: "зверя отбили от дворов",
  chelovek: "зверь порвал человека",
} as const;
// Карточки кромки, чей вариант даёт голову в книгу головных: номера вариантов с нуля; yamy — при вырытых ямах голова при любом варианте (оговорка 162).
export const GOLOVA_KARTOCHKI: Record<string, { varianty: number[]; yamy?: true }> = { noch_ottepeli: { varianty: [0], yamy: true } };
// Угроза «зверь» у места, что есть чем поднять (39.2): зверь разоряет борти.
export const ZVER_BYOT: { mesto: DeckPlace; slovo: string }[] = [{ mesto: "borti", slovo: "зверь разорил борти" }];

// ---------- лихо: что растит и что сбивает (likho.md, 3) ----------
// Сила — словом документа: сильно, заметно, слегка; числа — ручки marka.likhoSilno, likhoZametno, likhoSlegka.
export type Sila = "slegka" | "zametno" | "silno";
export type LikhoRastit = "golod" | "bez_nadela" | "suda_net" | "korchma" | "pustye" | "torg" | "poroki" | "bez_zhalovanya" | "volnitsa";
export type LikhoSbivaet = "strazha" | "sud" | "syty" | "khram" | "strogost" | "tvyordaya";
export const LIKHO_RASTIT: { id: LikhoRastit; name: string; sila: Sila }[] = [
  { id: "golod", name: "хлеба не хватит до нови", sila: "silno" },
  { id: "bez_nadela", name: "пришлые без надела ждут у ворот", sila: "zametno" },
  { id: "suda_net", name: "суда давно не было", sila: "zametno" },
  { id: "korchma", name: "корчма без присмотра — в ней гнездо", sila: "zametno" },
  { id: "pustye", name: "брошенные избы", sila: "slegka" },
  { id: "torg", name: "осенний торг и санный путь", sila: "slegka" },
  { id: "poroki", name: "порок с прикрытием в совете", sila: "slegka" },
  { id: "bez_zhalovanya", name: "стража без жалованья", sila: "zametno" },
  { id: "volnitsa", name: "рука — вольница", sila: "slegka" },
];
export const LIKHO_SBIVAET: { id: LikhoSbivaet; name: string; sila: Sila }[] = [
  { id: "strazha", name: "стража: десятник и служилые", sila: "zametno" },
  { id: "sud", name: "суд и сход", sila: "zametno" },
  { id: "syty", name: "деревни держатся", sila: "slegka" },
  { id: "khram", name: "жрец в марке", sila: "slegka" },
  { id: "strogost", name: "рука — строгость", sila: "slegka" },
  { id: "tvyordaya", name: "рука — твёрдая", sila: "zametno" },
];
// Где лихо держится, когда место без присмотра (ответ автора на вопрос И37г1, 5): корчма.
export const GNEZDO_MESTO: DeckPlace = "korchma";
// Что слышно на ступени лиха (likho.md, 2 и 6): строка следа и каналы — по первому, где след лёг. Ступень «тихо» следов не оставляет.
export const LIKHO_SLEDY: { stupen: number; gde: Channel[]; mesto: DeckPlace; text: string }[] = [
  { stupen: 1, gde: ["molva"], mesto: "melnitsa", text: "с мельницы мешки носят — и никто не видел" },
  { stupen: 1, gde: ["zhaloba", "molva"], mesto: "nizhnyaya", text: "на торгу обвесили" },
  { stupen: 1, gde: ["molva"], mesto: "delyanka", text: "дрова с делянки возят ночью" },
  { stupen: 2, gde: ["vedomost"], mesto: "zamok", text: "в кладовых недостача" },
  { stupen: 2, gde: ["zhaloba", "molva"], mesto: "verkhnyaya", text: "со двора свели овцу — и не первый раз" },
  { stupen: 2, gde: ["ushi", "molva"], mesto: "korchma", text: "в корчме ночами возы" },
  { stupen: 3, gde: ["molva"], mesto: "perevoz", text: "у перевоза опять свели коней" },
  { stupen: 3, gde: ["zhaloba", "molva"], mesto: "perevoz", text: "обоз обнесли на дороге: купцы едут мимо" },
];
// Угроза «лихо» у места, что есть чем поднять (39.2): перевоз.
export const LIKHO_BYOT: { mesto: DeckPlace; slovo: string }[] = [{ mesto: "perevoz", slovo: "у перевоза обнесли возы и срезали канат" }];
// Потоки серебра, что тощают при «лихих людях»: купцы объезжают марку (likho.md, 8).
export const LIKHO_POTOKI: string[] = ["myto", "sbor_korchmy"];
// Рука Сенешаля (likho.md, 7): что она делает, словами — для текста месяца и файла выборов.
export const RUKA_SLOVA: Record<"volnitsa" | "tikho" | "strogost" | "tvyordaya", { name: string; chto: string }> = {
  volnitsa: { name: "вольница", chto: "лихо растёт само; всё на виду — молва громкая" },
  tikho: { name: "тихо", chto: "как повелось" },
  strogost: { name: "строгость", chto: "лихо падает быстрее; молва тише; стража дороже, служба тяжелее" },
  tvyordaya: { name: "твёрдая рука", chto: "лихо падает сильно, но копится скрыто; стража очень дорога, руки уходят в дозоры" },
};

// ---------- дворы: причины ухода на весах главы (naselenie.md, 1.2) ----------
// id — из VOICE_REASONS (src/data/marka/voices.ts): тем же словом причину называет советник на собрании. chashi — на какие желания и удержки главы причина ложится:
// у кого чаша тяжелее, тому причина весомее. chtoSnimet — чем причину снять, словами: для взгляда дизайнера.
export interface PrichinaDef { id: string; chashi: (Want | Hold)[]; chtoSnimet: string }
export const PRICHINY_UKHODA: PrichinaDef[] = [
  { id: "zver", chashi: ["strakh", "blizkie"], chtoSnimet: "натиск упал, набегов нет" },
  { id: "negde_spryatatsya", chashi: ["strakh", "blizkie"], chtoSnimet: "тын у деревни" },
  { id: "golod", chashi: ["blizkie", "dengi"], chtoSnimet: "добрый урожай, достаток двора" },
  { id: "nepravyy_sud", chashi: ["pochet", "chistaya_sovest"], chtoSnimet: "суд и сход, лихо ниже «воруют»" },
  { id: "tyazhyolaya_sluzhba", chashi: ["pokoy"], chtoSnimet: "руки не сняты с полей, рука не строже «тихо»" },
  { id: "lgota_vyshla", chashi: ["dengi"], chtoSnimet: "достаток двора" },
  { id: "slukh_o_zemle", chashi: ["novoe", "dengi"], chtoSnimet: "соседи не косятся" },
  { id: "obida", chashi: ["pochet"], chtoSnimet: "обида забыта или заглажена" },
];
// Где двор стоит: у реки его бьёт разлив, на краю — зверь (ответ автора на вопрос И37г1, 6). Доли — ручки marka.dvorURekiDolya и dvorNaKrayuDolya.
export type GdeDvor = "u_reki" | "na_krayu" | "v_seredine";
export const GDE_DVOR: Record<GdeDvor, string> = { u_reki: "у реки", na_krayu: "на краю", v_seredine: "в середине" };
// Беда погоды в деревне: какую угрозу какая деревня знает и по каким дворам она бьёт (39.2: нижняя — разлив).
export const BEDA_DEREVNI: { ugroza: "razliv"; derevnya: "nizhnyaya"; gde: GdeDvor; slovo: string }[] = [
  { ugroza: "razliv", derevnya: "nizhnyaya", gde: "u_reki", slovo: "разлив: вода в избах у реки" },
];
// Кто уходит из двора, когда двор уходит не целиком (naselenie.md, 1.3).
export const UKHOD_CHASTYU = { syn: "ушёл к бывалым или на льготу к соседу", doch: "вышла замуж в другую марку" } as const;

// ---------- волны пришлых (naselenie.md, 2.1; svyazi.md, 31) ----------
// Волна встаёт у ворот в названный месяц поры и ждёт до конца поры do: весной — с ледохода до конца сева, осенью — с конца жатвы до конца торга.
export const VOLNY: { id: "vesna" | "osen"; pora: Pora; mesyats: "pervyy" | "posledniy"; do: Pora; name: string; zhdut: string }[] = [
  { id: "vesna", pora: "ledokhod", mesyats: "pervyy", do: "sev", name: "весенняя волна", zhdut: "до конца сева" },
  { id: "osen", pora: "zhatva", mesyats: "posledniy", do: "torg", name: "осенняя волна", zhdut: "до конца торга" },
];
export const VOLNA_KARTOCHKA = "u_okolitsy", VOLNA_SLOT = "пришлые";
// Кто идёт к околице — по происхождению «Откуда и чей»; какая слава кого ведёт — FAME_PRISHLYE (sides.ts). vest — весть мира, что гонит таких вдвое охотнее;
// natisk — идут туда, где зверь, а значит, работа (42). beglyy — на них право владетеля принять нескольких в год (naselenie.md, 2.2).
export const VOLNA_ORIGINS: { origin: string; name: string; mnogo: string; vest?: string; natisk?: true; beglyy?: true }[] = [
  { origin: "prishly_na_lgotu", name: "пришлые на льготу", mnogo: "пришлых на льготу" },
  { origin: "beglyy_s_zakata", name: "беглые из-за реки", mnogo: "беглых из-за реки", vest: "голод за рекой: беглые идут к кромке", beglyy: true },
  { origin: "vtoroy_syn", name: "вторые сыновья", mnogo: "вторых сыновей" },
  { origin: "byvaly", name: "бывалые", mnogo: "бывалых", natisk: true },
];
// Слава — что двигает её сторону в жизни марки (42): слово для летописи.
export const SLAVA_POVODY: Record<string, { storona: FameId; v: 1 | -1; slovo: string }> = {
  prinyali: { storona: "prinimayut", v: 1, slovo: "здесь принимают и ссужают" },
  otbili: { storona: "ukryto", v: 1, slovo: "зверя здесь бьют" },
  nabeg: { storona: "ukryto", v: -1, slovo: "зверь ходит по дворам" },
  tyn: { storona: "ukryto", v: 1, slovo: "поставили тын" },
  sud: { storona: "pravda", v: 1, slovo: "Сенешаль сам судит" },
  voruyut: { storona: "pravda", v: -1, slovo: "воров не ловят" },
};

// ---------- рождения и смерти фоном (naselenie.md, 3.5) ----------
// Строки сводки: у остальных — одной строкой заставки раз в четверть года.
export const FON_SLOVA = { syn: "сын", doch: "дочь" } as const;
