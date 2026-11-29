// Люди старта — данные генератора нового ядра (задача И36; замысел — docs/design/svyazi.md, 48.2 и 48.4, решено 28.11.2026).
// Кто где живёт и откуда родом у совета, кто первый помощник, челядь по ролям, мастера при местах, служба в деревне,
// ядра представителей сил и людей лора — полюсами признаков и чертами мешка. Сам человек собирается генератором по семени (src/sim/marka/start.ts).
// Сколько людей — ручки раздела marka в src/sim/balance.ts. Возраст здесь — рамка роли, как у ROSTER прототипа, а не число баланса.
import type { C3Post, DeckPlace, ForceId } from "../deck";
import type { PoleKey } from "../types";
import type { EarPost } from "./ramka";

export type Derevnya = "nizhnyaya" | "verkhnyaya";
export const DEREVNI: Derevnya[] = ["nizhnyaya", "verkhnyaya"];
export const DEREVNYA_NAMES: Record<Derevnya, string> = { nizhnyaya: "нижняя деревня", verkhnyaya: "верхняя деревня" };
// Где человек живёт: место владения или за его пределами — ставка, соседи по Талице.
export type Zhivyot = "zamok" | Derevnya | "stavka" | "sosedi" | "les";
export const ZHIVYOT_NAMES: Record<Zhivyot, string> = { zamok: "замок", nizhnyaya: "нижняя деревня", verkhnyaya: "верхняя деревня", stavka: "ставка", sosedi: "соседи по Талице", les: "лес за кромкой" };
export type Let = [number, number];

// ---------- совет: где живёт набольший и кто его первый помощник (koncept-3.md, 9.1 и 9.3) ----------
// dvor — набольший держит двор в деревне: он глава двора и входит в счёт дворов. origins — из каких происхождений («Откуда и чей») генератор берёт одно.
// pomoshchnik — первый помощник, свой человек советника: родич из его двора, служилый десятка или человек замка.
// zhalovanye — на жалованье владения: ловчий держит двор в верхней деревне, у самой кромки, а кормит его замок (svyazi.md, 43.4; решено 28.11.2026).
export type HelperKind = "rodich" | "sluzhilyy" | "zamok";
export interface SeatHome {
  post: C3Post; derevnya?: Derevnya; gde: Zhivyot; dvor?: true; zhalovanye?: true; origins: string[]; vozrast: Let;
  pomoshchnik: { kak: HelperKind; name: string; origins?: string[]; vozrast?: Let };
}
export const SOVET_HOMES: SeatHome[] = [
  { post: "klyuchnik", gde: "zamok", origins: ["iz_chelyadi"], vozrast: [40, 58], pomoshchnik: { kak: "zamok", name: "подключник", origins: ["iz_chelyadi"], vozrast: [20, 35] } },
  { post: "desyatnik", gde: "zamok", origins: ["sluzhily_rod", "byvaly"], vozrast: [35, 55], pomoshchnik: { kak: "sluzhilyy", name: "старший из служилых" } },
  { post: "starosta", derevnya: "nizhnyaya", gde: "nizhnyaya", dvor: true, origins: ["starozhil"], vozrast: [45, 62], pomoshchnik: { kak: "rodich", name: "родич старосты" } },
  { post: "pisar", gde: "zamok", origins: ["khramovy_vyuchenik", "iz_vadely"], vozrast: [30, 50], pomoshchnik: { kak: "zamok", name: "подьячий писаря", origins: ["iz_chelyadi", "khramovy_vyuchenik"], vozrast: [17, 28] } },
  { post: "starosta", derevnya: "verkhnyaya", gde: "verkhnyaya", dvor: true, origins: ["starozhil"], vozrast: [45, 62], pomoshchnik: { kak: "rodich", name: "родич старосты" } },
  { post: "lovchiy", gde: "verkhnyaya", dvor: true, zhalovanye: true, origins: ["starozhil", "byvaly"], vozrast: [30, 55], pomoshchnik: { kak: "rodich", name: "подручный ловчего" } },
];

