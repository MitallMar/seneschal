// Колода событий акта 1: формат карточки, первая пачка — 40 карточек (задача И28) и вторая — 103 карточки, № 41–143 (задача И32). Замысел — docs/design/koloda.md.
// Здесь только данные: движка событий ещё нет. Карточка — одна завязка со слотами; генератор подставит людей, место и время,
// а натура того, кто решает, двинет выбор. id — будущие ключи сохранений: не менять.
import type { PoleKey, Want, Hold, Channel, ThreadId, HolderRole, LinkGroup } from "./types";
import type { Force, SecretId } from "./forces";
import type { Clarity } from "./threads";
import { u, naNiti, shkala, SCALE_FORCE, type Cond, type Usl } from "./conditions";

// ---------- словари колоды ----------
// Уровень — кто решает и кто видит (koncept-3.md, раздел 10).
export type CardLevel = "lichnoe" | "dolzhnostnoe" | "peresechenie" | "stol";
export const CARD_LEVELS: Record<CardLevel, string> = { lichnoe: "личное", dolzhnostnoe: "должностное", peresechenie: "пересечение", stol: "стол Сенешаля" };
// Вид: событие, эпизод дела (какого — поле delo), предание или весть; во второй пачке — ход силы и опора (sily.md, 6.3 и раздел 9).
export type CardKind = "sobytie" | "epizod" | "predanie" | "vest" | "khod" | "opora";
export const CARD_KINDS: Record<CardKind, string> = {
  sobytie: "событие", epizod: "эпизод дела", predanie: "предание", vest: "весть", khod: "ход силы", opora: "опора",
};
// Дела Сенешаля (koncept-3.md, раздел 12, каталог).
export type DealId =
  | "doma_v_zamke" | "knigi_i_schyot" | "sud_i_skhod" | "arkhiv_i_predaniya" | "obezd_derevni" | "kromka" | "osmotr_rabot" | "mezha_i_pokosy"
  | "v_stavku" | "k_sosedyam" | "k_lesnym" | "v_vadelu" | "smotr_po_ledokhodu" | "osenniy_torg" | "vyezdnoy_sud";
export const DEALS: { id: DealId; name: string }[] = [
  { id: "doma_v_zamke", name: "Дома в замке" }, { id: "knigi_i_schyot", name: "Книги и счёт" }, { id: "sud_i_skhod", name: "Суд и сход" },
  { id: "arkhiv_i_predaniya", name: "Архив и предания" }, { id: "obezd_derevni", name: "Объезд деревни" }, { id: "kromka", name: "Кромка" },
  { id: "osmotr_rabot", name: "Осмотр работ" }, { id: "mezha_i_pokosy", name: "Межа и покосы" }, { id: "v_stavku", name: "В ставку" },
  { id: "k_sosedyam", name: "К соседям" }, { id: "k_lesnym", name: "К лесным" }, { id: "v_vadelu", name: "В Ваделу" },
  { id: "smotr_po_ledokhodu", name: "Смотр по ледоходу" }, { id: "osenniy_torg", name: "Осенний торг" }, { id: "vyezdnoy_sud", name: "Выездной суд" },
];
// Места владения первого акта (koncept-3.md, 3.1).
export type DeckPlace =
  | "zamok" | "nizhnyaya" | "verkhnyaya" | "pashnya" | "pokosy" | "vypas" | "melnitsa" | "perevoz" | "korchma" | "borti" | "delyanka" | "kromka" | "chasovnya" | "shakhta";
export const DECK_PLACES: { id: DeckPlace; name: string }[] = [
  { id: "zamok", name: "замок" }, { id: "nizhnyaya", name: "нижняя деревня у брода" }, { id: "verkhnyaya", name: "верхняя деревня у опушки" },
  { id: "pashnya", name: "пашня" }, { id: "pokosy", name: "покосы" }, { id: "vypas", name: "выпас" }, { id: "melnitsa", name: "мельница у залома" },
  { id: "perevoz", name: "перевоз" }, { id: "korchma", name: "корчма" }, { id: "borti", name: "борти" }, { id: "delyanka", name: "делянка" },
  { id: "kromka", name: "кромка" }, { id: "chasovnya", name: "часовня" }, { id: "shakhta", name: "старая шахта" },
];
// Где: место владения; «деревня» — любая из двух; «любое» — где угодно. За пределами владения — поле outside.
export type CardWhere = DeckPlace | "derevnya" | "lyuboe";
export const WHERE_ANY: Record<"derevnya" | "lyuboe", string> = { derevnya: "деревня — любая из двух", lyuboe: "любое место" };
export type Outside = "stavka" | "sosed" | "doroga";
export const OUTSIDE: Record<Outside, string> = { stavka: "ставка", sosed: "сосед", doroga: "дорога" };
// Когда: по дорожке года (koncept-3.md, 5.1) или в любой месяц.
export type CardWhen = "ledokhod" | "sev" | "mezhen" | "zhatva" | "torg" | "sanny_put" | "zima" | "lyuboy";
export const CARD_WHEN: Record<CardWhen, string> = {
  ledokhod: "ледоход", sev: "сев", mezhen: "межень", zhatva: "жатва", torg: "осенний торг", sanny_put: "санный путь", zima: "зима", lyuboy: "в любой месяц",
};
// Темы колоды акта 1 (koloda.md, раздел 2): первая пачка закрывает восемь из десяти, вторая — «дорогу» и «метки».
// Три раздела второй пачки стоят вне десяти тем: ступени нитей, ходы сил с опорами и соседи по Талице.
export type CardTheme = "zemlya" | "dvory" | "kromka" | "khram" | "dengi" | "doroga" | "lyudi" | "sovet" | "metki" | "predaniya" | "niti" | "sily" | "sosedi" | "znanie";
export const CARD_THEMES: Record<CardTheme, string> = {
  zemlya: "земля и межи", dvory: "дворы — уходят и приходят", kromka: "кромка и зверь", khram: "храм и обряд", dengi: "деньги, подать, долги",
  doroga: "дорога, перевоз, торг", lyudi: "люди и семьи", sovet: "совет и суд", metki: "метки", predaniya: "предания и вести",
  niti: "ступени нитей", sily: "ходы сил и опоры", sosedi: "соседи по Талице",
  znanie: "знание и следы", // одиннадцатая тема: как Сенешаль узнаёт — свои уши, молва, следы, книги (ответ автора на вопрос И34)
};
// Сила за карточкой (koloda.md, 7.0, поле «Сила»): чей это ход или кто стоит за карточкой. hod — номер хода силы (src/data/forces.ts, moves),
// opora — id её опоры; «lyubaya» — любая сила (так пишут соглядатаи). text — оговорка словами карточки.
export type ForceId = Force["id"];
export interface CardForce { sila: ForceId | "lyubaya"; hod?: number; opora?: string; text?: string }
// Шкалы сил (forces.ts, scales): расположение и подозрение палаты, напор и вес Ратши. v: +1 — вверх, −1 — вниз.
export type ForceScaleId = "raspolozhenie" | "podozrenie" | "napor" | "ves";
export { SCALE_FORCE };
export interface CardScaleMove { sila: ForceId; scale: ForceScaleId; v: 1 | -1 }

// ---------- разметка под движок (задача И33; svyazi.md, разделы 8–11) ----------
// «Когда» — срок или сезон (8.6): срок — событие привязано к дорожке года и вне её не бывает; сезон — обычно бывает тогда,
// но повод сильнее: нить, ход силы или строка «дальше» зовут карточку в любой месяц.
export type WhenKind = "srok" | "sezon";
export const WHEN_KINDS: Record<WhenKind, string> = {
  srok: "срок: привязано к дорожке года и вне её не бывает", sezon: "сезон: обычно тогда, но повод сильнее",
};
// Толпа — участник без слота: сторона или группа, не человек (8.3, 11.2). Группы — из словаря связей; ещё совет, туллы и марка целиком.
export type Crowd = LinkGroup | "sovet" | "tully" | "marka";
export const CROWDS_EXTRA: Record<Exclude<Crowd, LinkGroup>, string> = { sovet: "совет и помощники", tully: "туллы с того берега", marka: "люди марки без разбора" };
// Кто решает (11.3): слоты карточки; Сенешаль; тот, до кого дошло; тот, кто остался за главного.
export type CardDecider = { kto: "roli"; slots: string[] } | { kto: "seneschal" | "doshlo" | "za_glavnogo" };
// Что стало с работой на месте: сделана, не сделана, наполовину.
export type WorkDone = "da" | "net" | "napolovinu";
// Отложенный исход (10.2): запись с условием и сроком — сборщик проверяет её и, когда условие сошлось, кладёт событие.
// Сюда же идёт исход-развилка: «по случаю», «по натуре человека» — условие названо, следствие словами карточки остаётся в text, а что выйдет — ветвями vetvi.
// esli — условия словаря поводов; srok — срок словами карточки; card и budet — карточка, которая выпадет; pole — что изменится, если ложится в поля.
// vetvi — у развилки «по случаю» и «по натуре» каждой ветви свои поля исхода (И33а).
export type OutcomeFields = Omit<CardOutcome, "text" | "otlozhen" | "faktura">;
// naSmotre — «на смотре решит воевода» (ответ автора по сверке И37д, 3): исход ждёт момента смотра и тянется жребием, только если Сенешаля на смотре нет;
// при нём воевода спрашивает его самого — карточкой 103 «Смотр по ледоходу», и исход — по его ответу. У одного смотра — один исход.
export interface CardDeferred { esli: Usl[]; srok?: string; text: string; card?: string; budet?: string; pole?: OutcomeFields; vetvi?: CardBranch[]; naSmotre?: true }
// Ветвь развилки (И33а; ответ автора 6, koloda.md, раздел 9). text — слова карточки, а где карточка называет одну сторону («может треснуть») — вторая словами разметки.
// Одно из четырёх: pole — что изменится; nichego — ничего не меняется; card — дальше решает карточка; vopros — состояние меняется, а поля под это нет.
// po — у ветви «по натуре»: кому она по душе, метками словаря; движок выбирает ветвь по весам человека на роли. Метки — прикидка разметки, правятся по прогонам.
export type BranchQuestion = "zdorovye" | "skot" | "zemlya" | "kromka" | "svedenie" | "smysl";
export const BRANCH_QUESTIONS: Record<BranchQuestion, string> = {
  zdorovye: "здоровье и жизнь человека: ранен, порван, беда в родах",
  skot: "скот и кони: пал, увели, взял зверь",
  zemlya: "земля владения: межа отошла соседу",
  kromka: "зверь сдвинулся к деревне: натиск кромки в исходах не пишется",
  svedenie: "сведение силы о марке: книгу палаты исправили или нет",
  smysl: "что это значит для состояния, карточка не говорит",
};
// tolko — ветвь возможна только при таком состоянии: «kon_zanyat» — к смотру занят конь у соседа (И37в3).
export interface CardBranch { text: string; po?: CardLike[]; pole?: OutcomeFields; nichego?: true; card?: string; vopros?: BranchQuestion; tolko?: "kon_zanyat" }
// Слово коня, занятого у соседа, в описи: по нему ветвь «конь пал — занятый» узнаёт, что такой конь есть.
export const KON_ZANYATYY = "конь, занятый у соседа";
// Три поля исхода из ответов автора (И33а; koloda.md, раздел 9, ответ 1).
// Знание: ясный след, дошедший до решающего сразу (svyazi.md, 13), или раскрытие — запись журнала и её цепочка назад в пределах одного человека и его нити (16.2).
// o — о ком: слот карточки; chto — что стало известно, словами карточки; kanal — каким каналом, если карточка его называет;
// mozhet — карточка говорит «может открыться»: не наверняка; naruzhu — цепочка уходит наружу, к силе или лицу лиха: эта ссылка открывается догадкой (16.2).
// proyasnyaet — нового следа нет: смутные следы о человеке, что уже лежат в записях, становятся ясными (16.1, проверка; 145 «Проверить делом»).
// yasnee — за угощением говорят больше: молва доходит на шаг яснее (148, 149); prismotr — «велеть присмотреть»: свой человек месяц смотрит за тем, о ком принёс след (146).
export type KnowKind = "sled" | "raskrytie";
export const KNOW_KINDS: Record<KnowKind, string> = { sled: "ясный след, дошедший сразу", raskrytie: "раскрытие: запись журнала и её цепочка" };
export interface CardKnow { kak: KnowKind; o?: string; chto: string; kanal?: Channel; mozhet?: true; naruzhu?: true; proyasnyaet?: true; yasnee?: true; prismotr?: true }
// Слава марки в округе (svyazi.md, опись состояния, строка 31): вверх или вниз; slovo — слово славы, если карточка его называет. От неё зависят волны пришлых (naselenie.md, 2.1).
// storona — сторона славы по смыслу исхода, если слова нет: приём и ссуда — «принимают», долг и слово — «слово», суд и наказание — «правда», зверь и укрытие — «укрыто» (И37а2).
export interface CardFame { v: 1 | -1; slovo?: string; storona?: "prinimayut" | "slovo" | "pravda" | "ukryto" }
// Человек: поправка весов (желание или удержка, вверх или вниз), переход между кругами населения (naselenie.md) или уход — марка теряет человека.
// kto — слот карточки, «Сенешаль» или человек словами карточки.
export type PersonChange = "vesy" | "krug" | "ukhod" | "cherta";
export const PERSON_CHANGES: Record<PersonChange, string> = {
  vesy: "поправка весов", krug: "переход между кругами", ukhod: "уход: жив и может вернуться", cherta: "черта из мешка",
};
export type Circle = "blizhnie" | "vidnye" | "ostalnye";
export const CIRCLES: Record<Circle, string> = { blizhnie: "ближние", vidnye: "видные", ostalnye: "остальные" };
// cherta — человек получает черту из мешка (trait); поправка весов рядом с ней — только при условии esli: «место» вверх — у честолюбивого (И33б).
export interface CardPerson { kto: string; chto: PersonChange; want?: Want; hold?: Hold; v?: 1 | -1; kuda?: Circle; trait?: string; esli?: PoleKey }
// Поля исхода по ответам автора на вопросы И33а и И34 (задача И33б; koloda.md, 9.1 и 11).
// Здоровье: кто и что — ранен (черта здоровья из src/data/health.ts), слёг на срок или погиб; ili — «или» второй человек (роженица или ребёнок);
// izredka — изредка, случаем, выходит хуже. Погиб — не уход: ушедший жив и может вернуться.
export type HealthBlow = "ranen" | "slyog" | "pogib";
export const HEALTH_BLOWS: Record<HealthBlow, string> = { ranen: "ранен", slyog: "слёг на срок", pogib: "погиб" };
export interface CardHealth { kto: string; ili?: string; chto: HealthBlow; trait?: string; izredka?: "pogib" }
// Достаток двора на роли — на ступень вниз (naselenie.md, 1): скот и кони отдельно не считаются. prichina — что ложится на весы главы двора;
// peshiy — пал конь служилого: он пеший до покупки, конных к смотру меньше.
// v: +1 — достаток на ступень вверх: добро дошло до двора — лес, тёлка (И39; ответ автора на вопрос Ч12, 2).
export interface CardWealth { kto: string; v: 1 | -1; prichina?: "zver"; peshiy?: true }
// Доля места (svyazi.md, 39.1): целиком своё или пополам с соседом — пополам отдача вполовину, пока не откупили или межу не перемерили.
export type PlaceShare = "svoyo" | "popolam";
export const PLACE_SHARES: Record<PlaceShare, string> = { svoyo: "целиком своё", popolam: "пополам с соседом" };
// Зверь у деревни (svyazi.md, 43.3): до срока набег и карточки зверя у этой деревни выпадают чаще, весом; натиск марки не меняется.
export interface CardRaid { derevnya: "derevnya" | "nizhnyaya" | "verkhnyaya"; do: string }
// Сведение силы о марке становится правдой; zheton — жетон, который пересчитывается по правде.
export interface CardIntel { sila: ForceId; o: string; pravda: true; zheton?: string }
// Спрятанное — запас по правде и по докладу (svyazi.md, 44.3): кто прячет и что стало — растёт, открыто, ушло в паёк, продано (недостача) или списано.
export type HiddenMove = "rastyot" | "otkryto" | "v_payok" | "nedostacha" | "spisano";
export const HIDDEN_MOVES: Record<HiddenMove, string> = {
  rastyot: "спрятанное растёт: запас по правде больше, чем в докладе", otkryto: "спрятанное открыто: доклад сходится с правдой", v_payok: "спрятанное уходит в паёк",
  nedostacha: "правда меньше, спрятанное не растёт: недостача", spisano: "недостачу списали: в книге сходится, правды не искали",
};
export interface CardHidden { kto: string; chto: HiddenMove }
// Тайна Сенешаля — род из словаря тайн (forces.ts, SENESCHAL_SECRETS; sily.md, 7.4); znaet — кто ещё знает, слотами карточки.
export interface CardSecret { id: SecretId; znaet?: string[] }
// Рамка (svyazi.md, 25): право из словаря прав и ступень, куда оно сдвинуто, — или «по этому делу» (poDelu), когда право карточка не называет; nadzor — кто за кем смотрит.
export type FrameRight = "ryady" | "otpiski" | "vydacha" | "prodazha" | "traty" | "naryad" | "sud" | "sluzhba" | "kromka" | "priyom" | "pokosy";
export type FrameStep = "sam" | "krupnoe" | "vsyo";
// Знающие нити (И33в; ответ автора на вопрос И33б): чужая тайна — это нить человека на роли, а у нити есть «кто знает» (niti.md, 1).
// Исход прибавляет (+1) или убирает (−1) знающего: kto — слот карточки; derzhit — знающий ещё и держит: требует за молчание.
export interface CardKnowers { nit: ThreadId; kto: string; v: 1 | -1; derzhit?: true }
// milost — милость: кого Сенешаль позвал к своему столу, слотом карточки (svyazi.md, 25.4; И39).
export interface CardFrame { komu?: string; pravo?: FrameRight; stupen?: FrameStep; poDelu?: true; nadzor?: { kto: string; za: string }; milost?: string }

// ---------- словарь ролей (svyazi.md, 11.2): слот → род и условие поиска человека ----------
// Шесть родов: где сборщик ищет человека на роль (8.3).
export type RoleRod = "dolzhnost" | "sluzhba" | "sila" | "dvor" | "prishlye" | "cherta";
export const ROLE_RODS: { id: RoleRod; name: string; gde: string }[] = [
  { id: "dolzhnost", name: "должность", gde: "совет и помощники" },
  { id: "sluzhba", name: "служба и мастер при месте", gde: "видные при месте; нет места — нет роли" },
  { id: "sila", name: "человек силы или стороны", gde: "представители сил, соседи, лица лиха; приезжих сборщик приводит" },
  { id: "dvor", name: "двор и родня", gde: "видные и строки дворов — по возрасту и месту в доме" },
  { id: "prishlye", name: "пришлые", gde: "по происхождению («Откуда и чей»); волна пришлых, гости" },
  { id: "cherta", name: "по черте или нити", gde: "у кого есть черта или нить; свидетель — кто был рядом" },
];
// Должности совета Концепта 3 (koncept-3.md, 9.1): два старосты, десятник, ключник, писарь, ловчий; жрец — когда он есть в марке.
export type C3Post = "starosta" | "pisar" | "desyatnik" | "klyuchnik" | "lovchiy" | "zhrets";
export const C3_POSTS: Record<C3Post, string> = { starosta: "староста", pisar: "писарь", desyatnik: "десятник", klyuchnik: "ключник", lovchiy: "ловчий", zhrets: "жрец" };
// Место в доме (naselenie.md, 1.1): по нему ищут человека в строке двора.
export type HouseRole = "glava" | "zhena" | "vdova" | "vdovets" | "syn" | "doch" | "rebyonok" | "starik" | "rabotnik" | "lyuboy" | "dvor";
export const HOUSE_ROLES: Record<HouseRole, string> = {
  glava: "глава двора", zhena: "жена", vdova: "вдова, что держит двор", vdovets: "вдовец", syn: "взрослый сын", doch: "дочь на выданье", rebyonok: "ребёнок",
  starik: "старик", rabotnik: "работник, батрак", lyuboy: "любой взрослый двора", dvor: "двор целиком: глава с семьёй",
};
// Строка словаря. slots — написания слота: пара в двух написаниях — одна строка. Условие поиска — полями по роду и словами (ishchem):
// post и pomoshchnik — должность совета и её помощник; mesto — при каком месте служит; sila и rep — представитель силы (forces.ts);
// storona — человек соседей по Талице; holder — роль «кто держит» из словаря нитей; priezzhiy — приезжий: сборщик приводит его сам (8.2);
// dom — место в доме; origin — происхождения; metka — у человека метка; khozyain — хозяин нити, названной в поводе; mnogo — на слоте несколько человек.
export interface RoleWord {
  slots: string[];
  rod: RoleRod;
  ishchem: string;
  post?: C3Post;
  pomoshchnik?: true;
  mesto?: CardWhere[];
  sila?: ForceId;
  rep?: string;
  storona?: "sosedi";
  holder?: HolderRole;
  priezzhiy?: true;
  lesnye?: true;             // человек стороны «лесные»: Сайвэ из-за кромки
  vernulsya?: string;        // сын двора марки, ушедший до начала партии: сборщик приводит его сам и пишет родство с человеком на этом слоте
  dom?: HouseRole;
  origin?: string[];
  metka?: true;
  khozyain?: true;
  mnogo?: true;
  vse?: true;                // на слот встают все годные, а не один: кандидаты на место (И37е)
  novyy?: true;              // строка заведена разметкой И33: в карточках роль названа словами, без слота; «старший» (И33а) — судья, которого в ролях карточки нет
  pusto?: true;              // «нет такого — роль пуста»: без человека на этом слоте карточка всё равно ложится (И37б)
}
export const ROLE_WORDS: RoleWord[] = [
  // должность
  { slots: ["староста"], rod: "dolzhnost", post: "starosta", ishchem: "староста деревни; какой из двух — по месту карточки, «оба» — оба" },
  { slots: ["староста_верх"], rod: "dolzhnost", post: "starosta", mesto: ["verkhnyaya"], ishchem: "староста верхней деревни" },
  { slots: ["писарь"], rod: "dolzhnost", post: "pisar", ishchem: "писарь" },
  { slots: ["десятник"], rod: "dolzhnost", post: "desyatnik", ishchem: "десятник" },
  { slots: ["ключник"], rod: "dolzhnost", post: "klyuchnik", ishchem: "ключник" },
  { slots: ["ловчий"], rod: "dolzhnost", post: "lovchiy", ishchem: "ловчий" },
  { slots: ["жрец"], rod: "dolzhnost", post: "zhrets", ishchem: "жрец марки или жрец союза; нет жреца — нет роли" },
  { slots: ["помощник"], rod: "dolzhnost", pomoshchnik: true, ishchem: "помощник советника, названного в карточке" },
  { slots: ["помощник писаря"], rod: "dolzhnost", post: "pisar", pomoshchnik: true, ishchem: "помощник писаря" },
  { slots: ["помощник ключника"], rod: "dolzhnost", post: "klyuchnik", pomoshchnik: true, ishchem: "помощник ключника" },
  { slots: ["советник"], rod: "dolzhnost", ishchem: "любой из совета — тот, кого назвал повод", novyy: true },
  { slots: ["старший"], rod: "dolzhnost", ishchem: "староста деревни или советник сферы — старший над теми, о ком карточка", novyy: true },
  { slots: ["соперник"], rod: "dolzhnost", pusto: true, ishchem: "советник, который выиграл спор на собрании совета; участники были заодно, а Сенешаль перерешил — соперника нет, роль пуста" },
  // служба и мастер при месте
  { slots: ["служилый"], rod: "sluzhba", mesto: ["zamok", "kromka"], ishchem: "служилый десятка" },
  { slots: ["стражник"], rod: "sluzhba", mesto: ["zamok"], ishchem: "служилый в дозоре на стене" },
  { slots: ["сторож"], rod: "sluzhba", mesto: ["derevnya"], ishchem: "сторож при деревне" },
  { slots: ["служка"], rod: "sluzhba", mesto: ["chasovnya"], ishchem: "служка при часовне" },
  { slots: ["служанка"], rod: "sluzhba", mesto: ["zamok"], ishchem: "челядь замка; свои уши Сенешаля" },
  { slots: ["свой человек"], rod: "sluzhba", mesto: ["zamok"], ishchem: "челядь или воспитанник с пометой «свой человек Сенешаля», у которого лежит след" },
  { slots: ["мельник"], rod: "sluzhba", mesto: ["melnitsa"], ishchem: "мастер при мельнице" },
  { slots: ["мельничиха"], rod: "sluzhba", mesto: ["melnitsa"], dom: "zhena", ishchem: "жена мельника" },
  { slots: ["перевозчик"], rod: "sluzhba", mesto: ["perevoz"], ishchem: "мастер при перевозе" },
  { slots: ["корчмарь"], rod: "sluzhba", mesto: ["korchma"], holder: "korchmar", ishchem: "мастер при корчме" },
  { slots: ["бортник"], rod: "sluzhba", mesto: ["borti"], ishchem: "мастер при бортях" },
  { slots: ["повитуха"], rod: "sluzhba", mesto: ["derevnya"], ishchem: "повитуха деревни" },
  // человек силы или стороны
  { slots: ["воевода"], rod: "sila", sila: "svetlost", rep: "voevoda", ishchem: "воевода в ставке" },
  { slots: ["подьячий"], rod: "sila", sila: "svetlost", rep: "podyachiy", ishchem: "подьячий палаты" },
  { slots: ["сборщица"], rod: "sila", sila: "svetlost", rep: "sborshchitsa", ishchem: "сборщица палаты" },
  { slots: ["ревизор"], rod: "sila", sila: "svetlost", priezzhiy: true, ishchem: "ревизор палаты — человек из генератора под эту роль" },
  { slots: ["гонец"], rod: "sila", sila: "svetlost", priezzhiy: true, ishchem: "гонец палаты или воеводы" },
  { slots: ["Ратша"], rod: "sila", sila: "ratsha", rep: "ratsha", ishchem: "сам Ратша", novyy: true },
  { slots: ["его человек"], rod: "sila", sila: "ratsha", rep: "ego_chelovek", ishchem: "человек Ратши" },
  { slots: ["игрок"], rod: "sila", sila: "ratsha", priezzhiy: true, ishchem: "заезжий игрок, нанятый человеком Ратши" },
  { slots: ["заимодавец"], rod: "sila", sila: "ratsha", rep: "zaimodavets", holder: "zaimodavets", ishchem: "заимодавец в ставке; бывает в доле с Ратшей" },
  { slots: ["сосед"], rod: "sila", storona: "sosedi", ishchem: "владетель соседней марки или его посланный; какой — по словам карточки" },
  { slots: ["староста соседа", "староста_соседа"], rod: "sila", storona: "sosedi", ishchem: "староста соседней марки" },
  { slots: ["побитый"], rod: "sila", storona: "sosedi", ishchem: "парень из соседней марки, побитый в драке", novyy: true },
  { slots: ["скупщик"], rod: "sila", holder: "skupshchik", priezzhiy: true, ishchem: "скупщик — на торгу, в корчме, у перевоза; лицо лиха, если берёт краденое" },
  { slots: ["вожак"], rod: "sila", holder: "vozhak", ishchem: "вожак ватаги; лицо лиха" },
  { slots: ["старый_товарищ"], rod: "sila", holder: "stary_tovarishch", priezzhiy: true, ishchem: "товарищ пришлого по прежнему лихому делу" },
  { slots: ["обозник"], rod: "sila", priezzhiy: true, ishchem: "обозник, старшой обоза — марки или ставский" },
  { slots: ["посыльный"], rod: "sila", priezzhiy: true, ishchem: "посыльный чужого владетеля или храма", novyy: true },
  { slots: ["приезжий"], rod: "sila", priezzhiy: true, ishchem: "проезжий маг или вербовщик гильдейского двора", novyy: true },
  { slots: ["хозяин воза"], rod: "sila", priezzhiy: true, ishchem: "хозяин воза, с которым ехал обозник", novyy: true },
  { slots: ["управитель заставы"], rod: "sila", priezzhiy: true, ishchem: "управитель заставы на дороге в Ваделу", novyy: true },
  { slots: ["лесной"], rod: "sila", priezzhiy: true, lesnye: true, ishchem: "Сайвэ из тех, что живут за кромкой; человек стороны «лесные»" },
  // двор и родня
  { slots: ["вдова"], rod: "dvor", dom: "vdova", ishchem: "вдова, что держит двор" },
  { slots: ["вдовец"], rod: "dvor", dom: "vdovets", ishchem: "вдовец" },
  { slots: ["муж"], rod: "dvor", dom: "glava", ishchem: "муж той, о ком карточка" },
  { slots: ["жена"], rod: "dvor", dom: "zhena", ishchem: "жена — чужая для того, о ком карточка", novyy: true },
  { slots: ["отец"], rod: "dvor", dom: "glava", ishchem: "отец невесты, ребёнка или помощника — по словам карточки" },
  { slots: ["мать"], rod: "dvor", dom: "zhena", ishchem: "мать ребёнка или девушки" },
  { slots: ["жених"], rod: "dvor", dom: "syn", ishchem: "неженатый сын двора, служилый или помощник" },
  { slots: ["невеста", "девушка"], rod: "dvor", dom: "doch", ishchem: "дочь на выданье", novyy: true },
  { slots: ["сын"], rod: "dvor", dom: "syn", ishchem: "взрослый сын крепкого двора" },
  { slots: ["ребёнок"], rod: "dvor", dom: "rebyonok", ishchem: "ребёнок двора, по возрасту", novyy: true },
  { slots: ["семья", "двор"], rod: "dvor", dom: "dvor", mnogo: true, ishchem: "двор целиком: решает глава по своим весам (naselenie.md, 1.2)" },
  { slots: ["роженица"], rod: "dvor", dom: "zhena", ishchem: "жена на сносях" },
  { slots: ["старик"], rod: "dvor", dom: "starik", ishchem: "одинокий старик" },
  { slots: ["старожил"], rod: "dvor", dom: "starik", origin: ["starozhil"], ishchem: "старик из старых дворов — помнит, как было" },
  { slots: ["хозяин"], rod: "dvor", dom: "glava", ishchem: "глава двора, что уходил и вернулся" },
  { slots: ["сосед по полосе"], rod: "dvor", dom: "glava", ishchem: "глава двора, чья полоса рядом" },
  { slots: ["мужик"], rod: "dvor", dom: "lyuboy", ishchem: "мужик из деревни" },
  { slots: ["батрак"], rod: "dvor", dom: "rabotnik", ishchem: "батрак" },
  { slots: ["рыбак"], rod: "dvor", dom: "glava", ishchem: "глава двора с дочерью на выданье" },
  { slots: ["сваты"], rod: "dvor", dom: "glava", mnogo: true, ishchem: "родня жениха: отец жениха — глава двора" },
  { slots: ["вернувшийся"], rod: "dvor", dom: "syn", priezzhiy: true, vernulsya: "отец", ishchem: "сын двора марки, ушедший на заработки до начала партии; сборщик приводит его сам и пишет родство с {отец}" },
  { slots: ["обидчик"], rod: "dvor", dom: "lyuboy", ishchem: "мужик из деревни, что обидел при людях", novyy: true },
  // пришлые
  { slots: ["пришлый", "пришлые"], rod: "prishlye", origin: ["prishly_na_lgotu", "beglyy_s_zakata", "byvaly"], ishchem: "пришлый двор или человек — по происхождению; ветвь нити «прошлое» — по поводу" },
  { slots: ["беглый", "беглые"], rod: "prishlye", origin: ["beglyy_s_zakata"], ishchem: "беглый — от владетеля, храма или палаты" },
  { slots: ["вторые сыновья"], rod: "prishlye", origin: ["vtoroy_syn"], mnogo: true, ishchem: "вторые сыновья из тесного домена" },
  { slots: ["поселенец"], rod: "prishlye", origin: ["prishly_na_lgotu"], ishchem: "двор, взятый на льготу" },
  { slots: ["бывалый"], rod: "prishlye", origin: ["byvaly"], ishchem: "бывалый при обозе или артели" },
  { slots: ["тулл", "туллья"], rod: "prishlye", origin: ["tull"], ishchem: "тулл с того берега", novyy: true },
  // по черте или нити
  { slots: ["меченый", "меченая"], rod: "cherta", metka: true, ishchem: "человек с меткой; какой — по словам карточки" },
  { slots: ["чуйка"], rod: "cherta", metka: true, ishchem: "меченый, что слышит зверя" },
  { slots: ["доносчица"], rod: "cherta", holder: "donoschitsa", ishchem: "соседка или сосед, которые косятся и ждут награды" },
  { slots: ["видевший"], rod: "cherta", ishchem: "свидетель — кто был рядом: ребёнок или баба" },
  { slots: ["кандидаты", "кандидат"], rod: "cherta", mnogo: true, vse: true, ishchem: "кого прочат на место: воспитанник Сенешаля (а нет — сирота из челяди замка), родич советника, парень из деревни (сын старосты, гость скамейки)" },
  { slots: ["челобитчики"], rod: "cherta", mnogo: true, ishchem: "те, кто принёс жалобу" },
  { slots: ["хозяин нити"], rod: "cherta", khozyain: true, ishchem: "у кого идёт нить, названная в поводе, на её ступени", novyy: true },
  { slots: ["держатель"], rod: "cherta", ishchem: "кто держит нить: узнал и требует — лицо лиха, советник или человек Ратши", novyy: true },
  { slots: ["обиженный"], rod: "cherta", ishchem: "у кого память обиды на Сенешаля: снятый, наказанный, обойдённый", novyy: true },
  { slots: ["предупредивший"], rod: "cherta", ishchem: "кто знал наперёд и предупредил: нить «соглядатай» или «Знается с лихими людьми»", novyy: true },
  { slots: ["проситель"], rod: "cherta", khozyain: true, ishchem: "у кого нить на ступени просьбы — той, где решает Сенешаль" },
  { slots: ["тот, о ком след"], rod: "cherta", ishchem: "о ком догадка или ясный след в записях Сенешаля" },
  { slots: ["свидетель"], rod: "cherta", pusto: true, ishchem: "свой человек или тот, кто принёс след; нет такого — роль пуста" },
  { slots: ["говорун"], rod: "cherta", pusto: true, ishchem: "общительный или тот, кто чужих тайн не держит, среди людей места; нет такого — роль пуста" },
];
// Род слота (И39б; ответ автора на вопрос И39а, 4): у слота, где род в самом имени, на роль идёт человек этого пола. Род — у слота, а не у строки словаря:
// «меченый, меченая» и «тулл, туллья» — одна строка. Мужской род здесь только у слов, что называют мужчину по смыслу (отец, муж, мужик, старик, сын);
// «хозяин», «пришлый», «ловчий» и названия служб — слова роли: на них встаёт любой, а текст карточки подстраивается вставкой «[слот:он|она]».
export type SlotPol = "m" | "zh";
export const SLOT_POL: Record<string, SlotPol> = {
  "мужик": "m", "отец": "m", "муж": "m", "вдовец": "m", "жених": "m", "сын": "m", "старик": "m", "сваты": "m", "вернувшийся": "m", "побитый": "m", "обидчик": "m",
  "жена": "zh", "вдова": "zh", "мать": "zh", "невеста": "zh", "девушка": "zh", "роженица": "zh", "повитуха": "zh", "мельничиха": "zh", "служанка": "zh",
  "сборщица": "zh", "доносчица": "zh", "меченая": "zh", "туллья": "zh",
};
export const polSlota = (slot: string): SlotPol | undefined => SLOT_POL[slot];
// Годится ли человек на слот по роду: zh — женщина.
export const godenPoPolu = (slot: string, zh: boolean | undefined): boolean => { const pol = SLOT_POL[slot]; return !pol || (pol === "zh") === !!zh; };
// Слова должностей с женской формой (И39в; ответ автора на вопрос И39б, 4): слово в тексте карточки ставится по роду человека на роли — во всём тексте,
// и в названиях вариантов. slots — слоты, на которых ищут человека: берётся первый занятый; никого с этой должностью на ролях нет — слово остаётся как есть.
// formy — мужская форма → женская: именительный, родительный, дательный, творительный, предложный. Форма на «-а» («ключника», «ловчего») читается как
// родительный падеж; где она стоит в винительном («пишут на ключника»), текст карточки даёт её вставкой: «[ключник:на ключника|на ключницу]».
// Множественное число не трогается. Женские слова — те же, что у должности в строках движка (postSlovo).
const nik = (osnova: string): [string, string][] => [
  [`${osnova}ник`, `${osnova}ница`], [`${osnova}ника`, `${osnova}ницы`], [`${osnova}нику`, `${osnova}нице`], [`${osnova}ником`, `${osnova}ницей`], [`${osnova}нике`, `${osnova}нице`],
];
export const DOLZHNOSTI_PO_RODU: { slots: string[]; formy: [string, string][] }[] = [
  { slots: ["ключник"], formy: nik("ключ") },
  { slots: ["десятник"], formy: nik("десят") },
  { slots: ["помощник", "помощник писаря", "помощник ключника"], formy: nik("помощ") },
  { slots: ["советник"], formy: nik("совет") },
  { slots: ["ловчий"], formy: [["ловчий", "ловчая"], ["ловчего", "ловчей"], ["ловчему", "ловчей"], ["ловчим", "ловчей"], ["ловчем", "ловчей"]] },
  { slots: ["жрец"], formy: [["жрец", "жрица"], ["жреца", "жрицы"], ["жрецу", "жрице"], ["жрецом", "жрицей"], ["жреце", "жрице"]] },
];
export const roleWord = (slot: string): RoleWord => {
  const r = ROLE_WORDS.find((x) => x.slots.includes(slot));
  if (!r) throw new Error(`В словаре ролей нет слота ${slot}`);
  return r;
};

// ---------- правила по умолчанию (svyazi.md, 11.3) ----------
// Ясность следа, если карточка её не называет, — по каналу; без канала дело само на виду — «громко».
export const CHANNEL_YASNOST: Record<Channel, Clarity> = {
  ushi: "smutno", molva: "smutno", vid: "zametno", prisutstvie: "zametno", doklad: "zametno", vedomost: "yasno", zhaloba: "yasno", mesto: "yasno",
};
export const traceYasnost = (t: CardTrace, kanal?: Channel): Clarity => t.yasnost ?? (kanal ?? t.gde[0] ? CHANNEL_YASNOST[(kanal ?? t.gde[0])!] : "gromko");
// Кто решает: разметка карточки, а где её нет — стол: Сенешаль. У личного, должностного и пересечения слоты решающих размечены в самой карточке.
export const cardDecider = (c: DeckCard): CardDecider => c.reshaet ?? { kto: "seneschal" };
// Величины словами: «слегка» — шаг, «заметно» — два, «сильно» и «резко» — три.
export const VELICHINY: Record<string, number> = { "слегка": 1, "заметно": 2, "сильно": 3, "резко": 3 };

// ---------- кому вариант по душе ----------
// Метка — полюс признака («poryadok+» — людям порядка), желание или удержка из словаря (src/data/portrait.ts) либо «основа»:
// вложить в долгое, а не в показное (cherty-dannye.md, раздел 9, «Крепкая основа»).
export type CardLike = PoleKey | Want | Hold | "osnova";
// Слова карточек → метки словаря (koloda.md, раздел 6; перевод принят автором 25.11.2026).
export type LikeWord =
  | "обычай" | "порядок" | "выгода" | "покой" | "новое" | "смелость" | "жёсткость" | "гордость" | "вера" | "осторожность" | "щедрость" | "свои" | "прямота"
  | "страх" | "забота" | "мир" | "правда" | "основа" | "смирение" | "мягкость" | "терпение" | "вспыльчивость" | "лукавство" | "любопытство" | "вольность"
  | "сомнение" | "честолюбие" | "близкие" | "место" | "верность";
export const LIKE_WORDS: { word: LikeWord; says: string; likes: CardLike[] }[] = [
  { word: "обычай", says: "по душе чтящим обычай", likes: ["lyubopytstvo-"] },
  { word: "порядок", says: "порядок", likes: ["poryadok+"] },
  { word: "выгода", says: "выгода", likes: ["dengi"] },
  { word: "покой", says: "покой", likes: ["pokoy"] },
  { word: "новое", says: "новое", likes: ["novoe"] },
  { word: "смелость", says: "смелость", likes: ["smelost+"] },
  { word: "жёсткость", says: "жёсткость", likes: ["zhestkost+"] },
  { word: "гордость", says: "гордость", likes: ["gordost+"] },
  { word: "вера", says: "по душе набожным; вера", likes: ["vera+"] },
  { word: "осторожность", says: "по душе осторожным", likes: ["smelost-"] },
  { word: "щедрость", says: "по душе щедрым", likes: ["shchedrost+"] },
  { word: "свои", says: "по душе тем, кто держится своих; кто своих не сдаёт", likes: ["privyazannost+"] },
  { word: "прямота", says: "по душе держащим слово; прямым и честным", likes: ["chestnost+"] },
  { word: "страх", says: "по душе боящимся", likes: ["strakh"] },
  { word: "забота", says: "забота; где вариант стоит серебра, добра или дохода, в карточке рядом стоит «щедрость»", likes: ["zhestkost-"] },
  { word: "мир", says: "мир: мягкие легче уступают, смиренным не нужна победа в споре", likes: ["zhestkost-", "gordost-"] },
  { word: "правда", says: "по правде", likes: ["chestnost+", "sovest"] },
  { word: "основа", says: "основа: вложить в долгое — дворы, сруб, запас, порядок в книгах, — а не в показное", likes: ["osnova"] },
  { word: "смирение", says: "по душе смиренным", likes: ["gordost-"] },
  { word: "мягкость", says: "по душе мягким", likes: ["zhestkost-"] },
  { word: "терпение", says: "по душе терпеливым", likes: ["terpenie+"] },
  { word: "вспыльчивость", says: "по душе вспыльчивым", likes: ["terpenie-"] },
  { word: "лукавство", says: "по душе лукавым", likes: ["chestnost-"] },
  { word: "любопытство", says: "по душе любопытным", likes: ["lyubopytstvo+"] },
  { word: "вольность", says: "по душе вольным", likes: ["poryadok-"] },
  { word: "сомнение", says: "по душе сомневающимся", likes: ["vera-"] },
  { word: "честолюбие", says: "по душе честолюбивым", likes: ["chestolyubie+"] },
  { word: "близкие", says: "близкие", likes: ["blizkie"] },
  { word: "место", says: "место", likes: ["mesto"] },
  { word: "верность", says: "верность — верность Сенешалю", likes: ["vernost"] },
];

// ---------- карточка ----------
// Роль. slot — имя слота, как в завязке: «{староста}»; без слота — участник, которого генератор не подставляет.
// trait, want, thread — условие на роль: черта из мешка, желание, нить и её ступень.
// Разметка (И33): novyy — слот дан разметкой, в карточке роль названа словами; tolpa — участник без слота: сторона или группа;
// k — участник без слота уточняет уже названную роль (или называет, кем ещё её можно занять); bias — пристрастие доклада у роли.
// iz — из какой деревни человек, если не из той, где событие: сваты из нижней в верхней, староста нижней у перевоза (И39).
export interface CardRole {
  slot?: string; text?: string; trait?: string; want?: Want; thread?: { nit: ThreadId; step?: string; vetv?: string; spit?: true };
  novyy?: true; tolpa?: Crowd; k?: string[]; bias?: string; iz?: "nizhnyaya" | "verkhnyaya";
  pol?: SlotPol; // род роли в этой карточке, когда слот его не называет, а смысл требует: «меченый — жених», «тот, кто ходил к чужой жене» (И39б)
}
// Исход варианта. text — исход словами карточки; пусто, если карточка исхода не называет. Серебро — в условных единицах: −1 — трата, −2 — большая трата, +1 — приход (сколько это монет, покажут прогоны с движком).
// Хлеб и сено — словами. Дворы — сколько пришло или ушло. Слово Сенешаля: +1 — крепнет, −1 — слабеет, «zalog» — дано под залог.
// Отношения: кто (слот в скобках или группа словами) и в какую сторону. Лихо: +1 — растёт, −1 — падает (likho.md, раздел 3).
// Вторая пачка: shkala — шкалы сил словом; doverie — доверие соседей по Талице (sily.md, 16), doverieDo — до какой ступени;
// tyagota — вариант против души Сенешаля (koncept-3.md, 13.2); zhetonHod — что стало с жетоном, который уже лежит на дорожке;
// podChuzhoyRukoy — акт идёт дальше «под чужой рукой» по уговору (118, отступное).
export interface CardOutcome {
  text: string;
  serebro?: number;
  khleb?: string;
  seno?: string;
  dvory?: number;
  slovo?: 1 | -1 | "zalog";
  // k — к кому: слот второго человека, когда добро или обиду помнят не тому, кто решал, — «отец помнит добро спасителю» (И39)
  otnosheniya?: { kto: string; v: 1 | -1; k?: string }[];
  likho?: 1 | -1;
  // вариант открывает или двигает нить; kak — нить засыпает, стоит или шагает вниз; u — у кого нить, если не у человека на роли: «пропавший» — у родни (И33б);
  // neTot — у варианта-разговора: ступень, на которую нить встаёт, когда подход не действует, — «не тот — нить на „Тянет“» (147.1; И38)
  nit?: { nit: ThreadId; step?: string; kak?: "spit" | "stoit" | "vniz"; u?: string; neTot?: string };
  trait?: string;                          // вариант даёт черту из мешка
  delo?: DealId;                           // вариант — отдельное дело Сенешаля
  zheton?: string;                         // жетон обязательства на дорожке года
  zhetonHod?: { zheton: string; chto: "sorvan" | "sdvinut" | "ugroza" | "tsel" | "zakryt" }; // жетон сорван, сдвинут, под угрозой, цел, закрыт (И33а): слово сдержано
  // конь к смотру (И37в2): вариант кладёт недостающее в опись, а не слово о жетоне — жетон «люди к смотру» примеряет коня сам. v: 1 — конь есть: до конца смотра
  // (мерин, заёмный, зачёт воеводы), а купленный — nasovsem; v: -1 — коня не стало до конца смотра: оставлен в острожке, пал заёмный.
  kon?: { chto: string; v: 1 | -1; nasovsem?: true };
  // вклад в подать (И37г1; правило коня — srez.md, 26, ответ 2): вариант кладёт в опись то, что идёт в счёт урока, а жетон подати считает остаток.
  // myod — мёд уходит сборщице сейчас и по её цене; svoyo — серебро, что вариант тратит, идёт в счёт подати; zerno — зерно на подать смолото к сроку.
  podat?: { chto: "myod" | "svoyo" | "zerno" };
  // трата из кошеля Сенешаля — «из своего» (И37г1а; ответ автора на вопрос И37г1, 8): −1 — трата, −2 — большая трата; казна владения не тратится
  koshel?: -1 | -2;
  // мёд марки на торгу (54; И37г1б; ответ автора на вопрос И37г1а, 4): skupshchik — продать дома по цене скупщика; vadela — везти в Ваделу с обозом: полная цена,
  // но серебро придёт по санному пути, позже срока подати; rost — отдать заимодавцу в рост по его цене: вклад в жетон роста; sosedi — везти с соседями: полная цена за вычетом их доли
  myod?: "skupshchik" | "vadela" | "rost" | "sosedi" | "zhdyot";
  shkala?: CardScaleMove[];
  doverie?: 1 | -1;
  doverieDo?: string;
  tyagota?: true;
  podChuzhoyRukoy?: true;
  // Разметка исходов словами (И33; svyazi.md, 10.2). Новые поля: ступень места; укрытие деревни; руки заняты до срока; работа сделана или нет.
  mesto?: { mesto: DeckPlace; v: 1 | -1 };
  ukrytie?: { derevnya: "nizhnyaya" | "verkhnyaya" | "derevnya" | "zamok"; v: 1 | -1 };
  ruki?: { kto: string; do?: string };
  // posle — работа встаёт в очередь, но ждёт: «рыть после смотра» до смотра не роют (И37ж)
  rabota?: { chto: string; sdelana: WorkDone; posle?: "smotr" };
  otlozhen?: CardDeferred[];   // отложенный исход и исход-развилка
  faktura?: true;              // исход остаётся строкой летописи, состояния не меняет
  // дело о сене до травы (178; И37ж): kupit — купить у соседей недостающее втридорога; zanyat — занять у деревни, жетон «долг деревне — с покоса»;
  // vygon — коней на выгон до срока: сено ест одна скотина; soloma — сена не прибавляется: скот дотянет до травы тощим
  senoDelo?: "kupit" | "zanyat" | "vygon" | "soloma";
  // Три поля из ответов автора (И33а): что стало известно; слава марки; что стало с человеком.
  znanie?: CardKnow;
  slava?: CardFame;
  chelovek?: CardPerson;
  // Поля из ответов автора (И33б): здоровье; достаток двора; доля места; зверь у деревни; сведение силы; спрятанное; тайна Сенешаля; рамка.
  zdorovye?: CardHealth;
  dostatok?: CardWealth;
  dolya?: { mesto: DeckPlace; chto: PlaceShare };
  nabeg?: CardRaid;
  svedenie?: CardIntel;
  spryatannoe?: CardHidden;
  tayna?: CardSecret;
  ramka?: CardFrame;
  // второй помощник советнику (69; И37в): komu — слот советника; iz — кого берут: воспитанника Сенешаля, родича советника или сына старосты
  pomoshchnik?: { komu: string; iz: "vospitannik" | "rodich" | "syn_starosty" };
  znayut?: CardKnowers;        // знающие нити: чужая тайна (И33в)
}
// Вариант. words — слова карточки «кому по душе», likes — они же метками словаря (собирает v()).
// derzhit — какие удержки против варианта (svyazi.md, 9.2): совесть — по умолчанию у вариантов «по душе лукавым»; страх — за вариант можно ответить;
// верность — вариант за спиной Сенешаля или против его слова; «правило» в карточку не пишется: движок сверяет вариант с рамкой игрока.
// razgovor — вариант Сенешаля, где он говорит с человеком (9.4): слот собеседника; выбрав вариант, игрок выбирает подход.
// tolkoSeneshal — вариант, который по смыслу говорит сам Сенешаль («Пообещать долю с разницы»): советник, решая дело без него, такого не берёт (И37е).
// chuzhoe — вариант называет взять чужое добро: слот хозяина. Кто назвал такой вариант в споре при всех, тому хозяин помнит обиду, чем бы спор ни кончился
// (ответ автора по И37е, 2): «хотел забрать мерина».
export interface CardVariant {
  text: string; words: LikeWord[]; likes: CardLike[]; outcome: CardOutcome; derzhit?: Exclude<Hold, "pravilo">[]; razgovor?: string; tolkoSeneshal?: true; chuzhoe?: string;
}
// След: канал из словаря (CHANNELS) и текст. Каналов несколько — видно по любому из них; без канала — карточка его не называет: дело само на виду.
// yasnost — ясность следа, если карточка её называет; note — оговорка из скобок: «если сводили свои», «в замке», «палаты».
// poTekstu — канал дан разметкой по тексту строки: карточка его не называет (11.3); zametka — строка не след, а оговорка карточки.
// pri — след ложится только при этих вариантах, номера с единицы (И37е): след — от того, что случилось. «Сожжённый первый ряд» — только если писарь ряд жёг.
export interface CardTrace { gde: Channel[]; text: string; yasnost?: Clarity; note?: string; poTekstu?: true; zametka?: true; pri?: number[] }
// Дальше: на карточку колоды (card), на нить словаря (nit) и её ступень (step) или на карточку, которой ещё нет (budet — её название).
// zametka — строка «дальше» словами остаётся заметкой: ни карточки, ни нити за ней нет (10.3).
export interface CardNext { text: string; card?: string; nit?: ThreadId; step?: string; budet?: string; zametka?: true }
// Просьба по нити (144 «Просит»; koloda.md, 10.1): на какой ступени нити человек идёт к Сенешалю, чего просит и чего стоит «дать»; pole — цена полем, где она названа прямо.
// zheton, zakryt и srok — столбец «условие»: при «дать с условием» у каждой нити свой жетон — чужое слово Сенешалю (svyazi.md, 32.4), чем закрыть и срок.
// slovami — просьба словами завязки: слот {просьба}; у главы двора на нити «уйти» её заменяет причина ухода (PROSBY_DVORA; ответ автора по сверке И37д, 1).
export interface CardAsk {
  nit: ThreadId; step: string; prosit: string; slovami: string; stoit: string; pole?: OutcomeFields;
  zheton: string; zakryt: "uplata" | "ruki" | "sostoyanie" | "vozderzhanie"; zakrytText: string; srok: string;
}
// Повод правки (163 «Правка чернилами»; koloda.md, 10.3): условие словаря поводов, что стоит в строке книги — {запись} — и что под правкой.
// Поводов несколько — берётся первый по порядку списка: он самый тяжёлый.
export interface CardCause { usl: Cond; povod: string; zapis: string[]; zapisText: string; pod: string }
// Исход опоры: написан вручную; kogda — когда он выпадает.
export interface AnchorOutcome { name: string; kogda?: string; text?: string }
// Слово по месту события: слот текста и что в него встаёт в замке, в деревне, в корчме; inache — в любом другом месте.
export interface MestoSlovo { slot: string; zamok?: string; derevnya?: string; korchma?: string; inache: string }
// Слово по поре года: «до ледохода» зимой, «до травы» в ледоход — слово о сроке не спорит с порой, в которую карточка выпала (И37ж).
export interface PoraSlovo { slot: string; pory: Partial<Record<Exclude<CardWhen, "lyuboy">, string>>; inache: string }
export interface DeckCard {
  n: number;                 // номер в koloda.md
  id: string;
  name: string;
  theme: CardTheme;
  level?: CardLevel;         // у предания уровня нет: решает тот, до кого дошла молва
  rises?: CardLevel | "molva"; // «→»: куда карточка поднимается; у предания — уходит в молву
  kind: CardKind;
  delo?: DealId;             // у эпизода — какого дела
  // likho — карточка лиха (likho.md, раздел 10); zapasy — дело о хлебе, сене и запасах: на кону сам запас (тема пристрастия, И37б3). Метку ставят руками: новым карточкам — чат
  tags?: ("sled" | "beda" | "likho" | "zapasy")[];
  // ступень или начало нити; esli — при каком условии; ili — «или» вторая нить; vetv — ветвь нити
  thread?: { nit: ThreadId; step?: string; start?: boolean; esli?: string; ili?: ThreadId; vetv?: string };
  sila?: CardForce;          // чей ход или кто стоит за карточкой
  hod?: { open: boolean; openNote?: string; otkrytaya?: string }; // у хода силы: открытый или скрытый; otkrytaya — карточка с открытой стороной хода
  opora?: { chtoSmotrit?: string; vybor?: string; ishody: AnchorOutcome[]; dosrochno?: string; gdeSeneschal?: string }; // у опоры
  where: CardWhere[];
  outside?: Outside;         // место за пределами владения
  whereNote?: string;        // как место названо в карточке
  when: CardWhen;
  kogda?: WhenKind;          // срок или сезон — у карточки с «когда»; «в любой месяц» — без пометы в первых двух пачках, в третьей карточка называет сезон сама
  whenNote?: string;
  who: CardRole[];
  usl: Usl[];                // повод условиями словаря (src/data/conditions.ts): нужны все; пусто — «время, место и роли»
  // вес карточки в сборщике: при условии выпадает чаще (+1) или реже (−1); у карточек лиха — на ступенях над нижней (И33а); без условия — всегда: находка, весть (И39а)
  ves?: { esli?: Cond; v: 1 | -1 }[];
  oneOf?: { slots: string[]; trait: string }; // черта — у одного из этих слотов
  povod?: string;
  chtoDelaet?: string;       // у скрытого хода и опоры — что делает сила
  byotPo?: string;           // у хода — по чему бьёт
  skryto?: true;             // карточка идёт скрыто (третья пачка): решает человек на роли, игрок встречает только следы
  prosby?: CardAsk[];        // у 144 «Просит»: что просит хозяин нити и чего стоит «дать» — по нити и ступени
  zametki?: string[];        // оговорки карточки к вариантам: действуют при любом варианте
  povody?: CardCause[];      // у 163 «Правка чернилами»: по какому поводу в книге правленая строка — что в ней и что под правкой
  introStol?: string;        // завязка, когда дело дождалось Сенешаля на столе: «вечером после совета» в конце месяца уже не вечер (И37ж)
  poMestu?: MestoSlovo[];
  poPore?: PoraSlovo[];      // слово завязки по поре года, в которую карточка выпала    // слово завязки по месту, где событие: «у ворот» в замке, «у старосты» в деревне (И37ж) — вместо вилки «у ворот, на дороге, у старосты»
  vstavki?: string[];        // слоты текста, которые не роли: {запись} — строка из таблицы повода, {сколько}, {двор}, {дающий} — внутри неё
  intro?: string;            // завязки нет у скрытого хода и опоры: игрок встречает только следы
  decides?: string;          // чьи это варианты, если не того, кому карточка выпала по уровню
  reshaet?: CardDecider;     // кто решает, разметкой; нет — по уровню (cardDecider)
  variants: CardVariant[];   // пусто у скрытого хода, опоры и хода с открытой стороной в другой карточке
  ispolnenie?: string;       // у хода — как он ложится на натуру исполнителя
  traces: CardTrace[];
  shkaly?: string[];         // у хода и опоры — как ход и ответ двигают шкалы, словами карточки
  vyshe?: string;
  vysheUsl?: Cond[];         // «выше» условиями словаря: хватает любого
  dalshe: CardNext[];
  // po — на что карточка опирается кроме текстов мира: документ замысла, справочник края
  source: { how: "kak_est" | "perenos" | "po_zamyslu"; from?: string; texts: number[]; po?: string };
}

const likesOf = (words: LikeWord[]): CardLike[] => [...new Set(words.flatMap((x) => LIKE_WORDS.find((q) => q.word === x)!.likes))];
// Вариант: текст, слова «кому по душе», исход словами и его поля.
// Удержки против варианта: совесть — по умолчанию у вариантов «по душе лукавым» (svyazi.md, 9.2), остальное — разметкой.
// bezSovesti — вариант «по душе лукавым», где обмана нет: торг, розыск, проволочка (И33а; ответ автора 3, koloda.md, раздел 9).
type VariantExtra = Pick<CardVariant, "derzhit" | "razgovor" | "tolkoSeneshal" | "chuzhoe"> & { bezSovesti?: true };
const derzhitOf = (words: LikeWord[], extra: VariantExtra): Pick<CardVariant, "derzhit" | "razgovor" | "tolkoSeneshal" | "chuzhoe"> => {
  const list = [...new Set([...(words.includes("лукавство") && !extra.bezSovesti ? ["sovest" as const] : []), ...(extra.derzhit ?? [])])];
  return { ...(list.length ? { derzhit: list } : {}), ...(extra.razgovor ? { razgovor: extra.razgovor } : {}), ...(extra.tolkoSeneshal ? { tolkoSeneshal: true as const } : {}),
    ...(extra.chuzhoe ? { chuzhoe: extra.chuzhoe } : {}),
  };
};
// Вариант: текст, слова «кому по душе», исход словами и его поля; последним — что держит и с кем разговор.
const v = (text: string, words: LikeWord[], outcome: string, fields: Omit<CardOutcome, "text"> = {}, extra: VariantExtra = {}): CardVariant => ({
  text, words, likes: likesOf(words), outcome: { text: outcome, ...fields }, ...derzhitOf(words, extra),
});
const slot = (name: string, extra: Omit<CardRole, "slot"> = {}): CardRole => ({ slot: name, ...extra });
// Участник без слота — одно из трёх (svyazi.md, 11.2): толпа, уточнение к названной роли или роль, получившая слот разметкой.
const tolpa = (text: string, gruppa: Crowd): CardRole => ({ text, tolpa: gruppa });
const utoch = (text: string, ...k: string[]): CardRole => ({ text, k });
const rol = (name: string, text: string, extra: Omit<CardRole, "slot" | "text" | "novyy"> = {}): CardRole => ({ slot: name, text, novyy: true, ...extra });
const roli = (...slots: string[]): CardDecider => ({ kto: "roli", slots });
const DOSHLO: CardDecider = { kto: "doshlo" };
const SENESCHAL: CardDecider = { kto: "seneschal" };
const ZA_GLAVNOGO: CardDecider = { kto: "za_glavnogo" };
const tr = (gde: Channel | Channel[], text: string, extra: Omit<CardTrace, "gde" | "text"> = {}): CardTrace => ({ gde: Array.isArray(gde) ? gde : [gde], text, ...extra });
const asIs = (...texts: number[]): DeckCard["source"] => ({ how: "kak_est", texts });
const moved = (from: string, ...texts: number[]): DeckCard["source"] => ({ how: "perenos", from, texts });
const byDoc = (po: string, ...texts: number[]): DeckCard["source"] => ({ how: "po_zamyslu", texts, po });
const shk = (scale: ForceScaleId, v: 1 | -1): CardScaleMove => ({ sila: SCALE_FORCE[scale], scale, v });
const up = (kto: string): { kto: string; v: 1 } => ({ kto, v: 1 });
const down = (kto: string): { kto: string; v: -1 } => ({ kto, v: -1 });
// Добро или обида одного человека на другого: upK("{отец}", "мужик") — отец помнит добро мужику.
const upK = (kto: string, k: string): { kto: string; v: 1; k: string } => ({ kto, v: 1, k });
const downK = (kto: string, k: string): { kto: string; v: -1; k: string } => ({ kto, v: -1, k });
// Карточка-ступень доброй нити (И39): нить у роли на ступени — или нити у неё ещё нет, и тогда карточка сама её открывает.
const nitIliNet = (rol: string, nit: ThreadId, ...steps: string[]): Cond[] =>
  [...steps.map((s) => naNiti(rol, nit, s)), u.nit("idyot", { rol, nit, net: true, text: "нити ещё нет — карточка её открывает" })];
// Ветви развилки: vt — поля или ничего (null); vc — дальше решает карточка. Последним — кому ветвь по душе.
// Ветвь, которая не легла в поля, пишется записью с vopros из BRANCH_QUESTIONS; сейчас таких нет: все вопросы закрыты ответами автора (И33б).
const po = (list?: CardLike[]): { po?: CardLike[] } => (list ? { po: list } : {});
const vt = (text: string, pole: OutcomeFields | null, likes?: CardLike[]): CardBranch => ({ text, ...po(likes), ...(pole ? { pole } : { nichego: true }) });
const vc = (text: string, card: string, likes?: CardLike[]): CardBranch => ({ text, ...po(likes), card });
// Знание: след (ясный, сразу) и раскрытие; слава марки; лихо не ниже ступени и вес на ступенях над ней.
const sled = (chto: string, o?: string, extra: Omit<CardKnow, "kak" | "chto" | "o"> = {}): CardKnow => ({ kak: "sled", ...(o ? { o } : {}), chto, ...extra });
const raskr = (chto: string, o?: string, extra: Omit<CardKnow, "kak" | "chto" | "o"> = {}): CardKnow => ({ kak: "raskrytie", ...(o ? { o } : {}), chto, ...extra });
const likhoOt = (slovo: string): Cond => u.likho("stupen", { slovo, ot: true });
const likhoVes = (slovo: string): NonNullable<DeckCard["ves"]> => [{ esli: likhoOt(slovo), v: 1 }];
// Вес «реже» без условия: находки и вести расходятся по году, а не открывают каждую партию (ответ автора на вопрос И39, 1).
const REZHE: { v: -1 } = { v: -1 };

export const DECK: DeckCard[] = [
  // ---------- земля и межи ----------
  {
    n: 1, id: "mezha_do_sukhoy_beryozy", name: "Межа «до сухой берёзы»", theme: "zemlya", level: "peresechenie", rises: "stol", kind: "epizod", delo: "mezha_i_pokosy",
    where: ["pokosy"], when: "mezhen", kogda: "srok",
    who: [slot("староста"), rol("староста соседа", "староста соседа"), slot("старожил")],
    usl: [],
    intro: "Межу ведут «до сухой берёзы», а берёзу сломала гроза. На её месте пень, и сосед говорит, что пень не тот.",
    reshaet: roli("староста", "староста соседа"),
    variants: [
      v("Поверить старожилу", ["обычай"], "старики довольны, сосед в обиде", { otnosheniya: [up("старожилы"), down("сосед")] }),
      v("Звать межевщика из ставки и идти по книге", ["порядок"], "серебро и месяц ожидания, покос стоит", { serebro: -1, seno: "покос стоит месяц" }),
      v("Разделить спорное пополам", ["мир"], "ворчат обе деревни", { otnosheniya: [down("своя деревня"), down("деревня соседа")] }),
      v("Уступить соседу ради добрососедства", ["смирение", "покой"], "сена меньше, деревня считает, что её не защитили", { seno: "сена меньше", otnosheniya: [up("сосед"), down("своя деревня")] }),
    ],
    traces: [tr("vid", "староста [староста:вернулся с покоса злой|вернулась с покоса злая]"), tr("molva", "в корчме смеются про пень")],
    vyshe: "Старосты не сошлись, или сосед — Ратша.",
    vysheUsl: [u.bylo("ne_soshlis"), u.sila("na_roli", { sila: "ratsha", text: "сосед — Ратша" })],
    dalshe: [{ text: "через год спорят снова — карточка «Межевой камень»; поставили камень — закрыто", budet: "Межевой камень" }],
    source: asIs(15),
  },
  {
    n: 2, id: "kosyat_pod_ruku", name: "Косят «под руку»", theme: "zemlya", level: "stol", kind: "epizod", delo: "mezha_i_pokosy",
    where: ["pokosy"], whereNote: "пустой клин у межи", when: "mezhen", kogda: "srok",
    who: [slot("сосед"), tolpa("его косцы", "sosedi"), slot("писарь")],
    usl: [u.khozyaystvo("ruki", { net: true, text: "клин стоял пустым: рук нет" })],
    intro: "Люди {сосед} без письма палаты скосили клин владения, что стоял пустым. Говорят: «под руку, пока у вас рук нет».",
    variants: [
      v("Идти с книгой и читать статью", ["порядок"], "сено вернут натрое, как решит выездной суд", { seno: "сено вернут натрое — по решению выездного суда", otlozhen: [{ esli: [u.bylo("sobytie", { delo: "vyezdnoy_sud", text: "выездной суд решил" })], srok: "как решит выездной суд", text: "сено вернут натрое" }] }),
      v("Забрать сено силой с десятником", ["смелость", "жёсткость"], "сено своё, ссора с соседом и жалоба воеводе", { seno: "сено своё", otnosheniya: [down("{сосед}")] }),
      v("Сдать клин соседу в наём на год", ["выгода"], "серебро, но клин «привыкает» к чужим косам", { serebro: 1, otlozhen: [{ esli: [], srok: "через год", text: "клин «привыкает» к чужим косам", budet: "Клин привык к чужим косам" }] }),
      v("Промолчать", ["покой"], "сено ушло, деревня видит слабость", { seno: "сено ушло", otnosheniya: [down("своя деревня")] }),
    ],
    traces: [tr("mesto", "свежие стога на чужой стороне межи"), tr("vedomost", "недостача сена")],
    dalshe: [{ text: "«Клин привык к чужим косам» — через год сосед говорит «так было всегда»", budet: "Клин привык к чужим косам" }],
    source: asIs(49, 50, 55),
  },
  {
    n: 3, id: "klin_za_pud_myoda", name: "Клин за пуд мёда", theme: "zemlya", level: "stol", kind: "epizod", delo: "sud_i_skhod",
    where: ["pokosy", "borti"], when: "lyuboy",
    who: [slot("старожил", { text: "из соседней деревни" }), slot("староста")],
    usl: [],
    intro: "Соседи двадцать лет косят клин по устному уговору с покойным бароном, за пуд мёда в год. Уговора на письме нет. Мёда в последние годы тоже не было.",
    variants: [
      v("Признать уговор и записать", ["прямота"], "слово Сенешаля крепнет, клин потерян", { slovo: 1, seno: "клин потерян" }),
      v("Не признавать", ["порядок"], "клин вернулся, у соседей обида", { seno: "клин вернулся", otnosheniya: [down("соседи")] }),
      v("Признать, но требовать мёд за прошлые годы", ["выгода"], "соседи платят неохотно или уходят с клина сами", { otnosheniya: [down("соседи")] }),
    ],
    traces: [tr("vedomost", "мёд в описи борти"), tr("molva", "старожил рассказывает «как было при бароне»")],
    dalshe: [],
    source: asIs(50),
  },
  {
    n: 4, id: "pomol_ispolu_na_zalome", name: "Помол исполу на заломе", theme: "zemlya", level: "peresechenie", kind: "sobytie",
    where: ["melnitsa"], when: "zhatva", kogda: "srok", whenNote: "после жатвы",
    who: [slot("мельник"), tolpa("соседняя деревня", "sosedi"), slot("староста")],
    usl: [],
    intro: "Мельница стоит на межевом заломе и мелет исполу, по старому ряду. Теперь соседи говорят, что межа идёт по левому берегу, и мельница — их наполовину.",
    reshaet: roli("мельник", "староста"),
    variants: [
      v("Держаться ряда", ["порядок"], "помол идёт, спор тлеет", { faktura: true }),
      v("Перемерить межу", ["новое"], "серебро, а исход может оказаться не в пользу владения", { serebro: -1, otlozhen: [{ esli: [u.mir("sluchay")], text: "исход может оказаться не в пользу владения", vetvi: [vt("межа легла в пользу владения", null), vt("не в пользу владения", { dolya: { mesto: "melnitsa", chto: "popolam" } })] }] }),
      v("Откупить их половину", ["выгода", "покой", "основа"], "серебра много, мельница целиком своя", { serebro: -2 }),
    ],
    traces: [tr("zhaloba", "мельник придерживает чужой помол"), tr("mesto", "очередь у мельницы")],
    vyshe: "Мельник не мелет соседям — те идут жаловаться.",
    vysheUsl: [u.bylo("postupok", { rol: "мельник", text: "не мелет соседям — те идут жаловаться" })],
    dalshe: [],
    source: asIs(55),
  },
  {
    n: 5, id: "dopakhat_polosu_vdovy", name: "Допахать полосу вдовы", theme: "zemlya", level: "dolzhnostnoe", rises: "stol", kind: "sobytie",
    where: ["pashnya"], when: "sev", kogda: "srok",
    who: [slot("вдова", { text: "ушла из деревни" }), slot("сосед по полосе"), slot("староста")],
    usl: [u.dvor("ushyol", { rol: "вдова", text: "ушла к родне до весны" })],
    intro: "Вдова ушла к родне до весны. Сосед просит её полосу «допахать, пока не вернётся».",
    reshaet: roli("староста"),
    variants: [
      v("Отдать на год за долю зерна вдове", ["забота"], "полоса не пустует", { khleb: "доля зерна — вдове" }),
      v("Отдать соседу без условий", ["выгода"], "вдова вернётся — спор", { otlozhen: [{ esli: [u.dvor("ushyol", { rol: "вдова", net: true, text: "вдова вернулась" })], text: "спор", budet: "Чья полоса" }] }),
      v("Держать пустой", ["порядок"], "полоса зарастает", { khleb: "полоса не сеяна" }),
    ],
    traces: [],
    dalshe: [{ text: "вдова вернулась — «Чья полоса» (стол)", budet: "Чья полоса" }],
    source: asIs(46),
  },
  // ---------- дворы — уходят и приходят ----------
  {
    n: 6, id: "chuzhie_v_izbe", name: "Чужие в избе", theme: "dvory", level: "stol", kind: "sobytie",
    where: ["derevnya"], when: "ledokhod", kogda: "sezon",
    who: [slot("хозяин", { text: "вернулся" }), slot("пришлые"), slot("староста")],
    usl: [u.dvor("ushyol", { rol: "хозяин", text: "ушёл на зиму на заработки и вернулся" }), u.bylo("postupok", { rol: "староста", text: "поселил пришлых в его избу «до решения»" })],
    intro: "[хозяин:Хозяин ушёл на зиму на заработки, вернулся — а в его избе|Хозяйка ушла на зиму на заработки, вернулась — а в её избе] живут пришлые. Староста [староста:поселил|поселила] их «до решения».",
    variants: [
      v("Вернуть избу прежним хозяевам, пришлым дать место на выселке", ["порядок", "основа"], "руки и серебро на сруб", { serebro: -1, ruki: { kto: "руки на сруб" } }),
      v("Оставить пришлых, прежним хозяевам дать льготу на новый двор", ["забота", "щедрость"], "хозяин в обиде, но остаётся", { otnosheniya: [down("{хозяин}")] }),
      v("Выселить пришлых", ["правда"], "двор пришлых уходит из владения", { dvory: -1 }),
    ],
    traces: [tr("mesto", "две семьи под одной крышей"), tr("molva", "ссора у колодца")],
    dalshe: [{ text: "староста помнит, кто его поправил", zametka: true }],
    source: asIs(46),
  },
  {
    n: 7, id: "ushyol_do_vesny", name: "«Ушёл до весны»", theme: "dvory", level: "dolzhnostnoe", kind: "sobytie",
    where: ["zamok"], whereNote: "писарская: в карточке вместо места названа роль — {писарь}", when: "sanny_put", kogda: "sezon",
    who: [slot("беглые", { text: "двор, что уходит" }), slot("писарь")],
    usl: [u.dvor("sobiraetsya_uyti", { rol: "беглые", text: "уходит на зиму к родне за реку" })],
    intro: "Двор уходит на зиму к родне за реку и просит записать его не «ушёл», а «ушёл до весны»: тогда земля останется за ним.",
    decides: "писарь",
    reshaet: roli("писарь"),
    variants: [
      v("Записать «до весны»", ["забота"], "двор, может, вернётся, а может, и нет", { otlozhen: [{ esli: [], srok: "весной", text: "двор, может, вернётся, а может, и нет", budet: "Вернулись или нет" }] }),
      v("Записать «ушёл»", ["порядок"], "землю можно отдать пришлым", { dvory: -1 }),
      v("Уговорить остаться: семена в долг до сева", ["основа"], "серебро и хлеб; двор остаётся", { serebro: -1, khleb: "семена в долг до сева" }),
    ],
    traces: [tr("mesto", "пустой двор с заколоченной дверью")],
    dalshe: [{ text: "весной — «Вернулись или нет»", budet: "Вернулись или нет" }],
    source: asIs(53),
  },
  {
    n: 8, id: "vtorye_synovya_bez_otpuska", name: "Вторые сыновья без отпуска", theme: "dvory", level: "stol", kind: "sobytie",
    where: ["zamok"], whereNote: "ворота замка", when: "sev", kogda: "sezon",
    who: [slot("вторые сыновья", { text: "трое, из соседнего домена" }), rol("посыльный", "посыльный от их владетеля")],
    usl: [u.dvor("pust", { text: "просятся на пустые дворы" })],
    intro: "Трое вторых сыновей из тесного домена просятся на пустые дворы. Отпуска у них нет: владетель требует выдать их или заплатить выход.",
    variants: [
      v("Принять, они вольные", ["смелость"], "три двора, ссора с соседом", { dvory: 3, otnosheniya: [down("сосед")] }),
      v("Принять и заплатить выход", ["порядок", "мир", "основа"], "три двора за серебро", { dvory: 3, serebro: -1 }),
      v("Выдать", ["покой"], "соседу услуга, слава владения как места, куда приходят, падает", { otnosheniya: [up("сосед")], slava: { v: -1, storona: "prinimayut" } }),
    ],
    traces: [tr("molva", "молва о том, где принимают")],
    dalshe: [],
    source: moved("из храмового владения", 72),
  },
  {
    n: 9, id: "poselenets_ukhodit_do_sroka", name: "Поселенец уходит до срока", theme: "dvory", level: "dolzhnostnoe", kind: "sobytie",
    where: ["derevnya"], when: "zhatva", kogda: "sezon", whenNote: "после жатвы",
    who: [slot("поселенец"), slot("староста")],
    usl: [u.dvor("na_lgote", { rol: "поселенец" }), u.dvor("sobiraetsya_uyti", { rol: "поселенец" })],
    intro: "[поселенец:Поселенец, взятый|Поселенка, взятая] на льготу, уходит до срока. По ряду [поселенец:он должен|она должна] вернуть корову и семена, изба остаётся владению.",
    reshaet: roli("староста"),
    variants: [
      v("Взыскать по ряду", ["порядок"], "корова вернулась, а в округе говорят, что здесь строго", { dvory: -1, slava: { v: -1, slovo: "здесь строго" } }),
      v("Отпустить с коровой", ["забота", "щедрость"], "добрая слава, убыток", { dvory: -1, slava: { v: 1, storona: "slovo" } }),
      v("Узнать, почему уходит", ["любопытство", "терпение"], "время старосты; может открыться нить", { znanie: raskr("почему уходит; может открыться нить", "поселенец", { mozhet: true }) }),
    ],
    traces: [tr("mesto", "свободная изба")],
    dalshe: [],
    source: asIs(56),
  },
  {
    n: 10, id: "pustye_marki_prodayut_grafam", name: "«Пустые марки продают графам»", theme: "dvory", level: "stol", kind: "sobytie",
    where: ["nizhnyaya", "verkhnyaya"], whereNote: "обе деревни", when: "lyuboy",
    who: [slot("корчмарь", { text: "или обозник — разносчик слуха" }), tolpa("деревни", "derevni")],
    usl: [u.mir("vest", { text: "по корчмам говорят, что воевода продаёт пустые марки графам" }), u.dvor("sobiraetsya_uyti", { text: "люди уходят, не дожидаясь графа" })],
    intro: "По корчмам говорят, что воевода продаёт пустые марки графам. Люди уходят, не дожидаясь графа.",
    variants: [
      v("Выйти на сход и дать слово, что марку не продадут", ["смелость", "прямота"], "слово Сенешаля под залог", { slovo: "zalog", zheton: "обещание деревням" }),
      v("Ехать в ставку за грамотой", ["порядок"], "дело «В ставку»; месяц без Сенешаля", { delo: "v_stavku" }),
      v("Найти, кто пустил слух", ["любопытство", "лукавство"], "свои уши; может, Ратша", { znanie: raskr("кто пустил слух; может, Ратша", "корчмарь", { kanal: "ushi", naruzhu: true }) }, { bezSovesti: true }),
    ],
    traces: [tr("mesto", "две семьи собирают возы")],
    dalshe: [{ text: "если слово дано — жетон «обещание деревням» на дорожке", zametka: true }],
    source: asIs(53, 73),
  },
  {
    n: 11, id: "dobro_broshennykh_dvorov", name: "Добро брошенных дворов", theme: "dvory", level: "peresechenie", kind: "sobytie",
    where: ["chasovnya", "derevnya"], when: "ledokhod", kogda: "sezon",
    who: [slot("жрец"), tolpa("вернувшаяся родня", "rodnya"), slot("староста")],
    usl: [u.dvor("ushyol", { net: true, text: "родня брошенных дворов вернулась" })],
    intro: "[жрец:Жрец взял|Жрица взяла] себе добро брошенных дворов — наковальню и борону. Родня вернулась и требует назад.",
    reshaet: roli("жрец", "староста"),
    variants: [
      v("Вернуть родне", ["правда"], "жрец в обиде", { otnosheniya: [down("{жрец}")], likho: -1 }),
      v("Оставить храму", ["вера"], "родня ропщет", { otnosheniya: [down("вернувшаяся родня")], likho: 1 }),
      v("Выкупить для деревни", ["основа"], "серебро; наковальня общая", { serebro: -1 }),
    ],
    traces: [],
    dalshe: [],
    source: asIs(46),
  },
  {
    n: 12, id: "vy_ukhodite_my_sadimsya", name: "«Вы уходите — мы садимся»", theme: "dvory", level: "stol", kind: "sobytie",
    where: ["derevnya"], whereNote: "пустые дворы", when: "ledokhod", kogda: "sezon",
    who: [tolpa("туллы с того берега", "tully"), slot("староста"), tolpa("соседи по дворам", "derevni")],
    usl: [u.dvor("pust", { n: 2 })],
    intro: "Туллы с того берега сели в два пустых двора: «вы уходите — мы садимся». Люди косятся.",
    variants: [
      v("Принять и записать", ["любопытство"], "дворы не пустуют; соседи ворчат, туллы держат слово", { dvory: 2, otnosheniya: [down("соседи по дворам"), up("туллы")] }),
      v("Выселить", ["свои"], "дворы пусты, туллы в обиде", { otnosheniya: [down("туллы")] }),
      v("Принять на год, с условием", ["порядок"], "спор отложен", { dvory: 2, otlozhen: [{ esli: [], srok: "через год", text: "спор отложен" }] }),
    ],
    traces: [tr("mesto", "тулльи козы объедают плетни")],
    dalshe: [{ text: "тулльи козы объедают плетни (№ 46) — следующая карточка", budet: "Тулльи козы" }],
    source: asIs(53, 46),
  },
  // ---------- кромка и зверь ----------
  {
    n: 13, id: "sledy_na_ldu", name: "Следы на льду", theme: "kromka", level: "dolzhnostnoe", kind: "sobytie", tags: ["sled"],
    where: ["kromka"], whereNote: "кромка, река", when: "sanny_put", kogda: "sezon", whenNote: "первый лёд",
    who: [slot("видевший", { text: "ребёнок или баба" }), slot("десятник"), slot("ловчий")],
    usl: [u.mir("pogoda", { text: "первый лёд" }), u.kromka("zver", { text: "зверь пробует лёд" })],
    intro: "На льду у того берега следы идут и возвращаются: зверь пробует лёд. [видевший:Видевший сказал|Видевшая сказала] бабам, а не десятнику.",
    decides: "тот, до кого дошло",
    reshaet: DOSHLO,
    variants: [
      v("Удвоить дозор на берегу", ["порядок"], "люди и сено", { seno: "сено дозору", ruki: { kto: "дозор на берегу" } }),
      v("Ловчему идти по следу", ["смелость"], "можно найти лёжку, можно потерять человека", { otlozhen: [{ esli: [u.mir("sluchay")], text: "можно найти лёжку, можно потерять человека", vetvi: [vt("нашли лёжку", { znanie: sled("лёжка зверя") }), vt("потеряли человека", { nit: { nit: "propavshiy", u: "родня пропавшего" } })] }] }),
      v("Не поднимать шума", ["покой"], "если зверь перейдёт, спросят, кто знал", { otlozhen: [{ esli: [u.kromka("zver", { text: "зверь перейдёт лёд" })], text: "спросят, кто знал", budet: "Зверь перешёл лёд" }] }, { derzhit: ["strakh"] }),
    ],
    traces: [tr(["ushi", "prisutstvie"], "до Сенешаля доходит, только если в деревне есть свои уши или он сам там был")],
    dalshe: [{ text: "«Зверь перешёл лёд» (беда, стол)", budet: "Зверь перешёл лёд" }],
    source: asIs(74),
  },
  {
    n: 14, id: "ushastaya_na_vyshku", name: "«Ушастая» на вышку", theme: "kromka", level: "lichnoe", rises: "dolzhnostnoe", kind: "sobytie",
    where: ["derevnya"], when: "zima", kogda: "sezon",
    who: [slot("меченая", { text: "девушка, что слышит зверя" }), slot("ловчий"), rol("мать", "её мать")],
    usl: [u.chelovek("metka", { rol: "меченая", text: "слышит зверя раньше собак" })],
    intro: "Девушку с меткой дразнят «ушастой». Ловчий хочет посадить её на вышку: она слышит зверя раньше собак.",
    reshaet: roli("ловчий"),
    variants: [
      v("Нанять за плату", ["смелость", "новое"], "ранняя весть о звере, мать против", { serebro: -1, otnosheniya: [down("её мать")], ukrytie: { derevnya: "derevnya", v: 1 } }),
      v("Не брать", ["осторожность", "вера"], "девушку дразнят дальше", { faktura: true }),
      v("Брать только с матерью и при свидетелях", ["порядок"], "дороже", { serebro: -2, ukrytie: { derevnya: "derevnya", v: 1 } }),
    ],
    traces: [],
    dalshe: [{ text: "нить «метка» — смотр, гильдия, Вадела", nit: "metka" }],
    source: asIs(74),
  },
  {
    n: 15, id: "chya_golova", name: "Чья голова", theme: "kromka", level: "peresechenie", kind: "sobytie",
    where: ["kromka"], when: "zima", kogda: "sezon",
    who: [rol("тулл", "тулл"), slot("ловчий"), slot("писарь")],
    usl: [],
    intro: "[тулл:Тулл нашёл|Туллья нашла] дохлого зверя с болтом ловчего. Кому головные — [тулл:нашедшему|нашедшей] или стрелку?",
    reshaet: roli("ловчий", "писарь"),
    variants: [
      v("Тому, чья стрела", ["порядок"], "тулл больше не скажет, где лёжка", { otnosheniya: [down("тулл")] }),
      v("Тому, кто нашёл", ["щедрость"], "ловчий в обиде", { otnosheniya: [down("{ловчий}")] }),
      v("Пополам", ["мир"], "оба ворчат", { otnosheniya: [down("тулл"), down("{ловчий}")] }),
    ],
    traces: [tr("molva", "ловчий хвастает в корчме или молчит")],
    dalshe: [],
    source: asIs(76, 74),
  },
  {
    n: 16, id: "ukho_snova", name: "Ухо снова", theme: "kromka", level: "dolzhnostnoe", kind: "sobytie", thread: { nit: "dengi", step: "первая кража" },
    where: ["zamok"], whereNote: "писарская", when: "zima", kogda: "sezon",
    who: [slot("мужик", { text: "из деревни" }), slot("писарь"), slot("десятник")],
    oneOf: { slots: ["мужик", "писарь", "десятник"], trait: "nechist_na_ruku" },
    usl: [u.ili(naNiti("писарь", "dengi", "первая кража"), naNiti("десятник", "dengi", "первая кража"))],
    povod: "Нить «деньги» у писаря или десятника на ступени «первая кража».",
    intro: "За одну голову зверя заплачено дважды: у головы урезано ухо. Кто-то принёс её снова.",
    reshaet: roli("писарь", "десятник"),
    variants: [
      v("Разобраться тихо", ["осторожность", "терпение"], "может открыться, что писарь [писарь:знал|знала]", { znanie: raskr("может открыться, что писарь [писарь:знал|знала]", "писарь", { mozhet: true }) }),
      v("Выпороть мужика при всех", ["жёсткость"], "урок, но писарь остаётся в тени", { otnosheniya: [down("{мужик}")] }),
      v("Списать на недогляд", ["покой"], "нить идёт дальше", { nit: { nit: "dengi", step: "привычка" }, spryatannoe: { kto: "тот, кто списал", chto: "spisano" } }),
    ],
    traces: [tr("vedomost", "головных больше, чем убитых зверей")],
    dalshe: [],
    source: asIs(76),
  },
  {
    n: 17, id: "staya_idyot_na_derevnyu", name: "Стая идёт на деревню", theme: "kromka", level: "stol", kind: "sobytie", tags: ["beda"],
    where: ["verkhnyaya"], when: "zima", kogda: "sezon",
    who: [slot("десятник"), slot("староста_верх")],
    usl: [u.kromka("natisk", { text: "стая идёт на верхнюю деревню" })],
    intro: "Стая идёт на верхнюю деревню. Если десятник уведёт людей, замок останется без стражи; не уведёт — деревня одна.",
    variants: [
      v("Вести людей в деревню", ["смелость"], "замок открыт на ночь", { ukrytie: { derevnya: "verkhnyaya", v: 1 }, ruki: { kto: "служилые десятника", do: "на ночь" } }),
      v("Собрать деревню за тын замка", ["порядок"], "скот и дворы под зверем", { otlozhen: [{ esli: [u.mir("sluchay")], text: "скот и дворы под зверем", vetvi: [vt("зверь прошёл мимо", null), vt("скот и дворы под зверем", { dostatok: { kto: "один-два двора деревни", v: -1, prichina: "zver" } })] }] }),
      v("Звать бывалых", ["осторожность"], "серебро вперёд, их слово — их цена", { serebro: -1 }),
    ],
    traces: [tr("mesto", "после набега уходят дворы")],
    dalshe: [],
    source: moved("с острожка Крайний", 75),
  },
  {
    n: 18, id: "sheptat_lesu", name: "«Шептать лесу»", theme: "kromka", level: "peresechenie", kind: "sobytie",
    where: ["verkhnyaya", "chasovnya"], when: "lyuboy",
    who: [tolpa("бабы деревни", "derevni"), slot("жрец"), rol("старший", "староста деревни или советник сферы")],
    usl: [],
    intro: "Бабы стали всерьёз «шептать лесу» у кромки. Жрец запрещает. В деревне ссора.",
    reshaet: roli("старший"),
    variants: [
      v("Поддержать [жрец:жреца|жрицу]", ["вера"], "бабы шепчут тайком", { faktura: true }),
      v("Не мешать", ["покой"], "жрец в обиде, лесные могут услышать", { otnosheniya: [down("{жрец}")], otlozhen: [{ esli: [u.mir("sluchay")], text: "лесные могут услышать", vetvi: [vt("не услышали", null), vt("лесные услышали", { otnosheniya: [up("лесные")] })] }] }),
      v("Звать ловчего рассудить, что лес любит", ["новое"], "спорно", { faktura: true }),
    ],
    traces: [tr("mesto", "ленточки на кустах у кромки")],
    dalshe: [],
    source: asIs(78),
  },
  {
    n: 19, id: "pyan_v_dozore", name: "Пьян в дозоре", theme: "kromka", level: "dolzhnostnoe", kind: "sobytie", thread: { nit: "pyanstvo" },
    where: ["zamok"], whereNote: "стена замка", when: "zima", kogda: "sezon",
    who: [slot("стражник", { trait: "charka" }), slot("десятник")],
    usl: [u.nit("idyot", { rol: "стражник", nit: "pyanstvo" })],
    intro: "Стражник пьян в дозоре и говорит: «лютый мороз, грелся». Мороза не было.",
    reshaet: roli("десятник"),
    variants: [
      v("Наказать при всех", ["порядок"], "стражник в обиде", { otnosheniya: [down("{стражник}")], likho: -1 }),
      v("Прикрыть", ["свои"], "нить идёт дальше", { nit: { nit: "pyanstvo" }, likho: 1 }, { derzhit: ["vernost"] }),
      v("Отправить к жрецу", ["вера"], "стражник кается или нет", { otlozhen: [{ esli: [u.chelovek("priznak", { rol: "стражник", text: "по натуре" })], text: "стражник кается или нет", vetvi: [vt("кается", { chelovek: { kto: "стражник", chto: "vesy", hold: "sovest", v: 1 } }, ["vera+", "sovest"]), vt("не кается", null, ["vera-"])] }] }),
    ],
    traces: [],
    vyshe: "Если в ту ночь что-то случилось.",
    vysheUsl: [u.bylo("sobytie", { text: "в ту ночь что-то случилось" })],
    dalshe: [],
    source: moved("с острожка Крайний", 77),
  },
  // ---------- храм и обряд ----------
  {
    n: 20, id: "pokhoronit_po_staromu", name: "Похоронить по-старому", theme: "khram", level: "stol", kind: "sobytie",
    where: ["chasovnya"], whereNote: "часовня, кладбище", when: "lyuboy",
    who: [slot("семья", { text: "семья покойного" }), slot("жрец"), slot("сосед", { text: "доносчик" })],
    usl: [u.bylo("sobytie", { rol: "семья", text: "в семье покойник: положили в землю, а не сожгли" }), u.mir("ukaz", { text: "указ велит сжигать; палата берёт пеню" })],
    intro: "Семья тайно положила покойника в землю, а не сожгла, как велит указ. Сосед донёс. Палата берёт пеню.",
    variants: [
      v("Заплатить пеню за семью", ["забота", "щедрость"], "серебро", { serebro: -1 }),
      v("Взыскать пеню с семьи", ["порядок"], "семья обеднела, сосед доволен", { otnosheniya: [down("{семья}"), up("{сосед}")] }),
      v("Замять", ["покой"], "палата узнает позже, и пени больше", { serebro: -2 }, { derzhit: ["strakh"] }),
    ],
    traces: [tr("mesto", "свежая могила у старого кладбища")],
    dalshe: [],
    source: asIs(1, 37, 43),
  },
  {
    n: 21, id: "melnichikha_pri_kotoroy_bog_otvechaet", name: "Мельничиха, при которой бог отвечает", theme: "khram", level: "peresechenie", kind: "sobytie",
    where: ["melnitsa"], when: "lyuboy",
    who: [slot("мельничиха"), slot("мельник"), slot("жрец"), rol("старший", "староста деревни или советник сферы")],
    usl: [],
    intro: "Говорят, при мельничихе бог отвечает чаще. К ней тайком ходят молиться. Жрец хочет приписать её к часовне, муж против.",
    reshaet: roli("старший"),
    variants: [
      v("На стороне жреца", ["вера"], "мельник в обиде, помол медленнее", { otnosheniya: [down("{мельник}")], khleb: "помол медленнее" }),
      v("На стороне мужа", ["порядок"], "жрец пишет в храм", { otnosheniya: [down("{жрец}")] }),
      v("Пусть молятся при мельнице, а жрец приходит туда", ["новое"], "обоим не по нраву", { otnosheniya: [down("{мельник}"), down("{жрец}")] }),
    ],
    traces: [tr("mesto", "тропа к мельнице после вечерни")],
    dalshe: [],
    source: moved("из Бродов", 33),
  },
  {
    n: 22, id: "knigi_po_slukhu", name: "Книги «по слуху»", theme: "khram", level: "dolzhnostnoe", kind: "sobytie",
    where: ["chasovnya"], when: "lyuboy",
    who: [slot("служка"), slot("писарь")],
    usl: [u.dolzhnost("zanyata", { slovo: "жрец", net: true, text: "приход годами стоял без жреца" })],
    intro: "Годами приход стоял без жреца, книги вёл служка — «по слуху и без лет». Теперь в межах и годах путаница.",
    reshaet: roli("писарь"),
    variants: [
      v("Писарю переписать набело", ["порядок", "основа"], "месяц работы", { ruki: { kto: "писарь", do: "месяц" }, rabota: { chto: "книги набело", sdelana: "da" } }),
      v("Оставить как есть", ["покой"], "спор о меже найдёт опору в путанице", { otlozhen: [{ esli: [u.sosed("spor", { text: "спор о меже" })], text: "спор о меже найдёт опору в путанице" }] }),
      v("Сверить со старожилами", ["обычай", "терпение"], "время, но заодно предания", { ruki: { kto: "писарь" } }),
    ],
    traces: [],
    dalshe: [{ text: "находка в архиве — старая межа или старый долг", zametka: true }],
    source: asIs(41),
  },
  {
    n: 23, id: "desyatyy_snop", name: "Десятый сноп", theme: "khram", level: "stol", kind: "sobytie",
    thread: { nit: "dengi", esli: "если ключник «Нечист на руку» — это ступень его нити" },
    where: ["chasovnya"], when: "zhatva", kogda: "srok",
    who: [slot("ключник"), slot("жрец")],
    usl: [u.bylo("postupok", { rol: "ключник", text: "увёз десятый сноп вместе с долей владения" })],
    intro: "[ключник:Ключник увёз|Ключница увезла] десятый сноп вместе с долей владения. Жрец стыдит Сенешаля при людях на сходе.",
    variants: [
      v("Вернуть сноп и извиниться при людях", ["прямота"], "слово Сенешаля крепнет, ключник в обиде", { slovo: 1, otnosheniya: [down("{ключник}")], khleb: "десятый сноп — храму" }),
      v("Вернуть тихо", ["мир"], "на сходе осталось как было", { khleb: "десятый сноп — храму" }),
      v("Стоять на своём", ["гордость"], "жрец пишет в храм, деревни смотрят", { otnosheniya: [down("{жрец}")] }),
    ],
    traces: [],
    dalshe: [],
    source: moved("управитель барона", 41),
  },
  {
    n: 24, id: "gde_zhech_myortvykh", name: "Где жечь мёртвых", theme: "khram", level: "peresechenie", kind: "sobytie",
    where: ["kromka", "derevnya"], when: "zima", kogda: "sezon",
    who: [tolpa("бабы", "derevni"), slot("жрец"), slot("ловчий"), rol("старший", "староста деревни или советник сферы")],
    usl: [u.kromka("zver", { text: "звери перешли лёд" })],
    intro: "Бабы говорят, что звери перешли лёд из-за дыма кострища, ушедшего за реку. Спорят, где и при каком ветре жечь мёртвых.",
    reshaet: roli("старший"),
    variants: [
      v("Перенести кострище", ["вера", "осторожность"], "верят приметам и боятся зверя; труд и спор", { rabota: { chto: "перенести кострище", sdelana: "da" } }),
      v("Оставить", ["порядок"], "бабы боятся", { faktura: true }),
      v("Жечь по ветру, как скажет ловчий", ["новое"], "бабы спокойнее, если ловчему верят; [жрец:жрец недоволен|жрица недовольна], что обряд решает ловчий", { otnosheniya: [down("{жрец}")] }),
    ],
    traces: [],
    dalshe: [],
    source: asIs(78),
  },
  // ---------- деньги, подать, долги ----------
  {
    n: 25, id: "drova_v_dolg", name: "Дрова в долг", theme: "dengi", level: "dolzhnostnoe", kind: "sobytie", thread: { nit: "dolg", start: true },
    where: ["derevnya"], when: "sanny_put", kogda: "sezon",
    who: [slot("староста"), slot("вдова", { text: "или бедный двор" }), rol("заимодавец", "заимодавец")],
    usl: [u.khozyaystvo("urozhay", { slovo: "худой", text: "после худого лета" }), u.dvor("dolg", { rol: "вдова", text: "дрова в долг под поруку старосты" })],
    intro: "После худого лета двор взял дрова в долг под поруку старосты до жатвы, с ростом. Отдать нечем.",
    decides: "староста",
    reshaet: roli("староста"),
    variants: [
      v("Платить за двор из своих", ["забота", "щедрость"], "у старосты нить «долг»", { nit: { nit: "dolg", step: "занял" }, trait: "v_dolgakh", likho: 1 }),
      v("Отказаться от поруки", ["порядок"], "двор уходит", { dvory: -1, likho: 1 }),
      v("Идти к Сенешалю", ["осторожность", "верность"], "выше, на стол", { faktura: true }),
    ],
    traces: [],
    vyshe: "Староста идёт к Сенешалю.",
    vysheUsl: [u.bylo("postupok", { rol: "староста", text: "идёт к Сенешалю" })],
    dalshe: [{ text: "нить «долг» — koloda.md, раздел 4", nit: "dolg" }],
    source: moved("из Тальмиры", 1),
  },
  {
    n: 26, id: "dve_knigi_skupshchika", name: "Две книги скупщика", theme: "dengi", level: "dolzhnostnoe", kind: "sobytie", tags: ["sled"],
    where: ["korchma"], whereNote: "корчма, торг", when: "torg", kogda: "srok",
    who: [rol("скупщик", "скупщик добра — мёда и шкур"), slot("ключник")],
    usl: [],
    intro: "Скупщик держит две книги и показывает ту, «что для мытников». [ключник:Ключник сказал «так» и ушёл|Ключница сказала «так» и ушла].",
    decides: "ключник",
    reshaet: roli("ключник"),
    variants: [
      v("Разоблачить", ["порядок"], "скупщик больше не берёт добро", { likho: -1 }),
      v("Взять с него за молчание", ["выгода", "лукавство"], "нить «посулы»", { nit: { nit: "posuly" }, serebro: 1, likho: 1 }, { derzhit: ["vernost"] }),
      v("Промолчать", ["покой"], "скупщик торгует по двум книгам дальше, мыто недобирают", { likho: 1 }, { derzhit: ["vernost"] }),
    ],
    traces: [tr("vedomost", "цена мёда на торгу выше, чем в книге ключника")],
    dalshe: [],
    source: moved("из Жердей", 60),
  },
  {
    n: 27, id: "seno_palaty", name: "Сено палаты", theme: "dengi", level: "stol", kind: "sobytie", tags: ["zapasy"],
    where: ["zamok"], whereNote: "ведомость", when: "zima", kogda: "sezon",
    who: [slot("ключник"), slot("писарь")],
    usl: [u.sila("dolg", { sila: "svetlost", text: "доля палаты лежит сеном в стогах" })],
    intro: "Доля палаты лежит сеном в стогах. Продать некому, вывезти не на чем.",
    variants: [
      v("Везти в ставку своими возами", ["порядок"], "люди и кони на месяц", { ruki: { kto: "люди и кони", do: "на месяц" } }),
      v("Продать соседу", ["выгода"], "палата может не признать", { serebro: 1, seno: "сено палаты продано соседу", otlozhen: [{ esli: [u.mir("sluchay")], text: "палата может не признать", vetvi: [vt("палата признала", null), vt("палата не признала", { shkala: [shk("podozrenie", 1)] })] }] }),
      v("Отдать сеном на коней воеводы в счёт смотра", ["новое"], "надо договориться", { seno: "сено — на коней воеводы" }),
    ],
    traces: [],
    dalshe: [{ text: "жетон «долг палате» на дорожке", zametka: true }],
    source: asIs(50),
  },
  {
    n: 28, id: "plata_s_vdovyey_telezhki", name: "Плата с вдовьей тележки", theme: "dengi", level: "dolzhnostnoe", kind: "sobytie",
    where: ["perevoz"], when: "mezhen", kogda: "sezon",
    who: [slot("перевозчик"), slot("вдова")],
    usl: [],
    intro: "Перевозчик берёт «с колёс», и с вдовьей тележки тоже. Другой перевозчик отдаёт ей свои медяки.",
    decides: "тот, до кого дошло",
    reshaet: DOSHLO,
    variants: [
      v("Велеть брать по ряду", ["порядок"], "со всех одинаково; кому платить нечем, ищут обход по льду (карточка 29)", { otlozhen: [{ esli: [u.mir("pogoda", { text: "лёд встал" })], text: "кому платить нечем, ищут обход по льду", card: "utonul_v_obkhod" }] }),
      v("Освободить вдов", ["забота", "щедрость"], "убыток перевоза", { serebro: -1 }),
      v("Пусть решает перевозчик", ["вольность", "покой"], "дальше решает натура перевозчика", { otlozhen: [{ esli: [u.chelovek("priznak", { rol: "перевозчик", text: "по натуре" })], text: "дальше решает натура перевозчика", vetvi: [vt("берёт плату", { otnosheniya: [down("вдова")] }, ["shchedrost-", "dengi"]), vt("пропускает даром", { otnosheniya: [up("вдова")] }, ["shchedrost+"])] }] }),
    ],
    traces: [tr("molva", "молва про доброго перевозчика или про злого")],
    dalshe: [{ text: "кому платить нечем, ищут обход по льду", card: "utonul_v_obkhod" }],
    source: moved("с Зыбки", 53),
  },
  {
    n: 29, id: "utonul_v_obkhod", name: "Утонул в обход", theme: "dengi", level: "stol", kind: "sobytie",
    where: ["perevoz"], when: "sanny_put", kogda: "srok", whenNote: "первый лёд",
    who: [slot("вдова", { text: "вдова обозника с детьми" }), rol("хозяин воза", "хозяин воза"), slot("перевозчик")],
    usl: [u.mir("pogoda", { text: "первый лёд" })],
    intro: "Обозник поехал в обход перевоза по льду и утонул с чужим возом. Вдове кормить детей нечем, все винят плату за перевоз.",
    variants: [
      v("Помочь вдове из казны", ["забота", "щедрость"], "серебро", { serebro: -1 }),
      v("Заставить хозяина воза", ["правда"], "хозяин возит ей соль, как в лоре", { otnosheniya: [down("хозяин воза")] }),
      v("Снизить плату на зиму", ["мир"], "убыток перевоза", { serebro: -1 }),
    ],
    traces: [],
    dalshe: [],
    source: moved("с Девятой заставы", 64, 66),
  },
  // ---------- люди и семьи ----------
  {
    n: 30, id: "sol_po_vadelinskoy_tsene", name: "Соль по ваделинской цене", theme: "lyudi", level: "lichnoe", kind: "sobytie",
    where: ["lyuboe"], when: "sanny_put", kogda: "sezon",
    who: [slot("жених", { text: "помощник советника" }), rol("отец", "будущий тесть")],
    usl: [u.chelovek("dostatok", { rol: "жених", net: true, text: "у жениха столько нет" })],
    intro: "Будущий тесть ставит условием свадьбы соль по ваделинской цене. У жениха столько нет.",
    decides: "жених",
    reshaet: roli("жених"),
    variants: [
      v("Просить у советника", ["свои"], "советник даст в долг услуги — близость растёт, откажет — обида", { otlozhen: [{ esli: [u.chelovek("priznak", { text: "по натуре советника" })], text: "советник даст в долг услуги — близость растёт, откажет — обида", vetvi: [vt("советник даст в долг услуги — близость растёт", { otnosheniya: [up("жених")] }, ["shchedrost+"]), vt("откажет — обида", { otnosheniya: [down("жених")] }, ["shchedrost-"])] }] }),
      v("Занять", ["вспыльчивость", "близкие"], "начало нити «долг»", { nit: { nit: "dolg", step: "занял" }, trait: "v_dolgakh", likho: 1 }),
      v("Ждать год", ["терпение"], "свадьба через год, если тесть не отдаст дочь другому", { otlozhen: [{ esli: [], srok: "через год", text: "свадьба через год, если тесть не отдаст дочь другому" }] }),
    ],
    traces: [],
    vyshe: "Просьба к Сенешалю — личная просьба (koncept-3.md, 8.1).",
    vysheUsl: [u.bylo("postupok", { rol: "жених", text: "просит Сенешаля" })],
    dalshe: [{ text: "свадьба — Сенешаль посаженный отец", nit: "svadba" }],
    source: asIs(56),
  },
  {
    n: 31, id: "pridanoe_nazad", name: "Приданое назад", theme: "lyudi", level: "stol", kind: "epizod", delo: "sud_i_skhod",
    where: ["lyuboe"], when: "lyuboy",
    who: [tolpa("род невесты", "rodnya"), slot("вдовец")],
    usl: [u.bylo("sobytie", { text: "невеста умерла бездетной" })],
    intro: "Невеста умерла бездетной. Её род требует назад приданое и прабабкины серьги.",
    variants: [
      v("По ряду — вернуть всё", ["порядок"], "род невесты доволен, вдовец беднеет и в обиде", { otnosheniya: [up("род невесты"), down("{вдовец}")] }),
      v("По обычаю — серьги вернуть, остальное нет", ["обычай"], "обе стороны ворчат, но спор закрыт", { otnosheniya: [down("род невесты"), down("{вдовец}")] }),
      v("Поделить", ["мир"], "обе стороны в обиде вполовину", { otnosheniya: [down("род невесты"), down("{вдовец}")] }),
    ],
    traces: [],
    dalshe: [],
    source: asIs(44),
  },
  {
    n: 32, id: "mechenyy_zhenikh", name: "Меченый жених", theme: "lyudi", level: "lichnoe", kind: "sobytie",
    where: ["derevnya"], when: "sanny_put", kogda: "sezon",
    who: [slot("рыбак"), slot("меченый", { text: "жених", pol: "m" })],
    usl: [u.chelovek("metka", { rol: "меченый" })],
    intro: "[рыбак:Рыбак|Рыбачка] отказывает меченому жениху: «у детей будут кошачьи глаза».",
    decides: "жених",
    reshaet: roli("меченый"),
    variants: [
      v("Сватать снова, со сватами и подарками", ["щедрость", "терпение"], "серебро жениха; [рыбак:рыбак смягчился|рыбачка смягчилась] — нить «свадьба», ступень «сватовство»; нет — отказ при людях, обида", { nit: { nit: "svadba", step: "сватовство" } }),
      v("Увезти невесту тайком", ["смелость", "вспыльчивость"], "нить «любовь» — побег; у рыбака обида роду, может начаться «месть»", { nit: { nit: "lyubov", step: "побег" }, otnosheniya: [downK("{рыбак}", "меченый")] }),
      v("Отступиться", ["смирение", "покой"], "невесту отдают другому, у жениха обида на деревню — может начаться «уйти»", { otlozhen: [{ esli: [u.chelovek("priznak", { rol: "меченый", text: "по натуре" })], text: "у жениха обида на деревню — может начаться «уйти»", vetvi: [vt("начинается «уйти»", { nit: { nit: "uyti" } }, ["gordost+"]), vt("обида остаётся обидой", null, ["terpenie+", "blizkie"])] }] }),
      v("Просить Сенешаля замолвить слово", ["верность"], "выше, на стол", { faktura: true }),
    ],
    traces: [],
    vyshe: "Жених просит Сенешаля замолвить слово. Слово Сенешаля за меченого видят все меченые и все, кто их боится.",
    vysheUsl: [u.bylo("postupok", { rol: "меченый", text: "просит Сенешаля замолвить слово" })],
    dalshe: [{ text: "нить «метка»", nit: "metka" }],
    source: asIs(37),
  },
  {
    n: 33, id: "otets_zovyot_k_torgu", name: "Отец зовёт к торгу", theme: "lyudi", level: "lichnoe", kind: "sobytie",
    where: ["zamok"], when: "torg", kogda: "srok", whenNote: "перед осенним торгом",
    who: [slot("помощник писаря"), rol("отец", "его отец — лавочник в Ваделе")],
    usl: [],
    intro: "Отец зовёт [помощник писаря:сына|дочь] назад в лавку к осеннему торгу: брату одному тяжело.",
    decides: "помощник писаря",
    reshaet: roli("помощник писаря"),
    variants: [
      v("Уехать", ["свои", "близкие"], "писарь без помощника, нить «уйти»", { nit: { nit: "uyti" } }),
      v("Остаться", ["честолюбие", "место"], "отец в обиде, брату тяжело", { otnosheniya: [down("{отец}")] }),
      v("Просить отпуск на месяц", ["близкие", "место"], "месяц писарь один; помощник вернётся — или останется у отца", { otlozhen: [{ esli: [u.mir("sluchay")], srok: "через месяц", text: "помощник вернётся — или останется у отца", vetvi: [vt("помощник вернётся", null), vt("останется у отца", { chelovek: { kto: "помощник писаря", chto: "ukhod" } })] }] }),
    ],
    traces: [],
    vyshe: "Просит Сенешаля отпустить — это и есть выбор игрока.",
    vysheUsl: [u.bylo("postupok", { rol: "помощник писаря", text: "просит Сенешаля отпустить" })],
    dalshe: [],
    source: asIs(56),
  },
  {
    n: 34, id: "povitukha_ne_doedet", name: "Повитуха не доедет", theme: "lyudi", level: "lichnoe", kind: "sobytie", tags: ["beda"],
    where: ["derevnya"], when: "ledokhod", kogda: "srok",
    who: [slot("роженица"), rol("туллья", "туллья-повитуха"), slot("муж")],
    usl: [u.bylo("sobytie", { rol: "роженица", text: "роды" }), u.mir("pogoda", { text: "лёд не держит: повитуха из ставки не доедет" })],
    intro: "Повитуха из ставки не доедет по льду. Роды принимает туллья.",
    decides: "муж",
    reshaet: roli("муж"),
    variants: [
      v("Пустить туллью", ["любопытство", "смелость"], "обошлось — доверие к туллам растёт, беда — винят туллов", { otlozhen: [{ esli: [u.mir("sluchay")], text: "обошлось — доверие к туллам растёт, беда — винят туллов", vetvi: [vt("обошлось — доверие к туллам растёт", { otnosheniya: [up("туллы")] }), vt("беда — винят туллов", { otnosheniya: [down("туллы")], zdorovye: { kto: "роженица", ili: "ребёнок", chto: "slyog", izredka: "pogib" } })] }] }),
      v("Ждать повитуху", ["обычай", "страх"], "роды без помощи, опасно для роженицы и ребёнка (zdorovye.md)", { otlozhen: [{ esli: [u.mir("sluchay")], text: "роды без помощи, опасно для роженицы и ребёнка (zdorovye.md)", vetvi: [vt("обошлось", null), vt("беда с роженицей или ребёнком", { zdorovye: { kto: "роженица", ili: "ребёнок", chto: "slyog", izredka: "pogib" } })] }] }),
      v("Звать знахарку", ["вера"], "своя, деревенская, но жрец косится", { faktura: true }),
    ],
    traces: [],
    dalshe: [{ text: "доверие к туллам в деревне растёт или падает", zametka: true }],
    source: asIs(52),
  },
  {
    n: 35, id: "smotr_metki", name: "Смотр метки", theme: "lyudi", level: "lichnoe", kind: "sobytie", thread: { nit: "metka", start: true },
    where: ["derevnya"], when: "zima", kogda: "srok", whenNote: "перед смотром метки",
    who: [slot("мать"), slot("отец"), rol("ребёнок", "ребёнок")],
    usl: [u.chelovek("vozrast", { rol: "ребёнок", text: "пятая или десятая зима" }), u.chelovek("metka", { rol: "ребёнок" })],
    intro: "Мать боится нести ребёнка на смотр метки: думает, храм заберёт. Отец помнит, что за чуткого на гильдейском дворе платят.",
    reshaet: roli("мать", "отец"),
    variants: [
      v("Нести", ["порядок", "выгода"], "ребёнок в книге меток, может уйти на гильдейский двор за плату; мать в страхе", { nit: { nit: "metka", step: "записан" } }),
      v("Прятать", ["близкие", "лукавство"], "черта «Прячет меченое дитя», нить «метка»", { nit: { nit: "metka", step: "прячут" }, trait: "pryachet_mechenoe" }),
      v("Спросить жреца", ["вера"], "решение уходит к жрецу: книга рождений у храма, укрыть потом уже не выйдет", { faktura: true }),
    ],
    traces: [tr("molva", "ребёнка не видно на улице"), tr("ushi", "соседка косится")],
    dalshe: [],
    source: asIs(57, 52),
  },
  // ---------- совет и суд ----------
  {
    n: 36, id: "izba_starika", name: "Изба старика", theme: "sovet", level: "stol", kind: "epizod", delo: "sud_i_skhod",
    where: ["derevnya"], whereNote: "хутор", when: "lyuboy",
    who: [slot("сосед"), slot("старик")],
    usl: [],
    intro: "Сосед обвиняет одинокого старика в колдовстве. Хочет его избу и огород у своей межи.",
    variants: [
      v("Разобрать", ["правда", "терпение"], "время; правда может выйти наружу", { znanie: raskr("правда может выйти наружу", "сосед", { mozhet: true }) }),
      v("Выселить старика", ["страх"], "изба соседу", { otnosheniya: [up("{сосед}")] }),
      v("Взять старика под защиту", ["мягкость", "смелость"], "слово Сенешаля; сосед в обиде", { slovo: "zalog", otnosheniya: [down("{сосед}")] }),
    ],
    traces: [tr("mesto", "у старика побиты окна")],
    dalshe: [],
    source: asIs(31),
  },
  {
    n: 37, id: "meshki_s_melnitsy", name: "Мешки с мельницы", theme: "sovet", level: "dolzhnostnoe", kind: "sobytie", tags: ["zapasy"],
    where: ["melnitsa"], when: "zhatva", kogda: "sezon", whenNote: "после жатвы",
    who: [slot("мельник"), slot("меченый", { text: "видит во тьме" }), slot("помощник ключника", { trait: "nechist_na_ruku" }), slot("ключник")],
    usl: [u.nit("idyot", { rol: "помощник ключника", nit: "dengi" })],
    intro: "С мельницы ночами таскают мешки. Мельник берёт в сторожа [меченый:меченого|меченую], что видит во тьме. [меченый:Меченый|Меченая] видит вора — и вор свой: помощник ключника.",
    decides: "мельник",
    reshaet: roli("мельник"),
    variants: [
      v("Поймать с поличным: ещё ночь в засаде, со свидетелями", ["порядок", "терпение"], "вора судят при людях, лихо падает; ключник в обиде за своего человека", { likho: -1, otnosheniya: [down("{ключник}")] }),
      v(
        "Сказать ключнику с глазу на глаз", ["осторожность", "мягкость"], "ключник решает [ключник:сам|сама]: накажет тихо или прикроет — тогда нить «деньги» идёт дальше",
        { otlozhen: [{ esli: [u.chelovek("priznak", { rol: "ключник", text: "по натуре" })], text: "ключник решает [ключник:сам|сама]: накажет тихо или прикроет — тогда нить «деньги» идёт дальше", vetvi: [vt("накажет тихо", { nit: { nit: "dengi", kak: "stoit" } }, ["poryadok+", "chestnost+"]), vt("прикроет — нить «деньги» идёт дальше", { nit: { nit: "dengi" } }, ["blizkie"])] }] },
      ),
      v("Взять с вора мукой за молчание", ["выгода", "лукавство"], "мельник сам в доле, мешки пропадают дальше, лихо растёт", { likho: 1, khleb: "мельник берёт мукой" }),
      v("Промолчать: меченым против людей кладовой не верят", ["страх"], "[меченый:меченому|меченой] не верят, мешки пропадают дальше, лихо растёт", { likho: 1 }),
    ],
    traces: [tr("vedomost", "помол не сходится"), tr("molva", "мельник взял в сторожа [меченый:меченого|меченую]")],
    dalshe: [{ text: "вор прикрыт — ступень нити «деньги» у помощника ключника", nit: "dengi" }],
    source: moved("из Ольховки", 31),
  },
  {
    n: 38, id: "gramota_kotoroy_nikto_ne_chital", name: "Грамота, которой никто не читал", theme: "sovet", level: "stol", kind: "epizod", delo: "sud_i_skhod",
    where: ["lyuboe"], when: "lyuboy",
    who: [slot("челобитчики"), slot("писарь")],
    usl: [],
    intro: "Челобитчики ссылаются на грамоту. Её за три медяка написал площадной писец у моста.",
    variants: [
      v("Прочитать и разоблачить", ["порядок"], "челобитчики посрамлены, в другой раз площадной грамоте не поверят", { otnosheniya: [down("{челобитчики}")] }),
      v("Принять, если в ней правда", ["правда"], "спор решён по делу, палата может придраться к грамоте", { otlozhen: [{ esli: [u.mir("sluchay")], text: "палата может придраться к грамоте", vetvi: [vt("палата не придралась", null), vt("палата придралась к грамоте", { shkala: [shk("podozrenie", 1)] })] }] }),
      v("Отослать в палату", ["осторожность", "покой"], "решать будет палата, долго; деревни видят, что своего суда марка не держит", { otnosheniya: [down("деревни")] }),
    ],
    traces: [],
    dalshe: [],
    source: moved("из Ваделы", 66),
  },
  // ---------- предания и вести ----------
  {
    n: 39, id: "srok_vyshel", name: "Срок вышел", theme: "predaniya", rises: "molva", kind: "predanie",
    where: ["nizhnyaya", "verkhnyaya"], whereNote: "деревни", when: "lyuboy",
    who: [slot("старожил")],
    usl: [u.mir("vest", { text: "старики помнят «обещание»: лес сто лет не тронется; срок вышел" })],
    vyshe: "Молва дошла до Сенешаля, или люди начали собирать возы.",
    vysheUsl: [u.bylo("uznali", { text: "молва дошла до Сенешаля" }), u.derevnya("slovo", { slovo: "собираются уйти", text: "люди начали собирать возы" })],
    intro: "Старики помнят «обещание»: лес сто лет не тронется. Срок вышел.",
    decides: "тот, до кого дошло",
    reshaet: DOSHLO,
    variants: [
      v("Развеять", ["сомнение"], "время и слово", { slovo: "zalog" }),
      v("Подтвердить у лесных", ["любопытство"], "дело «К лесным»", { delo: "k_lesnym" }),
      v("Промолчать", ["покой"], "люди готовы уходить", { otnosheniya: [down("деревни")] }),
    ],
    traces: [],
    dalshe: [],
    source: asIs(51),
  },
  {
    n: 40, id: "sosed_ushyol_perezhdat", name: "Сосед ушёл «переждать»", theme: "predaniya", level: "stol", kind: "vest",
    where: [], outside: "sosed", whereNote: "соседняя марка", when: "zima", kogda: "sezon",
    who: [slot("сосед", { text: "владетель" }), slot("староста соседа")],
    usl: [u.sosed("beda", { text: "сосед ушёл «переждать», оставив марку на старосту" })],
    intro: "Сосед ушёл «переждать», оставив марку на старосту и скрыв, что его нет. Через год палата напишет её выморочной.",
    variants: [
      v("Промолчать", ["выгода", "лукавство"], "соседская марка опустеет, её люди придут к вам", { otlozhen: [{ esli: [], srok: "через год", text: "соседская марка опустеет, её люди придут к вам" }] }),
      v("Написать в палату", ["порядок"], "сосед станет врагом", { otnosheniya: [down("{сосед}")] }),
      v("Помочь старосте держать марку", ["щедрость"], "время и люди; союзник", { otnosheniya: [up("{староста соседа}")], ruki: { kto: "люди марки" } }),
    ],
    traces: [],
    dalshe: [],
    source: asIs(53),
  },

  // ====================== вторая пачка (Ч6, задача И32): карточки 41–143 ======================
  // ---------- лихо — дорога, перевоз, корчма (пачка 6.1) ----------
  {
    n: 41, id: "sveli_koney_u_perevoza", name: "Свели коней у перевоза", theme: "doroga", level: "peresechenie", rises: "stol", kind: "sobytie", tags: ["likho"],
    where: ["perevoz"], when: "lyuboy", whenNote: "в любой месяц, чаще санный путь",
    who: [slot("перевозчик"), slot("десятник"), slot("служилый", { text: "на стороже" }), tolpa("беглые, что ночуют у реки", "prishlye")],
    usl: [likhoOt("воруют")],
    ves: likhoVes("лихие люди"),
    intro: "Ночью у перевоза свели двух коней — перевозчика и служилого. Перевозчик винит беглых, служилые — сонную сторожу. На заставах по лору так и не решили, беглые сводят или сторожа «от безделья».",
    reshaet: roli("перевозчик", "десятник"),
    variants: [
      v("Прогнать беглых от перевоза", ["жёсткость", "порядок"], "перевозчик доволен; беглые уходят — кто за реку, кто к лиху; если сводили свои, лихо не падает", { otnosheniya: [up("{перевозчик}")], otlozhen: [{ esli: [u.bylo("postupok", { rol: "служилый", text: "сводили свои" })], text: "лихо не падает" }] }),
      v("Сыскать по следу с ловчим", ["правда", "любопытство"], "нашли вора — лихо падает", { likho: -1 }),
      v("Заплатить перевозчику за коня", ["забота", "щедрость"], "серебро — трата; вор не найден — лихо растёт слегка", { serebro: -1, likho: 1 }),
      v("Поставить двоих на ночь у перевоза", ["осторожность", "основа"], "люди десятника на месяц", { ruki: { kto: "люди десятника", do: "на месяц" } }),
    ],
    traces: [tr("mesto", "пустое стойло у перевоза"), tr("molva", "в корчме спорят, кто свёл"), tr("ushi", "у служилого свежие деньги", { note: "если сводили свои" })],
    vyshe: "Конь был перевозчика — без коня перевоз стоит.",
    vysheUsl: [u.mesto("rabota", { mesto: "perevoz", net: true, text: "конь был перевозчика — без коня перевоз стоит" })],
    dalshe: [{ text: "нить «деньги» у служилого, если сводил он", nit: "dengi" }, { text: "51 «Лодку перевозчику»", card: "lodku_perevozchiku" }],
    source: moved("с Восьмой заставы", 64),
  },
  {
    n: 42, id: "pesok_vmesto_soli", name: "Песок вместо соли", theme: "doroga", level: "stol", kind: "sobytie", tags: ["likho"],
    where: ["zamok"], whereNote: "ведомость", when: "torg", kogda: "srok",
    who: [slot("ключник"), slot("скупщик", { text: "в ставке" })],
    usl: [u.bylo("postupok", { rol: "ключник", text: "соль на зиму взяли у скупщика без печати" }), likhoOt("шалят")],
    ves: likhoVes("воруют"),
    intro: "Соль на зиму взяли у скупщика без печати. Сверху соль, ниже песок. В Ваделе за такое совет отбирает у купца печать, а в ставке совета нет.",
    variants: [
      v("Ехать в ставку и требовать назад при людях", ["правда", "гордость"], "дело «В ставку»; скупщик вернёт половину или станет врагом", { delo: "v_stavku", otlozhen: [{ esli: [u.chelovek("priznak", { rol: "скупщик", text: "по натуре" })], text: "скупщик вернёт половину или станет врагом", vetvi: [
          vt("вернёт половину", { serebro: 1 }, ["strakh", "pokoy"]),
          vt("станет врагом", { otnosheniya: [down("скупщик")] }, ["gordost+"]),
        ] }] }, { razgovor: "скупщик" }),
      v("Жаловаться воеводе", ["порядок"], "воевода не пускает скупщика на торг — лихо падает; соль не вернут", { likho: -1 }),
      v("Промолчать и докупить", ["покой"], "серебро — трата; скупщик понял, что с марки можно, — лихо растёт", { serebro: -1, likho: 1 }),
      v("Впредь брать соль только с печатью и через своего человека", ["осторожность", "основа"], "соль дороже, зато верная", { faktura: true }),
    ],
    traces: [tr("vedomost", "соли меньше, чем куплено"), tr("doklad", "[ключник:ключник зол|ключница зла]")],
    dalshe: [{ text: "«Соли до весны не хватит»", budet: "Соли до весны не хватит" }],
    source: moved("из Ваделы", 64),
  },
  {
    n: 43, id: "beglyy_prositsya_na_voz", name: "Беглый просится на воз", theme: "doroga", level: "dolzhnostnoe", rises: "stol", kind: "sobytie", tags: ["likho"],
    where: [], outside: "doroga", whereNote: "дорога, обоз марки", when: "sanny_put", kogda: "srok",
    who: [slot("обозник", { text: "старшой обоза марки" }), slot("беглый")],
    usl: [likhoOt("тихо")],
    ves: likhoVes("шалят"),
    intro: "В пути к обозу просится беглый — работать за еду. По обычаю обозников беглых сажают на воз за работу, а на заставе выдают за возчика и берут медяк, как с воза.",
    decides: "старшой",
    reshaet: roli("обозник"),
    variants: [
      v("Взять за работу", ["мягкость"], "лишние руки; кто он — неизвестно", { otlozhen: [{ esli: [u.nit("idyot", { rol: "беглый", nit: "proshloe" })], text: "кто он — неизвестно" }] }),
      v("Взять медяк, как с воза", ["выгода", "лукавство"], "серебро — приход, мелочь; в ставке пойдёт молва", { serebro: 1 }, { derzhit: ["vernost"] }),
      v("Выдать на первой заставе", ["порядок", "страх"], "добрая слава у тех, кто ищет беглых, худая — у беглых", { slava: { v: -1, slovo: "здесь выдают" } }),
      v("Привезти в марку на пустой двор", ["новое", "основа"], "может стать двором, может — лихим", { otlozhen: [{ esli: [u.chelovek("priznak", { rol: "беглый", text: "по натуре" })], text: "может стать двором, может — лихим", vetvi: [vt("станет двором", { dvory: 1 }, ["pokoy", "blizkie"]), vt("станет лихим", { likho: 1 }, ["dengi"])], card: "izba_do_razbora" }] }),
    ],
    traces: [tr("doklad", "лишний человек в обозе", { note: "старшого" })],
    vyshe: "Беглого ищут, или старшой взял медяк за спиной.",
    vysheUsl: [u.nit("derzhatel", { rol: "беглый", nit: "proshloe", text: "беглого ищут" }), u.bylo("kartochka", { card: "beglyy_prositsya_na_voz", n: 2, text: "старшой взял медяк за спиной" })],
    dalshe: [{ text: "нить «прошлое» у пришлого", nit: "proshloe" }, { text: "47 «Изба „до разбора“»", card: "izba_do_razbora" }],
    source: asIs(64),
  },
  {
    n: 44, id: "skupshchik_prosit_mesto_u_perevoza", name: "Скупщик просит место у перевоза", theme: "doroga", level: "stol", kind: "sobytie", tags: ["likho"],
    where: ["perevoz"], when: "mezhen", kogda: "sezon",
    who: [slot("скупщик"), slot("перевозчик"), slot("староста", { text: "нижней деревни" })],
    usl: [likhoOt("шалят")],
    ves: likhoVes("воруют"),
    intro: "Скупщик просит поставить навес у перевоза — брать мёд, шкуры и лесное добро, пока возы ждут лодку. Обещает пошлину с каждого воза.",
    variants: [
      v("Пустить за пошлину", ["выгода"], "серебро — приход каждый торг; без присмотра скупщик даёт лиху сбыт — лихо растёт", { serebro: 1, likho: 1 }),
      v("Пустить, но с весами и при добрых свидетелях", ["порядок", "основа"], "пошлина меньше, лихо не растёт", { faktura: true }),
      v("Не пускать", ["осторожность", "покой"], "торг остаётся в ставке", { faktura: true }),
      v("Отдать место своему — старосте или вдове", ["свои", "забота"], "деревня довольна, скупщик в обиде", { otnosheniya: [up("деревня"), down("{скупщик}")] }),
    ],
    traces: [tr("mesto", "навес у перевоза"), tr("molva", "новый человек в корчме")],
    dalshe: [{ text: "26 «Две книги скупщика», если пустили без присмотра", card: "dve_knigi_skupshchika" }, { text: "гнездо лиха у перевоза", zametka: true }],
    source: moved("из Жердей", 60),
  },
  {
    n: 45, id: "zaimodavets_na_osennem_torge", name: "Заимодавец на осеннем торге", theme: "doroga", level: "peresechenie", rises: "stol", kind: "sobytie", tags: ["likho"],
    sila: { sila: "ratsha", hod: 4, text: "Ратша, ход 4 «Скупить долги»: заимодавец с ним в доле (sily.md, 15.6)" },
    where: [], outside: "stavka", when: "torg", kogda: "srok",
    who: [slot("заимодавец"), slot("староста"), tolpa("должники из деревни", "derevni")],
    // лихо не ниже «шалят» — или карточка выходит открытым лицом хода Ратши 4 «Скупить долги»: ход идёт по повестке силы (И33б)
    usl: [u.khozyaystvo("dolgi", { text: "долги людей марки у прежних кредиторов" }), u.ili(likhoOt("шалят"), u.sila("khod", { sila: "ratsha", hod: 4 }))],
    ves: likhoVes("воруют"),
    intro: "На торгу заимодавец скупает у прежних кредиторов долги людей марки — за дрова, соль, семена. Платит щедро, а держать будет сам.",
    reshaet: roli("староста"),
    variants: [
      v("Выкупить долги первым", ["забота", "щедрость", "основа"], "серебро — большая трата; люди должны марке, а не чужому", { serebro: -2 }),
      v("Запретить людям продавать долги", ["порядок", "жёсткость"], "кредиторы в обиде, долги остаются у прежних", { otnosheniya: [down("кредиторы")] }),
      v("Промолчать", ["покой"], "должники у заимодавца на крючке — лихо растёт", { likho: 1 }),
      v("Узнать, чьи у него деньги", ["любопытство"], "дело «В ставку» или свои уши; след ведёт к Ратше", { delo: "v_stavku", znanie: sled("чьи у него деньги: след ведёт к Ратше", "заимодавец", { naruzhu: true }) }),
    ],
    traces: [tr("molva", "в корчме говорят, что долги «купили»"), tr("doklad", "староста [староста:встревожен|встревожена]")],
    dalshe: [{ text: "нить «долг», ступень «на крючке»", nit: "dolg", step: "на крючке" }, { text: "должник — готовый агент Ратши (sily.md, 15.5)", zametka: true }],
    source: asIs(9, 52),
  },
  {
    n: 46, id: "oblava_v_korchme_a_tam_pusto", name: "Облава в корчме, а там пусто", theme: "doroga", level: "stol", kind: "sobytie", tags: ["likho"],
    where: ["korchma"], when: "lyuboy",
    who: [slot("десятник"), slot("корчмарь"), rol("предупредивший", "тот, кто знал об облаве")],
    usl: [u.seneschal("reshenie", { text: "Сенешаль велел взять в корчме игроков и скупщика" }), u.likho("litso", { text: "кто-то предупредил" }), likhoOt("воруют")],
    ves: likhoVes("лихие люди"),
    intro: "Ночью Сенешаль велел взять в корчме игроков и скупщика. Пришли — пусто, столы вытерты. Кто-то предупредил.",
    variants: [
      v("Допросить корчмаря при людях", ["жёсткость"], "корчмарь молчит, деревня шепчется", { faktura: true }, { razgovor: "корчмарь" }),
      v("Проверить вестью: сказать разным людям разное", ["лукавство", "терпение"], "дело месяца; видно, кто предупреждает", { znanie: sled("видно, кто предупреждает", "предупредивший") }),
      v("Закрыть корчму на месяц", ["порядок", "жёсткость"], "лихо падает ненадолго; люди без пива и без вестей, корчмарь — враг", { otnosheniya: [down("{корчмарь}")], likho: -1 }),
      v("Отступиться", ["покой"], "лихо знает, что у него свой человек в замке, — лихо растёт", { likho: 1 }),
    ],
    traces: [tr("doklad", "[десятник:десятник уверен|десятница уверена], что предупредил писарь", { note: "с пристрастием — «чернит»" })],
    dalshe: [{ text: "нить «соглядатай» у того, кто предупредил: «Знается с лихими людьми» работает в обе стороны", nit: "soglyadatay" }],
    source: byDoc("по likho.md, 10"),
  },
  {
    n: 47, id: "izba_do_razbora", name: "Изба «до разбора»", theme: "doroga", level: "dolzhnostnoe", rises: "stol", kind: "sobytie", tags: ["likho"],
    where: ["derevnya"], when: "ledokhod", kogda: "sezon", whenNote: "после зимы",
    who: [slot("пришлый", { text: "с семьёй" }), slot("староста")],
    usl: [u.dvor("pust", { text: "изба ушедшего двора" }), likhoOt("шалят")],
    ves: likhoVes("воруют"),
    intro: "В избу ушедшего двора без спроса [пришлый:сел пришлый|села пришлая] с семьёй — «до разбора». Работает, но кто [пришлый:он|она], никто не знает.",
    decides: "староста",
    reshaet: roli("староста"),
    variants: [
      v("Оставить на льготу и записать двором", ["мягкость", "основа"], "плюс двор; если [пришлый:он лихой|она лихая] — гнездо лиха", { dvory: 1, otlozhen: [{ esli: [naNiti("пришлый", "proshloe", undefined, "лихой")], text: "гнездо лиха" }] }),
      v("Выгнать", ["порядок", "страх"], "изба пустует, слава строгая", { slava: { v: -1, slovo: "здесь строго" } }),
      v("Оставить на пробу до осени", ["терпение", "осторожность"], "через сезон видно, [пришлый:чей он|чья она]", { otlozhen: [{ esli: [], srok: "через сезон", text: "видно, [пришлый:чей он|чья она]" }] }),
      v("Расспросить ловчего и корчмаря", ["любопытство"], "видно, ходят ли к [пришлый:нему|ней] по ночам", { znanie: sled("видно, ходят ли к [пришлый:нему|ней] по ночам", "пришлый") }),
    ],
    traces: [tr("mesto", "дым над брошенной избой"), tr("ushi", "ночные гости")],
    vyshe: "У пришлого чужие кони, или его ищут.",
    vysheUsl: [u.chelovek("dostatok", { rol: "пришлый", text: "у пришлого чужие кони" }), u.nit("derzhatel", { rol: "пришлый", nit: "proshloe", text: "его ищут" })],
    dalshe: [{ text: "нить «свой двор»", nit: "svoy_dvor" }, { text: "или нить «прошлое»", nit: "proshloe" }, { text: "гнездо лиха (likho.md, 4)", zametka: true }],
    source: moved("из Гарей, за Холодной", 23),
  },
  {
    n: 48, id: "dolya", name: "Доля", theme: "doroga", level: "stol", kind: "sobytie", tags: ["likho"],
    sila: { sila: "ratsha", hod: 11, text: "бывает подстроена Ратшей — ход 11 «Ловушка с долей» (sily.md, 15.6)" },
    where: ["lyuboe"], when: "torg", kogda: "srok", whenNote: "перед податью",
    who: [slot("вожак", { text: "лицо лиха" }), slot("скупщик", { text: "или" })],
    usl: [u.likho("litso", { rol: "вожак" }), likhoOt("воруют")],
    ves: likhoVes("лихие люди"),
    intro: "Перед податью лицо лиха приходит с глазу на глаз: «Не мешай нам на дороге — и к торгу у тебя будет серебро».",
    variants: [
      v("Взять долю", ["выгода", "лукавство"], "серебро — приход; круто против души Сенешаля — тягота; это его тайна; гнездо под крышей", { serebro: 1, tyagota: true, tayna: { id: "dolya_u_likha" } }, { derzhit: ["strakh"] }),
      v("Отказать и молчать", ["покой"], "лицо лиха знает, что Сенешаль знает", { faktura: true }),
      v("Отказать и взять его", ["жёсткость", "правда"], "облава; если это была ловушка Ратши, она лопнула; лихо падает", { likho: -1 }),
      v("Сделать вид, что согласен, и выследить", ["лукавство", "смелость"], "улика на того, кто стоит за ним; сорвётся — донос уйдёт первым", { otlozhen: [{ esli: [u.mir("sluchay")], text: "сорвётся — донос уйдёт первым", vetvi: [vt("не сорвалось", null), vt("сорвётся — донос уйдёт первым", { shkala: [shk("podozrenie", 1)] })] }], znanie: sled("улика на того, кто стоит за ним", "вожак", { naruzhu: true }) }, { derzhit: ["strakh"] }),
    ],
    traces: [tr("vedomost", "если взял — серебро в казне без строки", { note: "видит «Глаз-алмаз»" }), tr("molva", "лицо лиха может проговориться", { poTekstu: true })],
    dalshe: [{ text: "расплата по тому, кто узнал (likho.md, 8)", zametka: true }],
    source: byDoc("по likho.md, 8 и 10"),
  },
  {
    n: 49, id: "vozhak_u_ostrozhka", name: "Вожак у острожка", theme: "doroga", level: "stol", kind: "sobytie", tags: ["likho"],
    sila: { sila: "ratsha", hod: 5, text: "вожак бывает Ратшин — ход 5 «Кормить лихо» (sily.md, 15.6); взятый в артель, он — его глаза в марке" },
    where: [], outside: "stavka", whereNote: "ставка, острожек на росстани", when: "torg", kogda: "sezon", whenNote: "осень",
    who: [slot("вожак", { text: "ватаги бывалых" }), slot("десятник")],
    usl: [likhoOt("шалят")],
    ves: likhoVes("воруют"),
    intro: "К острожку на росстани приходит вожак с людьми при оружии: просит взять их артелью на зиму стеречь кромку. Говорят, кое-кто из них шалил на дороге.",
    variants: [
      v("Взять по ряду, как у Крайнего", ["порядок", "основа"], "серебро — трата; кромка крепче, лучшие при деле — лихо падает", { serebro: -1, likho: -1, ukrytie: { derevnya: "derevnya", v: 1 } }),
      v("Взять без ряда, за долю в головных", ["выгода", "вольность"], "дешевле, но артель своевольная", { ukrytie: { derevnya: "derevnya", v: 1 } }),
      v("Отказать", ["осторожность"], "ватага уходит на дорогу — лихо растёт", { likho: 1 }),
      v("Взять одного вожака в служилые", ["смелость", "честолюбие"], "остальные без вожака — кто уйдёт, кто сядет двором", { otlozhen: [{ esli: [u.mir("sluchay")], text: "остальные без вожака — кто уйдёт, кто сядет двором", vetvi: [vt("уйдут", null), vt("кто-то сядет двором", { dvory: 1 })] }] }),
    ],
    traces: [tr("molva", "новые люди в корчме"), tr("vedomost", "голов в книге головных больше")],
    dalshe: [{ text: "«Артель ушла до ледохода» — по ряду ушедшему ни платы, пеня 5 монет", budet: "Артель ушла до ледохода" }],
    source: moved("с Крайнего", 75, 76, 77),
  },
  {
    n: 50, id: "pripiska", name: "Приписка", theme: "doroga", level: "stol", kind: "sobytie", tags: ["likho"],
    sila: { sila: "svetlost", opora: "schyot_dvorov", text: "палата — опора «Счёт дворов на месте» (sily.md, 14.8)" },
    where: ["zamok"], when: "sanny_put", kogda: "srok", whenNote: "третий год, перед счётом дворов",
    who: [slot("писарь"), slot("староста")],
    usl: [u.vremya("god", { n: 3 }), u.ispytanie("uslovie", { slovo: "дворы", net: true, text: "по книге не хватает пяти дворов" }), likhoOt("тихо")],
    ves: likhoVes("шалят"),
    intro: "Перед счётом дворов писарь говорит тихо: «По книге не хватает пяти дворов. Можно записать бани и выселки — так делали». О Заломах ходит такой слух: «считали и бани».",
    variants: [
      v(
        "Приписать", ["лукавство", "выгода"], "по книге испытание сходится; тайна Сенешаля; ревизор найдёт — пеня и опала",
        { tayna: { id: "lozh_v_otpiske", znaet: ["писарь"] }, otlozhen: [{ esli: [u.sila("vskrylos", { sila: "svetlost", text: "ревизор найдёт приписку" })], text: "пеня и опала", card: "schyot_dvorov_na_meste" }] }, { derzhit: ["strakh"] },
      ),
      v("Счесть честно", ["правда"], "дворов не хватает, приговор строже, тайны нет", { faktura: true }),
      v("Срочно посадить пришлых на пустые дворы", ["смелость", "основа"], "люди без отбора — лихо, избы «до разбора»", { likho: 1, otlozhen: [{ esli: [], text: "избы «до разбора»", card: "izba_do_razbora" }] }),
      v("Ехать в ставку и просить отсрочки счёта", ["порядок", "терпение"], "дело «В ставку»; палата присматривается", { delo: "v_stavku", shkala: [shk("podozrenie", 1)] }),
    ],
    traces: [tr("ushi", "писарь по ночам переписывает листы")],
    dalshe: [{ text: "ход палаты «Ревизор» (sily.md, 14.5)", card: "revizor" }, { text: "избы «до разбора» — 47 «Изба „до разбора“»", card: "izba_do_razbora" }],
    source: asIs(55),
  },
  // ---------- дорога, перевоз и торг (пачка 6.1) ----------
  {
    n: 51, id: "lodku_perevozchiku", name: "Лодку перевозчику", theme: "doroga", level: "dolzhnostnoe", rises: "stol", kind: "sobytie",
    where: ["perevoz"], when: "ledokhod", kogda: "srok",
    who: [slot("перевозчик"), slot("ключник")],
    usl: [u.mesto("stupen", { mesto: "perevoz", text: "лёд сошёл, а лодка у перевозчика течёт" })],
    intro: "Лёд сошёл, а лодка у перевозчика течёт. Он просит новую и соли. По лору воевода советует преемнику: перевозчику — соли и раз в три года лодку; уйдёт перевозчик — уйдут и люди.",
    reshaet: roli("ключник"),
    variants: [
      v("Дать лодку и соль", ["забота", "щедрость", "основа"], "серебро — трата; перевоз держится", { serebro: -1 }),
      v("Велеть чинить старую", ["порядок", "выгода"], "дешевле; перевозчик ворчит", { otnosheniya: [down("{перевозчик}")] }),
      v("Отказать", ["жёсткость"], "у перевозчика нить «уйти»", { nit: { nit: "uyti" } }),
      v("Отдать перевоз нижней деревне миром", ["мир", "свои"], "староста при перевозе, перевозчик в обиде", { otnosheniya: [down("{перевозчик}")] }),
    ],
    traces: [tr("mesto", "возы ждут на берегу"), tr("molva", "перевозчик ругается в корчме")],
    vyshe: "Перевозчик сказал, что уйдёт.",
    vysheUsl: [u.nit("idyot", { rol: "перевозчик", nit: "uyti", text: "перевозчик сказал, что уйдёт" })],
    dalshe: [{ text: "нить «уйти» у перевозчика", nit: "uyti" }, { text: "без перевоза нижняя деревня «ворчит»", zametka: true }],
    source: asIs(49),
  },
  {
    n: 52, id: "polmedyaka_na_storozhu", name: "Полмедяка на сторожу", theme: "doroga", level: "stol", kind: "epizod", delo: "v_vadelu",
    where: [], outside: "doroga", when: "sanny_put", kogda: "srok",
    who: [slot("обозник", { text: "старшой обоза марки" }), rol("управитель заставы", "управитель заставы")],
    usl: [],
    intro: "На заставе берут сверх указа «полмедяка на сторожу», а сдачи не дают — одиночный воз платит целый медяк. Грамоты на мыто никто не читал: управитель кажет печать.",
    variants: [
      v("Заплатить и ехать", ["покой"], "серебро — трата, мелочь", { serebro: -1 }),
      v("Требовать грамоту", ["правда", "гордость"], "обоз держат полдня", { faktura: true }, { razgovor: "управитель заставы" }),
      v("Спрятать возы от счёта: «двенадцать подъезжают десятью»", ["лукавство"], "сберегли мелочь, поймают — пеня", { otlozhen: [{ esli: [u.bylo("uznali")], text: "поймают — пеня", pole: { serebro: -1 } }] }, { derzhit: ["strakh"] }),
      v("Пойти в обход по льду", ["смелость", "выгода"], "без мыта, но по лору обозник так и утонул с чужим возом", { otlozhen: [{ esli: [u.mir("sluchay")], text: "по лору обозник так и утонул с чужим возом", vetvi: [vt("прошли по льду", null), vc("обозник утонул с чужим возом", "utonul_v_obkhod")], card: "utonul_v_obkhod" }] }),
    ],
    traces: [tr("doklad", "доклад старшого с пристрастием")],
    dalshe: [{ text: "29 «Утонул в обход»", card: "utonul_v_obkhod" }, { text: "соседи по Талице зовут в общее челобитье о мыте (№ 51)", zametka: true }],
    source: asIs(64, 66),
  },
  {
    n: 53, id: "svoy_oboz_za_solyu", name: "Свой обоз за солью", theme: "doroga", level: "stol", kind: "sobytie",
    where: ["zamok"], when: "sanny_put", kogda: "srok",
    who: [slot("ключник"), slot("обозник"), slot("десятник")],
    usl: [],
    intro: "Соль в ставке на треть дороже ваделинской, к весне — до монеты за пуд. Ключник предлагает снарядить свой обоз в Ваделу по санному пути и заодно продать мёд и шкуры. Обоз — дюжина возов, люди и кони на месяц, двое бывалых.",
    variants: [
      v("Снарядить свой обоз", ["выгода", "основа"], "соль дешевле, мёд дороже; люди и кони на месяц из зимней марки, в пути зверь", { ruki: { kto: "люди и кони", do: "на месяц" }, otlozhen: [{ esli: [u.mir("sluchay")], text: "в пути зверь", vetvi: [vt("дошли без зверя", null), vc("в пути зверь", "nochnoy_krug")], card: "nochnoy_krug" }] }),
      v("Пристать к ставскому обозу", ["осторожность", "мир"], "людей меньше, но доля мала и ждать", { ruki: { kto: "люди при ставском обозе" } }),
      v("Купить в ставке", ["покой"], "серебро — трата", { serebro: -1 }),
      v("Взять соль в долг до торга", ["выгода"], "жетон «долг к торгу» на дорожке", { zheton: "долг к торгу" }),
    ],
    traces: [tr("mesto", "рук в деревне меньше, пока обоз в пути")],
    dalshe: [{ text: "эпизоды пути — 52 «Полмедяка на сторожу»", card: "polmedyaka_na_storozhu" }, { text: "55 «Ночной круг»", card: "nochnoy_krug" }],
    source: { ...asIs(), po: "kraya/trakt.md, «Обозы ставки»" },
  },
  {
    n: 54, id: "myod_po_svoey_tsene", name: "Мёд по своей цене", theme: "doroga", level: "stol", kind: "sobytie",
    where: [], outside: "stavka", when: "torg", kogda: "srok",
    who: [slot("скупщик"), slot("заимодавец", { text: "или" }), slot("ключник")],
    usl: [u.khozyaystvo("dobro", { text: "горький мёд марки к торгу" })],
    intro: "Горький мёд марки скупщики пишут по своей цене — две монеты за пуд вместо трёх. Везти дальше некому и не на чем, а подать — к сроку.",
    variants: [
      v("Продать как есть", ["покой"], "серебра меньше", { myod: "skupshchik" }),
      v("Придержать до санного пути и везти с обозом в Ваделу", ["терпение", "выгода"], "серебра больше, но жетон подати под угрозой", { myod: "vadela" }),
      v("Отдать мёдом в рост заимодавцу по его цене", ["мир"], "долг закрыт, хоть и дешевле", { myod: "rost" }),
      v("Везти вместе с соседями по Талице — союз возит мёд в Ваделу сам", ["новое", "свои"], "доверие соседей растёт, доля — им", { doverie: 1, myod: "sosedi" }),
      v("Отказать скупщику — мёд ждёт сборщицу", ["прямота"], "серебра нет, мёд уйдёт в подать по цене уплаты", { myod: "zhdyot" }),
    ],
    traces: [tr("vedomost", "цена в книге ключника ниже, чем на торгу")],
    dalshe: [{ text: "нить «деньги» у писаря, если сговор с мёдом идёт мимо Сенешаля («Один месяц»)", nit: "dengi" }],
    source: asIs(9, 52),
  },
  {
    n: 55, id: "nochnoy_krug", name: "Ночной круг", theme: "doroga", level: "stol", kind: "epizod", delo: "v_vadelu",
    where: [], outside: "doroga", when: "zima", kogda: "srok",
    who: [slot("обозник", { text: "старшой" }), slot("бывалый"), slot("служилый")],
    usl: [u.kromka("zver", { text: "ночью в круг саней зашёл зверь" })],
    povod: "Эпизод дела «В Ваделу» или обоза марки",
    intro: "Ночью в круг саней зашёл зверь, конь рвётся с привязи. По обычаю обозников держат огонь и рогатину, а не коней, и за конём в темноту не бегают.",
    variants: [
      v("Держать круг", ["порядок", "осторожность"], "коня может не стать, люди целы", { otlozhen: [{ esli: [u.mir("sluchay")], text: "коня может не стать, люди целы", vetvi: [vt("конь цел", null), vt("коня не стало", { dostatok: { kto: "хозяин коня", v: -1, peshiy: true } })] }] }),
      v("Бежать за конём", ["смелость", "вспыльчивость"], "конь цел — или человек порван", { otlozhen: [{ esli: [u.mir("sluchay")], text: "конь цел — или человек порван", vetvi: [vt("конь цел", null), vt("человек порван", { zdorovye: { kto: "тот, кто бежал за конём", chto: "ranen", trait: "staraya_rana", izredka: "pogib" } })] }] }),
      v("Разжечь второй костёр", ["новое", "страх"], "зверь отходит, дров до утра не хватит", { faktura: true }),
      v("Сенешаль встаёт с рогатиной сам", ["гордость", "смелость"], "люди видят старую выучку (koncept-3.md, 13.3)", { faktura: true }),
    ],
    traces: [tr("molva", "в корчме расскажут, если Сенешаль стоял сам")],
    dalshe: [{ text: "головы переродков — к острожку, головные", zametka: true }],
    source: { ...asIs(74), po: "kraya/trakt.md, «Обозы ставки»" },
  },
  {
    n: 56, id: "gostinyy_dvor_u_perevoza", name: "Гостиный двор у перевоза", theme: "doroga", level: "stol", kind: "sobytie",
    where: ["korchma", "perevoz"], when: "mezhen", kogda: "sezon",
    who: [slot("корчмарь"), slot("староста", { text: "нижней деревни" })],
    usl: [u.mesto("est", { mesto: "korchma" })],
    intro: "Корчмарь хочет при перевозе гостиный двор: возы ночуют, вести идут, марке пошлина. Просит лес с делянки и льготу на два года.",
    variants: [
      v("Дать лес и льготу", ["новое", "выгода"], "место «корчма» поднимается, проезжих больше — добрая слава места; без присмотра корчма растит лихо", { likho: 1, mesto: { mesto: "korchma", v: 1 }, slava: { v: 1, storona: "prinimayut" } }),
      v("Дать, но под присмотром десятника", ["порядок", "основа"], "лихо не растёт; корчмарь в обиде на надзор", { ramka: { nadzor: { kto: "десятник", za: "корчмарь" } }, otnosheniya: [down("{корчмарь}")], mesto: { mesto: "korchma", v: 1 } }),
      v("Отказать", ["обычай", "покой"], "староста [староста:доволен|довольна]: чужих меньше", { otnosheniya: [up("{староста}")] }),
      v("Строить на казну и сдать корчмарю", ["выгода", "основа"], "серебро — большая трата; доход марке, корчмарь — в найме", { serebro: -2, mesto: { mesto: "korchma", v: 1 } }),
    ],
    traces: [tr("mesto", "проезжие в нижней деревне")],
    dalshe: [
      { text: "44 «Скупщик просит место у перевоза»", card: "skupshchik_prosit_mesto_u_perevoza" },
      { text: "корчма без присмотра растит лихо (likho.md, 3)", zametka: true },
    ],
    source: moved("из Бродов", 9, 33),
  },
  {
    n: 57, id: "voda_pribyla", name: "Вода прибыла", theme: "doroga", level: "stol", kind: "sobytie",
    where: ["perevoz"], when: "ledokhod", kogda: "srok",
    who: [slot("перевозчик"), slot("десятник"), slot("староста")],
    usl: [u.mir("pogoda", { text: "половодье: брода нет, перевоз один" }), u.zheton("lezhit", { zheton: "люди к смотру" })],
    intro: "По ледоходу вода поднялась, брода нет. Перевоз один. Служилым надо на тот берег к смотру, деревне — сеять за рекой.",
    variants: [
      v("Сначала служилых к смотру", ["порядок"], "сев опаздывает", { ruki: { kto: "деревня", do: "пока служилых везут к смотру" } }),
      v("Сначала сев", ["забота", "основа"], "к смотру опоздали — грозит недоимка", { zhetonHod: { zheton: "люди к смотру", chto: "ugroza" } }),
      v("Вязать плоты", ["новое", "смелость"], "руки на день, плот может перевернуться", { ruki: { kto: "руки", do: "на день" }, otlozhen: [{ esli: [u.mir("sluchay")], text: "плот может перевернуться", vetvi: [vt("плоты дошли", null), vt("плот перевернулся", { zdorovye: { kto: "люди на плоту", chto: "slyog", izredka: "pogib" } })] }] }),
      v("Ждать, пока спадёт", ["покой", "терпение"], "опоздали понемногу всюду", { zhetonHod: { zheton: "люди к смотру", chto: "ugroza" }, ruki: { kto: "деревня" } }),
    ],
    traces: [tr("mesto", "возы на берегу")],
    dalshe: [{ text: "ход палаты «Смотр по ледоходу» (sily.md, 14.5)", card: "smotr_po_ledokhodu" }],
    source: { ...moved("из Бродов"), po: "в половодье брода нет (kraya/virta.md, «Броды»)" },
  },
  {
    n: 58, id: "chuzhoe_pismo_v_sumke", name: "Чужое письмо в сумке", theme: "doroga", level: "stol", kind: "sobytie",
    sila: { sila: "lyubaya", text: "любая — так пишут соглядатаи (sily.md, раздел 5)" },
    where: ["zamok"], when: "sanny_put", kogda: "srok",
    who: [slot("обозник")],
    usl: [u.nit("idyot", { nit: "soglyadatay", text: "в марке кто-то пишет на сторону" })],
    intro: "Обозник привёз в замок письмо за медяк, а в сумке у него лежит ещё одно, без имени, «тоже в вашу марку». По лору частные письма отдают встречному обозу за медяк.",
    variants: [
      v("Вскрыть", ["лукавство", "любопытство"], "видно, кто пишет и кому; против души Сенешаля — тягота", { tyagota: true, znanie: sled("видно, кто пишет и кому") }),
      v("Отдать, кому писано", ["правда", "прямота"], "Сенешаль ничего не знает", { faktura: true }),
      v("Отдать и приставить свои уши", ["терпение", "любопытство"], "видно, кто получил и что сделал", { znanie: sled("видно, кто получил и что сделал", undefined, { kanal: "ushi" }) }),
      v("Велеть обозникам впредь носить всё через замок", ["порядок"], "обозники в обиде, соглядатай ищет другой путь", { otnosheniya: [down("обозники")] }),
    ],
    traces: [tr("ushi", "тот, кому писано, ходит сам не свой")],
    dalshe: [{ text: "нить «соглядатай», ступень «пишет»", nit: "soglyadatay", step: "пишет" }, { text: "проверка вестью", zametka: true }],
    source: { ...asIs(), po: "kraya/trakt.md; niti.md, 3.4" },
  },
  // ---------- совет и пересечения в должностях (пачка 6.2) ----------
  {
    n: 59, id: "tyn_v_pokos", name: "Тын в покос", theme: "sovet", level: "peresechenie", rises: "stol", kind: "sobytie", tags: ["zapasy"],
    where: ["kromka", "pokosy"], when: "mezhen", kogda: "srok",
    who: [slot("десятник"), slot("староста", { text: "верхней деревни" })],
    usl: [u.kromka("ukrytie", { mesto: "verkhnyaya", text: "тын у опушки просел на два пролёта" })],
    intro: "Тын у опушки просел на два пролёта. Десятник просит у старосты десять мужиков на три дня. Староста отвечает: «Сено не ждёт, а тын двадцать лет стоял — и ещё постоит». На засеке у Белой балки было так же: вал осыпался на сорок шагов, а чинить некому — все на покосах или в дозоре.",
    reshaet: roli("десятник", "староста"),
    variants: [
      v("Десятник берёт людей силой", ["порядок", "жёсткость"], "тын цел, сена впритык; деревня ворчит на замок", { seno: "сена впритык", otnosheniya: [down("деревня")], rabota: { chto: "тын", sdelana: "da" } }),
      v("Староста людей не даёт", ["свои"], "сено есть, дыры в тыну до осени — угроза кромке растёт", { seno: "сено есть", rabota: { chto: "тын", sdelana: "net" }, ukrytie: { derevnya: "verkhnyaya", v: -1 } }),
      v("Сговориться: мужики чинят вечерами, служилые днём помогают косить", ["мир"], "и тын, и покос идут вполсилы; десятник помнит услугу", { otnosheniya: [upK("{десятник}", "староста")], rabota: { chto: "тын", sdelana: "napolovinu" } }),
      v("Нанять бывалых из ставки", ["основа"], "серебро — трата; деревня косит, тын чинят чужие руки", { serebro: -1, rabota: { chto: "тын", sdelana: "da" } }),
    ],
    traces: [tr("mesto", "дыра в тыну видна с выпаса"), tr("ushi", "староста с десятником не здороваются")],
    vyshe: "Не сошлись до собрания совета, или в дыру прошёл зверь.",
    vysheUsl: [u.bylo("ne_soshlis", { text: "не сошлись до собрания совета" }), u.kromka("zver", { text: "в дыру прошёл зверь" })],
    dalshe: [
      { text: "17 «Стая идёт на деревню», если тын стоит в дырах", card: "staya_idyot_na_derevnyu" },
      { text: "«Зверь через гнилой тын» (нить «недосмотр»)", nit: "nedosmotr", budet: "Зверь через гнилой тын" },
    ],
    source: moved("с Белой балки", 32),
  },
  {
    n: 60, id: "seno_za_golovy", name: "Сено за головы", theme: "sovet", level: "peresechenie", kind: "sobytie", tags: ["zapasy"],
    where: ["kromka", "zamok"], when: "zima", kogda: "sezon",
    poPore: [{ slot: "до срока", pory: { zima: "до ледохода", sanny_put: "до ледохода" }, inache: "до травы" }], vstavki: ["до срока"],
    who: [slot("ловчий"), slot("ключник")],
    usl: [u.khozyaystvo("seno", { slovo: "впритык", text: "сена в замковом стоге до ледохода впритык" })],
    intro: "Головные казна платит не деньгами, а сеном. [ловчий:Ловчий получил|Ловчая получила] на острожке воз сена за трёх волков и хочет продать его деревне. Ключник против: ловчий на жалованье владения, значит, и головы владения, и сено — в замковый стог, его {до срока} впритык. По лору это сено и так ходит по кругу: ловчий продаёт селу, село — острожку на коней, и все бранят казну.",
    reshaet: roli("ловчий", "ключник"),
    variants: [
      v("Сено в замковый стог", ["порядок", "основа"], "сена хватает; ловчий в обиде и ходит на зверя без охоты", { seno: "сена хватает", otnosheniya: [down("{ловчий}")] }),
      v("Сено ловчему", ["свои"], "[ловчий:ловчий доволен|ловчая довольна], у ключника «впритык»", { otnosheniya: [up("{ловчий}")] }),
      v("Пополам", ["мир"], "ворчат оба", { otnosheniya: [down("{ловчий}"), down("{ключник}")] }),
      v("Продать сено острожку самим", ["выгода"], "серебро — приход; в обиде и ловчий, и ключник", { serebro: 1, otnosheniya: [down("{ловчий}"), down("{ключник}")] }),
    ],
    traces: [tr("mesto", "лишний стог у избы ловчего"), tr("vedomost", "головное сено ловчего в замковый стог не легло, а в книге у ключника сена «впритык»")],
    dalshe: [{ text: "нить «тихий саботаж» у ловчего, если сено отняли при людях", nit: "sabotazh" }, { text: "15 «Чья голова»", card: "chya_golova" }],
    source: asIs(74, 76),
  },
  {
    n: 61, id: "kniga_protiv_zakroma", name: "Книга против закрома", theme: "sovet", level: "peresechenie", rises: "stol", kind: "sobytie", tags: ["zapasy"],
    sila: { sila: "svetlost", hod: 1, text: "палата — если у писаря спит черта «Пишет в палату», недостача уходит в палату (sily.md, 5; ход 1 «Книга против дела»)" },
    where: ["zamok"], whereNote: "замок, кладовые", when: "zhatva", kogda: "sezon", whenNote: "после жатвы",
    who: [slot("писарь"), slot("ключник"), rol("помощник", "помощники обоих")],
    usl: [u.khozyaystvo("nedostacha", { text: "по книге ржи на тридцать пудов больше, чем в закромах" })],
    intro: "По книге писаря ржи в закромах на тридцать пудов больше, чем [ключник:намерил ключник|намерила ключница]. Писарь говорит: [ключник:ключник недосмотрел или кому-то отсыпал|ключница недосмотрела или кому-то отсыпала]. Ключник: писарь пишет с чужих слов и считает мешки, которых не [писарь:видел|видела]. На Колыбельской заставе недостача в книге вышла от подручного писца, который по ночам «пересчитывал» добро у возов.",
    reshaet: roli("писарь", "ключник"),
    variants: [
      v(
        "Перемерить при добрых свидетелях", ["порядок", "правда"], "дело «Книги и счёт»; кто ошибся — в обиде; если крали — вор найден, лихо падает",
        { likho: -1, delo: "knigi_i_schyot", otlozhen: [{ esli: [u.nit("idyot", { rol: "помощник", nit: "dengi", text: "если крали" })], text: "вор найден, лихо падает; кто ошибся — в обиде" }] },
      ),
      v("Поверить книге", ["порядок"], "недостачу пишут [ключник:на ключника, он|на ключницу, она] в обиде", { otnosheniya: [down("{ключник}")] }),
      v("Поверить ключнику", ["свои"], "писарь в обиде: книгу не уважают", { otnosheniya: [down("{писарь}")] }),
      v("Списать на мышей и сырость", ["покой", "мир"], "если крали, крадут дальше — лихо растёт слегка", { likho: 1, spryatannoe: { kto: "ключник", chto: "spisano" }, otlozhen: [{ esli: [u.nit("idyot", { rol: "помощник", nit: "dengi", text: "если крали" })], text: "крадут дальше — лихо растёт слегка" }] }),
    ],
    traces: [tr("vedomost", "ведомость не сходится"), tr("ushi", "помощник выносит мешок по ночам", { note: "если крадёт он" })],
    vyshe: "Недостача больше десятой доли, или к подати не хватит.",
    vysheUsl: [u.khozyaystvo("nedostacha", { text: "недостача больше десятой доли" }), u.khozyaystvo("nuzhda_pered_podatyu", { text: "к подати не хватит" })],
    dalshe: [{ text: "нить «деньги» у того, кто взял", nit: "dengi" }, { text: "нить «недосмотр» у ключника, если правда мыши", nit: "nedosmotr" }],
    source: moved("с Колыбельской заставы", 45),
  },
  {
    n: 62, id: "sbor_na_poryadok", name: "Сбор «на порядок»", theme: "sovet", level: "dolzhnostnoe", rises: "stol", kind: "sobytie",
    where: ["nizhnyaya"], when: "lyuboy",
    who: [slot("староста"), slot("писарь"), slot("сторож", { text: "старостин родич" })],
    usl: [u.bylo("postupok", { rol: "староста", text: "завёл с каждого двора по медяку «на порядок»; сторожем стал его племянник" })],
    intro: "Староста [староста:завёл|завела] с каждого двора по медяку «на порядок» — сторожить выгон по ночам. Писарь [писарь:узнал|узнала] от мужиков: в книгах такого сбора нет, а сторожем стал старостин племянник. В Ракитном было так же: медяк «на порядок», и новым пастухом стал старостин племянник.",
    reshaet: roli("писарь"),
    variants: [
      v("Вписать сбор в книгу: медяки — владению, сторожу — жалованье", ["порядок", "основа"], "сбор под счётом; староста в обиде: «моё дело»", { otnosheniya: [down("{староста}")] }),
      v("Отменить и вернуть медяки при людях", ["правда"], "деревня довольна, староста [староста:опозорен|опозорена]", { otnosheniya: [up("деревня"), down("{староста}")] }),
      v("Выбрать сторожа на сходе", ["мир", "обычай"], "племянник останется, если выберут", { otlozhen: [{ esli: [u.derevnya("skhod")], text: "племянник останется, если выберут" }] }),
      v("Промолчать за долю", ["выгода", "лукавство"], "писарь и староста повязаны; лихо растёт слегка", { likho: 1 }, { derzhit: ["vernost"] }),
    ],
    traces: [tr("molva", "мужики ворчат про медяк"), tr("mesto", "у выгона новый сторож")],
    vyshe: "Дошла жалоба двора, или писарь доложил.",
    vysheUsl: [u.bylo("uznali", { text: "дошла жалоба двора" }), u.bylo("postupok", { rol: "писарь", text: "доложил" })],
    dalshe: [
      { text: "нить «родню пристроить» у старосты, ступень «пристроил»", nit: "rodnya", step: "пристроил" },
      { text: "нить «посулы» у писаря, если взял долю", nit: "posuly" },
    ],
    source: moved("из Ракитного", 20),
  },
  {
    n: 63, id: "sena_sluzhilym_ne_dam", name: "Сена служилым не дам", theme: "sovet", level: "peresechenie", rises: "stol", kind: "sobytie", tags: ["zapasy"],
    where: ["derevnya"], whereNote: "деревня обиженного старосты", when: "ledokhod", kogda: "sezon", whenNote: "ледоход — сев",
    who: [slot("староста"), slot("десятник"), slot("служилый")],
    usl: [
      u.vremya("mesyatsy", { mesyatsy: ["ledokhod", "sev"] }),
      u.otnosheniya("obida", { rol: "староста", k: "десятник", text: "тот хотел забрать его мерина к смотру, или другая" }),
      u.bylo("kartochka", { card: "seno_do_travy", varianty: [2, 3, 4], text: "178 «Сена до травы не хватит» решено так, что служилым сена не досталось" }),
    ],
    povod: "У старосты обида на десятника — тот хотел забрать его мерина к смотру, или другая, — а служилым сена не досталось: замок занял у деревни, выгнал коней до срока или кормит соломой. Сборщик карточку не тянет: её кладёт слой хозяйства — следом за 178. Нет обиды — нет и карточки.",
    intro: "Служилым до травы нечем кормить коней. Десятник просит сена у деревни, а староста отказывает: «Мерина у меня хотели взять — пусть теперь своих коней кормят сами». Служилые грозятся взять «по нужде». На суде о липняжском покосе сотник воеводы говорил так же: острожки — та же казна.",
    reshaet: roli("староста", "десятник"),
    variants: [
      v("Велеть старосте дать сено в долг до травы", ["порядок"], "кони сыты; староста помнит, что [староста:его|её] обидели дважды", { otnosheniya: [downK("{староста}", "десятник")] }),
      v("Дать сено из замкового стога", ["забота"], "в замке сена впритык", { seno: "в замке сена впритык" }),
      v("Пусть служилые берут сами", ["жёсткость"], "сено взято, двор жалуется, и встаёт вопрос, кто судит служилых — десятник или староста", { seno: "сено взято" }),
      v("Помирить с глазу на глаз: десятник признаёт, что мерина трогать не следовало", ["мир", "терпение"], "сено будет, [десятник:десятник уязвлён|десятница уязвлена]", { seno: "сено будет", otnosheniya: [down("{десятник}")] }, { razgovor: "десятник" }),
    ],
    traces: [tr("mesto", "тощие кони у служилых"), tr("molva", "староста в корчме поминает мерина")],
    vyshe: "Служилые взяли сено сами, или конь пал перед смотром.",
    vysheUsl: [u.bylo("postupok", { rol: "служилый", text: "служилые взяли сено сами" }), u.bylo("sobytie", { text: "конь пал перед смотром" })],
    dalshe: [{ text: "нить «месть» у старосты, если обида копится", nit: "mest" }, { text: "кто кого судит — в рамку (koncept-3.md, 11.4)", zametka: true }],
    source: { ...moved("с Липнягов", 50), po: "по «Одному месяцу на бумаге»" },
  },
  {
    n: 64, id: "komu_kromka", name: "Кому кромка", theme: "sovet", level: "peresechenie", rises: "stol", kind: "sobytie",
    where: ["kromka"], when: "ledokhod", kogda: "sezon", whenNote: "ледоход — сев",
    who: [slot("десятник"), slot("ловчий")],
    usl: [u.vremya("mesyatsy", { mesyatsy: ["ledokhod", "sev"] }), u.bylo("postupok", { rol: "ловчий", text: "без десятника взял людей — на ямы или на зверя" })],
    povod: "Ловчий без десятника взял людей — на ямы или на зверя.",
    intro: "Пока [десятник:десятник был|десятница была] на смотре, [ловчий:ловчий сам взял двоих мужиков и начал|ловчая сама взяла двоих мужиков и начала] рыть волчьи ямы у верхней. [десятник:Десятник вернулся|Десятница вернулась]: «Кромка моя — прошу уряда». Ловчий: «Зверь не ждёт, пока ты у воеводы».",
    reshaet: roli("десятник", "ловчий"),
    variants: [
      v("Кромку — десятнику", ["порядок"], "власть в одних руках; ловчий в обиде и без приказа больше не шагнёт", { otnosheniya: [down("{ловчий}")] }),
      v("Кромку — ловчему", ["новое"], "лес знает лучше, [десятник:десятник уязвлён|десятница уязвлена]", { otnosheniya: [down("{десятник}")] }),
      v("Разделить: десятнику служилые и огни, ловчему ямы и тропы", ["мир", "основа"], "оба немного недовольны, а работа идёт", { otnosheniya: [down("{десятник}"), down("{ловчий}")] }),
      v("Пусть сговорятся сами", ["покой"], "возьмёт тот, кто сильнее, и спор вернётся", { otlozhen: [{ esli: [u.mir("sluchay")], text: "возьмёт тот, кто сильнее, и спор вернётся", vetvi: [vt("кромку [десятник:взял десятник|взяла десятница]", { otnosheniya: [down("ловчий")] }), vt("кромку [ловчий:взял ловчий|взяла ловчая]", { otnosheniya: [down("десятник")] })] }] }),
    ],
    traces: [tr("doklad", "доклад десятника чернит [ловчий:ловчего|ловчую]"), tr("doklad", "ловчий, если без пристрастия, говорит как есть")],
    vyshe: "Десятник просит уряда на собрании совета.",
    vysheUsl: [u.bylo("postupok", { rol: "десятник", text: "просит уряда на собрании совета" })],
    dalshe: [
      { text: "нить «тихий саботаж» у проигравшего", nit: "sabotazh" },
      { text: "13 «Следы на льду», если кромку оставили без хозяина", card: "sledy_na_ldu" },
    ],
    source: { ...asIs(74, 75, 76), po: "по «Одному месяцу на бумаге»" },
  },
  {
    n: 65, id: "chya_delyanka", name: "Чья делянка", theme: "sovet", level: "peresechenie", kind: "sobytie",
    where: ["delyanka", "borti"], when: "sanny_put", kogda: "srok",
    who: [slot("ключник"), slot("ловчий"), slot("бортник")],
    usl: [],
    intro: "[ключник:Ключник велел|Ключница велела] рубить дрова на зиму у опушки — ближе возить. Ловчий говорит: там тропа и лёжка, рубка распугает зверя, и тот пойдёт к деревне. Бортник: там его борти. У ржавецких на месте дров рубить было негде — холм и орешник чужие. У владения лес есть, но каждый его кусок кому-то нужен.",
    reshaet: roli("ключник", "ловчий"),
    variants: [
      v("Рубить, где [ключник:велел ключник|велела ключница]", ["выгода", "порядок"], "дров вдоволь и близко; бортник в обиде, зверь сдвигается к деревне", { otnosheniya: [down("{бортник}")], mesto: { mesto: "borti", v: -1 }, otlozhen: [{ esli: [u.mir("sluchay")], text: "зверь сдвигается к деревне", vetvi: [vt("зверь остался в лесу", null), vt("зверь сдвигается к деревне", { nabeg: { derevnya: "derevnya", do: "до конца сезона" } })] }] }),
      v("Рубить дальше, за ручьём", ["осторожность", "основа"], "руки и кони на неделю дольше, дров впритык", { ruki: { kto: "руки и кони", do: "на неделю дольше" } }),
      v("Отдать решение старосте", ["мир"], "староста решит по-своему: рубить там, где не мешает его деревне", { otlozhen: [{ esli: [u.chelovek("priznak", { text: "по натуре старосты" })], text: "староста решит по-своему: рубить там, где не мешает его деревне", vetvi: [vt("рубить там, где не мешает его деревне", { rabota: { chto: "дрова", sdelana: "da" } }, ["blizkie"])] }] }),
      v("Рубить у опушки, но обойти борти", ["забота"], "бортник доволен, ловчий ворчит", { otnosheniya: [up("{бортник}"), down("{ловчий}")] }),
    ],
    traces: [tr("mesto", "свежая рубка у опушки"), tr("molva", "бортник ругается в корчме")],
    dalshe: [{ text: "место «борти» опускается на ступень, если рубили у бортей", zametka: true }, { text: "зверь у деревни — карточки темы «кромка и зверь»", zametka: true }],
    source: moved("из Ржавца", 61),
  },
  {
    n: 66, id: "ochered_k_zhernovam", name: "Очередь к жерновам", theme: "sovet", level: "peresechenie", rises: "stol", kind: "sobytie",
    where: ["melnitsa"], when: "zhatva", kogda: "srok", whenNote: "после жатвы",
    who: [slot("мельник"), slot("староста", { text: "оба" })],
    usl: [],
    intro: "После жатвы обе деревни везут зерно разом: до торга надо смолоть и на подать, и на зиму. Мельник один. Нижние говорят: мы ближе. Верхние: по обычаю наш черёд первый, мельницу ставили наши деды. У Заломов из-за общей мельницы спорили веками — помол исполу по ряду, а межу у залома делили снова и снова.",
    reshaet: roli("мельник", "староста"),
    variants: [
      v("По старому обычаю", ["обычай"], "верхние довольны, нижние ворчат", { otnosheniya: [up("верхние"), down("нижние")] }),
      v("По жребию", ["мир"], "ворчат обе", { otnosheniya: [down("нижние"), down("верхние")] }),
      v("Сначала зерно на подать, кто бы ни вёз, потом на зиму", ["порядок", "основа"], "подать в срок, обе деревни ждут", { podat: { chto: "zerno" } }),
      v("Мельнику молоть и ночами за прибавку", ["забота"], "серебро — трата; мельник выбивается из сил, жернов может треснуть", { serebro: -1, otlozhen: [{ esli: [u.mir("sluchay")], text: "жернов может треснуть", vetvi: [vt("жернов выдержал", null), vt("жернов треснул", { mesto: { mesto: "melnitsa", v: -1 } })] }] }),
    ],
    traces: [tr("mesto", "возы стоят у мельницы"), tr("molva", "драка у плотины, если не решили")],
    vyshe: "Старосты подрались, или подать под угрозой.",
    vysheUsl: [u.otnosheniya("vrazhda", { rol: "староста", text: "старосты подрались" }), u.zheton("srok_blizko", { zheton: "подать", text: "подать под угрозой" })],
    dalshe: [
      { text: "37 «Мешки с мельницы», если мелют ночью без присмотра", card: "meshki_s_melnitsy" },
      { text: "нить «деньги» у мельника, если «прибавку» он берёт мукой", nit: "dengi" },
    ],
    source: moved("с Заломов", 55),
  },
  {
    n: 67, id: "soglasilsya_na_sovete", name: "Согласился на совете", theme: "sovet", level: "stol", kind: "sobytie",
    thread: { nit: "sabotazh", step: "продавили" },
    where: ["zamok"], whereNote: "собрание совета", when: "sev", kogda: "sezon",
    who: [slot("ключник", { text: "или любой советник, проигравший спор" }), tolpa("совет", "sovet")],
    usl: [naNiti("ключник", "sabotazh", "продавили"), u.bylo("postupok", { rol: "ключник", text: "на собрании совета спор решили против него, при всех" })],
    povod: "На собрании совета спор решили против советника, при всех.",
    intro: "На совете решили дать трём слабым дворам семена в долг до жатвы. [ключник:Ключник был|Ключница была] против: запас впритык. [ключник:Согласился|Согласилась] вслух, а после совета [ключник:сказал|сказала] помощнику: «Дадим, сколько найдём».",
    decides: "Сенешаль после совета",
    variants: [
      v("Поговорить с ключником с глазу на глаз", ["терпение", "мир"], "нить стоит; эпизод дела", { nit: { nit: "sabotazh", kak: "stoit" } }, { razgovor: "ключник" }),
      v("Кому и сколько — пусть решает кладовая", ["вольность"], "[ключник:ключник доволен|ключница довольна]; совет видит, что спор с Сенешалем выигрывают тихо", { otnosheniya: [up("{ключник}")], ramka: { komu: "ключник", pravo: "vydacha", stupen: "sam" } }),
      v("Оставить как есть", ["покой"], "семена выдают поздно и на треть", { rabota: { chto: "выдача семян", sdelana: "napolovinu" } }),
      v("Велеть писарю записать выдачу при свидетелях", ["порядок", "жёсткость"], "семена выданы, ключник видит недоверие и в обиде", { otnosheniya: [down("{ключник}")] }),
    ],
    traces: [tr("ushi", "ворчал после совета", { yasnost: "smutno" }), tr("mesto", "семена выдают медленно")],
    dalshe: [
      { text: "нить «тихий саботаж», ступень «тянет»", nit: "sabotazh", step: "тянет" },
      { text: "«Сделано иначе», если дворы остались без семян к севу", budet: "Сделано иначе" },
    ],
    source: byDoc("ступень «Продавили» нити «тихий саботаж», по niti.md, 3.6"),
  },
  {
    n: 68, id: "mesto_u_stola", name: "Место у стола", theme: "sovet", level: "stol", kind: "sobytie",
    where: ["zamok"], when: "lyuboy", whenNote: "любой месяц, после удачи советника",
    who: [rol("советник", "советник, которого Сенешаль позвал к своему столу"), slot("писарь", { text: "или другой советник, который считает это место своим" })],
    usl: [u.seneschal("milost", { rol: "советник", text: "позвал к столу одного из совета — за удачу" })],
    povod: "Сенешаль позвал к столу одного из совета — за удачу: ловчий взял матёрого, староста привёл два двора.",
    intro: "После ужина писарь говорит ключнику так, чтобы слышали: «Теперь за столом сидят по волчьим головам». Мест у стола Сенешаля мало, и вся челядь знает, кто сидит ближе.",
    variants: [
      v("Звать набольших по очереди", ["порядок", "мир"], "милость дешевеет, обиды нет", { faktura: true }),
      v("Звать по заслуге", ["правда"], "[советник:позванный горд|позванная горда], писарь копит обиду", { otnosheniya: [up("позванный"), down("{писарь}")] }),
      v("Позвать отдельно того, кого обошли, и спросить совета", ["терпение"], "писарь [писарь:смягчился|смягчилась], позванный видит, что милость делят", { otnosheniya: [up("{писарь}")] }, { razgovor: "писарь" }),
      v("Никого больше не звать", ["покой"], "совет милости не видит — верность не растёт", { faktura: true }),
    ],
    traces: [tr("molva", "кто где сидит, видит вся челядь", { note: "в замке" }), tr("ushi", "писарь холоден с позванным")],
    dalshe: [{ text: "нить «подсидеть» у обиженного — повод «милость другому» (niti.md, 4.3)", nit: "podsidet" }],
    source: byDoc("по koncept-3.md, 11.1 и 11.4"),
  },
  {
    n: 69, id: "vtoroy_pomoshchnik", name: "Второй помощник", theme: "sovet", level: "stol", kind: "sobytie",
    where: ["zamok"], when: "lyuboy", whenNote: "любой месяц, когда освободилось место",
    who: [rol("советник", "советник"), slot("кандидаты", { text: "его родич, воспитанник Сенешаля, парень из деревни" })],
    usl: [u.dolzhnost("pomoshchnik", { rol: "советник", text: "освободилось второе место помощника" })],
    povod: "У советника освободилось второе место помощника.",
    intro: "У {советник} второе место пусто. Просит взять племянника: «Свой не продаст». Воспитаннику Сенешаля пора к делу. Деревня хочет своего — сына старосты.",
    variants: [
      v("Воспитанника", ["верность", "основа"], "свой глаз при советнике; {советник} видит надзор и может тянуть", {
        pomoshchnik: { komu: "советник", iz: "vospitannik" },
        otlozhen: [{ esli: [u.chelovek("priznak", { rol: "советник", text: "по натуре" })], text: "{советник} видит надзор и может тянуть", vetvi: [vt("тянет", { rabota: { chto: "дело сферы", sdelana: "napolovinu" } }, ["gordost+"]), vt("терпит надзор", null, ["terpenie+", "vernost"])] }] }),
      v("Племянника", ["свои"], "{советник} [советник:доволен|довольна]; в сфере все свои — видно хуже", { pomoshchnik: { komu: "советник", iz: "rodich" }, otnosheniya: [up("советник")] }),
      v("Сына старосты", ["мир"], "деревня довольна, а советнику помощник чужой", { pomoshchnik: { komu: "советник", iz: "syn_starosty" }, otnosheniya: [up("деревня")] }),
      v("Не вмешиваться в выбор", ["покой"], "второе место тоже уходит [советник:его|её] людям", { pomoshchnik: { komu: "советник", iz: "rodich" } }),
    ],
    traces: [tr("molva", "«опять [советник:его|её] родня»", { note: "если взяли племянника", pri: [2, 4] })],
    dalshe: [
      { text: "нить «родню пристроить», ступень «пристроил», если племянник", nit: "rodnya", step: "пристроил" },
      { text: "два помощника соперничают за преемство — нить «подсидеть»", nit: "podsidet" },
    ],
    source: byDoc("по koncept-3.md, 9.3"),
  },
  {
    n: 70, id: "slyog_pered_torgom", name: "Слёг перед торгом", theme: "sovet", level: "stol", kind: "sobytie",
    where: ["zamok"], when: "torg", kogda: "srok", whenNote: "перед осенним торгом",
    who: [slot("ключник", { text: "слёг" }), slot("помощник", { text: "его" }), slot("писарь")],
    usl: [u.ili(naNiti("ключник", "khvor"), u.chelovek("zdorovye", { rol: "ключник", text: "рана" }))],
    povod: "Ключник слёг за декаду до торга: нить «хворь» или рана.",
    intro: "Везти добро к торгу и платить подать — дело [ключник:ключника, а он|ключницы, а она] лежит в жару. [помощник:Помощник просится сам|Помощница просится сама]: «Цены знаю, скупщиков знаю». Писарь считает лучше, но торговаться не умеет. Можно ехать и самому — тогда это дело месяца.",
    variants: [
      v("Послать [помощник:помощника|помощницу]", ["новое", "смелость"], "помощник вырастет или ошибётся; ключник, встав, ревнует", { otnosheniya: [downK("{ключник}", "помощник")], otlozhen: [{ esli: [u.mir("sluchay")], text: "помощник вырастет или ошибётся", vetvi: [
          vt("помощник вырастет", { chelovek: { kto: "помощник", chto: "cherta", trait: "nabil_ruku", want: "mesto", v: 1, esli: "chestolyubie+" } }),
          vt("ошибётся", { serebro: -1 }),
        ] }] }),
      v("Послать писаря", ["порядок"], "счёт верный, мёд продан по цене скупщика", { faktura: true }),
      v("Ехать самому", ["осторожность"], "дело «Осенний торг» на месяц; ключник видит, что без [ключник:него|неё] справились", { delo: "osenniy_torg" }),
      v("Ждать, пока встанет", ["свои"], "торг может уйти, жетон подати под угрозой", { zhetonHod: { zheton: "подать", chto: "ugroza" } }),
    ],
    traces: [tr("molva", "помощник хвастает в корчме ставки", { note: "если ездил он", pri: [1] })],
    dalshe: [
      { text: "нить «подсидеть» у помощника, если торг удался, — повод «соперник ослаб»", nit: "podsidet" },
      { text: "54 «Мёд по своей цене»", card: "myod_po_svoey_tsene" },
    ],
    source: byDoc("по koncept-3.md, 9.2; niti.md, 3.7"),
  },
  {
    n: 71, id: "kogo_na_smotr", name: "Кого на смотр", theme: "sovet", level: "peresechenie", rises: "stol", kind: "sobytie",
    sila: { sila: "svetlost", hod: 9, text: "палата — ход 9 «Смотр по ледоходу» (sily.md, 14.5): кого привели, того воевода примет или не примет" },
    where: ["derevnya", "zamok"], whereNote: "деревни, замок", when: "ledokhod", kogda: "srok", whenNote: "перед ледоходом",
    who: [slot("десятник"), slot("староста"), slot("сын", { text: "крепкого двора" }), slot("батрак"), slot("пришлый", { text: "или" })],
    usl: [u.zheton("srok_blizko", { zheton: "люди к смотру" })],
    intro: "С деревни по счёту дворов на смотр идут двое — по лору человек с десяти дворов, со своим конём и оружием. Староста ставит батрака и пришлого с выселок: сыновья крепких дворов нужны к севу. Десятник требует сыновей: «Батрак с вилами и без коня — недоимка».",
    reshaet: roli("десятник", "староста"),
    variants: [
      v("Сыновей", ["порядок"], "смотр примет; к севу рук меньше, дворы в обиде на [десятник:десятника|десятницу]", { otnosheniya: [down("дворы")] }),
      v("Батрака и пришлого", ["свои"], "сев цел, воевода может не принять — недоимка в книгу", { otlozhen: [{ esli: [u.mir("sluchay")], text: "воевода может не принять — недоимка в книгу", vetvi: [vt("воевода принял", null), vt("воевода не принял — недоимка в книгу", { zhetonHod: { zheton: "люди к смотру", chto: "sorvan" } })] }] }),
      v("Батрака, но с конём и оружием из замка", ["забота", "основа"], "серебро — трата; смотр примет", { serebro: -1 }),
      v("Одного сына и одного батрака", ["мир"], "ворчат оба", { otnosheniya: [down("{десятник}"), down("{староста}")] }),
    ],
    traces: [tr("doklad", "доклад десятника с пристрастием"), tr("mesto", "батрак учится держать копьё")],
    vyshe: "Не сошлись, или пришлого ищут.",
    vysheUsl: [u.bylo("ne_soshlis"), u.nit("derzhatel", { rol: "пришлый", nit: "proshloe", text: "пришлого ищут" })],
    dalshe: [
      { text: "ход палаты «Смотр по ледоходу»", card: "smotr_po_ledokhodu" },
      { text: "нить «прошлое» у пришлого — на смотру его могут узнать", nit: "proshloe" },
    ],
    source: { ...asIs(), po: "kraya/polosa.md, «Подать и служба»" },
  },
  {
    n: 72, id: "tiun_nad_starostami", name: "Тиун над старостами", theme: "sovet", level: "stol", kind: "sobytie",
    where: ["zamok"], when: "lyuboy", whenNote: "не раньше второго года",
    who: [slot("староста", { text: "оба" }), slot("писарь"), rol("кандидат", "кандидат в тиуны")],
    usl: [u.vremya("god", { n: 2, ot: true }), u.schyot("raz", { n: 3, slovo: "за год", text: "старосты в третий раз за год несут спор на стол" })],
    povod: "Старосты в третий раз за год несут спор на стол.",
    intro: "Писарь говорит: «Над деревнями нужен один человек — тиун, чтобы старосты не носили сюда каждую межу». Старосты оба против: тиун — старший над ними, да ещё чужой.",
    variants: [
      v("Поставить тиуна из людей замка", ["порядок", "основа"], "споры реже доходят до стола; старосты в обиде, деревни ворчат", { otnosheniya: [down("старосты"), down("деревни")] }),
      v("Поставить старшим одного из старост", ["честолюбие"], "один горд, другой в обиде", { otnosheniya: [down("другой староста")] }),
      v("Не ставить", ["обычай", "мир"], "споры по-прежнему идут на стол", { faktura: true }),
      v("Отложить до осени", ["терпение"], "видно, который из старост справляется", { otlozhen: [{ esli: [], srok: "до осени", text: "видно, который из старост справляется" }] }),
    ],
    traces: [tr("ushi", "старосты вдруг заодно — против тиуна")],
    dalshe: [
      { text: "тиун — новый человек в совете (koncept-3.md, 9.1)", zametka: true },
      { text: "у обиженного старосты — «подсидеть»", nit: "podsidet" },
      { text: "или «тихий саботаж»", nit: "sabotazh" },
    ],
    source: byDoc("по koncept-3.md, 9.1; тиун владетеля —", 98),
  },
  {
    n: 73, id: "obeshchal_ot_imeni_seneshalya", name: "Обещал от имени Сенешаля", theme: "sovet", level: "stol", kind: "sobytie",
    where: ["derevnya", "chasovnya"], when: "lyuboy",
    who: [slot("староста", { text: "советник, который обещал, — здесь верхней" }), tolpa("деревня", "derevni")],
    usl: [u.bylo("postupok", { rol: "староста", text: "обещал от имени Сенешаля" })],
    povod: "Личное событие советника — знамение, нужда деревни, — и он обещает от имени Сенешаля.",
    intro: "Староста верхней [староста:увидел|увидела] знамение в треснувшем колоколе и [староста:пообещал|пообещала] деревне, что Сенешаль привезёт жреца к первому покосу. [староста:Пообещал|Пообещала] от его имени. Сенешаль узнаёт, когда деревня уже ждёт.",
    variants: [
      v("Подтвердить", ["прямота"], "чужое обещание становится жетоном на дорожке «жрец к покосу»: просить жреца у храма, ставить ему дом", { zheton: "жрец к покосу" }),
      v("Поправить при людях", ["правда"], "староста [староста:обижен|обижена], деревня разочарована", { otnosheniya: [down("{староста}"), down("деревня")] }),
      v("Наедине, по её вере: отслужить у колокола, а жреца — просить", ["вера", "терпение"], "обещание мягче, староста принимает", { faktura: true }, { razgovor: "староста" }),
      v("Промолчать", ["покой"], "к покосу жреца нет — деревня решает, что Сенешаль слова не держит; слово Сенешаля слабеет", { slovo: -1 }),
    ],
    traces: [tr("molva", "молва о жреце ходит по деревне")],
    dalshe: [{ text: "жетон «жрец к покосу»", zametka: true }, { text: "не сдержан — деревня «ворчит»", zametka: true }],
    source: byDoc("по «Одному месяцу на бумаге»"),
  },
  {
    n: 74, id: "dva_doklada", name: "Два доклада", theme: "sovet", level: "stol", kind: "sobytie",
    where: ["zamok"], whereNote: "собрание совета", when: "lyuboy",
    who: [utoch("двое советников с разным пристрастием доклада", "десятник", "староста"), slot("десятник", { text: "«сгущает»" }), slot("староста", { text: "«преуменьшает»" })],
    usl: [u.chelovek("pristrastie", { rol: "десятник", bias: "sgushchaet" }), u.chelovek("pristrastie", { rol: "староста", bias: "preumenshaet" })],
    povod: "Одно дело задевает две сферы, и доклады расходятся.",
    intro: "О стае у верхней десятник говорит: «Голов двенадцать. Нужно четверо на вышки и тын до сева». Староста: «Пара волков, бабы напугались. Людей не дам — сев». Правда где-то посередине, и каждый тянет к своей сфере.",
    variants: [
      v("Поверить десятнику", ["осторожность"], "люди на вышках, сев медленнее; если [десятник:он сгустил|она сгустила] — руки ушли зря", { ruki: { kto: "люди на вышках" }, otlozhen: [{ esli: [u.bylo("postupok", { rol: "десятник", text: "сгустил" })], text: "руки ушли зря" }] }),
      v("Поверить старосте", ["покой"], "сев идёт; если [староста:он преуменьшил|она преуменьшила] — зверь у тына", { otlozhen: [{ esli: [u.bylo("postupok", { rol: "староста", text: "преуменьшил" })], text: "зверь у тына", card: "staya_idyot_na_derevnyu" }] }),
      v("Послать ловчего посчитать следы", ["порядок", "терпение"], "правда — через декаду", { otlozhen: [{ esli: [], srok: "через декаду", text: "правда" }] }),
      v("Съездить самому", ["любопытство"], "дело «Кромка»; видно своими глазами, место освещено; на другое дело месяца не хватит", { delo: "kromka" }),
    ],
    traces: [tr("doklad", "со временем видно, кто из двоих сгущает: пристрастие доклада становится известно Сенешалю")],
    dalshe: [{ text: "17 «Стая идёт на деревню», если поверили не тому", card: "staya_idyot_na_derevnyu" }],
    source: byDoc("по cherty-dannye.md, 1.5; «Один месяц на бумаге»"),
  },
  {
    n: 75, id: "snyali_muzhikov_s_yam", name: "Сняли мужиков с ям", theme: "sovet", level: "peresechenie", kind: "sobytie",
    where: ["kromka", "verkhnyaya"], when: "sev", kogda: "sezon", whenNote: "сев, Сенешаль в отъезде",
    who: [slot("ключник", { text: "за главного в замке" }), slot("староста"), slot("ловчий")],
    usl: [u.seneschal("za_glavnogo", { rol: "ключник" }), u.bylo("postupok", { rol: "ловчий", text: "взял мужиков рыть ямы у верхней" })],
    povod: "Сенешаль в отъезде, за главного оставлен ключник или другой советник.",
    intro: "[ловчий:Ловчий взял|Ловчая взяла] мужиков рыть ямы у верхней. Староста жалуется тому, кто остался за главного: мужиков сняли с сева. [ключник:Ключник скуп|Ключница скупа] и стоит за хозяйство — ямы останавливает, вырыты они наполовину.",
    decides: "кто за главного",
    reshaet: ZA_GLAVNOGO,
    variants: [
      v("Снять мужиков с ям", ["порядок", "основа"], "сев идёт, ямы недорыты; ловчий запомнит", { otnosheniya: [down("{ловчий}")], rabota: { chto: "ямы", sdelana: "napolovinu" } }),
      v("Оставить мужиков на ямах", ["осторожность"], "сев медленнее, староста в обиде", { otnosheniya: [down("{староста}")], ruki: { kto: "мужики на ямах" } }),
      v("Половину туда, половину сюда", ["мир"], "ворчат оба", { otnosheniya: [down("{староста}"), down("{ловчий}")] }),
      v("Ждать Сенешаля", ["покой", "страх"], "неделя потеряна и там, и там", { faktura: true }),
    ],
    traces: [tr("mesto", "ямы наполовину"), tr("doklad", "ловчий скажет прямо: «[ключник:ключник снял|ключница сняла] мужиков»")],
    vyshe: "В ту же ночь зверь пришёл к верхней.",
    vysheUsl: [u.kromka("zver", { mesto: "verkhnyaya", text: "в ту же ночь зверь пришёл к верхней" })],
    dalshe: [{ text: "64 «Кому кромка»", card: "komu_kromka" }, { text: "ловчий помнит ключнику", zametka: true }],
    source: byDoc("по «Одному месяцу на бумаге»"),
  },
  // ---------- ступени нитей (пачка 6.3) ----------
  {
    n: 76, id: "skupshchik_nochuet_u", name: "Скупщик ночует у…", theme: "niti", level: "dolzhnostnoe", kind: "sobytie",
    thread: { nit: "dengi", step: "соблазн" },
    where: ["zamok"], whereNote: "замок, писарская или кладовая", when: "torg", kogda: "sezon", whenNote: "перед осенним торгом",
    who: [slot("писарь", { text: "советник с доступом" }), slot("ключник", { text: "или" }), slot("староста", { text: "или" }), slot("скупщик")],
    usl: [naNiti("писарь", "dengi", "соблазн"), u.dolzhnost("dostup", { rol: "писарь", text: "человек с доступом" }), u.mir("proezzhiy", { rol: "скупщик", text: "скупщик приехал раньше срока и ночует у него" })],
    povod: "Нить «деньги», ступень «соблазн»: скупщик приехал раньше срока и ночует у человека с доступом.",
    intro: "Скупщик мёда ночует у советника и предлагает записать мёд на осень по две монеты за пуд вместо трёх, а разницу поделить. По лору горький мёд марки так и пишут — по две вместо трёх.",
    decides: "советник",
    reshaet: roli("писарь", "ключник", "староста"),
    variants: [
      v("Согласиться", ["выгода", "лукавство"], "нить — на «первую кражу»; скупщик держит его", { nit: { nit: "dengi", step: "первая кража" } }, { derzhit: ["vernost"] }),
      v("Согласиться наполовину и показать ряд Сенешалю как цену торга", ["осторожность"], "цена чуть ниже честной, нить спит", { nit: { nit: "dengi", kak: "spit" } }),
      v("Отказать", ["правда"], "скупщик ищет другого", { faktura: true }),
      v("Сказать Сенешалю", ["верность"], "скупщик в обиде, на торгу марке цену не дадут", { otnosheniya: [down("{скупщик}")] }),
    ],
    traces: [tr("ushi", "«к нему ночью заходил скупщик»", { yasnost: "smutno" }), tr("ushi", "сожжённый первый ряд", { note: "если в писарской свой человек", pri: [2] })],
    dalshe: [
      { text: "нить «деньги», ступень «первая кража»", nit: "dengi", step: "первая кража" },
      { text: "54 «Мёд по своей цене»", card: "myod_po_svoey_tsene" },
    ],
    source: { ...asIs(9, 52), po: "«Один месяц на бумаге»" },
  },
  {
    n: 77, id: "nedostacha_na_myshey", name: "Недостача на мышей", theme: "niti", level: "dolzhnostnoe", rises: "stol", kind: "sobytie", tags: ["zapasy"],
    thread: { nit: "dengi", step: "первая кража" },
    where: ["zamok"], whereNote: "кладовые", when: "zima", kogda: "sezon",
    who: [slot("ключник"), slot("помощник", { text: "или его" }), slot("писарь")],
    usl: [u.ili(naNiti("ключник", "dengi", "первая кража"), naNiti("помощник", "dengi", "первая кража")), u.khozyaystvo("nedostacha", { text: "в описи кладовой не хватает двух мешков" })],
    povod: "Нить «деньги», ступень «первая кража»: взял раз, проверки не было.",
    intro: "В описи кладовой не хватает двух мешков. Ключник пишет: «мыши и сырость». Писарь пишет за [ключник:ним|ней], не глядя.",
    reshaet: roli("писарь"),
    variants: [
      v("Списать на мышей", ["покой"], "если взял — обошлось, нить идёт на «привычку»", { nit: { nit: "dengi", step: "привычка" }, spryatannoe: { kto: "хозяин нити", chto: "spisano" } }),
      v("Перемерить при свидетелях", ["порядок"], "если взял — суетится на проверке, нить засыпает", { nit: { nit: "dengi", kak: "spit" } }),
      v("Поставить второй ключ к кладовой", ["осторожность", "основа"], "честный обижен недоверием", { otlozhen: [{ esli: [u.nit("idyot", { rol: "ключник", nit: "dengi", net: true, text: "если честный" })], text: "честный обижен недоверием", pole: { otnosheniya: [down("{ключник}")] } }] }),
      v("Позвать кошку и молчать", ["терпение"], "через месяц видно, мыши это или нет", { otlozhen: [{ esli: [], srok: "через месяц", text: "видно, мыши это или нет" }] }),
    ],
    traces: [tr("vedomost", "мелкая недостача", { yasnost: "smutno", note: "видят ясно «Глаз-алмаз» и «Чует ложь»" })],
    vyshe: "Недостача повторилась.",
    vysheUsl: [u.schyot("raz", { n: 2, text: "недостача повторилась" })],
    dalshe: [
      { text: "обошлось — у взявшего черта «Нечист на руку» (скрытая), нить на «привычке»", nit: "dengi", step: "привычка" },
      { text: "61 «Книга против закрома»", card: "kniga_protiv_zakroma" },
    ],
    source: byDoc("по niti.md, 2.1"),
  },
  {
    n: 78, id: "brat_s_pustoy_telegoy", name: "Брат с пустой телегой", theme: "niti", level: "dolzhnostnoe", rises: "stol", kind: "sobytie",
    thread: { nit: "dengi", step: "привычка" },
    where: ["zamok", "melnitsa", "perevoz"], whereNote: "кладовые, мельница или перевоз", when: "lyuboy",
    who: [rol("хозяин нити", "человек с доступом", { thread: { nit: "dengi", step: "привычка" } }), rol("скупщик", "его «брат» с телегой"), slot("служанка", { text: "или другой из своих ушей" })],
    usl: [naNiti("хозяин нити", "dengi", "привычка"), u.dolzhnost("dostup", { rol: "хозяин нити", text: "человек при кладовой" })],
    povod: "Нить «деньги», ступень «привычка».",
    intro: "{хозяин нити} — при чужом добре, и по ночам к [хозяин нити:нему|ней] ездит «брат» с пустой телегой, а уезжает гружёный. На Колыбельской заставе так и вышло: подручный писец ночами «пересчитывал» добро у возов, к нему ездил «брат», а в книге копилась недостача.",
    reshaet: SENESCHAL,
    variants: [
      v("Устроить засаду", ["порядок", "смелость"], "вора берут с поличным, лихо падает", { likho: -1 }),
      v("Перевести человека без доступа", ["осторожность"], "кражи кончаются, человек в обиде", { otnosheniya: [down("человек")] }),
      v("Поговорить с глазу на глаз: «я знаю»", ["терпение"], "по натуре {хозяин нити} покается, затаится или сбежит", { otlozhen: [{ esli: [u.chelovek("priznak", { rol: "хозяин нити", text: "по натуре" })], text: "по натуре {хозяин нити} покается, затаится или сбежит", vetvi: [
          vt("покается", { nit: { nit: "dengi", kak: "vniz" } }, ["sovest"]),
          vt("затаится", { nit: { nit: "dengi", kak: "spit" } }, ["smelost-"]),
          vt("сбежит", { chelovek: { kto: "хозяин нити", chto: "ukhod" } }, ["strakh"]),
        ] }] }, { razgovor: "хозяин нити" }),
      v("Знать и молчать", ["лукавство"], "крючок: служит верно из страха; тягота — против «золотого правила»", { tyagota: true, nit: { nit: "dengi", step: "на крючке у Сенешаля" } }),
    ],
    traces: [tr("ushi", "ночная телега"), tr("vedomost", "недостачи от раза к разу", { yasnost: "zametno" }), tr("vid", "обновы не по жалованью")],
    vyshe: "Свои уши донесли, или недостача заметна в ведомости.",
    vysheUsl: [u.bylo("uznali", { text: "свои уши донесли" }), u.khozyaystvo("nedostacha", { text: "недостача заметна в ведомости" })],
    dalshe: [
      { text: "нить «деньги», ступень «не остановиться», если ничего не сделали", nit: "dengi", step: "не остановиться" },
      { text: "«на крючке у Сенешаля» — развязка", nit: "dengi", step: "на крючке у Сенешаля" },
    ],
    source: moved("с Колыбельской заставы", 45),
  },
  {
    n: 79, id: "ne_khvataet_k_podati", name: "Не хватает к подати", theme: "niti", level: "stol", kind: "sobytie",
    thread: { nit: "dengi", step: "не остановиться" },
    where: ["zamok"], when: "torg", kogda: "srok",
    who: [rol("хозяин нити", "человек на ступени «не остановиться»", { thread: { nit: "dengi", step: "не остановиться" } }), slot("писарь"), slot("староста")],
    usl: [naNiti("хозяин нити", "dengi", "не остановиться"), u.khozyaystvo("nedostacha", { text: "к подати недостача, которую не спишешь" })],
    povod: "Нить «деньги», ступень «не остановиться».",
    intro: "К подати недостача, которую не спишешь: собрали больше, чем дошло до казны. Деревня жалуется, что платила сполна.",
    variants: [
      v("Суд при людях: вернуть вдвое и снять с места", ["правда", "жёсткость"], "лихо падает, родня осуждённого помнит", { otnosheniya: [down("родня осуждённого")], likho: -1 }),
      v("Вернуть тихо и оставить на месте", ["мир"], "деревня не знает; человек на крючке у Сенешаля", { nit: { nit: "dengi", step: "на крючке у Сенешаля" } }),
      v("Доплатить подать из своего", ["забота", "щедрость"], "серебро — большая трата; жетон подати цел, вор не наказан", { koshel: -2, podat: { chto: "svoyo" } }),
      v("Выгнать из марки", ["жёсткость"], "двор пустеет", { dvory: -1 }),
    ],
    traces: [tr("zhaloba", "жалоба деревни"), tr("vedomost", "недостача в ведомости", { yasnost: "yasno" })],
    dalshe: [{ text: "недостача в подати — повод палате прислать ревизора (sily.md, 14.5, ход 11)", card: "revizor" }],
    source: byDoc("по niti.md, 2.1"),
  },
  {
    n: 80, id: "kto_to_znaet", name: "Кто-то знает", theme: "niti", level: "stol", kind: "sobytie",
    sila: { sila: "ratsha", text: "бывает Ратша — вор на крючке становится его агентом (sily.md, 15.5)" },
    thread: { nit: "dengi", step: "не остановиться" },
    where: ["lyuboe"], when: "lyuboy",
    who: [rol("хозяин нити", "человек на «привычке» или выше", { thread: { nit: "dengi" } }), rol("держатель", "тот, кто узнал, — лицо лиха, советник или человек Ратши")],
    usl: [naNiti("хозяин нити", "dengi", "не остановиться"), u.nit("derzhatel", { rol: "хозяин нити", nit: "dengi", text: "держатель узнал и требует" })],
    povod: "Нить «деньги», ступень «не остановиться»: держатель узнал и требует.",
    intro: "Человек при месте вдруг ворует крупно — воз, долю подати. Его держит тот, кто узнал прежние кражи. Сенешаль видит не кражу, а странное: человек боится, носит кому-то добро.",
    variants: [
      v("Выкупить у держателя", ["забота"], "серебро — трата; нить шаг вниз, человек должен Сенешалю", { serebro: -1, nit: { nit: "dengi", kak: "vniz" } }),
      v("Выследить держателя", ["любопытство", "терпение"], "свои уши на месяц; улика на того, кто держит", { znanie: sled("улика на того, кто держит", "держатель", { kanal: "ushi" }) }),
      v("Судить вора и не искать дальше", ["порядок"], "держатель уходит в тень", { faktura: true }),
      v("Дать держателю понять, что Сенешаль знает", ["смелость"], "держатель затаится или донесёт первым", { otlozhen: [{ esli: [u.chelovek("priznak", { rol: "держатель", text: "по натуре" })], text: "держатель затаится или донесёт первым", vetvi: [
          vt("затаится", { nit: { nit: "dengi", kak: "stoit" } }, ["smelost-", "strakh"]),
          vt("донесёт первым", { shkala: [shk("podozrenie", 1)] }, ["smelost+"]),
        ] }] }, { razgovor: "держатель" }),
    ],
    traces: [tr("ushi", "человек боится и ходит сам не свой"), tr("vedomost", "добро уходит из марки")],
    dalshe: [{ text: "если держатель — человек Ратши, след ведёт к Ратше", zametka: true }, { text: "у вора открывается «соглядатай»", nit: "soglyadatay" }],
    source: byDoc("по niti.md, 2.1; sily.md, 15.5"),
  },
  {
    n: 81, id: "s_gorya", name: "С горя", theme: "niti", level: "lichnoe", rises: "dolzhnostnoe", kind: "sobytie",
    thread: { nit: "pyanstvo", step: "чарка" },
    where: ["derevnya", "korchma"], when: "lyuboy", whenNote: "после похорон или беды",
    who: [slot("десятник", { text: "советник или видный", pol: "m" }), slot("ловчий", { text: "или" }), slot("мельник", { text: "или" }), slot("корчмарь"), rol("старший", "староста деревни или советник сферы")],
    usl: [naNiti("десятник", "pyanstvo", "чарка"), u.bylo("sobytie", { rol: "десятник", text: "схоронил своих, рана, провал" })],
    povod: "Нить «пьянство», ступень «чарка»: схоронил своих, рана, провал.",
    intro: "Схоронив жену, человек стал засиживаться в корчме. Корчмарь наливает в долг.",
    reshaet: roli("старший"),
    variants: [
      v("Дать дело, которое нельзя бросить", ["основа"], "нить стоит, если дело по нему", { nit: { nit: "pyanstvo", kak: "stoit" } }),
      v("Позвать жреца", ["вера"], "по натуре он утешится или отмахнётся", { otlozhen: [{ esli: [u.chelovek("priznak", { rol: "десятник", text: "по натуре" })], text: "по натуре он утешится или отмахнётся", vetvi: [vt("утешится", { nit: { nit: "pyanstvo", kak: "spit" } }, ["vera+"]), vt("отмахнётся", null, ["vera-"])] }] }),
      v("Велеть корчмарю не наливать в долг", ["порядок"], "корчмарь в обиде, человек пьёт на своё", { otnosheniya: [down("{корчмарь}")] }),
      v("Оставить", ["покой"], "горе пройдёт или нет", { otlozhen: [{ esli: [u.mir("sluchay")], text: "горе пройдёт или нет", vetvi: [vt("горе пройдёт", { nit: { nit: "pyanstvo", kak: "spit" } }), vt("не пройдёт", { nit: { nit: "pyanstvo" } })] }] }),
    ],
    traces: [tr("vid", "красное лицо, запах"), tr("prisutstvie", "в корчме по вечерам", { yasnost: "smutno" })],
    dalshe: [{ text: "нить «пьянство», ступень «запой»", nit: "pyanstvo", step: "запой" }, { text: "приходит «Пристрастился к чарке»", zametka: true }],
    source: byDoc("по niti.md, 2.4"),
  },
  {
    n: 82, id: "tretiy_den_ne_vykhodit", name: "Третий день не выходит", theme: "niti", level: "dolzhnostnoe", rises: "stol", kind: "sobytie",
    thread: { nit: "pyanstvo", step: "запой" },
    where: ["derevnya", "zamok"], whereNote: "деревня или замок", when: "zima", kogda: "sezon",
    who: [rol("советник", "советник в запое", { thread: { nit: "pyanstvo", step: "запой" } }), slot("помощник", { text: "его" })],
    usl: [naNiti("советник", "pyanstvo", "запой")],
    povod: "Нить «пьянство», ступень «запой».",
    intro: "Советник третий день не выходит из избы. Помощник прикрывает: «Хворает». Дело его сферы стоит.",
    decides: "помощник",
    reshaet: roli("помощник"),
    variants: [
      v("Прикрыть и вести дело в одиночку", ["свои"], "дело идёт вполсилы, помощник растёт", { rabota: { chto: "дело сферы", sdelana: "napolovinu" }, chelovek: { kto: "помощник", chto: "cherta", trait: "nabil_ruku", want: "mesto", v: 1, esli: "chestolyubie+" } }, { derzhit: ["vernost"] }),
      v("Сказать Сенешалю", ["порядок", "прямота"], "советник в обиде на [помощник:помощника|помощницу]", { otnosheniya: [downK("советник", "помощник")] }),
      v("Позвать жену и жреца", ["забота"], "[советник:советника заперли, он|советницу заперли, она] проспится", { nit: { nit: "pyanstvo", step: "чарка" } }),
      v("Прикрыть и ничего не делать", ["покой"], "место запущено", { rabota: { chto: "дело сферы", sdelana: "net" } }, { derzhit: ["vernost"] }),
    ],
    traces: [tr("ushi", "«третий день не выходит»"), tr("doklad", "доклад помощника путаный"), tr("mesto", "место запущено", { yasnost: "zametno" })],
    vyshe: "В сфере случилась беда.",
    vysheUsl: [u.bylo("sobytie", { text: "в сфере случилась беда" })],
    dalshe: [
      { text: "нить «подсидеть» у помощника, если он метит", nit: "podsidet" },
      { text: "«пьянство», ступень «провал»", nit: "pyanstvo", step: "провал" },
    ],
    source: byDoc("по niti.md, 2.4"),
  },
  {
    n: 83, id: "prospal_ogni", name: "Проспал огни", theme: "niti", level: "stol", kind: "sobytie",
    thread: { nit: "pyanstvo", step: "провал" },
    where: ["kromka"], whereNote: "кромка, вышка", when: "zima", kogda: "sezon",
    who: [slot("служилый", { thread: { nit: "pyanstvo" } }), slot("десятник", { text: "или", thread: { nit: "pyanstvo" } }), tolpa("соседи по Талице", "sosedi")],
    usl: [u.ili(naNiti("служилый", "pyanstvo", "провал"), naNiti("десятник", "pyanstvo", "провал")), u.sosed("beda", { text: "у соседей зажгли огонь-весть — зверь идёт" })],
    povod: "Нить «пьянство», ступень «провал».",
    intro: "У соседей зажгли огонь-весть — зверь идёт. На нашей вышке пьяный проспал, огонь дальше не передали. Соседняя деревня ждала подмоги и не дождалась.",
    variants: [
      v("Судить при всех и снять с вышки", ["порядок", "жёсткость"], "служилые ворчат на строгость", { otnosheniya: [down("служилые")] }),
      v("Простить, взяв зарок у жреца", ["вера", "мягкость"], "нарушит — сломается сильнее", { nit: { nit: "obet", step: "зарок" }, otlozhen: [{ esli: [u.bylo("postupok", { rol: "служилый", text: "нарушит зарок" })], text: "сломается сильнее", budet: "Сорвался" }] }),
      v("Ехать к соседям с повинной", ["правда", "мир"], "доверие соседей падает меньше", { doverie: -1 }),
      v("Промолчать", ["покой"], "соседи знают сами, и их доверие падает", { doverie: -1 }),
    ],
    traces: [tr("molva", "соседи помнят", { note: "союза" }), tr("zhaloba", "жалоба старшего союза", { yasnost: "yasno" })],
    dalshe: [
      { text: "доверие соседей вниз — «Подмога по огням» не придёт", card: "podmoga_po_ognyam" },
      { text: "«Зарок у жреца»", budet: "Зарок у жреца" },
      { text: "или «Сорвался»", budet: "Сорвался" },
    ],
    source: { ...asIs(), po: "kraya/polosa.md, «Острожки и огни-вести»" },
  },
  {
    n: 84, id: "propil_dolyu", name: "Пропил долю", theme: "niti", level: "stol", kind: "sobytie",
    thread: { nit: "pyanstvo", step: "под откос" },
    where: ["korchma"], outside: "stavka", when: "torg", kogda: "sezon", whenNote: "после осеннего торга",
    who: [slot("обозник", { text: "человек на ступени «под откос»", thread: { nit: "pyanstvo", step: "под откос" } }), slot("служилый", { text: "или" }), utoch("или работник", "обозник")],
    usl: [u.ili(naNiti("обозник", "pyanstvo", "под откос"), naNiti("служилый", "pyanstvo", "под откос"))],
    povod: "Нить «пьянство», ступень «под откос».",
    intro: "Везли выручку за мёд, а довезли половину: пропили в корчме ставки. По лору работники так пропили половину денег за шкуру, что по ряду шла в рост совету.",
    variants: [
      v("Взыскать с пропивших до медяка", ["порядок", "жёсткость"], "долг на их дворах — нить «долг»", { nit: { nit: "dolg" } }),
      v("Снять со службы", ["жёсткость"], "обида, может уйти из марки", { otnosheniya: [down("{обозник}")], otlozhen: [{ esli: [u.chelovek("priznak", { rol: "обозник", text: "по натуре" })], text: "может уйти из марки", vetvi: [vt("уйдёт из марки", { nit: { nit: "uyti" } }, ["gordost+"]), vt("останется с обидой", null, ["blizkie"])] }] }),
      v("Простить", ["мягкость"], "серебро — трата; другие поняли, что так можно", { serebro: -1 }),
      v("Разобрать, кто угощал", ["любопытство"], "в корчме ставки угощают не просто так", { znanie: sled("кто угощал: в корчме ставки угощают не просто так", undefined, { naruzhu: true }) }),
    ],
    traces: [tr("molva", "«пропил»"), tr("vedomost", "серебра меньше, чем сдано", { yasnost: "yasno" })],
    dalshe: [
      { text: "нить «долг»", nit: "dolg" },
      { text: "нить «деньги»", nit: "dengi" },
      { text: "нить «уйти»", nit: "uyti" },
      { text: "если угощал чужой — ход Ратши «Поить служилых» (6.4)", card: "poit_sluzhilykh" },
    ],
    source: moved("с башни у переправы", 67),
  },
  {
    n: 85, id: "vykhodila_ranenogo", name: "Выходила раненого", theme: "niti", level: "lichnoe", kind: "sobytie",
    thread: { nit: "lyubov", step: "приглянулись" },
    where: ["derevnya"], when: "lyuboy", whenNote: "после беды на кромке",
    who: [slot("служилый", { text: "раненый" }), slot("ловчий", { text: "или" }), slot("вдова", { text: "та, что выходила; или девушка из деревни" })],
    usl: [
      naNiti("служилый", "lyubov", "приглянулись"),
      u.chelovek("zdorovye", { rol: "служилый", text: "раненый" }),
      u.ili(u.bylo("kartochka", { card: "staya_idyot_na_derevnyu" }), u.bylo("kartochka", { card: "nochnoy_krug" })),
    ],
    povod: "Нить «любовь», ступень «приглянулись»: после 17 «Стая идёт на деревню» или 55 «Ночной круг».",
    intro: "Раненого служилого выходила вдова из нижней. Он встал, а ходить к её двору не перестал.",
    decides: "служилый",
    reshaet: roli("служилый"),
    variants: [
      v("Свататься", ["прямота"], "нить к «сватовству», Сенешаля зовут посаженым отцом", { nit: { nit: "lyubov", step: "сватовство" } }),
      v("Ходить, пока ходится", ["вольность"], "нить — «встречи»", { nit: { nit: "lyubov", step: "встречи" } }),
      v("Отблагодарить и уйти", ["осторожность"], "нить засыпает", { nit: { nit: "lyubov", kak: "spit" } }),
      v("Просить Сенешаля о дворе", ["близкие"], "личная просьба (88)", { otlozhen: [{ esli: [], text: "личная просьба", card: "prosit_dvor_pod_svadbu" }] }),
    ],
    traces: [tr("molva", "«третий вечер у её двора»", { yasnost: "smutno" })],
    dalshe: [{ text: "«свадьба» (пачка 4)", nit: "svadba" }, { text: "«свой двор» — новый двор марки", nit: "svoy_dvor" }],
    source: byDoc("по niti.md, 3.1"),
  },
  {
    n: 86, id: "otluchki_po_vecheram", name: "Отлучки по вечерам", theme: "niti", level: "dolzhnostnoe", rises: "stol", kind: "sobytie",
    thread: { nit: "lyubov", step: "встречи" },
    where: ["derevnya"], when: "lyuboy",
    who: [rol("хозяин нити", "советник или его помощник", { thread: { nit: "lyubov", step: "встречи" }, pol: "m" }), rol("жена", "чужая жена"), slot("муж"), rol("старший", "староста деревни или советник сферы")],
    usl: [naNiti("хозяин нити", "lyubov", "встречи"), u.chelovek("semya", { rol: "жена", text: "чужая жена: любить нельзя" })],
    povod: "Нить «любовь», ступень «встречи», тайно: любить нельзя.",
    intro: "Помощник десятника по вечерам уходит «проверить вышку», а к вышке не доходит. В деревне шепчутся про жену мельника.",
    reshaet: roli("старший"),
    variants: [
      v("Перевести подальше", ["порядок"], "разлучили; работа хуже, обида", { nit: { nit: "lyubov", step: "разрыв" }, otnosheniya: [down("{хозяин нити}")] }),
      v("Знать и молчать", ["покой"], "тайна копится", { znayut: { nit: "lyubov", kto: "старший", v: 1 } }),
      v("Сказать с глазу на глаз", ["прямота"], "он отступится или затаится", { otlozhen: [{ esli: [u.chelovek("priznak", { rol: "хозяин нити", text: "по натуре" })], text: "он отступится или затаится", vetvi: [
          vt("отступится", { nit: { nit: "lyubov", kak: "vniz" } }, ["sovest", "strakh"]),
          vt("затаится", { nit: { nit: "lyubov", kak: "stoit" } }, ["chestnost-"]),
        ] }] }, { razgovor: "хозяин нити" }),
      v("Позвать жреца увещевать", ["вера"], "огласка ближе", { faktura: true }),
    ],
    traces: [tr("ushi", "отлучки по вечерам"), tr("vid", "сам не свой")],
    vyshe: "Мельник что-то заподозрил.",
    vysheUsl: [u.bylo("uznali", { rol: "муж", text: "мельник что-то заподозрил" })],
    dalshe: [{ text: "«Серьги не по жалованью»", card: "sergi_ne_po_zhalovanyu" }, { text: "«Муж вернулся раньше»", card: "muzh_vernulsya_ranshe" }],
    source: byDoc("по niti.md, 3.1"),
  },
  {
    n: 87, id: "sergi_ne_po_zhalovanyu", name: "Серьги не по жалованью", theme: "niti", level: "dolzhnostnoe", rises: "stol", kind: "sobytie",
    thread: { nit: "lyubov", step: "подарки и просьбы" },
    where: ["derevnya"], outside: "stavka", when: "torg", kogda: "sezon", whenNote: "после осеннего торга",
    who: [rol("хозяин нити", "человек на ступени «подарки и просьбы»", { thread: { nit: "lyubov", step: "подарки и просьбы" }, pol: "m" }), rol("девушка", "та, кому дарит"), rol("старший", "староста деревни или советник сферы")],
    usl: [naNiti("хозяин нити", "lyubov", "подарки и просьбы")],
    povod: "Нить «любовь», ступень «подарки и просьбы».",
    intro: "У девушки из верхней — серьги с камешками, каких в марке не носят. Подарил писарь. Жалованья писаря на такие не хватит.",
    reshaet: roli("старший"),
    variants: [
      v("Спросить, откуда серебро", ["порядок"], "если из казны — открывается «деньги»", { nit: { nit: "dengi" } }, { razgovor: "хозяин нити" }),
      v("Прибавить жалованья", ["забота", "щедрость"], "серебро — трата; нужда снята, «деньги» не откроются", { serebro: -1 }),
      v("Не замечать", ["покой"], "траты растут", { otlozhen: [{ esli: [u.chelovek("dostatok", { rol: "хозяин нити", net: true, text: "жалованья не хватает" })], text: "траты растут", pole: { nit: { nit: "dengi", step: "соблазн" } } }] }),
      v("Помочь сосватать", ["мягкость"], "нить к «сватовству», траты кончаются", { nit: { nit: "lyubov", step: "сватовство" } }),
    ],
    traces: [tr("vid", "серьги не по доходу"), tr("vedomost", "траты", { yasnost: "zametno" })],
    vyshe: "У писаря недостача.",
    vysheUsl: [u.khozyaystvo("nedostacha", { text: "у писаря недостача" })],
    dalshe: [{ text: "нить «деньги», ступень «соблазн» — подарки не по доходу", nit: "dengi", step: "соблазн" }],
    source: byDoc("по niti.md, 3.1 и 2.1"),
  },
  {
    n: 88, id: "prosit_dvor_pod_svadbu", name: "Просит двор под свадьбу", theme: "niti", level: "stol", kind: "sobytie",
    thread: { nit: "lyubov", step: "подарки и просьбы" },
    where: ["zamok"], when: "zhatva", kogda: "sezon", whenNote: "после жатвы",
    who: [slot("жених", { text: "видный или служилый" }), slot("отец", { text: "невесты" })],
    usl: [naNiti("жених", "lyubov", "подарки и просьбы"), u.dvor("pust", { text: "просит пустой двор" })],
    povod: "Нить «любовь», ступень «подарки и просьбы», любить можно.",
    intro: "Парень просит пустой двор: отец невесты отдаст её только за хозяина. Просит и замолвить слово перед отцом.",
    variants: [
      v(
        "Дать двор и замолвить слово", ["забота", "основа"], "плюс двор; если отец откажет — слово Сенешаля не сдержано при людях",
        { dvory: 1, otlozhen: [{ esli: [u.chelovek("priznak", { rol: "отец", text: "если отец откажет" })], text: "слово Сенешаля не сдержано при людях", vetvi: [vt("отец согласится", null, ["blizkie"]), vt("отец откажет — слово Сенешаля не сдержано при людях", { slovo: -1 }, ["gordost+"])] }] }, { razgovor: "отец" },
      ),
      v("Дать двор, но без слова", ["осторожность"], "пусть сватается сам", { dvory: 1 }),
      v("Отказать: дворы — для пришлых на льготу", ["порядок"], "парень в обиде, может уйти", { otnosheniya: [down("{жених}")], otlozhen: [{ esli: [u.chelovek("priznak", { rol: "жених", text: "по натуре" })], text: "может уйти", vetvi: [vt("уйдёт", { nit: { nit: "uyti" } }, ["gordost+"]), vt("останется с обидой", null, ["blizkie"])] }] }),
      v("Дать двор в долг до трёх урожаев", ["выгода"], "двор будет, жених должен марке", { dvory: 1 }),
    ],
    traces: [tr("mesto", "свадебный поезд, если сладилось"), tr("molva", "молва «Сенешаль сватает»")],
    dalshe: [{ text: "«свадьба» (пачка 4)", nit: "svadba" }, { text: "«свой двор» (пачка 4)", nit: "svoy_dvor" }],
    source: byDoc("по niti.md, 3.1; koncept-3.md, 3.2 и 8.1"),
  },
  {
    n: 89, id: "muzh_vernulsya_ranshe", name: "Муж вернулся раньше", theme: "niti", level: "stol", kind: "sobytie",
    thread: { nit: "lyubov", step: "огласка" },
    where: ["derevnya"], when: "sanny_put", kogda: "sezon",
    who: [slot("муж"), rol("жена", "жена"), rol("хозяин нити", "тот, кто к ней ходил", { thread: { nit: "lyubov", step: "огласка" }, pol: "m" }), tolpa("родня обоих", "rodnya")],
    usl: [naNiti("хозяин нити", "lyubov", "огласка")],
    povod: "Нить «любовь», ступень «огласка».",
    intro: "Мужик вернулся с обоза раньше срока и застал у себя чужого. Утром родня мужа у ворот замка: требуют суда. Деревня говорит только об этом.",
    variants: [
      v("Суд своих людей при сходе", ["порядок"], "виновный платит, у мужа остаётся «месть»", { nit: { nit: "mest" } }),
      v("Мировая между семьями", ["мир", "терпение"], "тихо, но обиды остаются", { otnosheniya: [downK("{муж}", "хозяин нити")] }, { razgovor: "муж" }),
      v("Отдать решать жрецу", ["вера"], "позор громче, жрец осуждает", { faktura: true }),
      v("Выслать любившего из марки", ["жёсткость"], "двор пустеет, муж доволен", { dvory: -1, otnosheniya: [up("{муж}")] }),
    ],
    traces: [tr("zhaloba", "жалоба у ворот", { yasnost: "yasno" }), tr("molva", "муж вернулся раньше срока и застал у себя чужого", { yasnost: "gromko" })],
    dalshe: [
      { text: "«драка»", nit: "draka" },
      { text: "«месть»", nit: "mest" },
      { text: "«уйти»", nit: "uyti" },
      { text: "был ребёнок — «ребёнок на стороне»", nit: "krov" },
    ],
    source: byDoc("по niti.md, 3.1"),
  },
  {
    n: 90, id: "ukhodit_kogda_priezzhayut_iz_stavki", name: "Уходит, когда приезжают из ставки", theme: "niti", level: "dolzhnostnoe", rises: "stol", kind: "sobytie",
    thread: { nit: "proshloe", step: "тихо живёт" },
    where: ["derevnya"], when: "lyuboy",
    who: [rol("пришлый", "пришлый со спящей нитью «прошлое»", { thread: { nit: "proshloe", step: "тихо живёт", spit: true }, pol: "m" }), slot("десятник", { text: "который заметил" }), slot("староста", { text: "или" })],
    usl: [naNiti("пришлый", "proshloe", "тихо живёт"), u.mir("proezzhiy", { text: "приехали гонец палаты, сборщица или обоз" })],
    povod: "Нить «прошлое», ступень «тихо живёт»; приехали гонец палаты, сборщица или обоз.",
    intro: "Староста говорит между делом: «Как гонец из ставки — так Мирон в лес по дрова. Третий раз уже». Говор у пришлого чужой, на руке шрам.",
    reshaet: roli("десятник", "староста"),
    variants: [
      v("Поговорить с ним наедине", ["терпение"], "по натуре откроется или замкнётся", { otlozhen: [{ esli: [u.chelovek("priznak", { rol: "пришлый", text: "по натуре" })], text: "по натуре откроется или замкнётся", vetvi: [vt("откроется", { znanie: raskr("его прошлое", "пришлый") }, ["obshchitelnost+"]), vt("замкнётся", null, ["obshchitelnost-"])] }] }, { razgovor: "пришлый" }),
      v("Написать в ставку, кто он", ["порядок"], "если его ищут — найдут", { otlozhen: [{ esli: [u.nit("derzhatel", { rol: "пришлый", nit: "proshloe", text: "если его ищут" })], text: "найдут", pole: { nit: { nit: "proshloe", step: "пришли" } } }] }),
      v("Не трогать", ["мир"], "живёт, как жил", { faktura: true }),
      v("Присмотреть через свои уши", ["любопытство"], "видно, кого он сторонится", { znanie: sled("видно, кого он сторонится", "пришлый", { kanal: "ushi" }) }),
    ],
    traces: [tr("prisutstvie", "уходит, когда приезжают из ставки", { yasnost: "smutno" })],
    vyshe: "Староста сказал Сенешалю, или его ищут.",
    vysheUsl: [u.bylo("postupok", { rol: "староста", text: "сказал Сенешалю" }), u.nit("derzhatel", { rol: "пришлый", nit: "proshloe", text: "его ищут" })],
    dalshe: [{ text: "нить «прошлое», ступень «весть» — при следующем поводе", nit: "proshloe", step: "весть" }],
    source: byDoc("по niti.md, 3.3"),
  },
  {
    n: 91, id: "staryy_tovarishch_u_perevoza", name: "Старый товарищ у перевоза", theme: "niti", level: "dolzhnostnoe", rises: "stol", kind: "sobytie",
    thread: { nit: "proshloe", step: "весть", vetv: "лихой" },
    where: ["perevoz", "korchma"], when: "lyuboy",
    who: [rol("пришлый", "пришлый с ветвью «лихой»", { thread: { nit: "proshloe", step: "весть", vetv: "лихой" } }), slot("старый_товарищ", { text: "человек лиха" }), slot("перевозчик")],
    usl: [naNiti("пришлый", "proshloe", "весть", "лихой"), u.likho("stupen", { slovo: "воруют", ot: true })],
    povod: "Нить «прошлое», ступень «весть»: лихо поднялось до «воруют» или «лихих людей».",
    intro: "У перевоза третий день сидит чужой и спрашивает про [пришлый:пришлого|пришлую] с верхней. Потом зовёт [пришлый:его|её] в корчму: «Укрой на ночь — по старой памяти».",
    decides: "пришлый",
    reshaet: roli("пришлый"),
    variants: [
      v("Укрыть", ["свои"], "приходит «Знается с лихими людьми», через него лихо вербует", { trait: "znaetsya_s_likhimi" }, { derzhit: ["strakh"] }),
      v("Прогнать", ["осторожность"], "товарищ уходит, но помнит", { otnosheniya: [downK("{старый_товарищ}", "пришлый")] }),
      v("Сказать десятнику", ["порядок", "верность"], "облава бьёт в цель, лихо падает; у товарищей — «месть»", { likho: -1, nit: { nit: "mest" } }),
      v("Уйти с ним", ["вольность"], "двор пустеет, лицо лиха прибавилось", { dvory: -1 }),
    ],
    traces: [tr("mesto", "чужой у перевоза"), tr("molva", "перевозчик ворчит")],
    vyshe: "Пришлый пришёл к Сенешалю сам, или облава.",
    vysheUsl: [u.bylo("postupok", { rol: "пришлый", text: "пришёл к Сенешалю сам" }), u.seneschal("reshenie", { text: "облава" })],
    dalshe: [{ text: "«Предупреди об облаве»", budet: "Предупреди об облаве" }, { text: "гнездо лиха (likho.md, 4)", zametka: true }],
    source: { ...asIs(64), po: "по niti.md, 3.3" },
  },
  {
    n: 92, id: "khram_trebuet_vydat", name: "Храм требует выдать", theme: "niti", level: "stol", kind: "sobytie",
    thread: { nit: "proshloe", step: "пришли", vetv: "беглый" },
    where: ["zamok"], when: "lyuboy",
    who: [rol("беглый", "беглый из храмового владения", { thread: { nit: "proshloe", step: "пришли", vetv: "беглый" } }), rol("посыльный", "посыльный храма"), slot("писарь")],
    usl: [naNiti("беглый", "proshloe", "пришли", "беглый")],
    povod: "Нить «прошлое», ступень «пришли», ветвь «беглый».",
    intro: "Посыльный храма с полудня требует выдать [беглый:беглого|беглую], что третий год сидит на дворе в нижней. Воевода на такие требования отвечает «люди вольные», палата — «рядитесь сами».",
    variants: [
      v("Не выдавать: «люди вольные»", ["смелость"], "беглый верен; слава места: «здесь не выдают»; храм в обиде", { otnosheniya: [up("беглый"), down("храм")], slava: { v: 1, slovo: "здесь не выдают" } }),
      v("Выдать", ["порядок"], "храм в долгу; двор пустеет, слава места падает", { dvory: -1, slava: { v: -1, storona: "prinimayut" } }),
      v("Заплатить выход", ["основа"], "серебро — трата; мир с храмом, тайне конец", { serebro: -1, nit: { nit: "proshloe", step: "откупить" } }),
      v("Тянуть, отсылая к воеводе", ["лукавство"], "храм ждёт, [беглый:беглый может уйти сам|беглая может уйти сама]", { otlozhen: [{ esli: [u.chelovek("priznak", { rol: "беглый", text: "по натуре" })], text: "беглый может уйти сам", vetvi: [vt("уйдёт сам", { dvory: -1 }, ["strakh"]), vt("останется ждать", null, ["smelost+"])] }] }, { bezSovesti: true }),
    ],
    traces: [tr([], "посыльный с грамотой у ворот", { yasnost: "yasno" })],
    dalshe: [
      { text: "слава места — поток пришлых (как в карточке 8)", card: "vtorye_synovya_bez_otpuska" },
      { text: "«Выход за беглого»", budet: "Выход за беглого" },
    ],
    source: asIs(49, 72),
  },
  {
    n: 93, id: "vypravka_ne_muzhitskaya", name: "Выправка не мужицкая", theme: "niti", level: "lichnoe", rises: "stol", kind: "sobytie",
    thread: { nit: "proshloe", step: "узнали", vetv: "лучшие дни" },
    where: ["zamok"], outside: "stavka", whereNote: "смотр, замок", when: "ledokhod", kogda: "srok",
    who: [rol("пришлый", "пришлый с ветвью «лучшие дни» — бывший служилый с заслугами", { thread: { nit: "proshloe", step: "узнали", vetv: "лучшие дни" }, pol: "m" }), slot("десятник"), rol("воевода", "воевода на смотру")],
    usl: [naNiti("пришлый", "proshloe", "узнали", "лучшие дни"), u.seneschal("gde", { delo: "smotr_po_ledokhodu", text: "смотр по ледоходу" })],
    povod: "Нить «прошлое», ступень «узнали»; смотр по ледоходу.",
    intro: "На смотру старый сотник воеводы узнал в батраке с выселок своего бывшего [=десятника]: «Так это ты нам мост на Сороке держал?» Батрак отмолчался, а молва уже пошла.",
    reshaet: SENESCHAL,
    variants: [
      v("Почтить наедине и не выдавать", ["терпение"], "верен Сенешалю", { otnosheniya: [up("пришлый")] }, { razgovor: "пришлый" }),
      v("Дать ему место по прежнему умению — помощником десятника", ["честолюбие"], "«Расправил плечи», десятник ревнует", { trait: "raspravil_plechi", otnosheniya: [downK("{десятник}", "пришлый")] }),
      v("Не трогать", ["покой"], "молва решит сама", { faktura: true }),
      v("Удержать, если зовут назад на службу", ["забота"], "серебро — трата; марка сохраняет умелого", { serebro: -1 }),
    ],
    traces: [tr("molva", "«а он-то, оказывается…»")],
    dalshe: [
      { text: "«Старый сотник зовёт»", budet: "Старый сотник зовёт" },
      { text: "у десятника — «подсидеть», если новичок метит на место", nit: "podsidet" },
    ],
    source: byDoc("по niti.md, 3.3"),
  },
  {
    n: 94, id: "rasskazy_o_rzhavtse", name: "Рассказы о Ржавце", theme: "niti", level: "lichnoe", rises: "stol", kind: "sobytie",
    thread: { nit: "proshloe", step: "узнали", vetv: "лучшие дни" },
    where: ["korchma"], when: "zima", kogda: "sezon",
    who: [rol("пришлый", "пришлый с ветвью «лучшие дни» — бывший искатель с Ржавца", { thread: { nit: "proshloe", step: "узнали", vetv: "лучшие дни" } })],
    usl: [naNiti("пришлый", "proshloe", "узнали", "лучшие дни"), u.seneschal("gde", { mesto: "korchma", text: "Сенешаль зашёл в корчму" })],
    povod: "Нить «прошлое», ступень «узнали»; Сенешаль зашёл в корчму.",
    intro: "В корчме человек с обожжёнными руками рассказывает про ярусы Ржавца так, как рассказывают только те, кто ходил вниз. Сенешаль всю жизнь мечтал стать искателем.",
    decides: "Сенешаль",
    reshaet: SENESCHAL,
    variants: [
      v("Слушать до утра", ["новое"], "желание «новое» у Сенешаля растёт (koncept-3.md, 13.3)", { chelovek: { kto: "Сенешаль", chto: "vesy", want: "novoe", v: 1 } }),
      v("Позвать в замок и расспросить о деле", ["любопытство"], "знание лабиринта ко второму акту", { znanie: sled("знание лабиринта ко второму акту", "пришлый") }, { razgovor: "пришлый" }),
      v("Дать место — ловчему в помощь или к острожку", ["основа"], "умелый человек при деле", { chelovek: { kto: "пришлый", chto: "krug", kuda: "blizhnie" } }),
      v("Уйти, не дослушав", ["прямота"], "долг — прежде мечты", { faktura: true }),
    ],
    traces: [tr("molva", "Сенешаль в корчме до утра")],
    dalshe: [{ text: "«Ушёл назад» — гильдейский двор зовёт", nit: "proshloe", step: "ушёл назад" }, { text: "собеседник для мечты Сенешаля", zametka: true }],
    source: { ...asIs(), po: "kraya/rzhavec.md; по niti.md, 3.3" },
  },
  // ---------- ходы «его светлости» (пачка 6.4) ----------
  {
    n: 95, id: "kniga_protiv_dela", name: "Книга против дела", theme: "sily", level: "stol", kind: "khod",
    sila: { sila: "svetlost", hod: 1 }, hod: { open: true },
    where: [], when: "ledokhod", kogda: "sezon",
    who: [slot("гонец", { text: "палаты" }), slot("подьячий", { text: "или" }), slot("писарь")],
    usl: [shkala("podozrenie", "присматривается", "подозревает", "шлёт ревизора")],
    povod: "Подозрение «присматривается» и выше; весна. По лору книги палаты отстают от жизни: в Липнягах по книге 60 дворов, на деле около двадцати.",
    byotPo: "условию «дворы» и подати — подать считают по книге",
    intro: "Гонец палаты: «В книге за маркой пятьдесят дворов, а не сорок четыре. Подать к осени — по книге».",
    decides: "Сенешаль",
    variants: [
      v("Отписка с правдой", ["порядок", "правда"], "книгу могут исправить, а могут и нет; расположение чуть вверх", { shkala: [shk("raspolozhenie", 1)], otlozhen: [{ esli: [u.mir("sluchay")], text: "книгу могут исправить, а могут и нет", vetvi: [vt("книгу исправят", { svedenie: { sila: "svetlost", o: "дворы", pravda: true, zheton: "подать" } }), vt("не исправят", null)] }] }),
      v("Отписка с прикрасой: пустые дворы записать «ушедшими до весны»", ["лукавство"], "подать меньше, в книге палаты ложь — тайна Сенешаля; тягота", {
        tyagota: true, tayna: { id: "lozh_v_otpiske" },
        otlozhen: [{ esli: [u.sila("vskrylos", { sila: "svetlost", text: "вскроется ложь" })], text: "расположение вниз, подозрение вверх резко", pole: { shkala: [shk("raspolozhenie", -1), shk("podozrenie", 1)] } }],
      }, { derzhit: ["strakh"] }),
      v("Промолчать и платить по книге", ["покой"], "серебро — трата", { serebro: -1 }),
      v("Ехать в ставку и счесть с подьячим", ["основа"], "дело «В ставку» на месяц; книга верна", { delo: "v_stavku" }),
    ],
    ispolnenie: "Отписку пишет писарь, и его натура решает, что дойдёт: хитрый присвоит заслугу, небрежный напутает.",
    traces: [tr([], "гонец у ворот", { yasnost: "yasno" })],
    shkaly: ["правда в отписке — расположение вверх", "вскроется ложь — расположение вниз, подозрение вверх резко"],
    dalshe: [{ text: "ход 11 «Ревизор»", card: "revizor" }, { text: "опора «Счёт дворов на месте» (121)", card: "schyot_dvorov_na_meste" }],
    source: { ...asIs(49, 50), po: "«Один месяц на бумаге»" },
  },
  {
    n: 96, id: "podvody_sena_ostrozhku", name: "Подводы сена острожку", theme: "sily", level: "stol", kind: "khod", tags: ["zapasy"],
    sila: { sila: "svetlost", hod: 2 }, hod: { open: true },
    where: [], when: "zima", kogda: "sezon",
    who: [slot("воевода", { text: "указом через гонца" }), slot("ключник")],
    usl: [],
    povod: "Любая ступень; зима, сено у острожков на исходе.",
    byotPo: "сену до ледохода; рукам и коням на неделю",
    intro: "Указ воеводы: две подводы сена острожку на росстани до Сретенья. На жетоне срок.",
    decides: "Сенешаль",
    variants: [
      v("Отправить в срок", ["порядок"], "сена в марке впритык; расположение вверх, воевода запомнит", { seno: "сена в марке впритык", shkala: [shk("raspolozhenie", 1)] }),
      v("Отправить одну и отписать правду, почему одну", ["правда"], "расположение не падает, если отписка честная", { faktura: true }),
      v("Зачесть в долг казны за головные", ["лукавство", "выгода"], "палата «сочтёт» не скоро, часть пропадёт", { otlozhen: [{ esli: [], srok: "не скоро", text: "палата «сочтёт», часть пропадёт" }] }),
      v("Не отправлять", ["покой"], "жетон сорван, расположение вниз", { zhetonHod: { zheton: "подводы сена острожку", chto: "sorvan" }, shkala: [shk("raspolozhenie", -1)] }),
    ],
    ispolnenie: "Везёт обозник или служилый; ключник по натуре может отгрузить подмокшее.",
    traces: [tr([], "жетон на дорожке"), tr("mesto", "стог в замке тает")],
    shkaly: ["в срок — расположение вверх", "сорван — вниз"],
    dalshe: [{ text: "27 «Сено палаты»", card: "seno_palaty" }, { text: "«Хватит ли сена до ледохода»", budet: "Хватит ли сена до ледохода" }],
    source: { ...asIs(50), po: "«Один год на бумаге»" },
  },
  {
    n: 97, id: "pishi_ukhodyashchikh", name: "Пиши уходящих", theme: "sily", level: "stol", kind: "khod",
    sila: { sila: "svetlost", hod: 3 }, hod: { open: true },
    where: [], when: "lyuboy", whenNote: "любой месяц, когда дворы уходят",
    who: [slot("воевода", { text: "указом" }), slot("писарь"), slot("староста")],
    usl: [u.ili(u.dvor("sobiraetsya_uyti"), u.dvor("ushyol"))],
    povod: "В марке двор «собирается уйти» или ушёл; подозрение любое.",
    byotPo: "знанию палаты — она увидит настоящий счёт дворов",
    intro: "Указ: писать каждый уходящий двор — кто, откуда, сколько душ, куда. Список — в палату.",
    decides: "Сенешаль",
    variants: [
      v("Писать всех", ["порядок", "правда"], "палата видит правду; расположение вверх, подозрение не растёт", { shkala: [shk("raspolozhenie", 1)] }),
      v("Писать «ушёл до весны» тех, кто, может, вернётся", ["мягкость"], "дворов на бумаге больше; если вскроется — ложь в книге", {
        otlozhen: [{ esli: [u.sila("vskrylos", { sila: "svetlost", text: "если вскроется" })], text: "ложь в книге", pole: { shkala: [shk("podozrenie", 1)] } }],
      }, { derzhit: ["sovest", "strakh"] }),
      v("Писать не всех", ["лукавство"], "тайна Сенешаля; тягота", { tyagota: true, tayna: { id: "lozh_v_otpiske" } }, { derzhit: ["strakh"] }),
      v("Тянуть с исполнением", ["покой"], "указ лежит, расположение вниз понемногу", { shkala: [shk("raspolozhenie", -1)] }),
    ],
    ispolnenie: "Писарь и старосты пишут по своим натурам: староста, что «выгораживает», забудет своих.",
    traces: [tr("vedomost", "список у писаря")],
    shkaly: ["честный список — подозрение вниз", "расхождение со счётом — вверх"],
    dalshe: [{ text: "7 «Ушёл до весны»", card: "ushyol_do_vesny" }, { text: "опора «Счёт дворов на месте»", card: "schyot_dvorov_na_meste" }],
    source: { ...asIs(), po: "kraya/polosa.md; kraya/issola.md (подьячий на Зыбке)" },
  },
  {
    n: 98, id: "rassprosy_na_torgu", name: "Расспросы на торгу", theme: "sily", kind: "khod",
    sila: { sila: "svetlost", hod: 4 }, hod: { open: false },
    where: [], when: "torg", kogda: "srok", whenNote: "осенний торг, смотр",
    who: [slot("сборщица"), slot("подьячий", { text: "или" }), tolpa("обозники, служилые, старосты марки", "marka")],
    usl: [shkala("podozrenie", "присматривается", "подозревает", "шлёт ревизора"), u.vremya("mesyatsy", { mesyatsy: ["torg", "ledokhod"] })],
    povod: "Подозрение «присматривается» и выше.",
    chtoDelaet: "На торгу и на смотре расспрашивает людей марки — сколько дворов, кто ушёл, как платят, что говорят о Сенешале.",
    byotPo: "знанию палаты — сведения о марке",
    variants: [],
    ispolnenie: "Что узнают, зависит от тех, кого спросили: «Язык без костей» выложит и лишнее, «Молчун» — ничего, обиженный на Сенешаля — с прибавкой.",
    traces: [tr("ushi", "«сборщица спрашивала про дворы» — обозник или староста расскажет, если спросить", { yasnost: "smutno" })],
    shkaly: ["сведения палаты прибавляются", "ложь в отписке, совпавшая с расспросами, — подозрение вверх"],
    dalshe: [{ text: "ход 1 «Книга против дела»", card: "kniga_protiv_dela" }, { text: "или 11 «Ревизор»", card: "revizor" }],
    source: byDoc("по sily.md, 14.6"),
  },
  {
    n: 99, id: "ishchut_kto_napishet", name: "Ищут, кто напишет", theme: "sily", kind: "khod",
    sila: { sila: "svetlost", hod: 5 }, hod: { open: false },
    where: [], when: "lyuboy",
    who: [slot("подьячий"), slot("сборщица", { text: "или" }), rol("советник", "советник с подходящей натурой")],
    usl: [
      shkala("podozrenie", "подозревает"),
      u.ili(u.otnosheniya("obida", { rol: "советник" }), u.chelovek("priznak", { rol: "советник", pole: "chestolyubie+" }), u.nit("idyot", { rol: "советник", nit: "dolg" })),
    ],
    povod: "Подозрение «подозревает»; в совете есть человек с обидой, честолюбием или долгом.",
    chtoDelaet: "Открывает у советника нить «соглядатай» — «пиши в палату, что видишь, тебе зачтётся».",
    byotPo: "тайнам Сенешаля — у палаты появляется глаз в марке",
    variants: [],
    ispolnenie: "«Себе на уме» и обиженный соглашаются легко; «Держит слово» и верный откажут — и, может, скажут Сенешалю.",
    traces: [tr("ushi", "советник ездит в ставку чаще прежнего"), tr("ushi", "письма с обозом", { yasnost: "smutno" })],
    shkaly: ["у палаты агент", "подозрение растёт быстрее"],
    dalshe: [
      { text: "нить «соглядатай», ступень «пишет»", nit: "soglyadatay", step: "пишет" },
      { text: "того, кто пишет в палату, не судят (niti.md, 3.4) — убрать с места, перекупить, кормить ложью", zametka: true },
    ],
    source: byDoc("по sily.md, 5 и 14.6"),
  },
  {
    n: 100, id: "podyachiy_v_pomoshch", name: "Подьячий в помощь", theme: "sily", level: "stol", kind: "khod",
    sila: { sila: "svetlost", hod: 6 }, hod: { open: true },
    where: [], when: "lyuboy",
    who: [slot("подьячий"), slot("писарь")],
    usl: [shkala("podozrenie", "присматривается", "подозревает", "шлёт ревизора")],
    povod: "Подозрение «присматривается» и выше.",
    byotPo: "писарской — у палаты свои глаза в книгах",
    intro: "Палата шлёт подьячего «помогать писарю с книгами до торга». Жить ему в замке, есть за столом челяди.",
    decides: "Сенешаль",
    variants: [
      v("Принять и показать всё", ["правда"], "подозрение падает, если нечего прятать; писарь в обиде на надзор", { ramka: { nadzor: { kto: "подьячий", za: "писарь" } }, otnosheniya: [down("{писарь}")], shkala: [shk("podozrenie", -1)] }),
      v("Принять и приставить к нему воспитанника", ["лукавство", "осторожность"], "видно, что он пишет", { znanie: sled("видно, что он пишет", "подьячий", { kanal: "ushi" }) }, { bezSovesti: true }),
      v("Принять и кормить ложью", ["лукавство"], "тягота; если поймёт — беда", { tyagota: true, tayna: { id: "kormil_lozhyu" }, otlozhen: [{ esli: [u.bylo("uznali", { rol: "подьячий", text: "если поймёт" })], text: "беда" }] }, { derzhit: ["strakh"] }),
      v("Отказать: «справляемся сами»", ["гордость"], "расположение вниз", { shkala: [shk("raspolozhenie", -1)] }),
    ],
    ispolnenie: "Подьячий по натуре: честный пишет, что видит; ленивый — что скажут; берущий намекает.",
    traces: [tr("mesto", "чужой человек в писарской")],
    shkaly: ["отказ — расположение вниз", "ничего не нашёл — подозрение вниз"],
    dalshe: [{ text: "нить «посулы» у подьячего, если он берущий", nit: "posuly" }, { text: "61 «Книга против закрома»", card: "kniga_protiv_zakroma" }],
    source: byDoc("по sily.md, 14.5"),
  },
  {
    n: 101, id: "otsrochka_u_sborshchitsy", name: "Отсрочка у сборщицы", theme: "sily", level: "stol", kind: "khod",
    sila: { sila: "svetlost", hod: 7 }, hod: { open: true },
    where: [], when: "torg", kogda: "srok",
    who: [slot("сборщица")],
    usl: [shkala("raspolozhenie", "довольна", "ждёт"), u.khozyaystvo("nuzhda_pered_podatyu", { text: "подати не хватает" })],
    povod: "Расположение «довольна» или «ждёт»; подати не хватает.",
    byotPo: "жетону подати",
    intro: "Сборщица говорит наедине: отсрочить подать до санного пути можно. Но палате нужна услуга: взять на службу её родича или принять подать мёдом по её цене.",
    decides: "Сенешаль",
    variants: [
      v("Взять родича", ["мир"], "жетон отложен; при Сенешале чужой человек с роднёй в палате", { zhetonHod: { zheton: "подать", chto: "sdvinut" } }),
      v("Подать мёдом по её цене", ["выгода"], "мёда уходит больше, чем стоит подать", { podat: { chto: "myod" } }),
      v("Отказаться и платить в срок", ["правда", "гордость"], "серебро — большая трата; расположение вверх", { serebro: -2, shkala: [shk("raspolozhenie", 1)] }),
      v("Просить отсрочку без встречного требования", ["смирение"], "расположение вниз — «просьба без встречного»", { shkala: [shk("raspolozhenie", -1)] }, { razgovor: "сборщица" }),
    ],
    ispolnenie: "Сборщица по натуре: держит слово или «забудет» отсрочку в Ваделе.",
    traces: [tr([], "жетон сдвинут на дорожке")],
    shkaly: ["услуга — расположение не падает", "на сборщице — нить романа, если она идёт"],
    dalshe: [{ text: "родич сборщицы — человек палаты в марке (скамейка)", zametka: true }, { text: "роман (koncept-3.md, 13.4)", zametka: true }],
    source: byDoc("«Один год на бумаге»", 52),
  },
  {
    n: 102, id: "milost_po_nuzhde", name: "Милость по нужде", theme: "sily", level: "stol", kind: "khod",
    sila: { sila: "svetlost", hod: 8 }, hod: { open: true },
    where: [], when: "lyuboy", whenNote: "после беды или съезда",
    who: [slot("воевода", { text: "или гонец палаты" })],
    usl: [shkala("raspolozhenie", "довольна"), u.ili(u.mir("beda", { text: "пожар, волчья зима" }), u.mir("vest", { text: "съезд у его светлости дал денег на остроги" }))],
    povod: "Расположение «довольна»; в марке беда — пожар, волчья зима, — или съезд у его светлости дал денег на остроги.",
    byotPo: "беде — помогает, но с условием",
    intro: "Воевода шлёт служилого на зиму и полсотни монет «на острог, по нужде» — с отчётом к весне, на что ушло.",
    decides: "Сенешаль",
    variants: [
      v("Всё — на острог и отчёт по правде", ["порядок", "основа"], "острог крепче, расположение вверх", { shkala: [shk("raspolozhenie", 1)], ukrytie: { derevnya: "zamok", v: 1 } }),
      v("Часть — на хлеб деревне", ["забота"], "отчёт приукрашен — тайна; тягота", { tyagota: true, tayna: { id: "lozh_v_otpiske" } }, { derzhit: ["sovest", "strakh"] }),
      v("Служилого поставить на дорогу, а не на стену", ["выгода"], "лихо на дороге падает, стена слабее", { likho: -1, ukrytie: { derevnya: "zamok", v: -1 } }),
      v("Отказаться в пользу соседей, которым хуже", ["мир", "щедрость"], "доверие соседей вверх, марка без помощи", { doverie: 1 }),
    ],
    ispolnenie: "Деньги приходят поздно и обрезанной монетой (лор).",
    traces: [tr("mesto", "служилый воеводы в замке")],
    shkaly: ["отчёт честный — расположение вверх"],
    dalshe: [{ text: "ход 11 «Ревизор» проверит, куда ушло", card: "revizor" }],
    source: { ...asIs(49, 52), po: "kraya/issola.md" },
  },
  {
    n: 103, id: "smotr_po_ledokhodu", name: "Смотр по ледоходу", theme: "sily", level: "stol", kind: "khod",
    sila: { sila: "svetlost", hod: 9 }, hod: { open: true, openNote: "открытый, в срок дорожки" },
    where: [], when: "ledokhod", kogda: "srok", whenNote: "ледоход, каждый год",
    who: [slot("воевода"), slot("десятник"), tolpa("люди марки", "marka")],
    usl: [u.zheton("lezhit", { zheton: "люди к смотру" })],
    povod: "Ледоход; жетон «люди к смотру»: человек с десяти дворов, конный с двадцати.",
    byotPo: "условию «смотр»",
    intro: "Воевода принимает людей и коней. Одного конного не хватает: конь захромал в пути.",
    decides: "Сенешаль",
    variants: [
      v("Сказать как есть", ["правда"], "воевода решает по памяти о честности управителя: «конь захромал — принять»", { otlozhen: [{ esli: [u.otnosheniya("dobro", { rol: "воевода", text: "память воеводы о честности управителя" })], text: "«конь захромал — принять»" }] }, { razgovor: "воевода" }),
      v("Выставить за конного чужого коня", ["лукавство"], "принят; если узнают — недоимка и ложь", {
        otlozhen: [{ esli: [u.bylo("uznali")], text: "недоимка и ложь", pole: { zhetonHod: { zheton: "люди к смотру", chto: "sorvan" }, shkala: [shk("raspolozhenie", -1)] } }],
      }, { derzhit: ["strakh"] }),
      v("Просить отсрочки до межени", ["смирение"], "жетон сдвинут, воевода запомнит просьбу", { zhetonHod: { zheton: "люди к смотру", chto: "sdvinut" } }, { razgovor: "воевода" }),
      v("Промолчать", ["покой"], "недоимка в книгу смотра", { zhetonHod: { zheton: "люди к смотру", chto: "sorvan" }, shkala: [shk("raspolozhenie", -1)] }),
    ],
    ispolnenie: "Воевода по лору сух, слушает много; честного помнит.",
    traces: [tr("vedomost", "книга смотра", { note: "палаты" })],
    shkaly: ["без недоимки — расположение вверх", "недоимка — вниз"],
    dalshe: [{ text: "71 «Кого на смотр»", card: "kogo_na_smotr" }, { text: "нить «прошлое» у пришлого — на смотру узнают", nit: "proshloe" }],
    source: { ...asIs(), po: "kraya/polosa.md; «Один месяц на бумаге»" },
  },
  {
    n: 104, id: "sluzhilykh_na_dorogu", name: "Служилых на дорогу", theme: "sily", level: "stol", kind: "khod",
    sila: { sila: "svetlost", hod: 10 }, hod: { open: true },
    where: [], when: "lyuboy", whenNote: "после вестей о лихих людях",
    who: [slot("воевода"), slot("десятник")],
    usl: [u.likho("stupen", { slovo: "лихие люди", text: "купцы объезжают марку" })],
    povod: "Лихо на дороге «лихие люди»; купцы объезжают марку.",
    byotPo: "рукам и страже марки; лиху на дороге",
    intro: "Указ воеводы: дать четверых служилых в дозор на дорогу до торга. На дороге у марки шалят, купцы идут в объезд.",
    decides: "Сенешаль",
    variants: [
      v("Дать четверых", ["порядок"], "лихо на дороге падает, у стены людей меньше", { likho: -1, ruki: { kto: "четверо служилых", do: "до торга" } }),
      v("Дать двоих и бывалых за серебро", ["основа"], "серебро — трата; лихо падает", { serebro: -1, likho: -1, ruki: { kto: "двое служилых", do: "до торга" } }),
      v("Отписать, что людей нет", ["покой"], "воевода пишет в палату — расположение вниз", { shkala: [shk("raspolozhenie", -1)] }),
      v("Дать, но [десятник:десятника|десятницу] с ними", ["смелость"], "облава вернее, замок без десятника", { ruki: { kto: "четверо служилых и десятник", do: "до торга" } }),
    ],
    ispolnenie: "Служилые по натуре: смелые ловят, ленивые стоят у корчмы.",
    traces: [tr("mesto", "купцы снова идут через марку")],
    shkaly: ["исполнено — расположение вверх", "у Ратши ход 5 бьёт слабее"],
    dalshe: [{ text: "«Кормить лихо» (111)", card: "kormit_likho" }],
    source: byDoc("по likho.md, 8"),
  },
  {
    n: 105, id: "revizor", name: "Ревизор", theme: "sily", level: "stol", kind: "khod",
    sila: { sila: "svetlost", hod: 11 }, hod: { open: true },
    where: [], when: "lyuboy", whenNote: "через месяц-другой после ступени «шлёт ревизора»",
    who: [slot("ревизор", { text: "человек из генератора под эту роль" }), slot("писарь"), slot("ключник")],
    usl: [shkala("podozrenie", "шлёт ревизора")],
    povod: "Подозрение «шлёт ревизора».",
    byotPo: "книгам, запасам, счёту дворов, тайнам Сенешаля",
    intro: "Приехал ревизор палаты: считает дворы, смотрит книги и кладовые. Пробудет две недели.",
    decides: "Сенешаль",
    variants: [
      v(
        "Открыть всё", ["правда"], "ничего не нашёл — подозрение падает до «присматривается»; нашёл — пеня",
        { shkala: [shk("podozrenie", -1)], otlozhen: [{ esli: [u.sila("vskrylos", { sila: "svetlost", text: "нашёл" })], text: "пеня", card: "penya_i_vygovor" }] },
      ),
      v("Водить по исправному и прятать слабое", ["лукавство"], "тягота; найдёт — вдвое", {
        tyagota: true,
        otlozhen: [{ esli: [u.sila("vskrylos", { sila: "svetlost", text: "найдёт" })], text: "вдвое", card: "penya_i_vygovor" }],
      }, { derzhit: ["strakh"] }),
      v("Угощать и почитать", ["мягкость"], "ленивого и берущего это смягчит, честного — насторожит", { otlozhen: [{ esli: [u.chelovek("priznak", { rol: "ревизор", text: "по натуре" })], text: "ленивого и берущего это смягчит, честного — насторожит", vetvi: [
          vt("ленивого и берущего смягчит", { shkala: [shk("podozrenie", -1)] }, ["chestnost-", "pokoy"]),
          vt("честного насторожит", { shkala: [shk("podozrenie", 1)] }, ["chestnost+"]),
        ] }] }, { razgovor: "ревизор" }),
      v("Дать посул", ["выгода", "лукавство"], "берущий возьмёт и напишет «урону нет»; тайна, тягота; всплывёт — опала", { tyagota: true, tayna: { id: "posul_predstavitelyu" }, otlozhen: [{ esli: [u.sila("vskrylos", { sila: "svetlost", text: "всплывёт посул" })], text: "опала" }] }, { derzhit: ["strakh"] }),
    ],
    ispolnenie: "Натура ревизора: честный найдёт и запишет, ленивый сочтёт по книге, берущий поторгуется.",
    traces: [tr("mesto", "ревизор в замке"), tr("ushi", "его разговоры с людьми")],
    shkaly: ["ничего не нашёл — подозрение вниз", "нашёл — ход 12 «Пеня и выговор»"],
    dalshe: [{ text: "50 «Приписка»", card: "pripiska" }, { text: "ход 12", card: "penya_i_vygovor" }],
    source: byDoc("по sily.md, 14.4"),
  },
  {
    n: 106, id: "penya_i_vygovor", name: "Пеня и выговор", theme: "sily", level: "stol", kind: "khod",
    sila: { sila: "svetlost", hod: 12 }, hod: { open: true },
    where: [], when: "lyuboy", whenNote: "после того, как вскрылось",
    who: [rol("гонец", "гонец палаты с указом")],
    usl: [u.sila("vskrylos", { sila: "svetlost", text: "недоимка, излишек, ложь в отписке, доля у лиха" })],
    povod: "Вскрылось — недоимка, излишек, ложь в отписке, доля у лиха.",
    byotPo: "серебру, слову Сенешаля, приговору года",
    // {вина} — за что указ, словом повода: недоимка, излишек, ложь в книге, доля у лиха (И37г4; src/data/marka/sily.ts, VINY)
    intro: "Указ палаты: пеня за {вина} и выговор управителю. Указ прочтут у храма.", vstavki: ["вина"],
    decides: "Сенешаль",
    variants: [
      v("Заплатить и повиниться", ["правда", "смирение"], "серебро — трата; расположение не падает ниже", { serebro: -1 }),
      v("Заплатить и оправдаться отпиской", ["гордость"], "если довод верный, выговор снимут", { otlozhen: [{ esli: [u.sila("vskrylos", { sila: "svetlost", net: true, text: "если довод верный" })], text: "выговор снимут" }] }),
      v("Просить у сборщицы отсрочки пени", ["выгода"], "встречное требование", { otlozhen: [{ esli: [], text: "встречное требование", card: "otsrochka_u_sborshchitsy" }] }),
      v(
        "Ехать в Ваделу оправдываться в глаза", ["смелость"], "шесть декад отлучки; довод против Ратши, если донос был его",
        { delo: "v_vadelu", otlozhen: [{ esli: [u.sila("khod", { sila: "ratsha", hod: 2, text: "если донос был его" })], text: "довод против Ратши", pole: { shkala: [shk("ves", -1)] } }] },
      ),
    ],
    ispolnenie: "За долю у лиха — вдвое и опала; за крупное — снятие (likho.md, 8).",
    traces: [tr("molva", "указ читают у храма — слышит вся марка"), tr("mesto", "деревни ворчат", { poTekstu: true })],
    shkaly: ["расположение вниз на ступень", "у Ратши вес вверх, если донос его"],
    dalshe: [{ text: "приговор года — «на заметке» (119)", card: "prigovor_goda" }],
    source: byDoc("по likho.md, 8"),
  },
  // ---------- ходы Ратши (пачка 6.4) ----------
  {
    n: 107, id: "poit_sluzhilykh", name: "Поить служилых", theme: "sily", kind: "khod",
    sila: { sila: "ratsha", hod: 1 }, hod: { open: false },
    where: [], when: "ledokhod", kogda: "srok", whenNote: "смотр, осенний торг",
    who: [rol("Ратша", "Ратша"), slot("его человек", { text: "или" }), slot("служилый", { text: "марки — пьющий или болтливый" })],
    usl: [shkala("napor", "копает", "давит", "ва-банк"), u.vremya("mesyatsy", { mesyatsy: ["ledokhod", "torg"] }), u.bylo("sobytie", { rol: "служилый", text: "служилые марки в корчме ставки" })],
    povod: "Напор «копает» и выше; служилые марки в корчме ставки.",
    chtoDelaet: "Угощает и слушает.",
    byotPo: "знанию Ратши — ямы, конные, кто пьёт, кто должен",
    variants: [],
    ispolnenie: "«Молчун» не скажет ничего, «Язык без костей» выложит и лишнее; на нити «пьянство» — болтает.",
    traces: [tr("ushi", "служилые вернулись с похмелья и с гостинцем", { yasnost: "smutno" }), tr("doklad", "десятник, если спросить, скажет, что кто-то угощал", { poTekstu: true })],
    shkaly: ["у Ратши сведения (ясно или заметно)"],
    dalshe: [{ text: "ход 2 «Письмо в палату» через месяц", card: "pismo_v_palatu" }, { text: "84 «Пропил долю»", card: "propil_dolyu" }],
    source: byDoc("«Один месяц на бумаге»"),
  },
  {
    n: 108, id: "pismo_v_palatu", name: "Письмо в палату", theme: "sily", kind: "khod",
    sila: { sila: "ratsha", hod: 2 }, hod: { open: false },
    where: [], when: "lyuboy", whenNote: "любой месяц, есть сведение",
    who: [rol("Ратша", "Ратша")],
    usl: [u.sila("svedenie", { sila: "ratsha", text: "сведение против Сенешаля" })],
    povod: "У Ратши есть сведение против Сенешаля.",
    chtoDelaet: "Донос в палату: недорытые ямы, нехватка конных, недоимка, слух о доле.",
    byotPo: "подозрению палаты",
    variants: [],
    ispolnenie: "Сила доноса — ясность сведения × вес Ратши: «не слушают» — почти ничего, «верят» — даже смутное.",
    traces: [tr([], "через месяц-другой — гонец спрашивает о том, что знал только Ратша"), tr("molva", "слух «Ратша был в палате»", { note: "с искажением" })],
    shkaly: ["подозрение палаты вверх", "не подтвердился — вес Ратши вниз (агента кормили ложью — тем более)"],
    dalshe: [
      { text: "ход палаты 1", card: "kniga_protiv_dela" },
      { text: "ход палаты 4", card: "rassprosy_na_torgu" },
      { text: "ход палаты 11", card: "revizor" },
    ],
    source: byDoc("по sily.md, 15.6"),
  },
  {
    n: 109, id: "dary_pistsam", name: "Дары писцам", theme: "sily", kind: "khod",
    sila: { sila: "ratsha", hod: 3 }, hod: { open: false },
    where: [], when: "sanny_put", kogda: "srok", whenNote: "перед приговором года",
    who: [rol("Ратша", "Ратша"), slot("подьячий", { text: "или писец палаты" })],
    usl: [shkala("napor", "ждёт", "копает", "давит", "ва-банк")],
    povod: "Напор «ждёт» и выше; санный путь.",
    chtoDelaet: "Везёт дары писцам палаты; у берущего открывается нить «посулы», где дающий — Ратша.",
    byotPo: "весу Ратши в палате",
    variants: [],
    ispolnenie: "Честный писец дар вернёт — и запомнит; берущий станет рычагом.",
    traces: [tr([], "почти никаких", { zametka: true }), tr("prisutstvie", "сборщица может обмолвиться, что Ратшу в палате «слушают»", { yasnost: "smutno", poTekstu: true })],
    shkaly: ["вес вверх", "долг Ратши растёт — напор вверх"],
    dalshe: [{ text: "приговор года (119): при весе «верят» доносы бьют сильнее", card: "prigovor_goda" }],
    source: byDoc("по sily.md, 15.4"),
  },
  {
    n: 110, id: "skupit_dolgi", name: "Скупить долги", theme: "sily", kind: "khod",
    sila: { sila: "ratsha", hod: 4 }, hod: { open: false, otkrytaya: "zaimodavets_na_osennem_torge" },
    where: [], when: "torg", kogda: "srok",
    who: [slot("заимодавец", { text: "в доле с Ратшей" })],
    usl: [u.khozyaystvo("dolgi", { text: "у людей марки долги прежним кредиторам" })],
    povod: "У людей марки долги прежним кредиторам.",
    chtoDelaet: "Скупает долги людей марки и держит их сам.",
    byotPo: "людям — должники становятся рычагами",
    variants: [],
    ispolnenie: "Открытая сторона хода — карточка 45 «Заимодавец на осеннем торге».",
    traces: [tr("molva", "«долги купили»")],
    shkaly: ["у Ратши рычаги", "агенты из должников (15.5)"],
    dalshe: [{ text: "нить «долг», ступень «на крючке»", nit: "dolg", step: "на крючке" }],
    source: asIs(9, 52),
  },
  {
    n: 111, id: "kormit_likho", name: "Кормить лихо", theme: "sily", kind: "khod",
    sila: { sila: "ratsha", hod: 5 }, hod: { open: false },
    where: [], when: "ledokhod", kogda: "srok", whenNote: "перед смотром и податью",
    who: [slot("его человек"), slot("вожак", { text: "лиха" })],
    usl: [shkala("napor", "давит"), u.vremya("mesyatsy", { mesyatsy: ["ledokhod", "torg"] })],
    povod: "Напор «давит».",
    chtoDelaet: "Платит вожаку — шалить на дороге у марки перед смотром и податью.",
    byotPo: "дороге и торгу — купцы объезжают, подать недобрана; лихо растёт",
    variants: [],
    ispolnenie: "Вожак по натуре: жадный шалит сверх уговора, осторожный — меньше.",
    traces: [tr("mesto", "купцы в объезд, ограбленный обоз", { yasnost: "yasno" }), tr("ushi", "у вожака серебро не по добыче"), tr([], "след к Ратше — только через вожака или его человека", { zametka: true })],
    shkaly: ["лихо на дороге растёт", "у палаты — ход 10 «Служилых на дорогу»", "долг Ратши растёт"],
    dalshe: [
      { text: "49 «Вожак у острожка»", card: "vozhak_u_ostrozhka" },
      { text: "главный ход Ратши — «пустая дорога» (120)", card: "glavnyy_khod_ratshi" },
    ],
    source: byDoc("по likho.md, 8"),
  },
  {
    n: 112, id: "priezzhiy_igrok", name: "Приезжий игрок", theme: "sily", kind: "khod",
    sila: { sila: "ratsha", hod: 6 }, hod: { open: false },
    where: [], when: "ledokhod", kogda: "srok", whenNote: "перед смотром",
    who: [slot("его человек"), slot("игрок", { text: "заезжий в корчме марки или ставки" }), tolpa("служилые", "sluzhilye")],
    usl: [shkala("napor", "копает", "давит", "ва-банк")],
    povod: "Напор «копает» и выше.",
    chtoDelaet: "Заезжий игрок обыгрывает служилых в кости перед смотром — у них нет на сбрую и коня.",
    byotPo: "смотру и служилым — нить «азарт»",
    variants: [],
    ispolnenie: "Служилые по натуре: вольные и вспыльчивые садятся, осторожные — нет.",
    traces: [tr("molva", "игра в корчме по ночам"), tr("mesto", "служилый продаёт сбрую")],
    shkaly: ["у Ратши должники среди служилых"],
    dalshe: [{ text: "нить «азарт»", nit: "azart" }, { text: "смотр с недоимкой (103)", card: "smotr_po_ledokhodu" }],
    source: byDoc("по niti.md, 2.3"),
  },
  {
    n: 113, id: "pustit_slukh", name: "Пустить слух", theme: "sily", kind: "khod",
    sila: { sila: "ratsha", hod: 7 }, hod: { open: false },
    where: [], when: "lyuboy",
    who: [slot("его человек"), tolpa("корчма, торг, обозники", "marka")],
    usl: [shkala("napor", "копает", "давит", "ва-банк")],
    povod: "Напор «копает» и выше.",
    chtoDelaet: "Пускает слух: «пустые марки продают графам», «марку всё равно отдадут».",
    byotPo: "дворам — собираются уйти",
    variants: [],
    ispolnenie: "Слух идёт по людям; доверчивые и боящиеся верят первыми.",
    traces: [tr("mesto", "деревня «ворчит» без видимой причины"), tr("molva", "в корчме повторяют слух")],
    shkaly: ["дворы вниз, если слух не сбит"],
    dalshe: [{ text: "10 «„Пустые марки продают графам“»", card: "pustye_marki_prodayut_grafam" }, { text: "ход 10 «Сманить двор»", card: "smanit_dvor" }],
    source: asIs(53),
  },
  {
    n: 114, id: "nayti_obizhennogo", name: "Найти обиженного", theme: "sily", kind: "khod",
    sila: { sila: "ratsha", hod: 8 }, hod: { open: false },
    where: [], when: "lyuboy",
    who: [slot("его человек"), rol("обиженный", "обиженный")],
    usl: [u.otnosheniya("obida", { rol: "обиженный", text: "снятый, наказанный, обойдённый" })],
    povod: "В марке есть обиженный на Сенешаля — снятый, наказанный, обойдённый.",
    chtoDelaet: "Находит обиженного и открывает у него «месть», а через неё — «соглядатая».",
    byotPo: "тайнам Сенешаля — у Ратши глаз в марке",
    variants: [],
    ispolnenie: "«Злопамятный» соглашается, «Отходчивый» — нет; верность Сенешалю держит.",
    traces: [tr("ushi", "обиженный ездит в ставку"), tr("ushi", "чужой у [обиженный:его|её] двора")],
    shkaly: ["у Ратши агент (до двух)"],
    dalshe: [{ text: "нить «месть»", nit: "mest" }, { text: "нить «соглядатай»", nit: "soglyadatay" }],
    source: byDoc("по sily.md, 15.5"),
  },
  {
    n: 115, id: "podderzhat_togo_kto_metit", name: "Поддержать того, кто метит", theme: "sily", kind: "khod",
    sila: { sila: "ratsha", hod: 9 }, hod: { open: false },
    where: [], when: "lyuboy",
    who: [rol("Ратша", "Ратша"), rol("хозяин нити", "тот, кто метит", { thread: { nit: "podsidet" } })],
    usl: [u.nit("idyot", { rol: "хозяин нити", nit: "podsidet" })],
    povod: "У советника или помощника идёт нить «подсидеть».",
    chtoDelaet: "Подбрасывает ему промахи соперника, обещает слово «наверху».",
    byotPo: "совету — на месте сядет его человек",
    variants: [],
    ispolnenie: "Честолюбивый и лукавый берут; прямой отказывается.",
    traces: [tr("doklad", "доклады чернят соперника сильнее прежнего"), tr("ushi", "тот, кто метит, слишком много знает")],
    shkaly: ["у Ратши будущий агент в совете"],
    dalshe: [
      { text: "нить «подсидеть», ступень «копает»", nit: "podsidet", step: "копает" },
      { text: "70 «Слёг перед торгом»", card: "slyog_pered_torgom" },
    ],
    source: byDoc("по niti.md, 4.3"),
  },
  {
    n: 116, id: "smanit_dvor", name: "Сманить двор", theme: "sily", level: "stol", kind: "khod",
    sila: { sila: "ratsha", hod: 10 }, hod: { open: true, openNote: "открытый для деревни" },
    where: [], when: "lyuboy",
    who: [rol("Ратша", "Ратша через родню за межой"), rol("двор", "двор"), slot("староста")],
    usl: [shkala("napor", "давит"), u.dvor("sobiraetsya_uyti", { rol: "двор" })],
    povod: "Напор «давит»; двор «собирается уйти».",
    byotPo: "условию «дворы»",
    intro: "Двору из верхней обещают землю с льготой на пять лет у Ратшиной родни за межой. Староста [староста:узнал|узнала], когда двор уже продаёт корову.",
    decides: "староста или Сенешаль",
    reshaet: roli("староста"),
    variants: [
      v("Перебить льготой", ["забота", "основа"], "серебро — трата; двор остаётся", { serebro: -1 }),
      v("Снять причину ухода", ["правда", "терпение"], "дело месяца — узнать, почему уходят", { znanie: raskr("почему уходят", "двор") }),
      v("Пустить", ["покой"], "двор ушёл, дворы −1", { dvory: -1 }),
      v("Жаловаться старшему союза", ["порядок"], "Ратибор Ратшу не любит за жадность, но брат есть брат", { faktura: true }),
    ],
    ispolnenie: "Сманивает свояк двора за межой, по своей натуре: лукавый сулит больше, чем даст. Уйти или нет — решает глава двора по своим весам (naselenie.md, 1.2).",
    traces: [tr("mesto", "двор продаёт добро"), tr("molva", "«за межой льгота»")],
    shkaly: ["ушёл — дворы вниз, напор Ратши вверх"],
    dalshe: [{ text: "нить «уйти»", nit: "uyti" }, { text: "главный ход Ратши — «деревня уходит» (120)", card: "glavnyy_khod_ratshi" }],
    source: moved("с Сороки", 56),
  },
  {
    n: 117, id: "lovushka_s_doley", name: "Ловушка с долей", theme: "sily", level: "stol", kind: "khod",
    sila: { sila: "ratsha", hod: 11 }, hod: { open: true, openNote: "открытый для Сенешаля", otkrytaya: "dolya" },
    where: [], when: "torg", kogda: "srok", whenNote: "перед податью",
    who: [rol("вожак", "лицо лиха"), rol("Ратша", "Ратша ждёт")],
    usl: [shkala("napor", "давит"), u.khozyaystvo("nuzhda_pered_podatyu", { text: "Сенешаль в нужде перед податью" })],
    povod: "Напор «давит»; Сенешаль в нужде перед податью.",
    chtoDelaet: "Лицо лиха предлагает Сенешалю долю; Ратша ждёт, чтобы донести.",
    byotPo: "Сенешалю лично — его тайна",
    variants: [],
    ispolnenie: "Открытая сторона — карточка 48 «Доля».",
    traces: [],
    shkaly: ["взял — у Ратши ясное сведение, ход 2 бьёт в цель", "выследил — улика на Ратшу, вес вниз"],
    dalshe: [{ text: "главный ход Ратши — «донос с уликой» (120)", card: "glavnyy_khod_ratshi" }],
    source: byDoc("по likho.md, 8 и 10"),
  },
  {
    n: 118, id: "sosed_v_gostyakh", name: "Сосед в гостях", theme: "sily", level: "stol", kind: "khod",
    sila: { sila: "ratsha", hod: 12 }, hod: { open: true },
    where: [], when: "lyuboy",
    who: [rol("Ратша", "Ратша сам")],
    usl: [],
    povod: "Любая ступень; чаще «давит» и «ва-банк».",
    byotPo: "Сенешалю лично — совесть и мечта о дороге",
    intro: "Ратша приехал в гости, сел за стол как ровня. Предлагает мировую: уступи межу у берёзы и покос за ручьём — и он отзовёт челобитье. Или отступное: тихо отдай марку, оставайся при нём управителем, и плата будет хорошая — хватит на дорогу вниз, о которой Сенешаль всю жизнь мечтал.",
    decides: "Сенешаль",
    variants: [
      v("Мировая на его условиях", ["мир"], "межа и покос уходят, напор вниз на время", { shkala: [shk("napor", -1)] }),
      v("Отступное", ["новое"], "тягота — против совести; акт идёт «под чужой рукой» по уговору: Ратша барон, Сенешаль при нём, плата есть, марку можно вернуть (7.12)", { tyagota: true, podChuzhoyRukoy: true }, { derzhit: ["sovest"] }),
      v("Отказать при людях", ["гордость", "смелость"], "напор вверх", { shkala: [shk("napor", 1)] }),
      v("Торговаться и слушать", ["лукавство", "терпение"], "видно, чего он боится — долгов и огласки", { znanie: sled("видно, чего он боится — долгов и огласки", "Ратша") }, { razgovor: "Ратша", bezSovesti: true }),
    ],
    ispolnenie: "Ратша по натуре честолюбив и лукав: слово держит, пока выгодно.",
    traces: [tr("molva", "Ратша в замке — вся челядь видит")],
    shkaly: ["мировая — напор вниз", "отказ — вверх"],
    dalshe: [{ text: "1 «Межа „до сухой берёзы“»", card: "mezha_do_sukhoy_beryozy" }],
    source: byDoc("по sily.md, 15.6"),
  },
  // ---------- опоры (пачка 6.4) ----------
  {
    n: 119, id: "prigovor_goda", name: "Приговор года", theme: "sily", kind: "opora",
    sila: { sila: "svetlost", opora: "prigovor_goda" },
    where: [], when: "sanny_put", kogda: "srok", whenNote: "санный путь, каждый год",
    who: [tolpa("палата, грамоту в третий год даёт герцог", "palata"), tolpa("приговор читают у храма", "marka")],
    usl: [u.vremya("chasto", { slovo: "каждый год" })],
    opora: {
      chtoSmotrit: "пять условий испытания — дворы по книге (или по счёту ревизора), острог по отзыву воеводы, храм и жрец, смотр по книге смотра, подать по сборщице — и обе шкалы",
      ishody: [
        { name: "доволен", kogda: "первый и второй год", text: "на следующий год возможна милость (ход 8); деревни держатся" },
        { name: "на заметке", kogda: "первый и второй год", text: "указы чаще, ревизор раньше" },
        { name: "последнее слово", kogda: "первый и второй год", text: "расположение «на исходе»; дворы ворчат: боятся, что марку отдадут Ратше" },
        { name: "утвердить владетелем", kogda: "третий год", text: "грамоту даёт герцог" },
        { name: "отдать марку просителю", kogda: "третий год" },
      ],
      dosrochno: "расположение «на исходе» и сорван ещё один жетон палаты — приговор выносят не дожидаясь санного пути",
    },
    variants: [],
    traces: [tr([], "читают у храма — слышит вся марка")],
    shkaly: ["«доволен» — вес Ратши вниз"],
    dalshe: [],
    source: byDoc("по sily.md, 14.8"),
  },
  {
    n: 120, id: "glavnyy_khod_ratshi", name: "Главный ход Ратши", theme: "sily", kind: "opora",
    sila: { sila: "ratsha", opora: "glavnyy_khod_ratshi" },
    where: [], when: "torg", kogda: "srok", whenNote: "второй год, к осеннему торгу, раз в акт",
    who: [rol("Ратша", "Ратша")],
    usl: [u.vremya("god", { n: 2 }), u.vremya("chasto", { slovo: "раз в акт" })],
    opora: {
      vybor: "исход — по тому, что он знает и что успел подготовить",
      ishody: [
        { name: "донос с уликой", kogda: "он ясно знает тайну Сенешаля", text: "пеня, подозрение «шлёт ревизора»; при расположении «на исходе» — досрочный приговор" },
        { name: "пустая дорога", kogda: "лихо выкормлено до «лихих людей»", text: "купцы объезжают марку, подать недобрана — недоимка" },
        { name: "деревня уходит", kogda: "у Ратши свои люди среди старост и дворов", text: "дворы одной деревни уходят к его родне" },
        { name: "челобитье на съезде", kogda: "вес «верят»", text: "на съезде у его светлости он просит марку немедля; расположение на ступень вниз" },
        { name: "ничего не готово", text: "слух и письмо без улики" },
      ],
      gdeSeneschal: "заметил подготовку — выкупил долги, закрыл утечку, поставил служилых на дорогу — исход слабее",
    },
    variants: [],
    traces: [],
    dalshe: [{ text: "разоблачил связь Ратши с лихом — Ратшу снимают с просителей", zametka: true }, { text: "при провале испытания марку отдают человеку двора", zametka: true }],
    source: byDoc("по sily.md, 15.9"),
  },
  {
    n: 121, id: "schyot_dvorov_na_meste", name: "Счёт дворов на месте", theme: "sily", kind: "opora",
    sila: { sila: "svetlost", opora: "schyot_dvorov" },
    where: [], when: "sanny_put", kogda: "srok", whenNote: "третий год, перед последним приговором, раз в акт",
    who: [slot("подьячий"), slot("ревизор", { text: "или" }), rol("староста", "старосты"), rol("писарь", "писарь")],
    usl: [u.vremya("god", { n: 3 }), u.vremya("chasto", { slovo: "раз в акт" })],
    chtoDelaet: "Считает дворы по правде, а не по старой книге.",
    opora: {
      ishody: [
        { name: "книга сходится", text: "подозрение вниз, условие «дворы» засчитано по счёту" },
        { name: "дворов меньше, чем в книге, и это было в отписках", text: "условие по счёту, без пени" },
        { name: "приписка вскрылась", text: "пеня и опала (ход 12), подозрение «шлёт ревизора»" },
        { name: "дворов больше, чем в книге", text: "пришлые записаны не все: выговор писарю, расположение вверх" },
      ],
    },
    variants: [],
    traces: [tr("mesto", "подьячий ходит по деревням")],
    dalshe: [{ text: "50 «Приписка»", card: "pripiska" }, { text: "приговор третьего года", card: "prigovor_goda" }],
    source: { ...asIs(), po: "kraya/polosa.md" },
  },
  {
    n: 122, id: "novoe_tryokhletye_voevody", name: "Новое трёхлетье воеводы", theme: "sily", kind: "opora",
    sila: { sila: "svetlost", opora: "novoe_tryokhletye_voevody" },
    where: [], when: "ledokhod", kogda: "srok", whenNote: "весна третьего года, раз в акт",
    who: [rol("подьячий", "подьячий везёт грамоту"), slot("воевода", { text: "прежний или новый" })],
    usl: [u.vremya("god", { n: 3 }), u.vremya("chasto", { slovo: "раз в акт" })],
    opora: {
      ishody: [
        { name: "воевода остался", text: "его память о Сенешале держится: «честный управитель» или наоборот" },
        { name: "пришёл новый", text: "человек из генератора, без памяти о Сенешале, перед последним смотром: подход надо искать заново" },
        { name: "новый — из своих Ратши", kogda: "только если вес Ратши «верят»", text: "отзыв воеводы в палату станет строже" },
      ],
    },
    variants: [],
    traces: [tr([], "грамота читается в ставке"), tr("molva", "новый воевода объезжает марки")],
    dalshe: [{ text: "смотр третьего года (103)", card: "smotr_po_ledokhodu" }],
    source: { ...asIs(), po: "kraya/polosa.md" },
  },
  // ---------- метки (пачка 6.5) ----------
  {
    n: 123, id: "pyataya_zima", name: "Пятая зима", theme: "metki", level: "stol", kind: "sobytie",
    thread: { nit: "metka", step: "смотр" },
    where: ["zamok", "derevnya"], whereNote: "замок, деревни", when: "zima", kogda: "srok",
    who: [slot("писарь"), tolpa("семьи, чьи дети помечены в книге как «возможно»", "derevni"), rol("жрец", "жрец или маг, если его позвать")],
    usl: [naNiti(undefined, "metka", "смотр"), u.chelovek("vozrast", { text: "у детей, помеченных в книге, пятая или десятая зима" }), u.dolzhnost("zanyata", { slovo: "маг", net: true, text: "своего мага в марке нет" })],
    povod: "Нить «метка», ступень «смотр»: у детей, помеченных в книге, пятая или десятая зима.",
    intro: "По книге рождений у троих детей пятая зима — их надо смотреть. Своего мага в марке нет; жрец в ставке смотрит за плату, маг с посада Ваделы — дорого и далеко.",
    variants: [
      v("Звать [жрец:жреца|жрицу] из ставки", ["порядок"], "серебро — трата; в книге — правда, роспись уходит в палату", { serebro: -1 }),
      v("Смотреть самому, по слову родителей", ["покой"], "в книге — что скажут, ошибок много", { faktura: true }),
      v("Везти детей к магу в Ваделу с обозом", ["основа"], "серебро — большая трата; точно и надолго", { serebro: -2 }),
      v("Отложить до десятой зимы", ["терпение"], "в десять лет метку видно и без мага; палата спросит", { otlozhen: [{ esli: [], srok: "до десятой зимы", text: "в десять лет метку видно и без мага; палата спросит" }] }, { derzhit: ["strakh"] }),
    ],
    traces: [tr("vedomost", "роспись смотра в книге")],
    dalshe: [
      { text: "«Что писать в книге» (129)", card: "chto_pisat_v_knige" },
      { text: "найденному — «Полмонеты из мостового сбора» (135)", card: "polmonety_iz_mostovogo_sbora" },
    ],
    source: { ...asIs(), po: "temy/magiya.md, указ 3206; канон 02, 3.7" },
  },
  {
    n: 124, id: "rebyonka_ne_vidno", name: "Ребёнка не видно", theme: "metki", level: "dolzhnostnoe", rises: "stol", kind: "sobytie",
    thread: { nit: "metka", step: "прячут" },
    where: ["derevnya"], when: "lyuboy",
    who: [slot("староста"), rol("семья", "семья, что прячет ребёнка", { thread: { nit: "metka", step: "прячут" }, trait: "pryachet_mechenoe" }), tolpa("соседи", "derevni")],
    usl: [naNiti("семья", "metka", "прячут"), u.chelovek("cherta", { rol: "семья", trait: "pryachet_mechenoe" })],
    povod: "Нить «метка», ступень «прячут»: у родителей черта «Прячет меченое дитя».",
    intro: "У двора на выселках третий год не видно младшего. Мать говорит: хворый, на улицу не пускаем. Старостина жена шепчет, что ночью он видит без лучины.",
    decides: "староста",
    reshaet: roli("староста"),
    variants: [
      v("Сказать Сенешалю", ["порядок"], "дело на столе: что писать в книге", { otlozhen: [{ esli: [], text: "дело на столе: что писать в книге", card: "chto_pisat_v_knige" }] }),
      v("Поговорить с матерью: за меченого не заберут, а платят", ["терпение", "забота"], "мать, может, понесёт сама", { otlozhen: [{ esli: [u.chelovek("priznak", { rol: "семья", text: "по натуре" })], text: "мать, может, понесёт сама", vetvi: [vt("понесёт сама", { nit: { nit: "metka", step: "смотр" } }, ["dengi", "pravilo"]), vt("не понесёт", null, ["strakh"])] }] }, { razgovor: "семья" }),
      v("Промолчать: семья своя", ["свои"], "тайна держится, пока соседи молчат", { nit: { nit: "metka", kak: "stoit" }, znayut: { nit: "metka", kto: "староста", v: 1 }, otlozhen: [{ esli: [u.bylo("uznali", { text: "соседи заговорят" })], text: "тайна держится, пока соседи молчат", card: "sosedka_kositsya" }] }, { derzhit: ["vernost", "strakh"] }),
      v("Велеть принести на смотр", ["жёсткость"], "семья в страхе, может уйти", { otnosheniya: [down("{семья}")], otlozhen: [{ esli: [u.chelovek("priznak", { rol: "семья", text: "по натуре" })], text: "может уйти", vetvi: [vt("уйдут", { nit: { nit: "uyti" } }, ["strakh"]), vt("останутся", null, ["blizkie"])] }] }),
    ],
    traces: [tr("molva", "«ребёнка не видно»", { yasnost: "smutno" })],
    vyshe: "Соседи заговорили, или пятая зима.",
    vysheUsl: [u.bylo("uznali", { text: "соседи заговорили" }), u.chelovek("vozrast", { text: "пятая зима" })],
    dalshe: [{ text: "«Соседка косится» (126)", card: "sosedka_kositsya" }, { text: "нить «уйти» у семьи", nit: "uyti" }],
    source: asIs(57, 52),
  },
  {
    n: 125, id: "zhmuritsya_na_solntse", name: "Жмурится на солнце", theme: "metki", level: "dolzhnostnoe", rises: "stol", kind: "sobytie",
    thread: { nit: "metka", step: "прячут", vetv: "своя метка" },
    where: ["zamok", "kromka"], whereNote: "стена, вышка", when: "mezhen", kogda: "sezon",
    who: [slot("служилый", { text: "со своей меткой — видит в темноте, слепнет на солнце", thread: { nit: "metka" } }), slot("десятник")],
    usl: [naNiti("служилый", "metka", "прячут", "своя метка")],
    povod: "Нить «метка», ветвь «своя метка», ступень «прячут».",
    intro: "Служилый просится только в ночной дозор и днём ходит, щурясь. На смотре стрелял худо. Десятник думает — пьёт.",
    decides: "десятник",
    reshaet: roli("десятник"),
    variants: [
      v("Ставить его только в ночь", ["осторожность", "основа"], "ночной дозор лучше всех; днём одним человеком меньше", { ukrytie: { derevnya: "zamok", v: 1 } }),
      v("Спросить прямо", ["прямота"], "откроется или замкнётся", { otlozhen: [{ esli: [u.chelovek("priznak", { rol: "служилый", text: "по натуре" })], text: "откроется или замкнётся", vetvi: [vt("откроется", { znanie: raskr("его метка", "служилый") }, ["obshchitelnost+"]), vt("замкнётся", null, ["obshchitelnost-"])] }] }, { razgovor: "служилый" }),
      v("Выгнать за худую стрельбу", ["жёсткость"], "марка теряет ночной глаз", { chelovek: { kto: "служилый", chto: "ukhod" } }),
      v("Сказать Сенешалю", ["порядок"], "дело: писать ли взрослого в книгу меток", { otlozhen: [{ esli: [], text: "дело: писать ли взрослого в книгу меток", card: "chto_pisat_v_knige" }] }),
    ],
    traces: [tr("vid", "жмурится на солнце", { yasnost: "zametno" })],
    dalshe: [{ text: "записан — меченого могут сманить в обоз или на гильдейский двор", zametka: true }, { text: "«Школа зовёт» (130)", card: "shkola_zovyot" }],
    source: byDoc("по канону 02, 3.2"),
  },
  {
    n: 126, id: "sosedka_kositsya", name: "Соседка косится", theme: "metki", level: "dolzhnostnoe", rises: "stol", kind: "sobytie",
    thread: { nit: "metka", step: "кто-то знает" },
    where: ["derevnya"], when: "lyuboy",
    who: [slot("доносчица", { text: "соседка" }), rol("семья", "семья с меченым", { thread: { nit: "metka", step: "кто-то знает" } }), slot("староста")],
    usl: [naNiti("семья", "metka", "кто-то знает")],
    povod: "Нить «метка», ступень «кто-то знает».",
    intro: "Соседка ходит к старосте: у них меченый, пусть Сенешаль запишет — а ей за то награда, как по указу. Награды доносчице указ не даёт: полмонеты в месяц положены самому найденному.",
    reshaet: roli("староста"),
    variants: [
      v("Записать ребёнка и ничего ей не дать", ["порядок"], "семья в обиде на соседку; соседка злится — молва", { otnosheniya: [downK("{семья}", "доносчица"), down("{доносчица}")] }),
      v("Задобрить соседку, чтобы молчала", ["лукавство"], "серебро — трата; тайна держится, соседка держит семью", { serebro: -1, znayut: { nit: "metka", kto: "доносчица", v: 1, derzhit: true } }, { derzhit: ["vernost", "strakh"] }),
      v("Пристыдить соседку при сходе", ["правда", "мягкость"], "семья спасибо скажет, соседка — враг", { otnosheniya: [up("семья"), down("{доносчица}")] }, { razgovor: "доносчица" }),
      v("Промолчать", ["покой"], "соседка пойдёт дальше — к жрецу или в ставку", { otlozhen: [{ esli: [u.chelovek("priznak", { rol: "доносчица", text: "по натуре" })], text: "соседка пойдёт дальше — к жрецу или в ставку", vetvi: [vt("к жрецу", { nit: { nit: "metka" } }, ["vera+"]), vt("в ставку", { nit: { nit: "metka" }, shkala: [shk("podozrenie", 1)] }, ["poryadok+"])] }] }),
    ],
    traces: [tr("zhaloba", "жалоба"), tr("molva", "соседка ходит по дворам: у них меченый", { yasnost: "zametno" })],
    dalshe: [{ text: "«Звери идут на его слух» (127)", card: "zveri_idut_na_ego_slukh" }],
    source: byDoc("по niti.md, 4.2"),
  },
  {
    n: 127, id: "zveri_idut_na_ego_slukh", name: "Звери идут на его слух", theme: "metki", level: "peresechenie", rises: "stol", kind: "sobytie",
    thread: { nit: "metka", step: "кто-то знает" },
    where: ["derevnya", "kromka"], when: "zima", kogda: "sezon",
    who: [rol("семья", "семья с меченым ребёнком, что слышит зверя", { thread: { nit: "metka", step: "кто-то знает" } }), tolpa("соседи", "derevni"), slot("староста"), slot("ловчий")],
    usl: [naNiti("семья", "metka", "кто-то знает"), u.kromka("zver", { text: "зверь дважды подходил к тыну" })],
    povod: "Нить «метка», ступень «кто-то знает»; зверь подходил к деревне.",
    intro: "Зверь дважды подходил к тыну с той стороны, где живёт меченый мальчик. Соседи требуют выгнать семью: «звери идут на его слух». Ловчий говорит обратное: мальчик слышит зверя раньше собак — такого на вышку бы.",
    reshaet: roli("староста", "ловчий"),
    variants: [
      v("Защитить семью при сходе", ["правда", "смелость"], "соседи ворчат; слово Сенешаля крепнет у тех, кто не боится", { slovo: 1, otnosheniya: [down("соседи")] }),
      v("Взять мальчика к ловчему на вышку", ["новое", "основа"], "кромка чутче; мать боится за сына", { ukrytie: { derevnya: "derevnya", v: 1 } }),
      v("Переселить семью на другой край деревни", ["мир"], "страх меньше, семья в обиде", { otnosheniya: [down("семья")] }),
      v("Уступить соседям", ["страх"], "семья уходит — двор пустеет", { dvory: -1 }),
    ],
    traces: [tr("mesto", "побитые окна у двора"), tr("molva", "зверь идёт к тыну на слух меченого мальчика")],
    dalshe: [{ text: "14 «„Ушастая“ на вышку»", card: "ushastaya_na_vyshku" }, { text: "нить «уйти» у семьи", nit: "uyti" }],
    source: asIs(91),
  },
  {
    n: 128, id: "vypiska_dlya_svatov", name: "Выписка для сватов", theme: "metki", level: "lichnoe", rises: "stol", kind: "sobytie",
    thread: { nit: "metka", ili: "svadba" },
    where: ["derevnya"], when: "sanny_put", kogda: "sezon", whenNote: "санный путь, сватовство",
    who: [slot("сваты"), rol("семья", "семья невесты"), slot("писарь")],
    usl: [u.ili(naNiti("семья", "metka"), naNiti("семья", "svadba"))],
    povod: "Нить «метка» или «свадьба»: сваты просят выписку из книги рождений.",
    intro: "Сваты из нижней берут у писаря выписку о невесте из верхней. В книге против её имени — «возможно, с меткой». Сватовство встало.",
    reshaet: roli("писарь"),
    variants: [
      v("Дать выписку как есть", ["правда"], "сватовство может расстроиться", { otlozhen: [{ esli: [u.chelovek("priznak", { rol: "сваты", text: "по натуре" })], text: "сватовство может расстроиться", vetvi: [vt("сватовство расстроилось", { otnosheniya: [down("семья")] }, ["strakh"]), vt("сладилось", null, ["smelost+"])] }] }),
      v("Позвать жреца проверить и написать точно", ["порядок"], "серебро — трата; правда в книге", { serebro: -1 }),
      v("Вычеркнуть «возможно»", ["мягкость", "лукавство"], "свадьба будет; ложь в книге владетеля", { nit: { nit: "svadba" } }, { derzhit: ["vernost"] }),
      v("Поговорить со сватами: метка — не порча", ["терпение"], "по их натуре — поверят или нет", { otlozhen: [{ esli: [u.chelovek("priznak", { rol: "сваты", text: "по натуре" })], text: "по их натуре — поверят или нет", vetvi: [vt("поверят", { otnosheniya: [up("семья")] }, ["lyubopytstvo+"]), vt("не поверят", { otnosheniya: [down("семья")] }, ["strakh"])] }] }, { razgovor: "сваты" }),
    ],
    traces: [tr("molva", "сватовство расстроилось")],
    dalshe: [{ text: "32 «Меченый жених»", card: "mechenyy_zhenikh" }, { text: "нить «свадьба»", nit: "svadba" }],
    source: asIs(40),
  },
  {
    n: 129, id: "chto_pisat_v_knige", name: "Что писать в книге", theme: "metki", level: "stol", kind: "sobytie",
    thread: { nit: "metka", step: "смотр" },
    where: ["zamok"], when: "lyuboy", whenNote: "после рождения или смотра",
    who: [slot("повитуха"), slot("писарь"), rol("семья", "родители", { thread: { nit: "metka", step: "смотр" } })],
    usl: [naNiti("семья", "metka", "смотр"), u.ili(u.bylo("sobytie", { rol: "повитуха", text: "повитуха видела метку у новорождённого" }), u.bylo("kartochka", { card: "pyataya_zima", text: "смотр показал метку" }))],
    povod: "Нить «метка», ступень «смотр»: повитуха видела метку у новорождённого, или смотр показал её.",
    intro: "Повитуха говорит: у младенца в нижней глаза светятся в темноте. Роспись повитух по указу идёт в палату. Родители просят не писать.",
    variants: [
      v("Записать с меткой", ["порядок"], "роспись в палату; родители боятся, что заберут", { nit: { nit: "metka", step: "записан" } }),
      v("Записать «возможно»", ["осторожность"], "до пятой зимы решать не надо", { otlozhen: [{ esli: [], srok: "до пятой зимы", text: "до пятой зимы решать не надо", card: "pyataya_zima" }] }),
      v("Не писать", ["забота", "мягкость"], "семья верна; ложь в книге владетеля — тайна Сенешаля, тягота", { otnosheniya: [up("семья")], tyagota: true, tayna: { id: "lozh_v_otpiske" }, nit: { nit: "metka", step: "укрыт" } }, { derzhit: ["sovest", "strakh"] }),
      v("Записать и сказать родителям про полмонеты из мостового сбора", ["правда", "выгода"], "родители успокоены, палата должна семье", { nit: { nit: "metka", step: "записан" }, otnosheniya: [up("{семья}")] }, { razgovor: "семья" }),
    ],
    traces: [tr("vedomost", "роспись в книге")],
    dalshe: [{ text: "укрыт — найдёт проверка палаты или жрец", zametka: true }, { text: "«Книга к храму» (134)", card: "kniga_k_khramu" }],
    source: byDoc("по канону 02, 3.7; niti.md, 4.2"),
  },
  {
    n: 130, id: "shkola_zovyot", name: "Школа зовёт", theme: "metki", level: "stol", kind: "sobytie",
    thread: { nit: "metka", step: "записан" },
    where: ["zamok"], when: "lyuboy",
    who: [rol("приезжий", "приезжий маг или человек гильдейского двора"), rol("меченый", "меченый подросток", { thread: { nit: "metka", step: "записан" } }), rol("семья", "родители")],
    usl: [naNiti("меченый", "metka", "записан"), u.mir("proezzhiy", { rol: "приезжий", text: "по марке проезжает маг или вербовщик двора" })],
    povod: "Нить «метка», развязка «записан»; по марке проезжает маг или вербовщик двора.",
    intro: "Заезжий маг увидел дар у дочери кузнеца и велит везти её в школу в Ваделу. Гильдейский двор зовёт меченого парня, что чует тварей: «за чуткого платят». Родители не хотят отпускать, марке он нужен самой.",
    variants: [
      v("Отпустить в школу", ["новое"], "марка теряет человека, а маг из своих — когда-нибудь", { chelovek: { kto: "меченый", chto: "ukhod" } }),
      v("Удержать при марке — на вышку или к ловчему", ["основа"], "родители довольны, подросток в обиде", { otnosheniya: [up("родители"), down("подросток")] }),
      v("Отпустить за плату марке", ["выгода"], "серебро — приход; родители считают, что их продали", { serebro: 1, otnosheniya: [down("родители")] }),
      v("Пусть решат родители", ["покой"], "по их натуре", { otlozhen: [{ esli: [u.chelovek("priznak", { rol: "семья", text: "по натуре" })], text: "по их натуре", vetvi: [vt("отпустят", { chelovek: { kto: "меченый", chto: "ukhod" } }, ["novoe"]), vt("не отпустят", null, ["blizkie"])] }] }),
    ],
    traces: [tr("mesto", "подросток собирает узел")],
    dalshe: [{ text: "нить «уйти» у семьи", nit: "uyti" }, { text: "знакомый маг в Ваделе — ко второму акту", zametka: true }],
    source: { ...asIs(25), po: "зацепка Гари — Вадела, 3265" },
  },
  {
    n: 131, id: "chuyku_valit_bilo", name: "Чуйку валит било", theme: "metki", level: "peresechenie", rises: "stol", kind: "sobytie",
    where: ["derevnya"], whereNote: "деревня, острожек", when: "lyuboy",
    who: [slot("чуйка", { text: "меченый, что слышит зверя" }), slot("староста"), rol("жрец", "жрец, если есть"), slot("ловчий")],
    usl: [u.chelovek("metka", { rol: "чуйка", text: "слышит зверя; не выносит громкого" })],
    povod: "В деревне живёт чуйка с побочкой — не выносит громкого.",
    intro: "На тревогу деревня бьёт в било — и валит с ног чуйку, единственный слух у тына. Жрец по вечерам звонит в колокол, и чуйка лежит пластом. На Заполье спорили о том же.",
    reshaet: roli("староста", "жрец"),
    variants: [
      v("Тревогу давать огнём, а не билом", ["новое", "основа"], "чуйка цела, старики ворчат — обычай", { otnosheniya: [down("старики")] }),
      v("Чуйку отселить за тын в сторожку", ["забота"], "слух дальше от деревни, ему одиноко", { faktura: true }),
      v("Оставить как есть", ["обычай"], "на тревогу чуйка падает, в беду — без слуха", { ukrytie: { derevnya: "derevnya", v: -1 } }),
      v("Звонить реже", ["мир"], "жрец в обиде", { otnosheniya: [down("жрец")] }),
    ],
    traces: [tr("mesto", "чуйка лежит после звона")],
    dalshe: [{ text: "127 «Звери идут на его слух»", card: "zveri_idut_na_ego_slukh" }],
    source: asIs(75, 78),
  },
  {
    n: 132, id: "kleymyonoy_nazvali", name: "«Клеймёной» назвали", theme: "metki", level: "lichnoe", rises: "stol", kind: "sobytie",
    where: ["korchma", "derevnya"], when: "lyuboy",
    who: [rol("меченая", "меченая жена"), slot("муж", { text: "её" }), rol("обидчик", "обидчик"), rol("старший", "староста деревни или советник сферы")],
    usl: [u.chelovek("metka", { rol: "меченая" }), u.ili(u.vremya("prazdnik"), u.mesto("est", { mesto: "korchma" }))],
    povod: "В деревне есть меченая; праздник или корчма.",
    intro: "При людях обидчик назвал меченую «клеймёной». Муж по обычаю обязан заступиться — и заступился кулаком.",
    reshaet: roli("старший"),
    variants: [
      v("Судить обидчика за брань", ["правда"], "меченые видят, что их защищают", { otnosheniya: [up("меченые")] }),
      v("Судить обоих за драку", ["порядок"], "муж в обиде", { otnosheniya: [down("{муж}")] }),
      v("Помирить за чаркой", ["мир"], "брань останется в памяти", { faktura: true }, { razgovor: "муж" }),
      v("Не вмешиваться", ["покой"], "брань станет обычной", { faktura: true }),
    ],
    traces: [tr("vid", "разбитое лицо"), tr("molva", "при людях её назвали клеймёной — муж ответил кулаком")],
    dalshe: [{ text: "нить «драка»", nit: "draka" }, { text: "нить «месть»", nit: "mest" }],
    source: asIs(44),
  },
  {
    n: 133, id: "mechenaya_v_storozha", name: "Меченая в сторожа", theme: "metki", level: "lichnoe", rises: "dolzhnostnoe", kind: "sobytie",
    where: ["derevnya", "zamok"], when: "lyuboy",
    who: [rol("меченая", "меченая — видит во тьме или чует тварей"), slot("муж", { text: "её" }), slot("десятник")],
    usl: [u.chelovek("metka", { rol: "меченая", text: "видит во тьме или чует тварей" })],
    povod: "Десятнику нужен ночной глаз.",
    intro: "Меченая жена нанимается к десятнику в ночные сторожа без ведома мужа. Муж пришёл к воротам: «Жена моя, и плату за неё — мне».",
    decides: "десятник или Сенешаль",
    reshaet: roli("десятник"),
    variants: [
      v("Нанять, плату — ей", ["новое", "правда"], "муж в обиде, сторожа лучше", { otnosheniya: [down("{муж}")], ukrytie: { derevnya: "zamok", v: 1 } }),
      v("Нанять, плату — мужу", ["обычай"], "муж доволен, жена служит без охоты", { otnosheniya: [up("{муж}")], ukrytie: { derevnya: "zamok", v: 1 } }),
      v("Отказать", ["покой"], "ночной глаз потерян", { faktura: true }),
      v("Нанять обоих: муж при ней на стене", ["мир"], "сторожей двое, плата двойная — серебро — трата", { serebro: -1, ukrytie: { derevnya: "zamok", v: 1 } }),
    ],
    traces: [tr("mesto", "женщина на стене ночью"), tr("molva", "нанялась в ночные сторожа без ведома мужа")],
    dalshe: [{ text: "«Ушастая» на вышку (14)", card: "ushastaya_na_vyshku" }, { text: "нить «драка» у мужа", nit: "draka" }],
    source: asIs(44),
  },
  {
    n: 134, id: "kniga_k_khramu", name: "Книга к храму", theme: "metki", level: "stol", kind: "sobytie",
    where: ["zamok", "chasovnya"], when: "lyuboy", whenNote: "когда в марке появился жрец",
    who: [slot("жрец"), slot("писарь")],
    usl: [u.dolzhnost("novyy", { rol: "жрец", text: "в марке появился жрец — свой или жрец союза" }), u.seneschal("tayna", { text: "в книге рождений есть укрытые или «возможные»" })],
    povod: "В марке появился жрец — свой или жрец союза; в книге рождений есть укрытые или «возможные».",
    intro: "Жрец просит книгу рождений и меток — по канону её ведёт храм. Писарь книгу отдавать не хочет. В книге есть записи, которых жрецу видеть не нужно.",
    variants: [
      v("Отдать всю книгу как есть", ["порядок", "правда"], "укрытое всплывёт у жреца; писарь теряет рычаг", { otlozhen: [{ esli: [u.seneschal("tayna")], text: "укрытое всплывёт у жреца" }] }, { derzhit: ["strakh"] }),
      v("Отдать с этого дня, старое оставить в замке", ["осторожность"], "жрец в обиде на недоверие", { otnosheniya: [down("{жрец}")] }),
      v("Договориться с жрецом об укрытых", ["лукавство"], "тайна теперь на двоих", { znayut: { nit: "metka", kto: "жрец", v: 1 }, tayna: { id: "lozh_v_otpiske", znaet: ["жрец"] } }, { derzhit: ["strakh"], razgovor: "жрец" }),
      v("Тянуть", ["покой"], "[жрец:жрец недоволен|жрица недовольна], храм в ставке узнает", { otnosheniya: [down("{жрец}")] }, { derzhit: ["strakh"] }),
    ],
    traces: [tr("mesto", "жрец в писарской")],
    dalshe: [{ text: "нить «тихий саботаж» у писаря", nit: "sabotazh" }, { text: "укрытые меченые — тайна Сенешаля у жреца", zametka: true }],
    source: byDoc("по niti.md, 4.2 (решено 25.11.2026)"),
  },
  {
    n: 135, id: "polmonety_iz_mostovogo_sbora", name: "Полмонеты из мостового сбора", theme: "metki", level: "stol", kind: "sobytie",
    where: [], outside: "stavka", when: "lyuboy", whenNote: "после смотра",
    who: [rol("семья", "родители меченого", { thread: { nit: "metka", step: "записан" } }), slot("писарь"), tolpa("палата", "palata")],
    usl: [naNiti("семья", "metka", "записан"), u.sila("dolg", { sila: "svetlost", text: "полмонеты в месяц из мостового сбора не приходят третий срок" })],
    povod: "Меченый записан; полмонеты в месяц из мостового сбора не приходят третий срок.",
    intro: "Родители записанного меченого пришли к воротам: палата обещала полмонеты в месяц на ребёнка, а не платит уже полгода. «Записали — так платите».",
    variants: [
      v("Платить из казны марки, пока палата не заплатит", ["забота", "щедрость"], "серебро — трата; палата должна марке", { serebro: -1 }),
      v("Зачесть долг палаты в подать", ["лукавство", "выгода"], "палата «сочтёт» не скоро", { otlozhen: [{ esli: [], srok: "не скоро", text: "палата «сочтёт»" }] }),
      v("Написать в палату", ["порядок"], "ждать полгода", { otlozhen: [{ esli: [], srok: "полгода", text: "ждать полгода" }] }),
      v("Развести руками", ["покой"], "другие родители больше не понесут детей на смотр", { slava: { v: -1, storona: "slovo" } }),
    ],
    traces: [tr("mesto", "родители у ворот"), tr("molva", "молва «записывать без толку»")],
    dalshe: [{ text: "35 «Смотр метки» — матери прячут", card: "smotr_metki" }, { text: "долг палаты марке (sily.md, 14.7, «Зачесть долг казны»)", zametka: true }],
    source: { ...asIs(), po: "temy/magiya.md, указ 3206" },
  },
  // ---------- соседи по Талице (пачка 6.6) ----------
  {
    n: 136, id: "gat_soyuza", name: "Гать союза", theme: "sosedi", level: "stol", kind: "sobytie",
    where: [], outside: "sosed", whereNote: "сосед, дорога, ставка", when: "zhatva", kogda: "sezon", whenNote: "после жатвы или весной",
    who: [slot("сосед", { text: "посланный старшего союза" }), slot("староста"), slot("ключник")],
    usl: [
      u.vremya("mesyatsy", { mesyatsy: ["ledokhod", "sev"] }),
      u.sosed("prosba", { rol: "сосед", text: "союз делит, кому чинить общую гать к Становому: на съезде или при встрече старших — на смотру в ставке" }),
    ],
    povod: "Союз делит, кому чинить общую гать к Становому: на съезде или при встрече старших — на смотру в ставке.",
    intro: "Гать через болото к Становому общая: по ней возы союза идут к храму и на Ваделу. Союз расписал сажени — нашей марке мужиков на две недели. Весной это руки из сева, осенью — из молотьбы к торгу. На Сороке съезд когда-то простил бедной марке её долю: «у Кочкаря одни кочки».",
    variants: [
      v("Дать мужиков", ["основа", "прямота"], "доверие соседей растёт; на дорожку ложится жетон «люди на гать» к сроку; к сроку рук меньше — сев или молотьба опаздывают",
        { doverie: 1, zheton: "люди на гать", ruki: { kto: "мужики на гати", do: "две недели" } }),
      v("Откупиться", ["покой"], "серебро — трата; соседи наймут сами, но ворчат: «откупились»", { serebro: -1, otnosheniya: [down("соседи")] }),
      v("Просить простить, как бедную марку", ["смирение"], "доля снята; соседи считают марку слабой", { faktura: true }, { razgovor: "сосед" }),
      v("Выторговать: руки на гать — за жреца на пять марок", ["лукавство", "выгода"], "доверие держится, жрец ближе (143)", { ruki: { kto: "мужики на гати", do: "две недели" }, otlozhen: [{ esli: [], text: "жрец ближе", card: "zhrets_soyuza_na_pyat_marok" }] }, { razgovor: "сосед", bezSovesti: true }),
    ],
    traces: [tr("mesto", "мужики на гати"), tr("molva", "в корчме ругают «чужую дорогу»")],
    dalshe: [{ text: "гать не починили — весной возы союза идут в объезд, на съезде (141) это припомнят", card: "sezd_soyuza_u_khrama" }],
    source: moved("с Сороки", 57), // правка 28.11.2026 (И34): сезон вместо срока, повод шире, жетон «люди на гать»
  },
  {
    n: 137, id: "podmoga_po_ognyam", name: "Подмога по огням", theme: "sosedi", level: "dolzhnostnoe", rises: "stol", kind: "sobytie",
    where: ["kromka"], whereNote: "кромка, вышка", when: "zima", kogda: "sezon",
    who: [slot("десятник"), slot("служилый", { text: "на вышке" }), slot("сосед", { text: "Сухостой" })],
    usl: [u.sosed("beda", { rol: "сосед", text: "ночью на вышке Сухостоя три огня" })],
    povod: "Ночью на вышке Сухостоя три огня.",
    intro: "У Сухостоя горят три огня — по обычаю огней это беда, слать людей. До Сухостоя полночи пути по льду. На нашей стене шестеро, и зверь этой зимой ходит и к нашему тыну.",
    decides: "десятник",
    reshaet: roli("десятник"),
    variants: [
      v("Вести служилых самому", ["смелость", "прямота"], "доверие соседей растёт; стена на ночь пустая", { doverie: 1, ruki: { kto: "служилые", do: "на ночь" } }),
      v("Послать двоих и передать огонь дальше", ["порядок", "основа"], "подмога малая, но весть ушла; доверие не падает", { ruki: { kto: "двое служилых", do: "на ночь" } }),
      v("Только передать огонь", ["осторожность"], "свои целы; соседи запомнят, что не пришли, — доверие падает", { doverie: -1 }),
      v("Поднять мужиков с рогатинами", ["смелость", "вспыльчивость"], "людей много, выучки нет — раненые", { ruki: { kto: "мужики с рогатинами", do: "на ночь" }, otlozhen: [{ esli: [u.mir("sluchay")], text: "выучки нет — раненые", vetvi: [vt("обошлось", null), vc("раненые", "vykhodila_ranenogo")], card: "vykhodila_ranenogo" }] }),
    ],
    traces: [tr("mesto", "огни видны с вышки"), tr("molva", "соседи помнят", { note: "союза" })],
    vyshe: "Сенешаль в замке, или пострадал кто-то из наших.",
    vysheUsl: [u.seneschal("gde", { mesto: "zamok", text: "Сенешаль в замке" }), u.bylo("sobytie", { text: "пострадал кто-то из наших" })],
    dalshe: [
      { text: "пришли — подмога придёт и к нам", zametka: true },
      { text: "не пришли — не придёт (83 «Проспал огни»)", card: "prospal_ogni" },
      { text: "раненый — 85 «Выходила раненого»", card: "vykhodila_ranenogo" },
    ],
    source: { ...asIs(), po: "kraya/polosa.md, «Острожки и огни-вести»" },
  },
  {
    n: 138, id: "svadba_cherez_mezhu", name: "Свадьба через межу", theme: "sosedi", level: "lichnoe", rises: "stol", kind: "sobytie",
    thread: { nit: "lyubov", ili: "svadba" },
    where: ["derevnya"], outside: "sosed", when: "sanny_put", kogda: "sezon", whenNote: "санный путь, сватовство",
    who: [slot("жених", { text: "из нижней" }), rol("невеста", "невеста из Бережков"), slot("отец", { text: "невесты" }), slot("староста_соседа")],
    usl: [u.ili(naNiti("жених", "lyubov"), naNiti("жених", "svadba"))],
    povod: "Нить «любовь» или «свадьба»; сватаются через межу.",
    intro: "Парень из нижней сватает девушку из Бережков. Обе семьи согласны, спорят только, где молодым садиться двором. Отец невесты ставит условие: жить в Бережках — там пустой двор и льгота. Владетелю Бережков новый двор тоже кстати.",
    reshaet: SENESCHAL,
    variants: [
      v("Дать молодым двор у нас и льготу", ["забота", "щедрость"], "серебро — трата; плюс двор; доверие соседей падает слегка", { serebro: -1, dvory: 1, doverie: -1 }),
      v("Отпустить парня в Бережки", ["мир"], "доверие соседей растёт; у нас рук меньше", { doverie: 1 }),
      v("Уговориться с Бережками: эта пара — к ним, следующая — к нам", ["терпение"], "доверие растёт, обычай союза складывается", { doverie: 1 }, { razgovor: "староста_соседа" }),
      v("Пусть решают семьи", ["покой"], "по натуре отца невесты", { otlozhen: [{ esli: [u.chelovek("priznak", { rol: "отец", text: "по натуре" })], text: "по натуре отца невесты", vetvi: [vt("отдаст дочь через межу", { doverie: 1 }, ["blizkie"]), vt("откажет", { otnosheniya: [down("жених")] }, ["gordost+"])] }] }),
    ],
    traces: [tr("mesto", "свадебный поезд через межу"), tr("molva", "парень из нижней берёт невесту из Бережков")],
    dalshe: [
      { text: "нить «свадьба»", nit: "svadba" },
      { text: "нить «свой двор»", nit: "svoy_dvor" },
      { text: "породнились через межу — доверие соседей растёт легче", zametka: true },
    ],
    source: byDoc("по sily.md, 16", 56),
  },
  {
    n: 139, id: "smanili_poselentsev", name: "Сманили поселенцев", theme: "sosedi", level: "stol", kind: "sobytie",
    where: ["derevnya"], outside: "sosed", when: "ledokhod", kogda: "sezon", whenNote: "ледоход — сев",
    who: [slot("сосед", { text: "владетель Каменного Лога или его человек" }), slot("пришлый", { text: "на льготе" }), slot("староста")],
    usl: [u.vremya("mesyatsy", { mesyatsy: ["ledokhod", "sev"] }), u.dvor("na_lgote", { rol: "пришлый" }), u.sosed("pustye_khutora", { rol: "сосед" })],
    povod: "У нас пришлые на льготе, у соседа пустые хутора.",
    intro: "Два пришлых двора, что сели у нас прошлой осенью, собирают возы: в Каменном Логе им обещают льготу на пять лет вместо наших трёх и готовые срубы на брошенных хуторах. На Сороке сосед так же сманивал чужих поселенцев на своё болото.",
    variants: [
      v("Перебить льготой", ["забота", "щедрость", "основа"], "серебро — трата; дворы остаются", { serebro: -1 }),
      v("Жаловаться старшему союза", ["порядок"], "рассудит Ратибор; доверие соседей падает слегка", { doverie: -1 }),
      v("Требовать вернуть взятое — семена и лес", ["жёсткость"], "пришлые остаются со злобой или уходят ни с чем", { otnosheniya: [down("{пришлый}")] }, { razgovor: "пришлый" }),
      v("Отпустить", ["покой"], "минус два двора; соседи видят, что у нас можно сманивать", { dvory: -2 }),
    ],
    traces: [tr("mesto", "возы во дворах пришлых"), tr("molva", "«в Логе льгота пять лет»")],
    dalshe: [
      { text: "на съезде (141) союз может уговориться не сманивать", card: "sezd_soyuza_u_khrama" },
      { text: "если за этим Ратша — 116 «Сманить двор»", card: "smanit_dvor" },
    ],
    source: moved("с Сороки", 56),
  },
  {
    n: 140, id: "draka_na_mezhe", name: "Драка на меже", theme: "sosedi", level: "peresechenie", rises: "stol", kind: "sobytie",
    where: ["pokosy"], when: "mezhen", kogda: "srok",
    who: [tolpa("парни верхней и Бережков", "derevni"), slot("староста"), slot("староста_соседа"), rol("побитый", "побитый")],
    usl: [],
    povod: "Покос у межи.",
    intro: "На покосе у межи парни из верхней и из Бережков сошлись стенка на стенку — кому косить клин у ручья. Парню из Бережков проломили голову. Староста соседа требует виры, наши говорят: первыми полезли они.",
    reshaet: roli("староста", "староста_соседа"),
    variants: [
      v("Заплатить виру", ["мир"], "серебро — трата; доверие соседей растёт; деревня ворчит: «платим за их дурость»", { serebro: -1, otnosheniya: [down("деревня")], doverie: 1 }),
      v("Судить своих зачинщиков при людях", ["правда"], "доверие держится; деревня в обиде на замок", { otnosheniya: [down("деревня")] }),
      v("Требовать виры с них: и наш побит", ["гордость"], "спор идёт на съезд (141); доверие падает", { doverie: -1 }, { razgovor: "староста_соседа" }),
      v("Звать выездной суд воеводы", ["порядок", "терпение"], "суд не скоро; палата видит, что марки не ладят", { otlozhen: [{ esli: [], srok: "не скоро", text: "суд" }] }),
    ],
    traces: [tr("vid", "проломленная голова"), tr("molva", "драка у межи", { yasnost: "gromko" })],
    vyshe: "Побитый слёг надолго или умер — тогда суд герцога.",
    vysheUsl: [u.chelovek("zdorovye", { rol: "побитый", text: "побитый слёг надолго или умер — тогда суд герцога" })],
    dalshe: [
      { text: "нить «драка»", nit: "draka" },
      { text: "нить «месть»", nit: "mest" },
      { text: "1 «Межа „до сухой берёзы“»", card: "mezha_do_sukhoy_beryozy" },
    ],
    source: byDoc("по sily.md, 16"),
  },
  {
    n: 141, id: "sezd_soyuza_u_khrama", name: "Съезд союза у храма", theme: "sosedi", level: "stol", kind: "sobytie",
    sila: { sila: "svetlost", text: "«его светлость» — палата боится, что из союза «вырастет граф» (sily.md, 16)" },
    where: [], outside: "sosed", whereNote: "сосед — Становое", when: "sanny_put", kogda: "srok", whenNote: "санный путь, раз в год",
    who: [rol("сосед", "барон Ратибор — старший союза"), tolpa("владетели Бережков, Сухостоя, Каменного Лога", "sosedi"), rol("Ратша", "Ратша при брате")],
    usl: [u.sosed("sezd")],
    povod: "Санный путь; съезд союза при храме в Становом.",
    intro: "Ратибор просит подписать челобитье его светлости: отдать выморочные Липняги его второму сыну Ратиславу. Подпишут все марки — палата, может, и послушает. Ратша сидит за братом и молчит.",
    variants: [
      v("Подписать", ["мир"], "доверие соседей растёт до «ладят»; Ратибор помнит услугу; палата косится — расположение слегка вниз", { otnosheniya: [up("Ратибор")], shkala: [shk("raspolozhenie", -1)], doverie: 1, doverieDo: "ладят" }),
      v("Подписать за встречное: жреца на пять марок и прощённую долю гати", ["лукавство", "выгода"], "доверие растёт, жрец ближе (143)", { doverie: 1, otlozhen: [{ esli: [], text: "жрец ближе", card: "zhrets_soyuza_na_pyat_marok" }] }, { bezSovesti: true }),
      v("Не подписывать: «дело палаты»", ["осторожность", "порядок"], "палата довольна, соседи косятся", { shkala: [shk("raspolozhenie", 1)], doverie: -1 }),
      v("Наедине рассказать Ратибору о долгах и делах брата", ["смелость", "лукавство"], "братья врозь, Ратибор Ратшу не прикрывает; Ратша узнает — напор вверх", { shkala: [shk("napor", 1)] }, { derzhit: ["strakh"], razgovor: "сосед", bezSovesti: true }),
    ],
    traces: [tr("vedomost", "подписи под челобитьем", { note: "палаты" }), tr("molva", "о съезде говорят в корчме")],
    dalshe: [
      { text: "на съезд выходят споры 139", card: "smanili_poselentsev" },
      { text: "и 140", card: "draka_na_mezhe" },
      { text: "ход Ратши 12 «Сосед в гостях» (118)", card: "sosed_v_gostyakh" },
      { text: "ответ палаты на челобитье — не раньше чем через полгода", zametka: true },
    ],
    source: asIs(50, 51, 113),
  },
  {
    n: 142, id: "sukhostoy_prosit_khleba", name: "Сухостой просит хлеба", theme: "sosedi", level: "stol", kind: "sobytie", tags: ["zapasy"],
    where: ["zamok"], outside: "sosed", when: "zima", kogda: "sezon", whenNote: "зима — ледоход",
    who: [slot("сосед", { text: "владетель Сухостоя" }), slot("староста_соседа", { text: "или" }), slot("ключник")],
    usl: [u.vremya("mesyatsy", { mesyatsy: ["zima", "ledokhod"] }), u.sosed("beda", { rol: "сосед", text: "хлеб в Сухостое кончается" })],
    povod: "Зима; хлеб в Сухостое кончается.",
    intro: "Сухостой — передняя марка у самой кромки. Несколько зим назад он сгорел от огней на тыну, люди до сих пор живут в остроге и землянках. Владетель просит двадцать пудов хлеба в долг до новины — или взять до лета две семьи: кормить их нечем.",
    variants: [
      v("Дать хлеба в долг", ["забота", "щедрость"], "хлеба впритык до ледохода; доверие соседей растёт; Сухостой должен марке", { khleb: "хлеба впритык до ледохода", doverie: 1 }),
      v("Взять две семьи на наши пустые дворы", ["основа"], "плюс два двора, если останутся; у передней марки людей меньше — кромка там слабее", { dvory: 2 }),
      v("Дать хлеба за руки на гать", ["выгода", "мир"], "доверие держится", { faktura: true }),
      v("Отказать: самим впритык", ["осторожность", "покой"], "доверие падает; Сухостой припомнит на съезде", { doverie: -1 }),
    ],
    traces: [tr("mesto", "возы с хлебом на север"), tr("doklad", "ключник ворчит")],
    dalshe: [{ text: "Сухостой не устоит — передняя марка пустеет, кромка ближе к нам", zametka: true }, { text: "семьи осели — нить «свой двор»", nit: "svoy_dvor" }],
    source: asIs(51),
  },
  {
    n: 143, id: "zhrets_soyuza_na_pyat_marok", name: "Жрец союза на пять марок", theme: "sosedi", level: "stol", kind: "sobytie",
    where: ["chasovnya"], outside: "sosed", when: "ledokhod", kogda: "sezon", whenNote: "ледоход — сев",
    who: [slot("жрец", { text: "храма в Становом" }), rol("сосед", "владетель Каменного Лога"), slot("писарь")],
    usl: [u.vremya("mesyatsy", { mesyatsy: ["ledokhod", "sev"] }), u.ispytanie("uslovie", { slovo: "храм и жрец", net: true })],
    povod: "Условие испытания «в храме есть жрец»; жрец союза служит на четыре марки.",
    intro: "Жрец из Станового может ездить и к нам — тогда условие засчитано, пока [жрец:он|она] ездит. Но о том же просит Каменный Лог: [=жреца] у них нет с 3257, хоронят в землю, и зверь разрывает могилы. Двоих новых жрец не потянет; храм ждёт, кого поддержит союз.",
    variants: [
      v("Просить [жрец:жреца|жрицу] себе, взяв [жрец:его|её] корм и коня", ["основа"], "серебро — трата; условие засчитано; Каменный Лог в обиде — доверие соседей падает", { serebro: -1, otnosheniya: [down("Каменный Лог")], doverie: -1 }, { razgovor: "жрец" }),
      v("Уступить Логу и просить [=своего жреца] у храма в ставке", ["правда", "мир"], "доверие растёт; [=свой жрец] — серебро, большая трата, и не скоро", { serebro: -2, doverie: 1 }),
      v("Делить: неделю у нас, неделю в Логе", ["мир", "терпение"], "жрец устаёт — по натуре может отказаться от обоих", { otlozhen: [{ esli: [u.chelovek("priznak", { rol: "жрец", text: "по натуре" })], text: "жрец устаёт — по натуре может отказаться от обоих", vetvi: [vt("тянет обе марки", null, ["terpenie+"]), vt("откажется от обоих", { chelovek: { kto: "жрец", chto: "ukhod" } }, ["terpenie-"])] }] }),
      v("Позвать Лог хоронить при нашей часовне, куда ездит жрец", ["забота"], "доверие держится; покойников возят через межу", { faktura: true }),
    ],
    traces: [tr("mesto", "жрец в часовне по праздникам"), tr("molva", "«в Логе опять разрыли могилу»")],
    dalshe: [
      { text: "рассорились с соседями — жрец перестаёт ездить, условие снова не засчитано", zametka: true },
      { text: "134 «Книга к храму»", card: "kniga_k_khramu" },
    ],
    source: byDoc("по sily.md, 16 и 14.2", 51),
  },
  // ---------- третья пачка: под срез «Один месяц» (koloda.md, раздел 10; задача И34) ----------
  // Общие карточки (144–149) и карточки под ледоход (150–162). Написаны сразу под разметку И33: срок или сезон назван в карточке и у «любого месяца».
  {
    n: 144, id: "prosit", name: "Просит", theme: "niti", level: "stol", kind: "sobytie",
    where: ["lyuboe"], whereNote: "где Сенешаль", when: "lyuboy", kogda: "sezon", whenNote: "в любой месяц, повод сильнее",
    who: [slot("проситель", { text: "хозяин нити на ступени просьбы" }), slot("старший", { text: "его староста или советник сферы" })],
    usl: [
      u.ili(
        naNiti("проситель", "uyti", "просит"), naNiti("проситель", "nadel", "просит"), naNiti("проситель", "svoe_delo", "просит"), naNiti("проситель", "svoy_dvor", "лес"),
        naNiti("проситель", "vernulsya", "пришёл"), naNiti("проситель", "rodnya", "просит за своего"), naNiti("проситель", "dolg", "на крючке"),
      ),
      u.seneschal("gde", { slovo: "в марке", text: "Сенешаль там, куда проситель может дойти (svyazi.md, 6.2)" }),
    ],
    povod: "У просителя нить на ступени, где решает Сенешаль: «уйти» — «Просит», «надел» — «Просит», «своё дело» — «Просит», «свой двор» — «Лес», «вернулся» — «Пришёл», «родню пристроить» — «Просит за своего», «долг» — «На крючке». Сенешаль там, куда проситель может дойти (svyazi.md, 6.2).",
    prosby: [
      { nit: "uyti", step: "просит", prosit: "снять причину ухода: тын, суд, хлеб, место", slovami: "Просит расчёта и отпуска по-доброму — или чтобы сняли то, что гонит.", stoit: "по причине: руки, серебро, суд",
        zheton: "остаться до нови", zakryt: "vozderzhanie", zakrytText: "воздержание — не уходить", srok: "до нови" },
      { nit: "nadel", step: "просит", prosit: "клин, что присмотрел", slovami: "Просит клин под свою пашню — тот, что давно [проситель:присмотрел|присмотрела].", stoit: "клин уходит из общего; спор с соседями по полосе",
        zheton: "клин под пашню к севу", zakryt: "sostoyanie", zakrytText: "состояние — клин распахан", srok: "к севу" },
      { nit: "svoe_delo", step: "просит", prosit: "серебро и место: кузню, лавку, борти", slovami: "Просит серебра и места — поставить своё дело.", stoit: "серебро — трата; место", pole: { serebro: -1 },
        zheton: "ссуда к торгу", zakryt: "uplata", zakrytText: "уплата", srok: "к торгу" },
      { nit: "svoy_dvor", step: "лес", prosit: "лес на сруб", slovami: "Просит леса на сруб — ставить свой двор.", stoit: "лес с делянки, руки к сроку",
        zheton: "сруб под крышу до снега", zakryt: "sostoyanie", zakrytText: "состояние — сруб стоит", srok: "до снега" },
      { nit: "vernulsya", step: "пришёл", prosit: "принять на землю", slovami: "Просит принять на землю — избу или клин.", stoit: "изба или клин; спор, чья земля",
        zheton: "двор на земле к севу", zakryt: "sostoyanie", zakrytText: "состояние — двор сел", srok: "к севу" },
      { nit: "rodnya", step: "просит за своего", prosit: "место родичу — помощником, на службу", slovami: "Просит места родичу — в помощники или на службу.", stoit: "место; другой кандидат в обиде",
        zheton: "родич на месте до осени", zakryt: "sostoyanie", zakrytText: "состояние — человек на месте", srok: "до осени" },
      { nit: "dolg", step: "на крючке", prosit: "заступиться перед заимодавцем или ссудить", slovami: "Просит заступиться перед заимодавцем — или ссудить серебром.", stoit: "серебро — трата, или ссора с заимодавцем", pole: { serebro: -1 },
        zheton: "долг к торгу", zakryt: "uplata", zakrytText: "уплата", srok: "к торгу" },
    ],
    intro: "{проситель} [проситель:дождался|дождалась] Сенешаля {где} и не знает, куда деть руки. {просьба}{рядом}",
    // в деревне рядом стоит её староста; в замке и на дороге свидетеля нет — и строки о нём нет
    poMestu: [
      { slot: "где", zamok: "у ворот", derevnya: "у старосты", inache: "на дороге" },
      { slot: "рядом", derevnya: " {старший} стоит рядом и молчит: решать не [старший:ему|ей].", inache: "" },
    ],
    vstavki: ["просьба", "жетон", "где", "рядом"],
    decides: "Сенешаль",
    variants: [
      v("Дать", ["забота", "щедрость"], "цена — по таблице; проситель помнит добро; нить идёт к доброй развязке", { otnosheniya: [up("{проситель}")] }),
      v("Дать с условием", ["порядок", "основа"], "на дорожку ложится жетон со сроком: «{жетон}»; сдержит — добро вдвойне, сорвёт — нить назад, а у «уйти» — дальше, к уходу", {
        zheton: "условие просителю",
        otlozhen: [
          { esli: [u.bylo("postupok", { rol: "проситель", text: "сдержал условие" })], text: "сдержит — добро вдвойне", pole: { otnosheniya: [up("{проситель}")], zhetonHod: { zheton: "условие просителю", chto: "zakryt" } } },
          { esli: [u.zheton("sorvan", { zheton: "условие просителю" })], text: "сорвёт — нить назад" },
        ],
      }),
      v("Отложить", ["терпение"], "проситель ждёт по натуре — гордый недолго; нить стоит; через месяц-два придёт снова. Кто собрался уходить, ждать не станет: для него отсрочка — тот же отказ", { otlozhen: [{ esli: [], srok: "через месяц-два", text: "через месяц-два придёт снова" }] }),
      v("Отказать", ["покой"], "по правде, если просьба не по чину; нить шагает: «уйти» — на «Уходит», «долг» — на «Край»; проситель в обиде", { otnosheniya: [down("{проситель}")] }),
      v("Спросить, что за нужда", ["любопытство"], "подход, который работает, открывает причину (у «уйти» — что гонит), и просьба становится меньше",
        { znanie: raskr("причина просьбы: у «уйти» — что гонит", "проситель", { mozhet: true }) }, { razgovor: "проситель" }),
    ],
    traces: [tr("vid", "проситель у ворот"), tr("molva", "дал Сенешаль или нет — по деревне", { yasnost: "yasno" })],
    dalshe: [{ text: "по нити и варианту; при «дать с условием» — жетон", zametka: true }],
    source: byDoc("по svyazi.md, 11.4 и 6.2; «Один месяц на бумаге»"),
  },
  {
    n: 145, id: "po_sledu", name: "По следу", theme: "znanie", level: "stol", kind: "sobytie",
    where: ["lyuboe"], when: "lyuboy", kogda: "sezon", whenNote: "в любой месяц",
    who: [slot("тот, о ком след"), slot("свидетель", { text: "свой человек или тот, кто принёс след, если он есть" })],
    usl: [u.seneschal("zapis", { rol: "тот, о ком след", text: "Сенешаль вынес на стол догадку или ясный след из своих записей (svyazi.md, 14 и 16.3)" })],
    povod: "Сенешаль вынес на стол догадку или ясный след из своих записей (svyazi.md, 14 и 16.3).",
    intro: "В записях о человеке набралось: что замечено, откуда, насколько ясно. Для суда мало; чтобы делать вид, что ничего не знаешь, — много. Знает ли он, что Сенешаль догадывается, по следам не видно.",
    decides: "Сенешаль",
    variants: [
      v("Спросить прямо", ["прямота"], "подход, который работает, — признание или правда о причине, это раскрытие (svyazi.md, 16.2); не тот подход — замкнётся, следов о [тот, о ком след:нём|ней] месяц меньше",
        { znanie: raskr("признание или правда о причине", "тот, о ком след", { mozhet: true }) }, { razgovor: "тот, о ком след" }),
      v("Проверить делом", ["порядок", "терпение"], "дело месяца по [тот, о ком след:его|её] сфере или месту: «Книги и счёт», осмотр, объезд; смутные следы становятся ясными; [тот, о ком след:он|она] узнаёт, что под подозрением",
        { delo: "knigi_i_schyot", znanie: sled("смутные следы становятся ясными", "тот, о ком след", { proyasnyaet: true }) }),
      v("Знать и молчать", ["лукавство"], "крючок: [тот, о ком след:его|её] нить засыпает, [тот, о ком след:он|она] служит из страха (niti.md, 1.7); тягота; у Сенешаля тайна «покрыл порок»",
        { tyagota: true, tayna: { id: "kryuchok" }, chelovek: { kto: "тот, о ком след", chto: "vesy", hold: "strakh", v: 1 } }),
      v("Открыть при людях", ["жёсткость", "правда"], "дело выходит громко: суд, позор — или похвала, если след добрый (запас, тайная помощь); скупой и скрытный не любят, когда при людях лезут в их запасы; если в следах навет — бьёт по Сенешалю: невиновный в обиде, слово слабеет", {
        delo: "sud_i_skhod",
        otlozhen: [{
          esli: [u.seneschal("navet", { rol: "тот, о ком след", text: "в следах навет" })], text: "если в следах навет — бьёт по Сенешалю: невиновный в обиде, слово слабеет",
          pole: { slovo: -1, otnosheniya: [down("{тот, о ком след}")] },
        }],
      }),
    ],
    traces: [tr("molva", "«Сенешаль о [тот, о ком след:нём|ней] спрашивал»", { yasnost: "smutno", note: "кроме «знать и молчать»" })],
    dalshe: [{ text: "раскрытие (svyazi.md, 16.2); крючок", zametka: true }, { text: "суд — дело «Суд и сход»", zametka: true }],
    source: byDoc("по svyazi.md, 16.3; «Один месяц на бумаге»"),
  },
  {
    n: 146, id: "svoi_ushi", name: "Свои уши", theme: "znanie", level: "stol", kind: "sobytie",
    where: ["zamok"], when: "lyuboy", kogda: "sezon", whenNote: "в любой месяц, когда Сенешаль занят делом в замке",
    who: [slot("свой человек", { text: "челядь или воспитанник, свой у Сенешаля" })],
    usl: [u.seneschal("ushi", { rol: "свой человек", text: "у своего человека лежит след (svyazi.md, 13.1)" }), u.seneschal("gde", { mesto: "zamok", text: "Сенешаль занят делом в замке" })],
    povod: "У своего человека лежит след (svyazi.md, 13.1); Сенешаль занят делом в замке (решено 25.11.2026).",
    intro: "{свой человек} второй раз проходит мимо — с дровами, с бельём — и не уходит. Хочет что-то сказать, но не при всех.",
    decides: "Сенешаль",
    variants: [
      v("Выслушать сейчас", ["забота"], "след доходит: что [свой человек:видел сам|видела сама] — ясно, что [свой человек:слышал|слышала] от других — смутно", { znanie: sled("след своего человека: что [свой человек:видел сам|видела сама] — ясно, что [свой человек:слышал|слышала] от других — смутно", undefined, { kanal: "ushi" }) }),
      v("Велеть присмотреть", ["осторожность"], "след доходит, и весь месяц о том же человеке идут ясные следы; если заметят — тот узнаёт, что Сенешаль что-то знает, а свой человек в опасности", {
        znanie: sled("след доходит, и весь месяц о том же человеке идут ясные следы", undefined, { kanal: "ushi", prismotr: true }),
        otlozhen: [{ esli: [u.bylo("uznali", { rol: "свой человек", text: "если заметят" })], text: "если заметят — тот узнаёт, что Сенешаль что-то знает, а свой человек в опасности" }],
      }),
      v("Некогда", ["покой"], "след остаётся у своего человека и доходит позже и смутнее, через другого (svyazi.md, 13.5)",
        { otlozhen: [{ esli: [], srok: "позже", text: "след остаётся у своего человека и доходит позже и смутнее, через другого" }] }),
      v("Спросить, чего боится", ["мягкость", "терпение"], "если своего человека застали или [свой человек:ему|ей] грозят, [свой человек:он|она] скажет и это; верность вверх",
        { chelovek: { kto: "свой человек", chto: "vesy", hold: "vernost", v: 1 } }, { razgovor: "свой человек" }),
    ],
    ispolnenie: "Присматривает свой человек по натуре: совестливый за своими следить не станет, болтливый выдаст себя.",
    traces: [tr([], "нет — карточка сама доставляет след", { zametka: true })],
    dalshe: [{ text: "145 «По следу», если след ясный", card: "po_sledu" }],
    source: byDoc("по koncept-3.md, 11.1; «Один месяц на бумаге»"),
  },
  {
    n: 147, id: "vecherom_posle_soveta", name: "Вечером после совета", theme: "sovet", level: "stol", kind: "sobytie",
    where: ["zamok"], when: "lyuboy", kogda: "sezon", whenNote: "любой месяц, вечер после собрания совета",
    who: [slot("советник", { text: "тот, против кого на собрании решили спор", thread: { nit: "sabotazh", step: "продавили" } }), slot("соперник", { text: "кто спор выиграл" })],
    usl: [
      naNiti("советник", "sabotazh", "продавили"),
      u.bylo("postupok", { rol: "советник", k: "соперник", text: "на собрании спор решён против советника, при всех" }),
      u.ili(
        u.chelovek("priznak", { rol: "советник", pole: "chestnost+", text: "прямой" }), u.chelovek("priznak", { rol: "советник", pole: "gordost+", text: "гордый" }),
        u.chelovek("priznak", { rol: "советник", pole: "terpenie-", text: "вспыльчивый" }),
      ),
    ],
    povod: "На собрании спор решён против советника, при всех; его нить «тихий саботаж» встаёт на «Продавили». Советник — из тех, кто идёт сам: прямой, гордый или вспыльчивый. Кто молчит и тянет — тот карточка 67 «Согласился на совете».",
    intro: "После собрания {советник} задерживается у дверей. «Решили — так решили. Только ты, хозяин, меня до конца не дослушал». Решения не оспаривает, но и не уходит.",
    introStol: "{советник} так и ждёт разговора с того совета. «Решили — так решили. Только ты, хозяин, меня до конца не дослушал».",
    decides: "Сенешаль",
    variants: [
      v("Дослушать с глазу на глаз", ["мир", "терпение"], "подход, который работает, — нить засыпает, советник помнит, что с [советник:ним|ней] говорили как с [советник:равным|равной]; не тот — нить на «Тянет»",
        { nit: { nit: "sabotazh", kak: "spit", neTot: "тянет" }, otnosheniya: [up("{советник}")] }, { razgovor: "советник" }),
      v("Как исполнять — не указывать", ["вольность"], "права в рамке по этому делу; нить засыпает; совет видит: после собрания решение у Сенешаля можно переиграть — и первым это видит тот, кто спор выиграл",
        { nit: { nit: "sabotazh", kak: "spit" }, otnosheniya: [down("{соперник}")], ramka: { komu: "советник", stupen: "sam", poDelu: true } }),
      v("Стоять на своём", ["порядок", "жёсткость"], "нить на «Тянет»; советник в обиде", { nit: { nit: "sabotazh", step: "тянет" }, otnosheniya: [down("{советник}")] }),
      v("Некогда", ["покой"], "нить на «Тянет»; обида — по [советник:его|её] памяти: гордый помнит унижение при людях", { nit: { nit: "sabotazh", step: "тянет" } }),
    ],
    traces: [tr("ushi", "[советник:ворчал|ворчала] после совета", { yasnost: "smutno" })],
    dalshe: [{ text: "нить «тихий саботаж», ступень «Тянет»", nit: "sabotazh", step: "тянет" }, { text: "67", card: "soglasilsya_na_sovete" }],
    source: byDoc("по niti.md, 3.6; «Один месяц на бумаге»"),
  },
  {
    n: 148, id: "posidet_s_lyudmi", name: "Посидеть с людьми", theme: "znanie", level: "stol", kind: "sobytie",
    where: ["derevnya", "korchma"], whereNote: "деревня, корчма; где сход, свадьба, поминки", when: "lyuboy", kogda: "sezon", whenNote: "в любой месяц",
    who: [tolpa("люди места", "derevni"), slot("говорун", { text: "общительный или тот, кто чужих тайн не держит, если такой есть" })],
    usl: [
      u.seneschal("gde", { slovo: "на людях", text: "Сенешаль там, где собрались люди" }),
      u.ili(u.derevnya("skhod", { text: "сход" }), u.vremya("prazdnik", { text: "свадьба, поминки" }), u.mesto("est", { mesto: "korchma" })),
      u.mesto("molva", { text: "на месте лежит молва (svyazi.md, 13.1)" }),
    ],
    povod: "Сенешаль там, где собрались люди: сход, свадьба, поминки, корчма; на месте лежит молва (svyazi.md, 13.1).",
    poMestu: [{ slot: "где", korchma: "У бочки", derevnya: "У огня", inache: "У стола" }], vstavki: ["где"],
    intro: "{где} — мужики. Сенешаля здесь знают: при нём разговор стихает на миг и идёт дальше — о сене, о волках, о соседях.",
    decides: "Сенешаль",
    variants: [
      v("Посидеть и послушать", ["терпение"], "молва этого места доходит — со всеми её искажениями", { znanie: sled("молва этого места — со всеми её искажениями", undefined, { kanal: "molva" }) }),
      v("Угостить", ["щедрость"], "серебро — трата; доверие деревни вверх; за угощением говорят больше — молва доходит на шаг яснее",
        { serebro: -1, otnosheniya: [up("деревня")], znanie: sled("молва доходит на шаг яснее", undefined, { kanal: "molva", yasnee: true }) }),
      v("Расспросить говоруна", ["любопытство"], "подход «разговор и застолье»: если работает, [говорун:он|она] выкладывает, что знает о чужих делах; все видят, что Сенешаль расспрашивает",
        { znanie: sled("что он знает о чужих делах", "говорун", { mozhet: true }) }, { razgovor: "говорун" }),
      v("Уйти рано", ["покой"], "ничего не доходит; на свадьбе или поминках — обида хозяев: «Сенешаль побрезговал»", {
        otlozhen: [{ esli: [u.vremya("prazdnik", { text: "на свадьбе или поминках" })], text: "на свадьбе или поминках — обида хозяев: «Сенешаль побрезговал»", pole: { otnosheniya: [down("деревня")] } }],
      }),
    ],
    traces: [tr("molva", "«Сенешаль сидел с мужиками»", { note: "добрая" })],
    dalshe: [{ text: "молва места — в записи (svyazi.md, 14)", zametka: true }],
    source: byDoc("по koncept-3.md, 11.2; «Один месяц на бумаге»"),
  },
  {
    n: 149, id: "obozniki_v_korchme", name: "Обозники в корчме", theme: "znanie", level: "stol", kind: "sobytie",
    where: ["korchma"], outside: "stavka", whereNote: "ставка, дорога, корчма марки", when: "lyuboy", kogda: "sezon", whenNote: "в любой месяц",
    who: [slot("обозник", { text: "приезжий, старший обоза" }), tolpa("с ним возчики", "kuptsy")],
    usl: [u.seneschal("gde", { text: "Сенешаль в ставке, в дороге или в корчме марки" }), u.mir("proezzhiy", { rol: "обозник", text: "обоз в пути" })],
    povod: "Сенешаль в ставке, в дороге или в корчме марки; обоз в пути.",
    intro: "Обоз стоит на ночлег. Возчики сушат онучи у печи и говорят громко, как люди, которым завтра снова в дорогу: о ценах на соль, о палате, о том, кто кого видел в ставке.",
    decides: "Сенешаль",
    variants: [
      v("Послушать", ["терпение"], "доходит весть мира и молва из ставки — о ходе силы, если он был, — с искажением (svyazi.md, 13.5)",
        { znanie: sled("весть мира и молва из ставки — о ходе силы, если он был, — с искажением", undefined, { kanal: "molva", naruzhu: true }) }),
      v("Угостить и расспросить", ["любопытство", "щедрость"], "серебро — трата; молва на шаг яснее; {обозник} запомнит Сенешаля и в другой раз подсядет сам",
        { serebro: -1, otnosheniya: [up("{обозник}")], znanie: sled("молва на шаг яснее", undefined, { kanal: "molva", naruzhu: true, yasnee: true }) }),
      v("Передать письмо", ["порядок"], "по лору частные письма отдают встречному обозу за медяк (niti.md, 3.4): быстрее гонца, но что в письме, может узнать и чужой (svyazi.md, 18)",
        { otlozhen: [{ esli: [u.seneschal("tayna", { text: "в письме тайна Сенешаля" })], text: "что в письме, может узнать и чужой" }] }),
      v("Уйти спать", ["покой"], "ничего не доходит", { faktura: true }),
    ],
    traces: [tr([], "нет", { zametka: true })],
    dalshe: [{ text: "весть о ходе силы — в записи, строкой силы «по последним вестям»", zametka: true }],
    source: byDoc("по kraya/trakt.md, «Обозы ставки»; «Один месяц на бумаге»"),
  },
  {
    n: 150, id: "kon_k_smotru", name: "Конь к смотру", theme: "sovet", level: "peresechenie", rises: "stol", kind: "sobytie",
    where: ["zamok"], whereNote: "собрание совета", when: "ledokhod", kogda: "srok", whenNote: "перед смотром по ледоходу",
    who: [slot("десятник"), slot("староста"), slot("сосед", { text: "староста соседней марки или посланный союза" })],
    usl: [u.zheton("lezhit", { zheton: "люди к смотру" }), u.khozyaystvo("ruki", { net: true, slovo: "конные", text: "конных меньше, чем нужно" })],
    povod: "Жетон «люди к смотру» лежит на дорожке, а конных меньше, чем нужно. По лору служба — человек с десяти дворов, из них конный с двадцати, со своим конём и оружием; неявка — в недоимку.",
    intro: "До смотра две декады, а конь у служилых один. Десятник: «У старосты мерин без дела стоит — его и возьмём». Староста: «Мерин пашет. Без него сев не поднять».",
    decides: "участники; не сошлись — Сенешаль на собрании",
    reshaet: roli("десятник", "староста"),
    variants: [
      v("Взять мерина у старосты", ["порядок"], "смотр примет; руки заняты — сев медленнее; староста в обиде на [десятник:десятника|десятницу]", { kon: { chto: "мерин старосты", v: 1 }, ruki: { kto: "мерин старосты", do: "до смотра" }, otnosheniya: [downK("{староста}", "десятник")] }, { chuzhoe: "староста" }),
      v("Занять коня у соседа", ["мир"], "на дорожку ложится жетон соседу: подмога на покосе в межень; доверие соседей держится, пока жетон цел", {
        zheton: "подмога соседу на покосе", kon: { chto: KON_ZANYATYY, v: 1 },
        otlozhen: [{ esli: [u.zheton("sorvan", { zheton: "подмога соседу на покосе" })], text: "доверие соседей держится, пока жетон цел", pole: { doverie: -1 } }],
      }),
      v("Купить коня в ставке", ["щедрость"], "серебро — большая трата", { serebro: -2, kon: { chto: "конь, купленный в ставке", v: 1, nasovsem: true } }),
      v("Ехать с одним конным", ["покой"], "на смотре решит воевода — могут записать недоимку", {
        otlozhen: [{
          esli: [u.mir("sluchay")], text: "на смотре решит воевода — могут записать недоимку", naSmotre: true,
          vetvi: [vt("воевода принял", { kon: { chto: "воевода принял с одним конным", v: 1 } }), vt("записали недоимку", { zhetonHod: { zheton: "люди к смотру", chto: "sorvan" } })],
        }],
      }, { derzhit: ["strakh"] }),
    ],
    traces: [tr("mesto", "чужой конь в конюшне замка"), tr("molva", "староста в корчме поминает мерина", { note: "если коня взяли у него", pri: [1] })],
    vyshe: "Не сошлись на собрании.",
    vysheUsl: [u.bylo("ne_soshlis")],
    dalshe: [
      { text: "63 «Сена служилым не дам», если мерина взяли", card: "sena_sluzhilym_ne_dam" }, { text: "155 «Конь захромал»", card: "kon_zakhromal" },
      { text: "103 «Смотр по ледоходу»", card: "smotr_po_ledokhodu" },
    ],
    source: byDoc("по «Одному месяцу на бумаге»; kraya/polosa.md, «Подать и служба»"),
  },
  {
    n: 151, id: "yamy_do_smotra", name: "Ямы до смотра", theme: "kromka", level: "peresechenie", rises: "stol", kind: "sobytie",
    where: ["zamok"], whereNote: "собрание совета", when: "ledokhod", kogda: "sezon", whenNote: "ледоход — сев",
    who: [slot("ловчий"), slot("десятник"), slot("староста", { text: "если рыть мужиками" })],
    usl: [
      u.vremya("mesyatsy", { mesyatsy: ["sev"] }), u.kromka("natisk", { slovo: "зверь у кромки", ot: true }),
      u.ili(u.kromka("natisk", { slovo: "зверь у сёл", ot: true }), u.kromka("ukrytie", { net: true, text: "свежие следы у села: укрытие деревни — «нет»" })),
      u.zheton("lezhit", { zheton: "люди к смотру" }),
    ],
    povod: "Натиск не ниже «зверь у кромки» при свежих следах у села — у деревни нет укрытия — или «зверь у сёл»; жетон «люди к смотру» лежит.",
    intro: "Ловчий: «Следы у верхней свежие, волк крупнее прошлогоднего. Ямы рыть сейчас, пока земля мягкая». Десятник: «Ямы — дело служилых, а служилые нужны к смотру». По лору больше всего зверя по первому снегу и под весну.",
    decides: "участники; не сошлись — Сенешаль на собрании",
    reshaet: roli("ловчий", "десятник"),
    variants: [
      v("Рыть сейчас служилыми", ["осторожность", "основа"], "ямы к сроку; к смотру людей меньше — жетон «люди к смотру» под угрозой",
        { rabota: { chto: "ямы", sdelana: "da" }, zhetonHod: { zheton: "люди к смотру", chto: "ugroza" } }),
      v("Рыть после смотра", ["порядок"], "ямы позже; ловчий может начать [ловчий:сам|сама]", {
        rabota: { chto: "ямы", sdelana: "net", posle: "smotr" },
        otlozhen: [{
          esli: [u.chelovek("priznak", { rol: "ловчий", text: "по натуре" })], text: "ловчий может начать [ловчий:сам|сама]", card: "snyali_muzhikov_s_yam",
          // начал сам — работа смотра больше не ждёт
          vetvi: [{ ...vc("[ловчий:начал сам|начала сама]", "snyali_muzhikov_s_yam", ["poryadok-", "smelost+"]), pole: { rabota: { chto: "ямы", sdelana: "net" } } }, vt("ждёт смотра", null, ["poryadok+"])],
        }],
      }),
      v("Рыть мужиками деревни", ["забота"], "ямы к сроку; руки заняты — сев медленнее; староста в обиде",
        { rabota: { chto: "ямы", sdelana: "da" }, ruki: { kto: "мужики деревни", do: "до сева" }, otnosheniya: [down("{староста}")] }),
      v("Нанять артель", ["щедрость"], "серебро — трата; ямы к сроку, люди целы", { serebro: -1, rabota: { chto: "ямы", sdelana: "da" } }),
    ],
    traces: [tr("doklad", "свежие следы у верхней", { note: "ловчего" })],
    vyshe: "Не сошлись на собрании.",
    vysheUsl: [u.bylo("ne_soshlis")],
    dalshe: [
      { text: "75 «Сняли мужиков с ям», если ловчий начал сам", card: "snyali_muzhikov_s_yam" }, { text: "64 «Кому кромка», если ловчий начал сам", card: "komu_kromka" },
      { text: "162 «Ночь оттепели»", card: "noch_ottepeli" },
    ],
    source: byDoc("по «Одному месяцу на бумаге»; kraya/kromka.md, «Повадки зверя»"),
  },
  {
    n: 152, id: "payok_chelyadi", name: "Паёк челяди", theme: "dengi", level: "dolzhnostnoe", rises: "stol", kind: "sobytie", tags: ["zapasy"],
    where: ["zamok"], when: "zima", kogda: "sezon", whenNote: "зима — ледоход",
    who: [slot("ключник"), tolpa("челядь", "chelyad")],
    usl: [u.vremya("mesyatsy", { mesyatsy: ["ledokhod"] }), u.ili(u.khozyaystvo("khleb", { slovo: "впритык" }), u.khozyaystvo("khleb", { slovo: "не хватит" }))],
    povod: "Хлеба до нови «впритык» или «не хватит».",
    intro: "Ключник: «До нови дотянем, если челяди урезать паёк на четверть. Покупать не на что».",
    decides: "ключник; если права на паёк в рамке у него нет — Сенешаль",
    reshaet: roli("ключник"),
    variants: [
      v("Урезать челяди на четверть", ["основа", "выгода"], "хлеба хватит; челядь ворчит", { khleb: "хлеба хватит", otnosheniya: [down("челядь")] }),
      v("Урезать всем, и совету", ["правда", "мир"], "хлеба хватит; совет в обиде, челядь — нет", { khleb: "хлеба хватит", otnosheniya: [down("совет")] }),
      v("Купить хлеба", ["щедрость"], "серебро — трата", { serebro: -1 }),
      v("Взять у деревни в долг", ["покой"], "хлеба хватит; доверие деревни вниз; жетон «долг деревне к осени»", { khleb: "хлеба хватит", otnosheniya: [down("деревня")], zheton: "долг деревне к осени" }),
    ],
    traces: [tr("ushi", "челяди урезали паёк, ворчат", { yasnost: "yasno" })],
    vyshe: "Права на паёк у ключника нет.",
    vysheUsl: [u.seneschal("reshenie", { rol: "ключник", net: true, text: "права на паёк в рамке у ключника нет" })],
    dalshe: [{ text: "153 «Чёрный день», если у ключника запас", card: "chyornyy_den" }],
    source: byDoc("по «Одному месяцу на бумаге»"),
  },
  {
    n: 153, id: "chyornyy_den", name: "Чёрный день", theme: "dengi", level: "dolzhnostnoe", kind: "sobytie", tags: ["zapasy"], skryto: true,
    where: ["zamok"], whereNote: "кладовые", when: "zima", kogda: "sezon", whenNote: "зима — ледоход",
    who: [slot("ключник", { text: "скупой или с «основой» в натуре" })],
    usl: [
      u.vremya("mesyatsy", { mesyatsy: ["ledokhod"] }), u.khozyaystvo("khleb", { slovo: "впритык" }), u.dolzhnost("dostup", { rol: "ключник", text: "доступ к кладовым" }),
      u.chelovek("priznak", { rol: "ключник", pole: "shchedrost-", text: "скупой или с «основой» в натуре" }),
    ],
    povod: "Хлеба «впритык»; у ключника доступ к кладовым.",
    intro: "Ключник по ночам переносит мешки зерна в дальний чулан — «на чёрный день». В доклад они не идут. Ключ от чулана [ключник:он|она] носит на шее.",
    decides: "ключник",
    reshaet: roli("ключник"),
    variants: [
      v("Отсыпать тайком", ["основа", "осторожность"], "за спиной Сенешаля; запас «по правде» больше, чем в докладе", { spryatannoe: { kto: "ключник", chto: "rastyot" } }, { derzhit: ["vernost"] }),
      v("Сказать Сенешалю", ["верность", "правда"], "запас открыт, куда его — решает Сенешаль", { znanie: sled("запас ключника открыт", "ключник", { kanal: "doklad" }), spryatannoe: { kto: "ключник", chto: "otkryto" } }),
      v("Пустить в паёк", ["забота"], "паёк не урезают", { spryatannoe: { kto: "ключник", chto: "v_payok" } }),
      v("Продать на сторону", ["выгода", "лукавство"], "нить «деньги» — со «Соблазна» на «Первую кражу»", { nit: { nit: "dengi", step: "первая кража" }, spryatannoe: { kto: "ключник", chto: "nedostacha" } }, { derzhit: ["strakh"] }),
    ],
    traces: [tr("ushi", "ключ от чулана на шее", { yasnost: "smutno" }), tr("vedomost", "мешков в кладовой меньше, чем было", { yasnost: "zametno", note: "если продал", pri: [4] })],
    dalshe: [{ text: "145 «По следу» — открыть чулан, оставить или похвалить", card: "po_sledu" }, { text: "нить «деньги», если продал", nit: "dengi" }],
    source: byDoc("по «Одному месяцу на бумаге»"),
  },
  {
    n: 154, id: "ryad_na_podpis", name: "Ряд на подпись", theme: "dengi", level: "stol", kind: "sobytie",
    where: ["zamok"], when: "ledokhod", kogda: "sezon", whenNote: "от ледохода до торга",
    who: [slot("писарь"), slot("скупщик")],
    usl: [
      u.vremya("mesyatsy", { mesyatsy: ["sev", "mezhen", "zhatva", "torg"] }),
      // только после скупщика (ответ автора по сверке И37д, 4): ряд есть, когда писарь в 76 согласился — целиком или наполовину. Чей ряд — решает право:
      // «сам» — писарь подписывает его без Сенешаля; «крупное — ко мне» — ряд ждёт Сенешаля на столе
      u.bylo("kartochka", { card: "skupshchik_nochuet_u", rol: "писарь", varianty: [1, 2], text: "скупщик побывал у писаря, и в 76 писарь согласился — целиком или наполовину" }),
    ],
    povod: "Скупщик побывал у писаря: в 76 «Скупщик ночует у…» писарь согласился — целиком или наполовину — и ряд готов. При праве «ряды и сделки — сам» писарь подписывает его без Сенешаля; при «крупное — ко мне» ряд ждёт Сенешаля на столе.",
    intro: "Писарь кладёт на стол ряд: мёд на осень скупщику — по две с половиной монеты за пуд. «Цена торга, хозяин. Больше скупщик не даст».",
    decides: "Сенешаль",
    variants: [
      v("Подписать", ["покой"], "серебра к торгу меньше, чем по честной цене; нить писаря спит", { serebro: -1, nit: { nit: "dengi", kak: "spit" } }),
      v("Отказать", ["правда"], "скупщик в обиде, на торгу цену не дадут; писарь видит недоверие", { otnosheniya: [down("{скупщик}"), down("{писарь}")] }),
      v("Проверить цену", ["порядок", "терпение"], "дело «Книги и счёт» или спросить цену в ставке; ряд ждёт", { delo: "knigi_i_schyot" }),
      v("Пообещать долю с разницы", ["выгода"], "«Найдёшь покупателя по три — десятая часть разницы твоя»; если подход работает, писарь ищет покупателя и нить засыпает — честно [писарь:ему|ей] выгоднее; если нет — писарь в обиде: за руку держат",
        { nit: { nit: "dengi", kak: "spit" } }, { razgovor: "писарь", tolkoSeneshal: true }),
    ],
    traces: [tr("molva", "«писарь мёд сговорил задёшево — скупщик хвастал»", { yasnost: "smutno", note: "если подписал", pri: [1] })],
    dalshe: [{ text: "нить «деньги»", nit: "dengi" }, { text: "54 «Мёд по своей цене»", card: "myod_po_svoey_tsene" }],
    source: byDoc("по «Одному месяцу на бумаге»; горький мёд «по две вместо трёх» —", 9, 52),
  },
  {
    n: 155, id: "kon_zakhromal", name: "Конь захромал", theme: "doroga", level: "stol", kind: "sobytie",
    where: [], outside: "doroga", whereNote: "дорога", when: "ledokhod", kogda: "srok", whenNote: "дорога к смотру или в ставку",
    who: [slot("служилый")],
    usl: [u.ili(u.seneschal("gde", { delo: "smotr_po_ledokhodu", text: "Сенешаль с людьми в дороге к смотру" }), u.seneschal("gde", { delo: "v_stavku", text: "или в ставку" }))],
    povod: "Сенешаль с людьми в дороге к смотру или в ставку.",
    intro: "На второй день пути конь под служилым захромал на переднюю. До ставки день, до острожка — полдня.",
    decides: "Сенешаль",
    variants: [
      v("Гнать дальше", ["смелость"], "к смотру поспеют; конь может пасть — если он занятый, долг соседу и жетон под угрозой", {
        otlozhen: [{
          esli: [u.mir("sluchay")], text: "конь может пасть — если он занятый, долг соседу и жетон под угрозой",
          vetvi: [
            vt("конь дошёл", null), vt("конь пал — свой: служилый пеший до покупки", { dostatok: { kto: "служилый", v: -1, peshiy: true } }),
            { ...vt("конь пал — занятый у соседа: долг соседу", { zheton: "конь соседу", zhetonHod: { zheton: "подмога соседу на покосе", chto: "ugroza" }, kon: { chto: "занятый конь пал", v: -1 } }), tolko: "kon_zanyat" },
          ],
        }],
      }),
      v("Оставить коня в острожке, служилого пешим", ["правда"], "на смотре решит воевода; конь цел", {
        kon: { chto: "конь оставлен в острожке", v: -1 },
        otlozhen: [{
          esli: [u.mir("sluchay")], text: "на смотре решит воевода", naSmotre: true,
          vetvi: [vt("воевода принял пешего", { kon: { chto: "воевода принял пешего", v: 1 } }), vt("записал недоимку", { zhetonHod: { zheton: "люди к смотру", chto: "sorvan" } })],
        }],
      }),
      v("Купить коня в ставке", ["щедрость"], "серебро — трата; конный есть", { serebro: -1 }),
    ],
    traces: [tr("vid", "служилый пешим")],
    dalshe: [{ text: "103 «Смотр по ледоходу»", card: "smotr_po_ledokhodu" }],
    source: byDoc("по «Одному месяцу на бумаге»"),
  },
  {
    n: 156, id: "sluzhilyy_otstal", name: "Служилый отстал", theme: "lyudi", level: "stol", kind: "sobytie",
    where: [], outside: "stavka", whereNote: "ставка", when: "ledokhod", kogda: "srok", whenNote: "смотр по ледоходу",
    who: [slot("служилый", { text: "пьющий или с нитью «уйти» или «прошлое»" }), slot("десятник")],
    usl: [
      u.seneschal("gde", { delo: "smotr_po_ledokhodu", text: "служилые марки в ставке, ночь перед смотром" }),
      u.ili(u.nit("idyot", { rol: "служилый", nit: "pyanstvo", text: "пьющий" }), u.nit("idyot", { rol: "служилый", nit: "uyti" }), u.nit("idyot", { rol: "служилый", nit: "proshloe" })),
    ],
    povod: "Служилые марки в ставке, ночь перед смотром.",
    intro: "Утром смотр, а одного служилого нет. Десятник: «С вечера в корчме сидел. Или ушёл совсем».",
    decides: "Сенешаль",
    variants: [
      v("Искать самому", ["терпение"], "найдут — к смотру поспеют или нет, по случаю; станет видно, где он был: у пьющего — корчма, у беглого прошлого — его кто-то узнал", {
        znanie: sled("где он был: у пьющего — корчма, у беглого прошлого — его кто-то узнал", "служилый"),
        otlozhen: [{
          esli: [u.mir("sluchay")], text: "найдут — к смотру поспеют или нет, по случаю",
          vetvi: [vt("к смотру поспели", null), vt("не поспели — недоимка", { zhetonHod: { zheton: "люди к смотру", chto: "sorvan" } })],
        }],
      }),
      v("Послать [десятник:десятника|десятницу]", ["порядок"], "десятник ищет по натуре: жёсткий приведёт битым, мягкий прикроет", {
        otlozhen: [{
          esli: [u.chelovek("priznak", { rol: "десятник", text: "по натуре" })], text: "десятник ищет по натуре: жёсткий приведёт битым, мягкий прикроет",
          vetvi: [vt("жёсткий приведёт битым", { otnosheniya: [down("{служилый}")] }, ["zhestkost+"]), vt("мягкий прикроет", { otnosheniya: [up("{служилый}")] }, ["zhestkost-"])],
        }],
      }),
      v("Ехать без него", ["покой"], "на смотре недоимка; вернётся — с ним разберётся десятник", { zhetonHod: { zheton: "люди к смотру", chto: "sorvan" } }),
    ],
    traces: [tr("vid", "служилый вернулся с похмелья или не вернулся"), tr("molva", "о нём говорили в корчме ставки")],
    dalshe: [{ text: "нить «пьянство», «уйти» или «прошлое» у служилого", nit: "pyanstvo" }, { text: "107 «Поить служилых», если поил Ратша", card: "poit_sluzhilykh" }],
    source: byDoc("по каталогу дел, «Смотр по ледоходу» (svyazi.md, 21.3)"),
  },
  {
    n: 157, id: "sosedi_meryayutsya_lyudmi", name: "Соседи меряются людьми", theme: "sosedi", level: "stol", kind: "sobytie",
    where: [], outside: "stavka", whereNote: "ставка", when: "ledokhod", kogda: "srok", whenNote: "смотр",
    who: [slot("староста соседа", { text: "или посланный союза" }), slot("воевода", { text: "смотрит" })],
    usl: [u.seneschal("gde", { delo: "smotr_po_ledokhodu", text: "соседи по Талице на том же смотре" })],
    povod: "Соседи по Талице на том же смотре.",
    intro: "На смотре люди марок стоят рядом. Староста соседа громко хвалит своих: «У нас конные как конные, а у иных — пахари с копьём».",
    decides: "Сенешаль",
    variants: [
      v("Ответить за своих", ["гордость"], "воевода смотрит с интересом; соседи косятся — доверие соседей вниз", { doverie: -1 }),
      v("Смолчать", ["смирение"], "соседи считают марку слабой", { faktura: true }),
      v("Позвать в общий дозор на дорогу", ["основа", "мир"], "на дорожку ложится жетон «общий дозор» к сроку; доверие соседей вверх; воевода это запомнит", { zheton: "общий дозор", doverie: 1, otnosheniya: [up("{воевода}")] }),
    ],
    traces: [tr("molva", "«на смотре марки мерялись людьми»", { note: "ставки" })],
    dalshe: [{ text: "доверие соседей", zametka: true }, { text: "на съезде (141) припомнят", card: "sezd_soyuza_u_khrama" }],
    source: byDoc("по каталогу дел, «Смотр по ледоходу» (svyazi.md, 21.3)"),
  },
  {
    n: 158, id: "znamenie", name: "Знамение", theme: "khram", level: "lichnoe", kind: "sobytie",
    where: ["derevnya", "chasovnya"], when: "zima", kogda: "sezon", whenNote: "зима — ледоход",
    who: [slot("староста", { text: "верующий или с пристрастием «видит знамения»; может быть и видный с тем же" })],
    usl: [
      u.vremya("mesyatsy", { mesyatsy: ["ledokhod"] }),
      u.ili(u.mir("pogoda", { text: "мороз" }), u.mir("beda", { text: "беда" }), u.khozyaystvo("urozhay", { text: "недород" }), u.bylo("sobytie", { text: "колокол треснул в мороз" })),
      u.dolzhnost("zanyata", { net: true, text: "в марке нет жреца" }),
      u.ili(u.chelovek("priznak", { rol: "староста", pole: "vera+", text: "верующий" }), u.chelovek("pristrastie", { rol: "староста", bias: "znameniya" })),
    ],
    ves: [{ esli: u.bylo("kartochka", { card: "obruch_na_kolokol", text: "колокол стянут обручем (173)" }), v: -1 }],
    povod: "Мороз, беда, недород или колокол, что треснул в мороз; в марке нет жреца.",
    intro: "В мороз треснул колокол на часовне. Наутро староста стоит у колокола и шепчет: «Знамение. Без жреца нам весна не в весну».",
    decides: "сам человек",
    reshaet: roli("староста"),
    variants: [
      v("Объявить знамением и пообещать деревне жреца от имени Сенешаля", ["вера", "гордость"], "обещает за хозяина без спроса; деревня ждёт жреца",
        { otlozhen: [{ esli: [], text: "деревня ждёт жреца", card: "obeshchal_ot_imeni_seneshalya" }] }, { derzhit: ["vernost"] }),
      v("Звать всех молиться у колокола", ["вера", "обычай"], "деревня спокойнее", { otnosheniya: [up("деревня")] }),
      v("Промолчать", ["страх"], "трещина остаётся трещиной", { faktura: true }),
      v("Сказать Сенешалю", ["покой", "обычай"], "что делать со знамением — лить колокол или просить жреца — решает Сенешаль", { znanie: sled("треснул колокол, староста видит знамение", "староста", { kanal: "doklad" }) }),
    ],
    traces: [tr("molva", "молва о знамении"), tr("mesto", "треснувший колокол")],
    dalshe: [{ text: "73 «Обещал от имени Сенешаля», если пообещала", card: "obeshchal_ot_imeni_seneshalya" }, { text: "нить «обет», если дала зарок", nit: "obet" }],
    source: byDoc("по «Одному месяцу на бумаге»"),
  },
  {
    n: 159, id: "posazhennyy_otets", name: "Посаженный отец", theme: "lyudi", level: "stol", kind: "sobytie",
    where: ["derevnya"], when: "sanny_put", kogda: "sezon", whenNote: "свадьбы: санный путь, ледоход — сев",
    who: [slot("жених"), slot("отец", { text: "его" })],
    usl: [u.vremya("mesyatsy", { mesyatsy: ["ledokhod", "sev"] }), naNiti("жених", "svadba", "сговор")],
    povod: "У жениха нить «свадьба» на «Сговоре».",
    intro: "Отец жениха пришёл с поклоном: сын женится, Сенешаля просят быть посаженным отцом — «чтобы молодым счастье и дом крепкий».",
    decides: "Сенешаль",
    variants: [
      v("Согласиться", ["забота", "обычай"], "дело месяца в деревне: свадьба, на ней 160 «Чаша за союз», 148 «Посидеть с людьми», просители; доверие деревни вверх", { delo: "obezd_derevni", otnosheniya: [up("деревня")] }),
      v("Послать подарок", ["щедрость"], "серебро — трата; чести меньше, обиды нет", { serebro: -1 }),
      v("Отказать", ["покой"], "семья в обиде, деревня судачит", { otnosheniya: [down("{отец}")] }),
    ],
    traces: [tr("mesto", "свадебный поезд", { note: "в заставке" })],
    dalshe: [{ text: "нить «свадьба», ступень «Свадьба»", nit: "svadba", step: "свадьба" }, { text: "160", card: "chasha_za_soyuz" }],
    source: byDoc("по «Одному месяцу на бумаге»"),
  },
  {
    n: 160, id: "chasha_za_soyuz", name: "Чаша за союз", theme: "lyudi", level: "stol", kind: "sobytie",
    where: ["derevnya"], whereNote: "на свадьбе или сходе, где роднятся две деревни", when: "sanny_put", kogda: "sezon", whenNote: "со свадьбой",
    who: [slot("староста", { text: "хозяин свадьбы или схода" }), tolpa("обе деревни", "derevni")],
    usl: [
      u.vremya("mesyatsy", { mesyatsy: ["ledokhod", "sev"] }), u.vremya("prazdnik", { text: "свадьба между деревнями марки" }),
      u.seneschal("gde", { slovo: "на свадьбе", text: "Сенешаль на ней" }),
    ],
    povod: "Свадьба между деревнями марки; Сенешаль на ней.",
    intro: "За столом обе деревни: жених из нижней, невеста из верхней. Староста встаёт с чашей — и смотрит на Сенешаля: поднимет ли тот первым.",
    decides: "Сенешаль",
    variants: [
      v("Поднять самому", ["гордость", "мир"], "почёт Сенешалю; доверие обеих деревень вверх", { otnosheniya: [up("деревни")] }),
      v("Дать поднять старосте", ["смирение"], "заслуга — старосте, [староста:его|её] деревня [староста:ему|ей] верит больше", { otnosheniya: [up("{староста}")] }),
      v("Промолчать", ["покой"], "ничего не меняется", { faktura: true }),
    ],
    traces: [tr("molva", "«Сенешаль пил за союз деревень»", { note: "если чашу поднял он; добрая", pri: [1] })],
    dalshe: [{ text: "родство между деревнями (naselenie.md, 3.3)", zametka: true }],
    source: byDoc("по «Одному месяцу на бумаге»"),
  },
  {
    n: 161, id: "u_okolitsy", name: "У околицы", theme: "dvory", level: "stol", kind: "sobytie",
    where: ["derevnya", "zamok"], whereNote: "деревня, ворота замка", when: "ledokhod", kogda: "srok", whenNote: "волна пришлых: ледоход — сев, после жатвы",
    who: [slot("пришлые", { text: "семья, по происхождению: беглые из-за реки, вторые сыновья, бывалые, пришлые на льготу" }), slot("староста")],
    // волна ждёт у околиц с ледохода до конца сева и с конца жатвы до конца торга; места под двор — пустая изба или земля (И37г2)
    usl: [u.vremya("mesyatsy", { mesyatsy: ["sev", "zhatva", "torg"] }), u.dvor("volna", { rol: "пришлые" }), u.ili(u.dvor("pust", { text: "в деревне есть пустая изба" }), u.dvor("zemlya", { text: "или земля" }))],
    povod: "Волна пришлых; в деревне есть пустая изба или земля.",
    intro: "У околицы телега, на ней баба с детьми, рядом мужик с топором за поясом. «Слышали, у вас на льготу берут». Откуда они, рассказывают по-своему — кто-то и приврёт.",
    decides: "Сенешаль; у старосты с правом в рамке — староста",
    variants: [
      v("Принять с ссудой", ["забота", "основа"], "двор +1; по ряду — изба, корова в долг, рожь на первую весну; хлеба меньше", { dvory: 1, khleb: "хлеба меньше" }),
      v("Принять на пробу до осени", ["осторожность"], "живут без ссуды; осенью видно, чей он", { otlozhen: [{ esli: [], srok: "осенью", text: "осенью видно, чей он" }] }),
      v("Принять без ссуды", ["выгода"], "двор +1; люди без надела — лихо растёт слегка", { dvory: 1, likho: 1 }),
      v("Отказать", ["покой"], "слава марки вниз: «здесь не принимают»", { slava: { v: -1, slovo: "здесь не принимают" } }),
    ],
    zametki: ["Беглых — по праву на беглых: сверх нескольких в год — ссора с тем, от кого бежали; у беглых нить «прошлое»."],
    traces: [tr("mesto", "новый дымок над избой", { note: "в заставке" })],
    vyshe: "Беглых больше, чем позволяет право.",
    vysheUsl: [u.schyot("raz", { rol: "пришлые", text: "беглых больше, чем позволяет право" })],
    dalshe: [{ text: "нить «прошлое» у беглых", nit: "proshloe" }, { text: "47 «Изба „до разбора“», если сели без спроса", card: "izba_do_razbora" }],
    source: byDoc("по «Одному месяцу на бумаге»; kraya/polosa.md, ряд владетеля с поселенцем; naselenie.md, 2"),
  },
  {
    n: 162, id: "noch_ottepeli", name: "Ночь оттепели", theme: "kromka", level: "dolzhnostnoe", kind: "sobytie",
    where: ["verkhnyaya", "kromka"], when: "zima", kogda: "sezon", whenNote: "зима — ледоход",
    who: [slot("ловчий"), slot("десятник", { text: "если служилые дома" })],
    usl: [u.vremya("mesyatsy", { mesyatsy: ["ledokhod"] }), u.kromka("natisk", { slovo: "зверь у сёл", ot: true }), u.kromka("ukrytie", { net: true, text: "укрытие деревни — нет или тын" })],
    povod: "Натиск не ниже «зверь у сёл»; укрытие деревни — нет или тын.",
    intro: "Ночь оттепели. Собаки лезут под крыльцо и молчат, скотина стоит не жуя — по лору вернейшие приметы близкого зверя. Ловчий у тына слушает темноту.",
    decides: "ловчий",
    reshaet: roli("ловчий"),
    variants: [
      v("Выйти на зверя", ["смелость"], "голова — в книгу головных; ловчий может быть [ловчий:ранен|ранена]",
        { otlozhen: [{ esli: [u.mir("sluchay")], text: "ловчий может быть [ловчий:ранен|ранена]", vetvi: [vt("ловчий [ловчий:цел|цела]", null), vt("ловчий [ловчий:ранен|ранена]", { zdorovye: { kto: "ловчий", chto: "ranen", trait: "staraya_rana" } })] }] }),
      v("Запереть скот и жечь огни на тыну", ["осторожность"], "по лору сытого зверя огонь отгонит, голодного — позовёт", {
        otlozhen: [{
          esli: [u.mir("sluchay")], text: "по лору сытого зверя огонь отгонит, голодного — позовёт",
          vetvi: [vt("сытого зверя огонь отгонит", null), vt("голодного — позовёт", { dostatok: { kto: "двор у тына", v: -1, prichina: "zver" } })],
        }],
      }),
      v("Звать служилых", ["порядок"], "если служилые дома, зверя отгонят; если на смотре — звать некого",
        { otlozhen: [{ esli: [u.seneschal("gde", { delo: "smotr_po_ledokhodu", text: "служилые на смотре" })], text: "если на смотре — звать некого" }] }),
      v("Ждать утра", ["покой"], "корова порвана", { dostatok: { kto: "двор, чья корова", v: -1, prichina: "zver" } }),
    ],
    zametki: ["Ямы вырыты — зверь в яме: голова в книгу головных, при любом варианте."],
    traces: [tr("mesto", "корова порвана"), tr("doklad", "следы стаи у тына", { note: "ловчего" })],
    vyshe: "Сенешаль в эту ночь в деревне — сцена выходит к нему эпизодом окна (svyazi.md, 6.2), решает он.",
    vysheUsl: [u.seneschal("gde", { mesto: "verkhnyaya", text: "Сенешаль в эту ночь в деревне" })],
    dalshe: [
      { text: "17 «Стая идёт на деревню», если натиск растёт", card: "staya_idyot_na_derevnyu" },
      { text: "у глав дворов верхней — нить «уйти»: «негде спрятаться»", nit: "uyti" },
    ],
    source: byDoc("по «Одному месяцу на бумаге»; kraya/kromka.md, «Повадки зверя»"),
  },
  // 163 — карточка дела «Книги и счёт» под срез (koloda.md, 10.3, Ч11; задача И35)
  {
    n: 163, id: "pravka_chernilami", name: "Правка чернилами", theme: "znanie", level: "stol", kind: "epizod", delo: "knigi_i_schyot",
    where: ["zamok"], whereNote: "замок, писарская", when: "lyuboy", kogda: "sezon", whenNote: "в любой месяц",
    who: [
      slot("писарь", { text: "чья рука в книге" }), slot("ключник", { text: "у него бирки кладовых" }), slot("староста", { text: "если правлена раскладка дворов" }),
    ],
    usl: [
      u.ili(
        u.seneschal("gde", { delo: "knigi_i_schyot", text: "Сенешаль сидит над книгами — дело «Книги и счёт»" }),
        u.seneschal("zapis", { rol: "писарь", text: "проверка по пометке «проверить» (svyazi.md, 16.3)" }),
      ),
      u.ili(
        u.nit("na_stupeni", { rol: "писарь", nit: "dengi", step: "первая кража", ot: true }), u.nit("na_stupeni", { rol: "писарь", nit: "posuly", step: "за решение", ot: true }),
        u.chelovek("pristrastie", { rol: "писарь", bias: "pryachet" }),
      ),
    ],
    povod: "Сенешаль сидит над книгами — дело «Книги и счёт» (ядро дела — точная ведомость, svyazi.md, 6.2) или проверка по пометке «проверить» (16.3). В книге писаря есть строка, которой он закрыл запись журнала (svyazi.md, 5), — по одному из трёх поводов.",
    povody: [
      {
        usl: u.nit("na_stupeni", { rol: "писарь", nit: "dengi", step: "первая кража", ot: true }), povod: "нить «деньги», ступень «первая кража» и выше",
        zapis: ["ржи челяди — {сколько} пудов", "мёду в кладовой — {сколько} пудов"], zapisText: "приход или выдача", pod: "взятое из казны или кладовой",
      },
      {
        usl: u.nit("na_stupeni", { rol: "писарь", nit: "posuly", step: "за решение", ot: true }), povod: "нить «посулы», ступень «за решение» и выше",
        zapis: ["{двор} — на льготе ещё год", "{двор} — на смотр не брать"], zapisText: "раскладка", pod: "решение в пользу {дающий}",
      },
      {
        usl: u.chelovek("pristrastie", { rol: "писарь", bias: "pryachet" }), povod: "пристрастие доклада «прячет»",
        zapis: ["ряд на мёд — по цене торга", "отписка в палату — ушла в срок"], zapisText: "его решение против права или наказа", pod: "запись, которую он не донёс (svyazi.md, 17)",
      },
    ],
    vstavki: ["запись", "сколько", "двор", "дающий"],
    intro: "Писарь подаёт книгу за книгой и стоит за плечом. На строке «{запись}» палец Сенешаля останавливается: здесь выскоблено и вписано заново, чернила свежее соседних. Писарь видит, где остановился палец.",
    decides: "Сенешаль",
    variants: [
      v("Спросить сразу, в глаза", ["прямота"], "Подход, который работает, — писарь говорит, что под строкой: описка подтверждается, или [писарь:он|она] признаётся — это раскрытие в пределах его нити (svyazi.md, 16.2); у «прячет» пристрастие становится известно Сенешалю (17). Нейтральный подход — «описка, хозяин»: правды нет, след остаётся заметным. Не тот — писарь замыкается: есть вина — страх вверх, нить засыпает, следов о [писарь:нём|ней] месяц меньше; вины нет — обида на недоверие, у гордого сильнее",
        { znanie: raskr("что под строкой: описка подтверждается, или [писарь:он|она] признаётся", "писарь", { mozhet: true }) }, { razgovor: "писарь" }),
      v("Сверить с биркой", ["порядок", "терпение"], "пересечение: запас сверяют с биркой {ключник}, раскладку — со счётом {староста}. Правда строки становится ясным следом. Разошлось — кто-то в обиде; не признался никто — 61 «Книга против закрома»; если у ключника свой запас «на чёрный день» (153), бирка выдаст и [ключник:его|её]. Сошлось — оба знают, что их проверяли: страх вверх у обоих до конца месяца; честный обижен недоверием. Если книгу и бирку правили вдвоём — сходится, и сговор остаётся в тени", {
        znanie: sled("правда строки", "писарь", { kanal: "vedomost" }),
        otlozhen: [{ esli: [u.khozyaystvo("nedostacha", { text: "книга и бирка разошлись, не признался никто" })], text: "не признался никто — 61 «Книга против закрома»", card: "kniga_protiv_zakroma" }],
      }),
      v("Отметить и промолчать", ["лукавство", "терпение"], "совесть не держит: обмана нет (как у 100.2). В записях Сенешаля — ясный след «правленая строка: {запись}» (ведомость): что правлено, видно, что под правкой — нет; в догадке след весит как ясный (svyazi.md, 15.2). К писарю открыт подход «крючок»: в любом разговоре можно сказать «я видел строку». [писарь:Заметил|Заметила] ли писарь — по натуре: осторожный решит, что заметили, — страх вверх до конца месяца; смелый решит, что пронесло. Тяготы нет: о пороке Сенешаль ещё не знает", {
        znanie: sled("правленая строка: {запись}", "писарь", { kanal: "vedomost" }),
        otlozhen: [{
          esli: [u.chelovek("priznak", { rol: "писарь", text: "по натуре" })], text: "[писарь:Заметил|Заметила] ли писарь — по натуре: осторожный решит, что заметили, — страх вверх до конца месяца; смелый решит, что пронесло",
          vetvi: [
            vt("осторожный решит, что заметили, — страх вверх до конца месяца", { chelovek: { kto: "писарь", chto: "vesy", hold: "strakh", v: 1 } }, ["smelost-"]),
            vt("смелый решит, что пронесло", null, ["smelost+"]),
          ],
        }],
      }, { bezSovesti: true }),
      v("Простить ошибку", ["мир"], "вслух: «Бывает. Перепиши набело». Строку переписывают — след «ведомость» гаснет. Вины нет — писарь помнит добро. Есть вина — по натуре: совестливому стыдно — совесть вверх по его нити, шаг к покаянию; лукавый решит: «хозяин смотрит, да не видит» — страх вниз, нить шагает легче", {
        otlozhen: [
          { esli: [u.nit("idyot", { rol: "писарь", net: true, text: "вины нет" })], text: "Вины нет — писарь помнит добро", pole: { otnosheniya: [up("{писарь}")] } },
          {
            esli: [u.chelovek("priznak", { rol: "писарь", text: "есть вина — по натуре" })],
            text: "Есть вина — по натуре: совестливому стыдно — совесть вверх по его нити, шаг к покаянию; лукавый решит: «хозяин смотрит, да не видит» — страх вниз, нить шагает легче",
            vetvi: [
              vt("совестливому стыдно — совесть вверх по его нити, шаг к покаянию", { chelovek: { kto: "писарь", chto: "vesy", hold: "sovest", v: 1 } }, ["sovest"]),
              vt("лукавый решит: «хозяин смотрит, да не видит» — страх вниз, нить шагает легче", { chelovek: { kto: "писарь", chto: "vesy", hold: "strakh", v: -1 } }, ["chestnost-"]),
            ],
          },
        ],
      }),
    ],
    zametki: [
      "Поводов несколько — берётся самый тяжёлый: деньги, посулы, «прячет». Нет ни одного — карточка не выпадает.",
      "Выше: нет — решает Сенешаль над книгами. Не выбрана в окне — строка лежит следом «ведомость» до следующей проверки (svyazi.md, 13.1).",
    ],
    traces: [
      tr("vedomost", "правленая строка в книге", { yasnost: "zametno", note: "лежит до карточки и после неё, пока строку не переписали" }),
      tr("ushi", "«писарь сидел над книгами до ночи»", { yasnost: "smutno", note: "ясно, если свой человек в писарской видел сам; если Сенешаль спросил или сверял: писарь чистит другие строки" }),
    ],
    dalshe: [
      { text: "145 «По следу»", card: "po_sledu" }, { text: "61 «Книга против закрома», если книга и бирка разошлись", card: "kniga_protiv_zakroma" },
      { text: "нить «деньги» или «посулы» — раскрытие, покаяние, крючок (niti.md, 1.7)", nit: "dengi" },
      { text: "у «прячет» — пристрастие в записях о писаре (svyazi.md, 17)", zametka: true },
    ],
    source: byDoc("по svyazi.md, 21.4; niti.md, 2.1 и 2.5; «Один месяц на бумаге»"),
  },
  // Четвёртая пачка — добрые карточки 164–177 (koloda.md, раздел 13, Ч12; задача И39). Знак, право и «не ждёт» — в src/data/marka/razmetka.ts.
  // У карточки-ступени доброй нити повод — группа «или»: нить на ступени или то, что есть в первый день; тогда исход сам открывает нить (ответ автора на вопрос Ч12, 5).
  {
    n: 164, id: "les_po_vode", name: "Лес по воде", theme: "doroga", level: "stol", kind: "sobytie",
    where: ["perevoz"], when: "ledokhod", kogda: "srok", whenNote: "ледоход: лес идёт, пока идёт лёд",
    who: [slot("перевозчик"), slot("староста", { text: "нижней", iz: "nizhnyaya" }), tolpa("соседи", "sosedi")],
    usl: [
      u.mesto("master", { mesto: "perevoz", text: "у перевоза мастер" }), u.mir("sluchay", { text: "находка" }),
    ],
    povod: "Ледоход; у перевоза мастер; по случаю — находка.",
    intro: "Лёд пошёл, и с ним пошёл лес: вывороти с подмытых берегов, сухие стволы, целые брёвна. Перевозчик с мужиками третий день тянет их баграми на отмель. Штабель вышел — хоть сруб ставь. Перевозчик: «Чьё оно теперь, хозяин? Мужики мокли, а лес-то твой, с реки».",
    decides: "Сенешаль; без него — староста нижней по праву «наряд»",
    variants: [
      v("Всё в замок, на тын и срубы", ["порядок", "основа"], "лес на две работы есть — «починка тына замка», «сруб избы для пришлых» встают в очередь без леса с делянки; мужики, что мокли с баграми, в обиде — доверие нижней на шаг мелкого счёта вниз",
        { otnosheniya: [down("нижние")] }),
      v("Кто вытащил, того и бревно", ["вольность", "мир"], "доверие нижней на шаг вверх; у двух-трёх дворов, что ловили, достаток на ступень вверх; на работы лесу нет",
        { otnosheniya: [up("нижние")], dostatok: { kto: "перевозчик", v: 1 } }),
      v("Поровну: половину замку, половину ловившим, вдовьим дворам на дрова", ["правда", "забота"], "лес на одну работу; вдовы помнят добро", { otnosheniya: [up("вдовы")] }),
      v("Часть — соседям, у кого лес на исходе", ["мир", "щедрость"], "доверие соседей на шаг вверх; лес на одну работу; свои ворчат: «чужим — даром»", { doverie: 1 }),
    ],
    traces: [tr("mesto", "штабель брёвен у перевоза"), tr("molva", "как поделили — по деревне", { yasnost: "yasno" })],
    dalshe: [{ text: "работы «починка тына замка», «сруб избы для пришлых»", zametka: true }, { text: "169 «Всем миром» — лес на сруб есть", card: "vsem_mirom" }],
    source: byDoc("по koloda.md, 13.1"),
  },
  {
    n: 165, id: "vytashchil_iz_polyni", name: "Вытащил из полыньи", theme: "lyudi", level: "stol", kind: "sobytie",
    thread: { nit: "dobroe_imya", step: "помог" },
    where: ["nizhnyaya"], whereNote: "нижняя деревня, у реки", when: "zima", kogda: "sezon", whenNote: "зима — ледоход: лёд ненадёжен",
    who: [
      slot("мужик", { text: "тот, кто вытащил, лучше смелый" }), slot("ребёнок", { text: "кого вытащили, из другого двора" }), slot("отец", { text: "отец спасённого" }),
      slot("староста", { text: "нижней" }),
    ],
    usl: [
      u.vremya("mesyatsy", { mesyatsy: ["ledokhod"] }),
      u.otnosheniya("rodstvo", { rol: "ребёнок", k: "отец", text: "сын своего отца" }), u.ili(...nitIliNet("мужик", "dobroe_imya", "помог")),
    ],
    povod: "Зима или ледоход. У {мужик} нити «доброе имя» нет — карточка её открывает — или она на «Помог».",
    intro: "[ребёнок:Сын|Дочь] {отец} [ребёнок:побежал|побежала] по последнему льду к перевозу и [ребёнок:ушёл|ушла] под воду у самого берега. {мужик} лёг на лёд, дотянулся багром и вытащил — сам по пояс мокрый. [ребёнок:Мальчишку|Девчонку] отпоили, к вечеру [ребёнок:он уже хвастал|она уже хвастала]. Видела вся деревня. Теперь {отец} стоит у ворот спасителя с шапкой в руках и не знает, чем отдарить.",
    decides: "Сенешаль; без него — староста нижней по праву «траты»",
    variants: [
      v("Отметить при людях и позвать к своему столу", ["забота", "обычай"], "милость — к столу (svyazi.md, 25.4): верность {мужик} вверх; нить «доброе имя» — на «Слушают»; {староста} ревнует — [староста:его|её] отношения к {мужик} вниз",
        { ramka: { milost: "мужик" }, nit: { nit: "dobroe_imya", step: "слушают", u: "мужик" }, otnosheniya: [downK("{староста}", "мужик"), upK("{отец}", "мужик")] }),
      v("Наградить серебром", ["щедрость"], "серебро — трата; {мужик} помнит добро; нить «доброе имя» стоит на «Помог» и идёт сама",
        { serebro: -1, nit: { nit: "dobroe_imya", step: "помог", u: "мужик" }, otnosheniya: [up("{мужик}"), upK("{отец}", "мужик")] }),
      v("Поставить его смотреть за льдом у перевоза до конца ледохода", ["порядок", "основа"], "руки: {мужик} у реки до сева; нить — на «Слушают»; доверие нижней на шаг вверх",
        { ruki: { kto: "{мужик}", do: "до сева" }, nit: { nit: "dobroe_imya", step: "слушают", u: "мужик" }, otnosheniya: [up("нижние"), upK("{отец}", "мужик")] }),
      v("Похвалить словом", ["покой"], "нить стоит на «Помог»: деревня видела и так", { nit: { nit: "dobroe_imya", step: "помог", u: "мужик" }, otnosheniya: [upK("{отец}", "мужик")] }),
    ],
    zametki: ["При любом варианте {отец} помнит добро {мужик} — отношения двоих вверх."],
    traces: [tr("molva", "«а он-то вытащил»", { yasnost: "yasno", note: "добрая" })],
    dalshe: [
      { text: "нить «доброе имя», ступень «Слушают»", nit: "dobroe_imya", step: "слушают" }, { text: "«Староста ревнует» — карточки ещё нет", budet: "Староста ревнует" },
      { text: "173 «Обруч на колокол» — у набожного отца зарок за спасённого сына", card: "obruch_na_kolokol" },
    ],
    source: byDoc("по koloda.md, 13.1; niti.md, 5.9"),
  },
  {
    n: 166, id: "zhernov_iz_ila", name: "Жернов из ила", theme: "zemlya", level: "stol", kind: "sobytie",
    where: ["melnitsa"], when: "ledokhod", kogda: "sezon", whenNote: "ледоход — сев: вода сошла",
    who: [slot("мельник"), slot("староста", { text: "нижней: мельница — угодье нижней (svyazi.md, 6.1)", iz: "nizhnyaya" })],
    usl: [
      u.vremya("mesyatsy", { mesyatsy: ["sev"] }), u.mesto("master", { mesto: "melnitsa", text: "при мельнице мастер" }),
      u.mesto("stupen", { mesto: "melnitsa", slovo: "крепко", net: true, text: "ступень мельницы ниже «крепко»; работа «жернов» не сделана" }), u.mir("sluchay", { text: "находка" }),
    ],
    ves: [REZHE],
    povod: "При мельнице мастер; ступень мельницы ниже «крепко»; работа «жернов» не сделана; по случаю — находка.",
    intro: "Вода сошла, и ниже плотины, где когда-то стояла прежняя мельница, из ила выступил жернов — целый, только мхом оброс. Мельник обошёл его трижды: «Таких теперь не тешут. Поставить вторым — помол вдвое». Мужики толкуют, что камень можно и продать: у соседей своей мельницы нет.",
    decides: "Сенешаль",
    variants: [
      v("Поставить на мельницу от владения", ["основа"], "работа «жернов» встаёт в очередь без траты на камень — руки и мастер; когда встанет, мельница на ступень вверх; мельник помнит добро", {
        otnosheniya: [up("{мельник}")],
        otlozhen: [{ esli: [], srok: "через сезон", text: "когда встанет, мельница на ступень вверх", pole: { mesto: { mesto: "melnitsa", v: 1 }, rabota: { chto: "жернов", sdelana: "da" } } }],
      }),
      v("Отдать мельнику: пусть ставит сам, а прибавка помола — ему", ["щедрость"], "мельница на ступень вверх, когда он поставит; отдача мельницы владению прежняя; у мельника открывается нить «своё дело» на «Ставит»", {
        nit: { nit: "svoe_delo", step: "ставит", u: "мельник" },
        otlozhen: [{ esli: [], srok: "через сезон", text: "мельница на ступень вверх, когда он поставит", pole: { mesto: { mesto: "melnitsa", v: 1 } } }],
      }),
      v("Продать соседям", ["выгода", "мир"], "серебро — приход; доверие соседей на шаг вверх; мельник в обиде: «из-под носа увели»", { serebro: 1, doverie: 1, otnosheniya: [down("{мельник}")] }),
      v("Пусть лежит до осени", ["покой"], "ничего не меняется", { faktura: true }),
    ],
    ispolnenie: "Во втором варианте мельник ставит камень по натуре: работящий — к севу, ленивый — к жатве.",
    traces: [tr("mesto", "жернов у плотины"), tr("mesto", "у мельницы очередь короче", { note: "если камень встал", pri: [1, 2] })],
    dalshe: [{ text: "работа «жернов»", zametka: true }, { text: "66 «Очередь к жерновам» — реже, когда камень встал", zametka: true }],
    source: byDoc("по koloda.md, 13.1"),
  },
  {
    n: 167, id: "svaty_iz_nizhney", name: "Сваты из нижней", theme: "lyudi", level: "peresechenie", rises: "stol", kind: "sobytie",
    thread: { nit: "svadba", step: "сватовство" },
    where: ["verkhnyaya"], when: "sanny_put", kogda: "sezon", whenNote: "свадьбы: санный путь, ледоход — сев",
    who: [
      slot("невеста"), slot("отец", { text: "отец невесты — глава двора верхней, середний или бедный" }),
      slot("жених", { text: "парень на возрасте из нижней", iz: "nizhnyaya" }), slot("сваты", { text: "отец жениха, глава двора нижней", iz: "nizhnyaya" }),
    ],
    usl: [
      u.vremya("mesyatsy", { mesyatsy: ["ledokhod", "sev"] }),
      u.otnosheniya("rodstvo", { rol: "невеста", k: "отец", text: "дочь на выданье" }), u.otnosheniya("rodstvo", { rol: "жених", k: "сваты", text: "в нижней есть парень на возрасте" }),
      u.ili(
        u.chelovek("semya", { rol: "отец", text: "у него дочь на выданье (семья роли)" }), u.chelovek("cherta", { rol: "отец", trait: "doch_na_vydanye" }),
        naNiti("отец", "svadba", "приданое"), naNiti("отец", "svadba", "сватовство"),
      ),
    ],
    povod: "У {отец} дочь на выданье (семья роли) или черта «Дочь на выданье», или нить «свадьба» на «Приданом» или «Сватовстве»; в нижней есть парень на возрасте. Нити нет — карточка открывает её на «Сватовстве».",
    intro: "В верхнюю приехали сваты из нижней: сын крепкого хозяина присмотрел дочь {отец}. Сладили всё, кроме приданого. Сваты хотят корову, а корова у {отец} одна, и та стельная. «Без коровы какой двор?» — «А с коровой мы сами без молока». Сидят третий час.",
    decides: "участники — два отца; не сошлись — Сенешаль",
    reshaet: roli("отец", "сваты"),
    variants: [
      v("Сойтись на тёлке к осени", ["мир", "терпение"], "нить «свадьба» — на «Сговор»; к осени двор невесты беднее — достаток на ступень вниз", {
        nit: { nit: "svadba", step: "сговор", u: "отец" },
        otlozhen: [{ esli: [], srok: "осенью", text: "к осени двор невесты беднее — достаток на ступень вниз", pole: { dostatok: { kto: "отец", v: -1 } } }],
      }),
      v("Сваты уступают корову", ["щедрость"], "нить — на «Сговор»; родня жениха ворчит про бесприданницу", { nit: { nit: "svadba", step: "сговор", u: "отец" } }),
      v("Корову в приданое — от замка", ["забота", "щедрость"], "серебро — трата; нить — на «Сговор»; доверие верхней на шаг вверх; по деревням — «Сенешаль приданое даёт»",
        { serebro: -1, nit: { nit: "svadba", step: "сговор", u: "отец" }, otnosheniya: [up("верхние")] }),
      v("Вместо коровы — лес молодым на сруб", ["основа"], "лес с делянки; у {жених} открывается нить «свой двор» сразу на «Рубит»; сваты согласны: двор дороже коровы",
        { nit: { nit: "svoy_dvor", step: "рубит", u: "жених" } }),
      v("Отложить свадьбу до осени", ["покой"], "нить — назад, на «Приданое»; молодые в обиде на отцов",
        { nit: { nit: "svadba", step: "приданое", u: "отец" }, otnosheniya: [downK("{невеста}", "отец"), downK("{жених}", "сваты")] }),
    ],
    zametki: ["Корову от замка и лес на сруб даёт Сенешаль: это его варианты на столе."],
    traces: [tr("molva", "сваты из нижней", { yasnost: "zametno" }), tr("molva", "«верхняя с нижней роднятся»", { note: "если сладилось; добрая", pri: [1, 2, 3, 4] })],
    vyshe: "Не сошлись, а Сенешаль в верхней — эпизод окна.",
    vysheUsl: [u.bylo("ne_soshlis")],
    dalshe: [
      { text: "159 «Посаженный отец»", card: "posazhennyy_otets" }, { text: "160 «Чаша за союз»", card: "chasha_za_soyuz" },
      { text: "родство между деревнями (naselenie.md, 3.3)", zametka: true },
    ],
    source: byDoc("по koloda.md, 13.1; niti.md, 5.2; «Один месяц на бумаге»"),
  },
  {
    n: 168, id: "vernulsya_s_remeslom", name: "Вернулся с ремеслом", theme: "dvory", level: "stol", kind: "sobytie",
    thread: { nit: "vernulsya", step: "пришёл" },
    where: ["nizhnyaya"], whereNote: "нижняя деревня, у околицы", when: "ledokhod", kogda: "sezon", whenNote: "ледоход — сев; выпадает и после жатвы: возвращаются, когда дороги открыты",
    who: [
      slot("отец", { text: "старожил, глава двора нижней" }),
      slot("вернувшийся", { text: "его сын, ушедший на заработки до начала партии, с умением «Кузнец»; сборщик приводит его сам и пишет родство с {отец}" }),
      utoch("с ним жена — из-за реки", "вернувшийся"), slot("староста", { text: "нижней" }),
    ],
    usl: [
      u.vremya("mesyatsy", { mesyatsy: ["sev", "zhatva"] }),
      u.chelovek("proiskhozhdenie", { rol: "отец", origin: "starozhil", text: "старожил" }), u.chelovek("vozrast", { rol: "отец", slovo: "в годах", text: "в годах" }),
      u.mir("sluchay"), u.ili(...nitIliNet("вернувшийся", "vernulsya", "пришёл")),
    ],
    ves: [REZHE, { esli: u.dvor("volna", { text: "в месяц волны пришлых" }), v: 1 }],
    povod: "{отец} — старожил в годах; по случаю. Волны пришлых карточка не ждёт: на старте её нет, её приведёт И37г; в месяц волны карточка выпадает чаще (весом).",
    intro: "У околицы встала телега, а на ней — сын {отец}, шесть лет как ушедший на заработки. Вернулся не один: жена из-за реки и мешок с инструментом — выучился у кузнеца на тракте. Старик плачет и не прячется. Сын: «Кузни в марке нет, я знаю. Дай место — поставлю».",
    decides: "Сенешаль; если право «приём» дано старосте — решает он",
    variants: [
      v("Принять и дать место под кузню", ["новое", "основа"], "молодые садятся своим двором — двор +1, на льготе; работа «кузня» встаёт в очередь — лес и руки, мастер он сам; у {вернувшийся} открывается нить «своё дело» на «Ставит»",
        { dvory: 1, nit: { nit: "svoe_delo", step: "ставит", u: "вернувшийся" } }),
      v("Принять в двор отца", ["близкие", "покой"], "двор не прибавился, в избе тесно; кузнечит по малости у отца в сарае; у {вернувшийся} открывается нить «свой двор» на «Лес»",
        { nit: { nit: "svoy_dvor", step: "лес", u: "вернувшийся" } }),
      v("Взять кузнецом при замке на жалованье", ["порядок"], "серебро — трата; живёт при замке, своего двора пока нет; ковка служилым и замку — своя",
        { serebro: -1, nit: { nit: "vernulsya", step: "пришёл", u: "вернувшийся" } }),
      v("Принять на пробу до осени", ["осторожность"], "живут у отца; осенью решать снова; сын в обиде: «родного — на пробу»", {
        nit: { nit: "vernulsya", step: "пришёл", u: "вернувшийся" }, otnosheniya: [down("{вернувшийся}")],
        otlozhen: [{ esli: [], srok: "осенью", text: "осенью решать снова" }],
      }),
    ],
    traces: [tr("molva", "«сын старика вернулся с ремеслом»", { note: "добрая" }), tr("mesto", "дым у новой кузни", { note: "если кузня встала; в заставке", pri: [1] })],
    dalshe: [
      { text: "нить «своё дело»", nit: "svoe_delo" }, { text: "или «свой двор»", nit: "svoy_dvor" }, { text: "работа «кузня»", zametka: true },
      { text: "173 «Обруч на колокол» — у набожного отца зарок за вернувшегося сына", card: "obruch_na_kolokol" },
    ],
    source: byDoc("по koloda.md, 13.1; niti.md, 5.10"),
  },
  {
    n: 169, id: "vsem_mirom", name: "Всем миром", theme: "dvory", level: "stol", kind: "sobytie",
    thread: { nit: "svoy_dvor", step: "рубит" },
    where: ["verkhnyaya"], when: "ledokhod", kogda: "sezon", whenNote: "ледоход; выпадает и в межень. Не в страду: рубят до сева и после",
    who: [slot("хозяин", { text: "ставит свой двор" }), slot("староста", { text: "верхней" }), tolpa("деревня", "derevni")],
    usl: [
      u.vremya("mesyatsy", { mesyatsy: ["mezhen"] }), u.seneschal("gde", { mesto: "verkhnyaya", text: "Сенешаль в верхней" }),
      u.ili(
        naNiti("хозяин", "svoy_dvor", "рубит"), u.chelovek("cherta", { rol: "хозяин", trait: "stavit_svoy_dvor" }),
        u.dvor("na_lgote", { rol: "хозяин", text: "глава двора на льготе, которому нужна изба" }),
        u.bylo("kartochka", { card: "u_okolitsy", text: "выпала 161 «У околицы» с исходом «принять с ссудой»" }),
      ),
    ],
    povod: "У {хозяин} нить «свой двор» на «Рубит», или черта «Ставит свой двор», или он глава двора на льготе, которому нужна изба, или выпала 161 «У околицы» с исходом «принять с ссудой». Сенешаль в верхней.",
    intro: "В верхней ставят сруб всем миром: мужики катят венцы, бабы конопатят мхом, мальчишки таскают щепу. [хозяин:Хозяин|Хозяйка] угощает чем может — квасом да тулькой. Сенешаля увидели — шапки сняли, работы не бросили. Староста: «Ещё день — и под крышу. Если гвоздей хватит».",
    decides: "Сенешаль",
    variants: [
      v("Прислать пива и хлеба на всех", ["забота", "щедрость"], "серебро — трата; сруб под крышей к сроку; доверие верхней на шаг вверх; дворы, что рубили себе без пива от замка, ворчат",
        { serebro: -1, nit: { nit: "svoy_dvor", step: "под крышу", u: "хозяин" }, otnosheniya: [up("верхние")] }),
      v("Дать железа на скобы и гвозди", ["основа"], "серебро — трата; нить «свой двор» проходит «Под крышу» без затыка", { serebro: -1, nit: { nit: "svoy_dvor", step: "под крышу", u: "хозяин" } }),
      v("Послать служилых подсобить", ["мир"], "руки: служилые на срубе две декады; сруб под крышей к сроку; служилые ворчат: «не наше дело» — доверие служилых на шаг мелкого счёта вниз",
        { ruki: { kto: "служилые", do: "две декады" }, nit: { nit: "svoy_dvor", step: "под крышу", u: "хозяин" }, otnosheniya: [down("служилые")] }),
      v("Встать под бревно с мужиками", ["смирение"], "доверие верхней на шаг вверх; {хозяин} помнит добро; гордые в совете косятся: не по чину",
        { nit: { nit: "svoy_dvor", step: "рубит", u: "хозяин" }, otnosheniya: [up("верхние"), up("{хозяин}")] }),
    ],
    traces: [tr("mesto", "сруб у деревни", { note: "в заставке" }), tr("molva", "«всем миром рубили»", { note: "добрая" })],
    dalshe: [{ text: "нить «свой двор», ступень «Под крышу», за ней новоселье и двор +1", nit: "svoy_dvor", step: "под крышу" }],
    source: byDoc("по koloda.md, 13.1; niti.md, 5.5"),
  },
  {
    n: 170, id: "artel_v_korchme", name: "Артель в корчме", theme: "doroga", level: "stol", kind: "sobytie",
    where: ["korchma"], when: "ledokhod", kogda: "sezon", whenNote: "ледоход — межень: артели идут по весне",
    who: [slot("приезжий", { text: "старший плотницкой артели" }), slot("корчмарь"), slot("староста", { text: "верхней", iz: "verkhnyaya" })],
    usl: [
      u.vremya("mesyatsy", { mesyatsy: ["sev", "mezhen"] }),
      u.ili(u.kromka("ukrytie", { mesto: "verkhnyaya", net: true, text: "у верхней укрытия нет" }), u.mesto("rabota", { mesto: "verkhnyaya", text: "или ждёт работа «тын у деревни»" })),
    ],
    povod: "У верхней укрытия нет, или ждёт работа «тын у деревни».",
    intro: "В корчме ночует артель — шестеро плотников с топорами, идут на заработки к союзу. Старший подсел сам: «Слыхали, у вас в верхней тын гнилой. За две недели поставим новый — за серебро и харч. Нам всё одно, где рубить». Корчмарь кивает: артель знакомая, в прошлом году ставила ему сарай.",
    decides: "Сенешаль; без него — староста верхней по праву «траты», найм на тын — крупное, на стол",
    variants: [
      v("Нанять на тын верхней", ["основа", "забота"], "серебро — большая трата; хлеб на харч — на шаг вниз; работа «тын у деревни» сделана: укрытие верхней — тын; доверие верхней на шаг вверх; мужики нижней ворчат: «и мы бы срубили за то же серебро»",
        { serebro: -2, khleb: "хлеба меньше", ukrytie: { derevnya: "verkhnyaya", v: 1 }, rabota: { chto: "тын у деревни", sdelana: "da" }, otnosheniya: [up("верхние")] }),
      v("Нанять на сруб избы для пришлых", ["порядок", "основа"], "серебро — трата; работа «сруб избы для пришлых» сделана; слава «здесь принимают» вверх",
        { serebro: -1, rabota: { chto: "сруб избы для пришлых", sdelana: "da" }, slava: { v: 1, slovo: "здесь принимают" } }),
      v("Свести артель с деревнями — пусть рядятся сами", ["вольность"], "замок не платит; у одного-двух крепких дворов шагает нить «свой двор»; корчмарь помнит добро — ему с этого перепадёт",
        { otnosheniya: [up("{корчмарь}")] }),
      v("Не нанимать", ["покой"], "артель уходит к соседям — «у Станового новый тын»", { faktura: true }),
    ],
    traces: [tr("molva", "артель ночевала в корчме"), tr("mesto", "новый тын у верхней", { note: "если наняли на тын; в заставке", pri: [1] })],
    dalshe: [{ text: "работа «тын у деревни» или «сруб избы для пришлых»", zametka: true }, { text: "жетон «укрытие к сроку», если лежал, — закрыт", zametka: true }],
    source: byDoc("по koloda.md, 13.1"),
  },
  {
    n: 171, id: "gosti_s_opushki", name: "Гости с опушки", theme: "kromka", level: "stol", kind: "sobytie",
    where: ["kromka"], when: "ledokhod", kogda: "sezon", whenNote: "ледоход — межень",
    who: [slot("ловчий"), slot("лесной", { text: "Сайвэ из тех, что живут за кромкой" })],
    usl: [
      u.vremya("mesyatsy", { mesyatsy: ["sev", "mezhen"] }),
      u.ili(u.seneschal("gde", { delo: "kromka", text: "Сенешаль на кромке — дело «Кромка»" }), u.seneschal("gde", { delo: "k_lesnym", text: "или «К лесным»" })),
    ],
    povod: "Сенешаль на кромке — дело «Кромка» или «К лесным».",
    intro: "У двора ловчего на опушке — лесной. Пришёл открыто, днём, с узлом: серебрянка — серебристый мох с опушки, его берут лекари, — и связка лесных трав. Пучок мха он кладёт на колоду: «Хозяину». Остальное — на мену: хочет железа и зерна.",
    decides: "Сенешаль",
    variants: [
      v("Меняться железом", ["выгода", "новое"], "серебро — трата (железо из запаса); на осеннем торгу мох и травы — серебро, приход; доверие лесных на шаг вверх", {
        serebro: -1, otnosheniya: [up("лесные")],
        otlozhen: [{ esli: [], srok: "осенью", text: "на осеннем торгу мох и травы — серебро, приход", pole: { serebro: 1 } }],
      }),
      v("Меняться зерном", ["щедрость", "мир"], "хлеб на шаг вниз; серебро к торгу — так же; доверие лесных на шаг вверх", {
        khleb: "хлеба меньше", otnosheniya: [up("лесные")],
        otlozhen: [{ esli: [], srok: "осенью", text: "серебро к торгу — так же", pole: { serebro: 1 } }],
      }),
      v("Отдарить и позвать в замок", ["любопытство"], "подход, который работает, — он говорит о тварях: где лёжка, куда ходит стая — ясный след; набожные в верхней косятся — доверие верхней на шаг мелкого счёта вниз",
        { znanie: sled("где лёжка, куда ходит стая", "лесной", { mozhet: true }), otnosheniya: [down("верхние")] }, { razgovor: "лесной" }),
      v("Взять подарок и отпустить без мены", ["покой"], "лесной уходит без обиды и без дела", { faktura: true }),
    ],
    traces: [tr("molva", "«альв приходил к ловчему»", { yasnost: "smutno", note: "по верхней" })],
    dalshe: [{ text: "доверие лесных", zametka: true }, { text: "дело «К лесным»", zametka: true }],
    source: byDoc("по koloda.md, 13.1; svyazi.md, 35.1"),
  },
  {
    n: 172, id: "dvoynya", name: "Двойня", theme: "lyudi", level: "stol", kind: "sobytie",
    where: ["nizhnyaya"], when: "lyuboy", kogda: "sezon", whenNote: "в любой месяц",
    who: [slot("отец", { text: "глава двора нижней, середний или бедный" }), slot("повитуха", { text: "нижней" })],
    usl: [u.chelovek("semya", { rol: "отец", text: "женат, жена в годах, когда рожают" }), u.mir("sluchay")],
    ves: [REZHE],
    povod: "{отец} женат, жена в годах, когда рожают (семья и возраст роли); по случаю. Если в нижней есть человек с умением «Кузнец», сборщик охотнее берёт его — как в бумажном месяце.",
    intro: "У {отец} жена родила двойню — оба живы, оба кричат. Повитуха всю ночь не отходила. Отец ходит хмельной от радости и сам не верит. Только изба тесная, а корова одна.",
    decides: "Сенешаль",
    variants: [
      v("Дать тёлку от замка", ["щедрость", "основа"], "серебро — трата; достаток двора на ступень вверх; у двух-трёх соседей по дворам — зависть: их отношения к {отец} вниз",
        { serebro: -1, dostatok: { kto: "отец", v: 1 } }),
      v("Послать молока и хлеба до травы", ["забота"], "хлеб на шаг вниз; лишние рты не роняют двор до осени", { khleb: "хлеба меньше" }),
      v("Отметить повитуху при людях", ["обычай"], "{повитуха} помнит добро; у неё открывается нить «доброе имя» на «Помог»; отец ждал подарка дому, а досталось слово",
        { otnosheniya: [up("{повитуха}")], nit: { nit: "dobroe_imya", step: "помог", u: "повитуха" } }),
      v("Поздравить словом", ["покой"], "двор рад и так; к осени лишние рты — достаток двора на ступень вниз", {
        otlozhen: [{ esli: [], srok: "осенью", text: "к осени лишние рты — достаток двора на ступень вниз", pole: { dostatok: { kto: "отец", v: -1 } } }],
      }),
    ],
    traces: [tr("molva", "двойня в нижней", { note: "добрая" })],
    dalshe: [{ text: "173 «Обруч на колокол» — у набожного отца зарок за двойню", card: "obruch_na_kolokol" }],
    source: byDoc("по koloda.md, 13.2; «Один месяц на бумаге»"),
  },
  {
    n: 173, id: "obruch_na_kolokol", name: "Обруч на колокол", theme: "khram", level: "stol", kind: "sobytie",
    thread: { nit: "obet", step: "исполняет" },
    where: ["chasovnya"], when: "lyuboy", kogda: "sezon", whenNote: "в любой месяц, кроме зимы: кровлю зимой не кроют",
    who: [slot("хозяин", { text: "дал зарок" }), slot("староста", { text: "верхней — ведёт часовню", iz: "verkhnyaya" })],
    usl: [
      u.vremya("mesyatsy", { mesyatsy: ["zima"], net: true, text: "кроме зимы" }),
      u.mesto("stupen", { mesto: "chasovnya", slovo: "запущено", text: "часовня «запущено», колокол треснул" }),
      u.ili(
        naNiti("хозяин", "obet", "зарок"), naNiti("хозяин", "obet", "держит"),
        u.chelovek("cherta", { rol: "хозяин", trait: "zarok" }), u.chelovek("cherta", { rol: "хозяин", trait: "stal_nabozhen" }),
        u.chelovek("priznak", { rol: "хозяин", pole: "vera+", text: "он набожный, и в журнале радость его двора — 165, 168, 172" }),
      ),
    ],
    povod: "Часовня «запущено», колокол треснул (старт). У {хозяин} нить «обет» на «Зароке» или «Держит», или черта «Дал зарок» или «Стал набожен», или в журнале радость его двора — 165, 168, 172 — и он набожный. Нити нет — карточка открывает её на «Исполняет».",
    intro: "{хозяин} [хозяин:дал|дала] зарок: за свою радость поставить часовне новую кровлю до покоса и стянуть треснувший колокол железным обручем. Дранку [хозяин:он колет сам|она колет сама], по вечерам. [хозяин:Пришёл|Пришла] просить: «Железа на обруч нет и лесу на стропила. Остальное — моё».",
    decides: "Сенешаль",
    variants: [
      v("Дать лес и железо", ["основа", "вера"], "серебро — трата; к покосу часовня на ступень вверх; колокол звонит глуше, но звонит; нить «обет» — к развязке «Исполнил»; доверие верхней на шаг вверх", {
        serebro: -1, nit: { nit: "obet", step: "исполняет", u: "хозяин" }, otnosheniya: [up("верхние")],
        otlozhen: [{ esli: [], srok: "к покосу", text: "к покосу часовня на ступень вверх", pole: { mesto: { mesto: "chasovnya", v: 1 } } }],
      }),
      v("Дать и прислать людей от замка", ["забота", "щедрость"], "руки: двое из челяди на часовне две декады; к сроку наверняка; [хозяин:гордый|гордая] {хозяин} в обиде: зарок [хозяин:его|её], а сделали за [хозяин:него|неё]", {
        serebro: -1, ruki: { kto: "двое из челяди", do: "две декады" }, nit: { nit: "obet", step: "исполняет", u: "хозяин" },
        otlozhen: [
          { esli: [], srok: "к покосу", text: "к сроку наверняка", pole: { mesto: { mesto: "chasovnya", v: 1 } } },
          { esli: [u.chelovek("priznak", { rol: "хозяин", pole: "gordost+", text: "гордый" })], text: "[хозяин:гордый|гордая] {хозяин} в обиде", pole: { otnosheniya: [down("{хозяин}")] } },
        ],
      }),
      v("Не помогать: зарок есть зарок", ["обычай", "правда"], "зарок — между [хозяин:ним|ней] и богом; кровля к покосу — по [хозяин:его|её] натуре; колокол стоит треснутый, пока не найдётся железо", {
        nit: { nit: "obet", step: "исполняет", u: "хозяин" },
        otlozhen: [{
          esli: [u.chelovek("priznak", { rol: "хозяин", text: "по его натуре" })], srok: "к покосу", text: "кровля к покосу — по [хозяин:его|её] натуре",
          vetvi: [vt("держит слово — успеет", { mesto: { mesto: "chasovnya", v: 1 } }, ["chestnost+"]), vt("вспыльчивый бросит на полдороге", null, ["terpenie-"])],
        }],
      }),
      v("Подождать жреца: колокол — дело храма", ["вера", "осторожность"], "{староста} верхней [староста:доволен|довольна]; {хозяин} в обиде, нить «обет» стоит",
        { nit: { nit: "obet", kak: "stoit", u: "хозяин" }, otnosheniya: [up("{староста}"), down("{хозяин}")] }),
    ],
    ispolnenie: "В третьем варианте кровлю кроет {хозяин} по натуре: держит слово — успеет, вспыльчивый бросит на полдороге.",
    traces: [tr("mesto", "новая кровля на часовне", { note: "в заставке" }), tr("molva", "«колокол снова звонит»", { note: "добрая" })],
    dalshe: [
      { text: "нить «обет»", nit: "obet" }, { text: "158 «Знамение» — реже", zametka: true },
      { text: "жетон «жрец к покосу» он не закрывает: это не жрец", zametka: true },
    ],
    source: byDoc("по koloda.md, 13.2 и 13.5, ответ 4; niti.md, 5.6"),
  },
  {
    n: 174, id: "sluzhka_prosit_knigu", name: "Служка просит книгу", theme: "khram", level: "stol", kind: "sobytie",
    thread: { nit: "gramota", step: "по складам" },
    where: ["chasovnya"], when: "lyuboy", kogda: "sezon", whenNote: "в любой месяц",
    who: [slot("служка", { text: "молодой" }), slot("писарь")],
    usl: [
      u.seneschal("gde", { mesto: "verkhnyaya", text: "Сенешаль в верхней" }),
      u.ili(
        naNiti("служка", "gramota", "по складам"), u.chelovek("cherta", { rol: "служка", trait: "uchitsya_gramote" }),
        u.chelovek("priznak", { rol: "служка", pole: "lyubopytstvo+", text: "любопытный" }),
      ),
    ],
    povod: "У {служка} нить «грамота» на «По складам», или черта «Учится грамоте», или он любопытный. Сенешаль в верхней. Нити нет — карточка открывает её на «По складам».",
    intro: "По кругу треснувшего колокола идут старые буквы. Служка всю зиму [служка:перерисовывал|перерисовывала] их углём на доску и по молитве, что знает наизусть, [служка:сам дознался|сама дозналась], какая буква что значит. «Дай книгу, хозяин. Хоть какую. Я верну».",
    decides: "Сенешаль",
    variants: [
      v("Дать книгу из замка", ["новое"], "нить «грамота» — вверх: книга есть; {служка} помнит добро; писарь косится: «замковые книги — в чужие руки»",
        { nit: { nit: "gramota", u: "служка" }, otnosheniya: [up("{служка}"), down("{писарь}")] }),
      v("Посадить по вечерам в писарскую, подручным", ["порядок", "основа"], "нить — на «Помогает писарю»; писарь по натуре: [писарь:рад|рада] помощнику или чует чужие глаза — если [писарь:ему|ей] есть что прятать, страх на шаг вверх", {
        nit: { nit: "gramota", step: "помогает писарю", u: "служка" },
        otlozhen: [{
          esli: [u.khozyaystvo("nedostacha", { text: "писарю есть что прятать" })], text: "если [писарь:ему|ей] есть что прятать, страх на шаг вверх",
          pole: { chelovek: { kto: "писарь", chto: "vesy", hold: "strakh", v: 1 } },
        }],
      }),
      v("Пусть учит жрец союза, когда станет ездить", ["вера", "терпение"], "нить спит, пока жрец не ездит", { nit: { nit: "gramota", kak: "spit", u: "служка" } }),
      v("Сказать, что не мужицкое это дело", ["обычай"], "нить «грамота» — развязка «Бросил»; {служка} в обиде", { nit: { nit: "gramota", kak: "spit", u: "служка" }, otnosheniya: [down("{служка}")] }),
    ],
    traces: [tr("vid", "«служка с книгой»"), tr("ushi", "вечерами в писарской двое", { note: "если в писарской; свои уши, если свой человек при писарской", pri: [2] })],
    dalshe: [{ text: "нить «грамота»", nit: "gramota" }, { text: "38 «Грамота, которой никто не читал» — когда служка начнёт читать сам", zametka: true }],
    source: byDoc("по koloda.md, 13.2; niti.md, 5.3"),
  },
  {
    n: 175, id: "pismo_ot_prezhnego_vospitannika", name: "Письмо от прежнего воспитанника", theme: "predaniya", level: "stol", kind: "sobytie",
    where: ["zamok"], when: "lyuboy", kogda: "sezon", whenNote: "в любой месяц",
    who: [slot("обозник", { text: "привёз письмо" }), utoch("прежний воспитанник — только в тексте письма: {имя} из мешка имён, не роль", "обозник")],
    usl: [u.seneschal("gde", { mesto: "zamok", text: "Сенешаль в замке" }), u.mir("sluchay")],
    ves: [REZHE],
    povod: "Сенешаль в замке; по случаю.",
    vstavki: ["имя"],
    intro: "Обозник отдал узелок и письмо, писанное ровной рукой. Пишет {имя}, из прежних сирот замка: служит подручным у купца в Ваделе, жив, женат. Кланяется и шлёт гостинец — нож и отрез сукна. «Если марке нужен человек к счёту — скажи, приеду. А что надо узнать в Ваделе — напиши».",
    decides: "Сенешаль",
    variants: [
      v("Звать назад, к счёту", ["близкие", "новое"], "к осени в марке грамотный человек — гость скамейки (naselenie.md, 4), жетон «место гостю» к сроку; писарь чует соперника — его отношения к Сенешалю вниз",
        { zheton: "место гостю", otnosheniya: [down("писарь")] }),
      v("Попросить вестей из Ваделы", ["любопытство"], "через месяц — весть о Ратше и о палате, строкой силы «по последним вестям»", {
        otlozhen: [{
          esli: [], srok: "через месяц", text: "через месяц — весть о Ратше и о палате",
          pole: { znanie: sled("весть о Ратше и о палате — строкой силы «по последним вестям»", undefined, { naruzhu: true }) },
        }],
      }),
      v("Отписать и отдарить", ["щедрость", "близкие"], "серебро — трата; челядь знает, что Сенешаль своих не забывает — у своих людей верность вверх", { serebro: -1, otnosheniya: [up("челядь")] }),
      v("Прочесть и отложить", ["покой"], "ничего не меняется", { faktura: true }),
    ],
    traces: [tr("ushi", "гостинец в покоях", { note: "служанка" })],
    dalshe: [{ text: "скамейка — гость", zametka: true }, { text: "149 «Обозники в корчме» — ответ уходит с обозом", zametka: true }],
    source: byDoc("по koloda.md, 13.2; koncept-3.md, 13.1"),
  },
  {
    n: 176, id: "k_lovchemu_v_uchenie", name: "К ловчему в учение", theme: "lyudi", level: "peresechenie", rises: "stol", kind: "sobytie",
    thread: { nit: "rebyonok", step: "ученье" },
    where: ["kromka", "verkhnyaya"], when: "lyuboy", kogda: "sezon", whenNote: "в любой месяц",
    who: [
      slot("ловчий"), slot("ребёнок", { text: "отрок 11–15 лет из верхней", iz: "verkhnyaya" }),
      slot("хозяин", { text: "кто растит отрока: взявший сироту", iz: "verkhnyaya" }), slot("вдова", { text: "или вдова, если отрок из вдовьего двора" }),
    ],
    usl: [
      u.otnosheniya("rodstvo", { rol: "ребёнок", k: "хозяин", text: "отрок растёт в его дворе" }),
      u.ili(
        naNiti("хозяин", "rebyonok", "растёт"), u.chelovek("cherta", { rol: "хозяин", trait: "sirota" }),
        u.chelovek("semya", { rol: "хозяин", net: true, text: "отрок — сын вдовьего двора верхней (семья роли)" }),
      ),
    ],
    povod: "У {хозяин} нить «ребёнок растёт» на «Растёт» или черта «Пригрел сироту»; или отрок — сын вдовьего двора верхней (семья роли). Нить идёт, только если отрок — сирота; у вдовьего сына нити нет.",
    intro: "[ребёнок:Мальчишка|Девчонка] третью неделю бегает за ловчим к ямам — сначала гоняли, теперь не гонят. [ловчий:Ловчий пришёл|Ловчая пришла] к {хозяин}: «Глаз верный, ноги лёгкие, зверя не боится. Отдай мне в учение — человека из [ребёнок:него|неё] сделаю». В ответ: «А пахать кто будет? [ребёнок:Он у меня один работник|Она у меня одна работница] растёт».",
    decides: "участники — ловчий и {хозяин}; не сошлись — Сенешаль",
    reshaet: roli("ловчий", "хозяин"),
    variants: [
      v("Отдать в учение", ["новое", "основа"], "у ловчего [ребёнок:ученик|ученица]; [ребёнок:работник|работница] уходит — к осени достаток двора на ступень вниз; нить «ребёнок растёт» — вверх по «Ученью»", {
        otlozhen: [
          { esli: [], srok: "осенью", text: "к осени достаток двора на ступень вниз", pole: { dostatok: { kto: "хозяин", v: -1 } } },
          { esli: [naNiti("хозяин", "rebyonok")], text: "нить «ребёнок растёт» — вверх по «Ученью»", pole: { nit: { nit: "rebyonok", step: "ученье", u: "хозяин" } } },
        ],
      }),
      v("Учить по вечерам, а днём — в поле", ["мир", "терпение"], "ученье медленнее; руки двора целы", { faktura: true }),
      v("Отдать, а двору — помощь от замка на пашню", ["забота", "щедрость"], "руки: двое из челяди на пашне двора в сев; достаток держится", { ruki: { kto: "двое из челяди", do: "в сев" } }),
      v("Оставить при доме", ["близкие", "обычай"], "ловчий в обиде; [ребёнок:смелый мальчишка|смелая девчонка] будет бегать к ямам [ребёнок:сам|сама]", {
        otnosheniya: [downK("{ловчий}", "хозяин")],
        otlozhen: [{ esli: [u.chelovek("priznak", { rol: "ребёнок", pole: "smelost+", text: "смелый" })], text: "[ребёнок:смелый мальчишка|смелая девчонка] будет бегать к ямам [ребёнок:сам|сама]" }],
      }),
    ],
    zametki: [
      "Отдали в учение — первый помощник ловчего, свой по крови, ревнует: семейные тропы показывают чужому. Отношения помощника к {ребёнок} вниз.",
      "Помощь от замка на пашню даёт Сенешаль: это его вариант на столе.",
    ],
    traces: [tr("vid", "[ребёнок:мальчишка|девчонка] при ловчем")],
    vyshe: "Не сошлись — {хозяин} идёт к Сенешалю.",
    vysheUsl: [u.bylo("ne_soshlis")],
    dalshe: [{ text: "нить «ребёнок растёт»", nit: "rebyonok" }, { text: "через годы — черта «Знает лес» у ученика", zametka: true }],
    source: byDoc("по koloda.md, 13.2; niti.md, 5.7"),
  },
  {
    n: 177, id: "trava_v_poyas", name: "Трава в пояс", theme: "zemlya", level: "peresechenie", rises: "stol", kind: "sobytie", tags: ["zapasy"],
    where: ["pokosy"], when: "mezhen", kogda: "srok", whenNote: "покос, межень",
    who: [slot("староста", { text: "нижней", iz: "nizhnyaya" }), slot("староста_верх"), slot("десятник")],
    usl: [
      u.ili(u.khozyaystvo("seno", { slovo: "не хватит", text: "сено до покоса «не хватит»" }), u.khozyaystvo("seno", { slovo: "впритык", text: "или «впритык»" })),
      u.mir("sluchay", { text: "год травный" }),
    ],
    povod: "Межень; сено до покоса «не хватит» или «впритык»; по случаю — год травный.",
    intro: "После мокрой весны трава на покосах в пояс: накосили больше, чем в любой год на памяти старост, — возов на десять лишку. Десятник: «Коням служилых — до будущей травы. Помнишь, как весной кормили чем попало?» Староста нижней: «Деревне в запас: зима длинная». Староста верхней: «Вдовьим дворам — у них косить некому».",
    decides: "участники; не сошлись — Сенешаль",
    reshaet: roli("староста", "староста_верх", "десятник"),
    variants: [
      v("Лишек — в замок, коням служилых", ["порядок", "основа"], "сено замка — «хватит» до травы; доверие служилых на шаг вверх; старосты в обиде на [десятник:десятника|десятницу]",
        { seno: "сено есть", otnosheniya: [up("служилые"), downK("{староста}", "десятник"), downK("{староста_верх}", "десятник")] }),
      v("Деревням поровну", ["мир"], "доверие обеих деревень на шаг вверх; служилые в обиде на старост", { otnosheniya: [up("деревни"), down("служилые")] }),
      v("Вдовьим и бедным дворам", ["забота", "щедрость"], "у вдовьих дворов достаток держится до весны; крепкие дворы ворчат", { otnosheniya: [up("вдовы")] }),
      v("Продать соседям по Талице", ["выгода", "мир"], "серебро — приход; доверие соседей на шаг вверх; свои ворчат: «чужим — за серебро»", { serebro: 1, doverie: 1 }),
    ],
    traces: [tr("mesto", "стога у покосов", { note: "в заставке" }), tr("molva", "кому досталось — по деревням")],
    vyshe: "Не сошлись.",
    vysheUsl: [u.bylo("ne_soshlis")],
    dalshe: [
      { text: "63 «Сена служилым не дам» — реже, если служилым досталось", zametka: true }, { text: "96 «Подводы сена острожку» — сено есть", zametka: true },
    ],
    source: byDoc("по koloda.md, 13.3"),
  },
  {
    n: 178, id: "seno_do_travy", name: "Сена до травы не хватит", theme: "dengi", level: "stol", kind: "sobytie", tags: ["zapasy"],
    where: ["zamok"], whereNote: "сеновал замка", when: "zima", kogda: "sezon", whenNote: "пока скот в стойле: санный путь — ледоход",
    who: [slot("ключник")],
    usl: [
      u.vremya("mesyatsy", { mesyatsy: ["sanny_put", "zima", "ledokhod"] }),
      u.ili(
        u.khozyaystvo("seno", { slovo: "не хватит", text: "сена в замке до травы «не хватит»" }),
        u.khozyaystvo("seno", { slovo: "впритык", text: "или «впритык», а запаса меньше, чем съедят до травы" }),
      ),
    ],
    povod: "Скот в стойле; сена в замке меньше, чем кони и скот съедят до травы. Сборщик карточку не тянет: её кладёт слой хозяйства — раз в месяц, когда запаса стало мало.",
    intro: "[ключник:Ключник|Ключница] ведёт к сеновалу: «Смотри сам, хозяин. До травы не дотянем: к выгону скотину на верёвках поднимать будем. Решай, пока есть чем кормить».",
    decides: "Сенешаль; без него — ключник по праву выдачи",
    variants: [
      v("Купить пару возов у соседей — втридорога", ["щедрость"], "серебро — трата: перед травой сено дороже всего; сена до травы хватит", { senoDelo: "kupit" }),
      v("Занять у деревни до покоса", ["мир"], "сена хватит; доверие деревни вниз; жетон «долг деревне — с покоса»", { senoDelo: "zanyat", otnosheniya: [down("деревня")] }),
      v("Коней — на выгон пораньше, сено — скотине", ["выгода", "основа"], "сено идёт одной скотине; кони служилых к траве тощие — служилые ворчат", { senoDelo: "vygon", otnosheniya: [down("служилые")] }),
      v("Подмешивать солому и рубить ветки", ["терпение"], "сена не прибавилось: скот дотянет до травы тощим — в сев пахать тяжелее, молока мало", { senoDelo: "soloma" }),
    ],
    traces: [tr("mesto", "пустой сеновал, скотина ревёт", { note: "если сена не прибавилось", pri: [4] })],
    dalshe: [{ text: "63 «Сена служилым не дам» — следом, если служилым сена не досталось, а у старосты обида на десятника", zametka: true }],
    source: byDoc("по голосам темы «Сено кончается» (golosa.md); правка по сверке бумажного месяца, И37е; правки автора — И37ж"),
  },
];

// Прежние названия вариантов (И39в, И39г): названия переписаны без рода, а файл выборов узнаёт вариант и по прежнему. n — номер карточки, v — номер варианта.
export const PREZHNIE_NAZVANIYA: { n: number; v: number; bylo: string }[] = [
  { n: 6, v: 1, bylo: "Вернуть избу хозяину, пришлым дать место на выселке" }, { n: 6, v: 2, bylo: "Оставить пришлых, хозяину дать льготу на новый двор" },
  { n: 15, v: 1, bylo: "Стрелку" }, { n: 15, v: 2, bylo: "Нашедшему" }, { n: 25, v: 1, bylo: "Платить за двор самому" },
  { n: 37, v: 4, bylo: "Промолчать: слово меченого против человека ключника" }, { n: 67, v: 2, bylo: "Пусть ключник сам решает, кому и сколько" },
  { n: 68, v: 3, bylo: "Позвать обиженного отдельно и спросить его совета" }, { n: 69, v: 2, bylo: "Племянника десятника" }, { n: 69, v: 4, bylo: "Пусть десятник выбирает сам" },
  { n: 80, v: 1, bylo: "Выкупить его у держателя" }, { n: 82, v: 1, bylo: "Прикрыть и делать за него" },
  { n: 94, v: 2, bylo: "Позвать его в замок и расспросить о деле" }, { n: 94, v: 3, bylo: "Дать ему место — ловчему в помощь или к острожку" },
  { n: 146, v: 4, bylo: "Спросить, чего он боится" }, { n: 147, v: 2, bylo: "Отдать ему, как исполнять" }, { n: 154, v: 4, bylo: "Его же выгодой" },
  { n: 163, v: 1, bylo: "Спросить при нём" }, { n: 173, v: 3, bylo: "Пусть исполняет сам" }, { n: 178, v: 1, bylo: "Купить пару возов" },
];
export const cardById = (id: string): DeckCard => {
  const c = DECK.find((x) => x.id === id);
  if (!c) throw new Error(`В колоде нет карточки ${id}`);
  return c;
};
