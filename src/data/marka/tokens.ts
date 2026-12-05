// Жетоны обязательств на дорожке года — строка описи состояния 18 (задача И35; замысел — docs/design/svyazi.md, разделы 32 и 36, решено 28.11.2026).
// Вид жетона: кому, кто кладёт, срок, чем закрыть, цена срыва, чьё слово. Жетоны, названные в исходах карточек (zheton в deck.ts), связаны с видами.
import type { CardWhen, ForceId } from "../deck";
import type { SrokKak } from "./calendar";
import type { SideId } from "./sides";

// Чем закрыть — четыре рода (32.2).
export type TokenRod = "uplata" | "ruki" | "sostoyanie" | "vozderzhanie";
export const TOKEN_RODS: { id: TokenRod; name: string; proveryaetsya: string }[] = [
  { id: "uplata", name: "уплата", proveryaetsya: "серебро, хлеб, сено или добро отданы" },
  { id: "ruki", name: "руки", proveryaetsya: "столько-то людей на столько-то декад к сроку — и эти руки не на севе" },
  { id: "sostoyanie", name: "состояние", proveryaetsya: "место на ступени, человек на месте, счёт сошёлся" },
  { id: "vozderzhanie", name: "воздержание", proveryaetsya: "чего-то не сделать до срока" },
];
// Состояние жетона (32.1, 32.3): лежит → под угрозой → закрыт, сдвинут или сорван.
export type TokenState = "lezhit" | "ugroza" | "zakryt" | "sdvinut" | "sorvan";
export const TOKEN_STATES: Record<TokenState, string> = { lezhit: "лежит", ugroza: "под угрозой", zakryt: "закрыт", sdvinut: "сдвинут", sorvan: "сорван" };
// Слово: большое или малое слово Сенешаля — по цене срыва для авторитета (svyazi.md, 33); чужое — слово другого человека Сенешалю (32.4), авторитета не трогает.
export type TokenWord = "maloe" | "bolshoe" | "chuzhoe";
export const TOKEN_WORDS: Record<TokenWord, string> = { maloe: "малое", bolshoe: "большое", chuzhoe: "чужое" };
// Кому должен: сторона, сила, гость скамейки или сам Сенешаль (чужое слово).
export type TokenTo = { storona: SideId } | { sila: ForceId } | { kto: "gost" | "seneschal" };
// Цена срыва полями: доверие стороны или расположение силы вниз на столько шагов; остальное — словами.
// storona «komu» — доверие падает у того, кому жетон положен: у той деревни, которой обещано.
export interface TokenFail { text: string; doverie?: { storona: SideId | "komu"; v: -1 | -2 }; raspolozhenie?: -1 | -2; nedoimka?: true; reshaetSeneschal?: true }
export type TokenId =
  | "podat" | "lyudi_k_smotru" | "ukaz" | "otsrochka_podati" | "rost_zaimodavtsu" | "podmoga_sosedu" | "kon_sosedu" | "lyudi_na_gat" | "obshchiy_dozor" | "zakryt_glaza"
  | "zhrets_k_pokosu" | "slovo_derevnyam" | "ukrytie_k_sroku" | "mesto_gostyu" | "dolg_derevne" | "dolg_seneshalyu";