// ---------- челядь замка (48.4): по ролям; nuzhen — без него замок не стоит, остальных отсекает ручка marka.chelyadDo ----------
// slot — слот словаря ролей (ROLE_WORDS), если роль в нём названа; uho — место службы, где он слышит (svyazi.md, 27.1); sirota — подобран Сенешалем.
// Челядь — в круге видных; в ближних из неё только свои люди Сенешаля — те, кого сценарий старта назвал его ушами (решено 28.11.2026).
export interface ServantDef { id: string; name: string; zh?: true; vozrast: Let; nuzhen?: true; slot?: string; uho?: EarPost; sirota?: true }
export const CHELYAD: ServantDef[] = [
  { id: "povar", name: "повар", vozrast: [30, 55], nuzhen: true, uho: "kukhnya" },
  { id: "kukharka", name: "кухарка", zh: true, vozrast: [25, 50], nuzhen: true, uho: "kukhnya" },
  { id: "istopnik", name: "истопник", vozrast: [11, 14], nuzhen: true, uho: "kukhnya", sirota: true },
  { id: "sluzhanka", name: "служанка", zh: true, vozrast: [17, 26], nuzhen: true, slot: "служанка", uho: "pokoi", sirota: true },
  { id: "sluzhanka2", name: "служанка", zh: true, vozrast: [16, 40], nuzhen: true, slot: "служанка", uho: "pokoi" },
  { id: "konyukh", name: "конюх", vozrast: [20, 50], nuzhen: true, uho: "konyushnya" },
  { id: "privratnik", name: "привратник", vozrast: [35, 60], nuzhen: true, uho: "vorota" },
  { id: "skotnitsa", name: "скотница", zh: true, vozrast: [20, 50], nuzhen: true },
  { id: "rabotnik", name: "работник", vozrast: [18, 45] },
  { id: "prachka", name: "прачка", zh: true, vozrast: [20, 50] },
];
// Воспитанники Сенешаля (koncept-3.md, 13.4): сироты, которых он подобрал. Старший — взрослый, свой человек при писарской; младшие — дети и отроки.
export const VOSPITANNIKI = { starshiy: [17, 20] as Let, mladshie: [7, 15] as Let, origin: "zamkovy_sirota" };
// Служилые десятка: живут в замке, один — с конём (48.4).
export const SLUZHILYE = { origins: ["sluzhily_rod", "byvaly"], vozrast: [19, 42] as Let, slot: "служилый" };

// Двор деревни: рамки возраста для генератора состава (48.4). zhenaMolozhe — на сколько лет жена моложе главы; vzroslyeDetiDo — до скольки лет взрослый
// сын или дочь живут в доме; materDo — до какого возраста мать рожает; starikDo — старше стариков в доме нет.
export const DVOR_LET = {
  glava: [26, 60] as Let, glavaNaLgote: [24, 42] as Let, vdova: [28, 55] as Let, zhenaMolozhe: [0, 7] as Let,
  zhenaOt: 17, vzroslyeDetiDo: 28, materDo: 45, starikDo: 85, ottsuDo: 60,
};
// Что берут по ряду поселенцу (naselenie.md, 2.2) и что бедный двор берёт в долг у заимодавца (svyazi.md, 48.4).
export const SSUDA: string[] = ["изба", "корова в долг", "рожь на первую весну"];
export const DOLGI_DVOROV: string[] = ["дрова", "соль", "семена"];
// Происхождение детей и жены двора — по происхождению главы: родились здесь или пришли с ним.
export const ORIGIN_SEMYI: Record<string, string> = {
  starozhil: "starozhil", prishly_na_lgotu: "prishly_na_lgotu", vtoroy_syn: "prishly_na_lgotu", beglyy_s_zakata: "beglyy_s_zakata", byvaly: "starozhil",
};

// ---------- мастера при местах (svyazi.md, 39.2): главы дворов; cherty — умение из мешка, если оно там есть ----------
export interface MasterDef { slot: string; mesto: DeckPlace; derevnya: Derevnya; cherty: string[]; zhena?: string }
export const MASTERA: MasterDef[] = [
  { slot: "мельник", mesto: "melnitsa", derevnya: "nizhnyaya", cherty: [], zhena: "мельничиха" },
  { slot: "перевозчик", mesto: "perevoz", derevnya: "nizhnyaya", cherty: ["znaet_vodu"] },
  { slot: "корчмарь", mesto: "korchma", derevnya: "nizhnyaya", cherty: [] },
  { slot: "бортник", mesto: "borti", derevnya: "verkhnyaya", cherty: ["bortnik"] },
];
// Служба в деревне — слоты словаря ролей рода «служба»: кто из дворов её несёт. kto — кого ищет генератор: по полу и возрасту.
export interface VillageJob { slot: string; gde: Derevnya[]; mesto?: DeckPlace; zh?: true; vozrast: Let; cherty: string[] }
export const SLUZHBA_DEREVNI: VillageJob[] = [
  { slot: "сторож", gde: ["nizhnyaya", "verkhnyaya"], vozrast: [40, 75], cherty: [] },
  { slot: "повитуха", gde: ["nizhnyaya", "verkhnyaya"], zh: true, vozrast: [38, 75], cherty: ["povitukha"] },
  { slot: "служка", gde: ["verkhnyaya"], mesto: "chasovnya", vozrast: [10, 70], cherty: [] },
];

