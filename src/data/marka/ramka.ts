// Рамка Сенешаля — строка описи состояния 12: как он устроил работу совета (задача И35; замысел — docs/design/svyazi.md, раздел 25, решено 28.11.2026).
// Здесь словари рамки: права, наказы и места службы своих ушей (раздел 27). Движка ещё нет: только данные.
import type { C3Post, CardOutcome, DeckPlace, LikeWord } from "../deck";
import type { Hold, ThreadId } from "../types";

// ---------- права (25.1) ----------
// Право — род дел, который советник решает сам. Три ступени.
export type PravoStep = "sam" | "krupnoe" | "vsyo";
export const PRAVO_STEPS: { id: PravoStep; name: string; text: string }[] = [
  { id: "sam", name: "сам", text: "решает и исполняет; в доклад идёт с его пристрастием" },
  { id: "krupnoe", name: "крупное — ко мне", text: "мелкое решает сам; крупное готовит и несёт на стол" },
  { id: "vsyo", name: "всё ко мне", text: "любое такое дело идёт в очередь стола" },
];
export type PravoId = "ryady" | "otpiski" | "vydacha" | "prodazha" | "traty" | "naryad" | "sud" | "sluzhba" | "kromka" | "priyom" | "pokosy";
// chyo — чьё право: должности совета; kazhdyy — у каждого в своей сфере; пусто — ничьё, пока Сенешаль не дал. svoyaDerevnya — староста своей деревни.
// start — ступень «как повелось»: Сенешаль годами вёл марку один, совет собран недавно. koMne — что значит «ко мне»; kartochki — карточки колоды, где право названо.
export interface PravoDef {
  id: PravoId; name: string; chyo: C3Post[]; chyoText: string; kazhdyy?: true; svoyaDerevnya?: true;
  start: PravoStep; koMne?: string; kartochki?: string[];
}
export const PRAVA: PravoDef[] = [
  { id: "ryady", name: "ряды и сделки — мёд, добро, наём", chyo: ["pisar"], chyoText: "писарь", start: "sam", koMne: "ряд готовит писарь, подписывает Сенешаль", kartochki: ["ryad_na_podpis"] },
  { id: "otpiski", name: "отписки в палату и воеводе", chyo: ["pisar"], chyoText: "писарь", start: "sam", koMne: "отписку показывают до отправки" },
  { id: "vydacha", name: "выдача из запаса — паёк, семена и сено в долг", chyo: ["klyuchnik"], chyoText: "ключник", start: "sam", koMne: "урезать паёк, дать семена — на стол", kartochki: ["payok_chelyadi", "seno_do_travy"] },
  { id: "prodazha", name: "продажа запаса и добра", chyo: ["klyuchnik"], chyoText: "ключник", start: "krupnoe" },
  { id: "traty", name: "траты серебра", chyo: [], chyoText: "каждый в своей сфере", kazhdyy: true, start: "krupnoe" },
  { id: "naryad", name: "наряд мужиков на работы", chyo: ["starosta"], chyoText: "староста своей деревни", svoyaDerevnya: true, start: "sam" },
  { id: "sud", name: "малый суд в деревне", chyo: ["starosta"], chyoText: "староста своей деревни", svoyaDerevnya: true, start: "sam", koMne: "жалобы идут на «Суд и сход»" },
  { id: "sluzhba", name: "служба — кого на смотр, наряд служилых", chyo: ["desyatnik"], chyoText: "десятник", start: "sam" },
  { id: "kromka", name: "работы на кромке — ямы, тропы, огни", chyo: ["desyatnik", "lovchiy"], chyoText: "десятник; часть — ловчему", start: "sam", koMne: "кто здесь хозяин, решает спор 64 «Кому кромка»", kartochki: ["komu_kromka"] },
  { id: "priyom", name: "приём пришлых", chyo: [], chyoText: "—", start: "vsyo", koMne: "дворы — условие испытания; можно дать старосте", kartochki: ["u_okolitsy"] },
  // одиннадцатое право (ответ автора на вопрос И37а2, 2): покос и межа внутри марки — дело старосты; спор с соседом трогает доверие стороны, а это крупное — идёт на стол
  {
    id: "pokosy", name: "покосы и межа — покос, межа, клин, спор о них с соседом", chyo: ["starosta"], chyoText: "староста своей деревни", svoyaDerevnya: true, start: "krupnoe",
    koMne: "спор с соседом — доверие стороны в исходе: крупное, на стол",
  },
];
export const pravoDef = (id: PravoId): PravoDef => PRAVA.find((x) => x.id === id)!;