// srokKak — срок по слову жетона (svyazi.md, 31): «к поре» — первый месяц поры, «до поры» — месяц перед ней; не задано — без предлога, последний месяц поры.
// srok — месяц дорожки года; srokText — как срок назван в списке («по указу», «к сроку»). kartochki — карточки, которые кладут жетон; hod — ход силы.
export interface TokenDef {
  id: TokenId; name: string; komu: TokenTo[]; komuText: string;
  kladyot: string; kartochki?: string[]; hod?: { sila: ForceId; n: number }; kalendar?: true;
  srok?: CardWhen; srokKak?: SrokKak; srokText: string;
  zakryt: TokenRod[]; zakrytText: string;
  sryv: TokenFail; slovo: TokenWord; slovoNote?: string;
}
// Жетоны первого акта (36). Жетоны второго акта — поставки палате, доля гильдии, сбор с искателей — позже.
export const TOKENS: TokenDef[] = [
  {
    id: "podat", name: "подать", komu: [{ sila: "svetlost" }], komuText: "палате", kladyot: "календарь, урок объявлен весной", kalendar: true,
    srok: "torg", srokText: "осенний торг", zakryt: ["uplata"], zakrytText: "уплата — серебром и добром на урок, повышенный все три года",
    sryv: { text: "недоимка: расположение вниз, пеня; при «на исходе» — досрочный приговор", raspolozhenie: -1, nedoimka: true }, slovo: "bolshoe",
  },
  {
    id: "lyudi_k_smotru", name: "люди к смотру", komu: [{ sila: "svetlost" }], komuText: "воеводе", kladyot: "календарь", kalendar: true,
    srok: "ledokhod", srokKak: "k", srokText: "ледоход", zakryt: ["sostoyanie"], zakrytText: "состояние — человек с десяти дворов, конный с двадцати, считая льготных, со своим конём и оружием",
    sryv: { text: "недоимка в книгу смотра; расположение вниз", raspolozhenie: -1, nedoimka: true }, slovo: "bolshoe",
  },
  {
    id: "ukaz", name: "указ — подводы сена острожку, служилых на дорогу, пиши уходящих", komu: [{ sila: "svetlost" }], komuText: "воеводе и палате",
    kladyot: "ход силы «требование» (sily.md, 14.5)", kartochki: ["podvody_sena_ostrozhku", "sluzhilykh_na_dorogu"],
    srokText: "по указу", zakryt: ["ruki", "uplata", "sostoyanie"], zakrytText: "руки, сено, список",
    sryv: { text: "расположение вниз; воевода пишет в палату", raspolozhenie: -1 }, slovo: "maloe",
  },
  {
    id: "otsrochka_podati", name: "отсрочка подати", komu: [{ sila: "svetlost" }], komuText: "палате через сборщицу", kladyot: "ход 7 «Отсрочка у сборщицы»", hod: { sila: "svetlost", n: 7 },
    srok: "torg", srokText: "следующий торг", zakryt: ["uplata"], zakrytText: "уплата и встречное требование сборщицы",
    sryv: { text: "как недоимка, вдвойне", raspolozhenie: -2, nedoimka: true }, slovo: "bolshoe",
  },
  {
    id: "rost_zaimodavtsu", name: "рост заимодавцу", komu: [{ storona: "zaimodavets" }], komuText: "заимодавцу", kladyot: "календарь, если на марке долг", kalendar: true,
    srok: "torg", srokText: "осенний торг", zakryt: ["uplata"], zakrytText: "уплата — серебром или мёдом по его цене",
    sryv: { text: "доверие вниз; скупает долги людей", doverie: { storona: "zaimodavets", v: -1 } }, slovo: "maloe",
  },
  {
    id: "podmoga_sosedu", name: "подмога соседу", komu: [{ storona: "sosedi" }], komuText: "соседям", kladyot: "150 «Конь к смотру»", kartochki: ["kon_k_smotru"],
    srok: "mezhen", srokText: "межень", zakryt: ["ruki"], zakrytText: "руки на покос",
    sryv: { text: "доверие соседей вниз на два", doverie: { storona: "sosedi", v: -2 } }, slovo: "maloe",
  },
  // пал конь, занятый у соседа к смотру (155.1): за коня платят серебром — отдельный долг от подмоги на покосе, которую отрабатывают руками (svyazi.md, 36; решено 28.11.2026)
  {
    id: "kon_sosedu", name: "конь соседу", komu: [{ storona: "sosedi" }], komuText: "соседям", kladyot: "155 «Конь захромал», ветвь «пал занятый конь»", kartochki: ["kon_zakhromal"],
    srok: "torg", srokText: "осенний торг", zakryt: ["uplata"], zakrytText: "уплата — цена коня",
    sryv: { text: "доверие соседей вниз", doverie: { storona: "sosedi", v: -1 } }, slovo: "maloe",
  },
  {
    id: "lyudi_na_gat", name: "люди на гать", komu: [{ storona: "sosedi" }], komuText: "союзу", kladyot: "136 «Гать союза»", kartochki: ["gat_soyuza"],
    srok: "mezhen", srokText: "лето", zakryt: ["ruki"], zakrytText: "руки",
    sryv: { text: "доверие соседей вниз на два; подмога по огням не придёт", doverie: { storona: "sosedi", v: -2 } }, slovo: "maloe",
  },
  {
    id: "obshchiy_dozor", name: "общий дозор", komu: [{ storona: "sosedi" }], komuText: "соседям", kladyot: "157 «Соседи меряются людьми»", kartochki: ["sosedi_meryayutsya_lyudmi"],
    srokText: "к сроку", zakryt: ["ruki"], zakrytText: "служилые в дозоре",
    sryv: { text: "доверие соседей вниз на два; подмога по огням не придёт", doverie: { storona: "sosedi", v: -2 } }, slovo: "maloe",
  },
  {
    id: "zakryt_glaza", name: "закрыть глаза на покос", komu: [{ storona: "sosedi" }], komuText: "соседям", kladyot: "2 «Косят „под руку“»", kartochki: ["kosyat_pod_ruku"],
    srok: "mezhen", srokText: "межень", zakryt: ["vozderzhanie"], zakrytText: "воздержание",
    sryv: { text: "соседи в обиде, палата — если узнает", doverie: { storona: "sosedi", v: -1 } }, slovo: "maloe",
  },
  {
    id: "zhrets_k_pokosu", name: "жрец к покосу", komu: [{ storona: "nizhnyaya" }, { storona: "verkhnyaya" }], komuText: "деревне",
    kladyot: "чужое обещание, подтверждённое Сенешалем (73)", kartochki: ["obeshchal_ot_imeni_seneshalya"],
    srok: "mezhen", srokKak: "k", srokText: "межень", zakryt: ["sostoyanie"], zakrytText: "состояние — жрец ездит или сидит в марке",
    sryv: { text: "доверие деревни вниз на два; дворы ворчат", doverie: { storona: "komu", v: -2 } }, slovo: "bolshoe", slovoNote: "это условие испытания",
  },
  // «марку не продадут»: слово на сходе обеим деревням (ответ автора на вопрос И35; svyazi.md, 36)
  {
    id: "slovo_derevnyam", name: "слово деревням — «марку не продадут»", komu: [{ storona: "nizhnyaya" }, { storona: "verkhnyaya" }], komuText: "обеим деревням",
    kladyot: "10 «Пустые марки продают графам», слово на сходе", kartochki: ["pustye_marki_prodayut_grafam"],
    srok: "sanny_put", srokText: "приговор года, санный путь", zakryt: ["sostoyanie"], zakrytText: "состояние — марка у Сенешаля",
    sryv: { text: "доверие обеих деревень вниз на два; дворы собираются уйти", doverie: { storona: "komu", v: -2 } }, slovo: "bolshoe",
  },
  {
    id: "ukrytie_k_sroku", name: "укрытие к сроку — тын к лету, ямы до снега", komu: [{ storona: "nizhnyaya" }, { storona: "verkhnyaya" }], komuText: "деревне",
    kladyot: "обещание Сенешаля: «Просит», «Знамение», вдова", kartochki: ["prosit", "znamenie"],
    srokText: "к сроку", zakryt: ["sostoyanie"], zakrytText: "состояние места",
    sryv: { text: "доверие деревни вниз; двор, который ждал, уходит", doverie: { storona: "komu", v: -1 } }, slovo: "maloe",
  },
  {
    id: "mesto_gostyu", name: "место гостю", komu: [{ kto: "gost" }], komuText: "гостю", kladyot: "обещание скамейки (naselenie.md, 4.4)",
    srokText: "к сроку", zakryt: ["sostoyanie"], zakrytText: "человек на месте",
    sryv: { text: "гость уходит обиженным, бывает к Ратше" }, slovo: "maloe",
  },
  {
    id: "dolg_derevne", name: "долг деревне", komu: [{ storona: "nizhnyaya" }, { storona: "verkhnyaya" }], komuText: "деревне", kladyot: "Сенешаль занял семена или сено", kartochki: ["payok_chelyadi", "seno_do_travy"],
    srok: "torg", srokKak: "k", srokText: "к осени", zakryt: ["uplata"], zakrytText: "уплата",
    sryv: { text: "доверие вниз", doverie: { storona: "komu", v: -1 } }, slovo: "maloe",
  },
  {
    id: "dolg_seneshalyu", name: "долг вдовы, «сруб под крышу»", komu: [{ kto: "seneschal" }], komuText: "Сенешалю",
    kladyot: "144 «Просит», «дать с условием» — свой жетон у каждой нити (koloda.md, 11, ответ 5)", kartochki: ["prosit"],
    srokText: "к сроку", zakryt: ["uplata", "sostoyanie", "vozderzhanie"], zakrytText: "уплата, состояние, воздержание",
    sryv: { text: "решает Сенешаль: простить или взыскать (32.4)", reshaetSeneschal: true }, slovo: "chuzhoe",
  },
];
export const tokenDef = (id: TokenId): TokenDef => {
  const t = TOKENS.find((x) => x.id === id);
  if (!t) throw new Error(`Нет вида жетона ${id}`);
  return t;
};
// Жетоны, названные в исходах карточек колоды (поля zheton и zhetonHod), → вид. Жетон без вида (null) — вопрос автору; сейчас таких нет.
export const DECK_TOKENS: Record<string, TokenId | null> = {
  "подать": "podat",
  "люди к смотру": "lyudi_k_smotru",
  "подводы сена острожку": "ukaz",
  "жрец к покосу": "zhrets_k_pokosu",
  "подмога соседу на покосе": "podmoga_sosedu",
  "люди на гать": "lyudi_na_gat",
  "общий дозор": "obshchiy_dozor",
  "долг деревне к осени": "dolg_derevne",
  "долг деревне — с покоса": "dolg_derevne",
  "условие просителю": "dolg_seneshalyu",
  "долг к торгу": "rost_zaimodavtsu",
  "обещание деревням": "slovo_derevnyam",
  "конь соседу": "kon_sosedu",
  "место гостю": "mesto_gostyu",
};
// Жетоны, что стоят на вехах испытания: подать, смотр, жрец. Исход, который их срывает или ставит под угрозу, — удар по испытанию (svyazi.md, 19.1; srez.md, 13, ответ 8).
export const ZHETONY_ISPYTANIYA: TokenId[] = ["podat", "otsrochka_podati", "lyudi_k_smotru", "zhrets_k_pokosu"];