// ---------- ядра представителей сил и людей лора (svyazi.md, 48.2: решено 28.11.2026) ----------
// Перевод слов sily.md (src/data/forces.ts) и текстов lore2 в полюса признаков и черты мешка: 2–3 полюса и 1–2 черты, новых черт нет,
// сверх слов источника ничего не придумано — где слов мало, полюсов меньше. slova — слова источника, otkuda — где они лежат.
// rep — id представителя силы в forces.ts; imya — имя человека лора (в мешках имён его нет); bezImeni — зовётся по должности.
// origin — происхождение по роли: у людей лора «Откуда и чей» в источниках не названо.
export interface CoreDef {
  id: string; name: string; sila?: ForceId; rep?: string; storona?: "sosedi"; imya?: string; bezImeni?: true; zh?: true;
  gde: Zhivyot; vozrast: Let; origin: string; polyusa: PoleKey[]; cherty: string[]; slova: string; otkuda: string;
}
export const FORCE_CORES: CoreDef[] = [
  {
    id: "sborshchitsa", name: "сборщица палаты", sila: "svetlost", rep: "sborshchitsa", zh: true, gde: "stavka", vozrast: [28, 32], origin: "iz_vadely",
    polyusa: ["poryadok+", "lyubopytstvo+"], cherty: ["zakony", "schyot_v_ume"],
    slova: "знает, как отсрочить, и это чего-то стоит; подать, отсрочка, способы платить; расспросы на торгу; около тридцати лет", otkuda: "sily.md, 14.4",
  },
  {
    id: "voevoda", name: "воевода", sila: "svetlost", rep: "voevoda", bezImeni: true, gde: "stavka", vozrast: [46, 60], origin: "sluzhily_rod",
    polyusa: ["terpenie+", "shchedrost-", "poryadok+"], cherty: ["kopeyka_k_kopeyke"],
    slova: "сух, ест мало, слушает много; бережёт сено и служилых, сам ведёт книгу сена с пустых покосов", otkuda: "sily.md, 14.4; lore2, kraya/polosa.md",
  },
  {
    id: "podyachiy", name: "подьячий палаты", sila: "svetlost", rep: "podyachiy", gde: "stavka", vozrast: [24, 45], origin: "iz_vadely",
    polyusa: ["poryadok+"], cherty: ["knizhnik"],
    slova: "ведёт книгу марки и отписки, ездит гонцом; остальное — генератор", otkuda: "sily.md, 14.4",
  },
  {
    id: "ratsha", name: "Ратша", sila: "ratsha", rep: "ratsha", imya: "Ратша", gde: "sosedi", vozrast: [44, 44], origin: "sluzhily_rod",
    polyusa: ["chestolyubie+", "chestnost-"], cherty: ["metit_vysoko", "v_dolgakh"],
    slova: "проситель, около 44 лет, честолюбив и лукав, без своей марки, в долгах", otkuda: "sily.md, 15.4; lore2, kraya/polosa.md и tablicy/imena.md",
  },
  {
    id: "ego_chelovek", name: "человек Ратши", sila: "ratsha", rep: "ego_chelovek", gde: "sosedi", vozrast: [25, 45], origin: "byvaly",
    polyusa: ["chestnost-", "obshchitelnost+"], cherty: ["znaetsya_s_likhimi"],
    slova: "доверенный для чёрной работы: связь с вожаком лиха, вербовка, слухи; такого можно перекупить", otkuda: "sily.md, 15.4",
  },
  {
    id: "zaimodavets", name: "заимодавец", sila: "ratsha", rep: "zaimodavets", gde: "stavka", vozrast: [38, 60], origin: "iz_vadely",
    polyusa: ["shchedrost-", "poryadok+"], cherty: ["tsena", "kopeyka_k_kopeyke"],
    slova: "скупает долги людей марки, в доле с Ратшей; рост в срок, мёд только по своей цене, залог", otkuda: "sily.md, 15.4; svyazi.md, 35.1",
  },
  {
    id: "ratibor", name: "барон Ратибор", storona: "sosedi", imya: "Ратибор", gde: "sosedi", vozrast: [48, 56], origin: "sluzhily_rod",
    polyusa: ["gordost+", "privyazannost+"], cherty: ["privyk_komandovat", "za_semyu_goroy"],
    slova: "барон Станового, старший союза; его люди скосили липняжские покосы без письма палаты; просит Липняги сыну; брата не любит за жадность, «но брат есть брат»",
    otkuda: "sily.md, 16; lore2, tablicy/imena.md; koloda.md, 116",
  },
  {
    id: "snovid", name: "жрец Сновид", storona: "sosedi", imya: "Сновид", gde: "sosedi", vozrast: [55, 70], origin: "khramovy_vyuchenik",
    polyusa: ["vera+", "chestnost+", "terpenie+"], cherty: ["kak_na_dukhu", "knizhnik"],
    slova: "жрец храма союза в Становом, служит на четыре марки; показал на суде о мёде; три дня писал челобитную союза, за неграмотных прикладывал руку",
    otkuda: "sily.md, 16; lore2, tablicy/imena.md и tablicy/sobytiya.md",
  },
];
export const coreDef = (id: string): CoreDef => {
  const c = FORCE_CORES.find((x) => x.id === id);
  if (!c) throw new Error(`Нет ядра человека ${id}`);
  return c;
};