// «Крупное» — вариант с большой тратой, с двором, жетоном или доверием стороны в исходе (25.1). Слова сторон в «отношениях» исхода — как их пишут карточки.
export const KRUPNOE: { pole: "serebro" | "dvory" | "zheton" | "doverie"; text: string }[] = [
  { pole: "serebro", text: "большая трата" }, { pole: "dvory", text: "двор приходит или уходит" },
  { pole: "zheton", text: "жетон ложится на дорожку или меняет состояние" }, { pole: "doverie", text: "доверие стороны" },
];
export const SIDE_WORDS: string[] = ["деревня", "деревни", "своя деревня", "нижние", "верхние", "соседи", "служилые", "лесные", "туллы", "храм", "челядь", "совет"];
export const krupnoe = (o: Omit<CardOutcome, "text">): boolean =>
  o.serebro === -2 || !!o.dvory || !!o.zheton || (!!o.zhetonHod && o.zhetonHod.chto !== "tsel") || o.doverie !== undefined || (o.otnosheniya ?? []).some((r) => SIDE_WORDS.includes(r.kto));

// ---------- наказы (25.2) ----------
// Наказ — направление для одного советника: фильтр на варианты карточек. za — слова «кому по душе», за которые наказ даёт прибавку;
// protiv — что наказ держит «правилом»: слова вариантов, удержки варианта и поля исхода.
// Поле исхода против наказа: хлеб и сено вниз, трата и большая трата, двор −1, доверие соседей вниз, нить «посулы»;
// по ответам автора (И35а): жетон под угрозой или сорван, лихо вверх, шкалы палаты вниз, беглые сверх права на беглых.
export type NakazPole =
  | "khleb_vniz" | "seno_vniz" | "trata" | "bolshaya_trata" | "dvor_minus" | "doverie_sosedey_vniz"
  | "zheton_ugroza" | "zheton_sorvan" | "likho_vverkh" | "shkaly_palaty_vniz" | "beglye_sverkh_prava";
export const NAKAZ_POLYA: Record<NakazPole, string> = {
  khleb_vniz: "хлеб вниз", seno_vniz: "сено вниз", trata: "трата", bolshaya_trata: "большая трата", dvor_minus: "двор −1", doverie_sosedey_vniz: "доверие соседей вниз",
  zheton_ugroza: "жетон под угрозой", zheton_sorvan: "жетон сорван", likho_vverkh: "лихо вверх", shkaly_palaty_vniz: "расположение палаты вниз или подозрение вверх",
  beglye_sverkh_prava: "двор +1 из беглых сверх права на беглых",
};
export type NakazId =
  | "berech_khleb" | "serebro_k_podati" | "dvory_derzhat" | "s_sosedyami_ne_ssoritsya" | "gostintsev_ne_brat" | "po_birke" | "lyudey_ne_obizhat" | "zverya_bit"
  | "slovo_derzhat" | "likho_davit" | "s_palatoy_ne_sporit" | "chuzhikh_ne_brat";
export interface NakazDef {
  id: NakazId; name: string; za: LikeWord[];
  protiv: { slova?: LikeWord[]; derzhit?: Hold[]; polya?: NakazPole[]; nit?: ThreadId; gde?: DeckPlace };
  protivText: string;
  komu?: string;             // главный адресат наказа, если он назван
}
// Двенадцать наказов таблицы 25.2: восемь первых и четыре по ответам автора на вопросы И35 (srez.md, раздел 11).
export const NAKAZY: NakazDef[] = [
  { id: "berech_khleb", name: "беречь хлеб до нови", za: ["основа"], protiv: { polya: ["khleb_vniz", "seno_vniz"] }, protivText: "хлеб и сено вниз" },
  { id: "serebro_k_podati", name: "серебро — к подати", za: [], protiv: { polya: ["trata", "bolshaya_trata"] }, protivText: "трата, большая трата" },
  { id: "dvory_derzhat", name: "дворы держать", za: ["забота"], protiv: { polya: ["dvor_minus"] }, protivText: "двор −1" },
  { id: "s_sosedyami_ne_ssoritsya", name: "с соседями не ссориться", za: ["мир"], protiv: { polya: ["doverie_sosedey_vniz"] }, protivText: "доверие соседей вниз" },
  { id: "gostintsev_ne_brat", name: "гостинцев не брать", za: ["правда"], protiv: { slova: ["лукавство"], nit: "posuly" }, protivText: "посулы; варианты «по душе лукавым»" },
  { id: "po_birke", name: "по бирке и при свидетелях", za: ["порядок"], protiv: { derzhit: ["strakh"] }, protivText: "варианты, которые держит «страх»" },
  { id: "lyudey_ne_obizhat", name: "людей не обижать", za: ["мир", "забота"], protiv: { slova: ["жёсткость"] }, protivText: "«жёсткость»" },
  { id: "zverya_bit", name: "зверя бить", za: ["смелость"], protiv: { slova: ["покой"], gde: "kromka" }, protivText: "«покой» на кромке" },
  { id: "slovo_derzhat", name: "слово держать", za: ["прямота"], protiv: { polya: ["zheton_ugroza", "zheton_sorvan"] }, protivText: "жетон под угрозой или сорван" },
  // за — «по правде» и «порядок», а не «жёсткость»: лихо сбивают суд по правде и стража (likho.md, 3)
  { id: "likho_davit", name: "лихо давить", za: ["правда", "порядок"], protiv: { polya: ["likho_vverkh"] }, protivText: "лихо вверх" },
  { id: "s_palatoy_ne_sporit", name: "с палатой не спорить", za: ["порядок"], protiv: { polya: ["shkaly_palaty_vniz"] }, protivText: "шкалы палаты вниз", komu: "главный адресат — писарь с отписками" },
  { id: "chuzhikh_ne_brat", name: "чужих не брать", za: [], protiv: { polya: ["beglye_sverkh_prava"] }, protivText: "беглые сверх права на беглых", komu: "для старосты, если ему дано право «приём»" },
];
// Правила рамки, которые не числа баланса, а устройство (25.2–25.5): по одному наказу на советника, до двух надзоров и двух человек у стола.
export const RAMKA_PRAVILA = {
  nakaz: "один наказ на советника, до отмены; ставится на собрании за авторитет",
  nadzor: "один советник смотрит за делами другого; до двух надзоров разом",
  uStola: "до двух человек; челядь к столу не зовут",
  zaGlavnogo: "кто решает то, что не ждёт, пока Сенешаля нет; не назначен — ключник",
} as const;
export const ZA_GLAVNOGO_PO_UMOLCHANIYU: C3Post = "klyuchnik";

// ---------- свои уши: место службы — что слышно (27.1) ----------
export type EarPost = "pisarskaya" | "kukhnya" | "konyushnya" | "pokoi" | "vorota" | "korchma" | "derevnya";
export interface EarPostDef { id: EarPost; name: string; slyshno: string; chyiDela: string; posty: C3Post[]; mesto: DeckPlace; pozzhe?: true }
export const EAR_POSTS: EarPostDef[] = [
  { id: "pisarskaya", name: "писарская", slyshno: "книги, ряды, гонцы палаты", chyiDela: "писарь", posty: ["pisar"], mesto: "zamok" },
  { id: "kukhnya", name: "кухня и кладовые", slyshno: "запас, паёк, кто что выносит", chyiDela: "ключник, челядь", posty: ["klyuchnik"], mesto: "zamok" },
  { id: "konyushnya", name: "конюшня и двор", slyshno: "служилые, кони, приезжие верхом", chyiDela: "десятник", posty: ["desyatnik"], mesto: "zamok" },
  { id: "pokoi", name: "покои и бельё", slyshno: "гости замка; советники, когда они в замке", chyiDela: "гости, совет", posty: [], mesto: "zamok" },
  { id: "vorota", name: "ворота", slyshno: "кто пришёл и ушёл: гонцы, обозы, просители", chyiDela: "приезжие, силы", posty: [], mesto: "zamok" },
  { id: "korchma", name: "корчма", slyshno: "молва деревни и приезжих", chyiDela: "—", posty: [], mesto: "korchma", pozzhe: true },
  { id: "derevnya", name: "деревня", slyshno: "жалобы, кто собирается уйти", chyiDela: "староста, дворы", posty: ["starosta"], mesto: "nizhnyaya", pozzhe: true },
];