// ---------- приезжие и люди соседей, которых сборщик событий приводит сам (svyazi.md, 8.2 и 8.3, пункт 5; задача И37а) ----------
// Гонца, обозника, скупщика, посыльного в марке на старте нет: когда карточке нужен такой человек, сборщик его создаёт — он остаётся в мире и может вернуться.
// origin — происхождение «Откуда и чей» по роли; gde — где такой человек живёт. Слот, которого здесь нет, — бывалый с дороги.
export interface PriezzhiyDef { origin: string; gde: Zhivyot; zh?: true }
export const PRIEZZHIE: Record<string, PriezzhiyDef> = {
  "гонец": { origin: "sluzhily_rod", gde: "stavka" }, "ревизор": { origin: "iz_vadely", gde: "stavka" }, "посыльный": { origin: "sluzhily_rod", gde: "sosedi" },
  "управитель заставы": { origin: "sluzhily_rod", gde: "stavka" }, "скупщик": { origin: "iz_vadely", gde: "stavka" }, "хозяин воза": { origin: "iz_vadely", gde: "stavka" },
  "игрок": { origin: "byvaly", gde: "stavka" }, "приезжий": { origin: "iz_vadely", gde: "stavka" }, "обозник": { origin: "byvaly", gde: "stavka" },
  "старый_товарищ": { origin: "byvaly", gde: "stavka" }, "староста соседа": { origin: "starozhil", gde: "sosedi" }, "староста_соседа": { origin: "starozhil", gde: "sosedi" },
  "побитый": { origin: "starozhil", gde: "sosedi" },
  // Сайвэ из-за кромки — человек стороны «лесные» (И39): своего происхождения у лесных в мешке нет, взято ближнее — «лесная кровь»
  "лесной": { origin: "polukrovka", gde: "les" },
};
// Прежний воспитанник Сенешаля, что пишет из Ваделы (175): в марке его нет — только имя в письме; заводится один раз и остаётся в мире.
export const PREZHNIY_VOSPITANNIK = { sluzhba: "прежний воспитанник", origin: "zamkovy_sirota", gde: "stavka" as Zhivyot };
// Умение вернувшегося с заработков сына (168): черта из мешка.
export const UMENIE_VERNUVSHEGOSYA = "kuznets";
export const PRIEZZHIY_PO_UMOLCHANIYU: PriezzhiyDef = { origin: "byvaly", gde: "stavka" };

// Черты, что ложатся реже, чем дал бы генератор натуры, у всех, кого движок готовит на место советника, — советников, помощников и гостей скамейки
// (И37б3, И37б4; srez.md, 23 и 24): пристрастие по теме — находка, а не правило.
// Ядра советников — порядок, терпение, бережливость — сами тянут «Копейку к копейке»; какой доле советников она может лечь — ручка marka.redkoUSoveta.
// Черту, названную в ядре человека, список не трогает. Прототип и эмулятор натуры его не читают: это правило старта нового ядра.
export const REDKO_U_SOVETA: string[] = ["kopeyka_k_kopeyke"];
// Места совета, которых правило редкости не касается (И37б4): ключник и его помощник — о запасах докладывает ключник, проверка — книга.
export const REDKO_KROME: string[] = ["klyuchnik"];
