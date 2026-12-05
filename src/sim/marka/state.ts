// Опись состояния нового ядра — среза «Один месяц» (задача И36; замысел — docs/design/svyazi.md, раздел 3: 31 строка; план среза — docs/design/srez.md).
// Здесь типы строк описи и пустое хранилище. Ядро стоит рядом с прототипом совета и ничего из него не трогает: общее — rng, util, натура, портрет, имена, здоровье, данные.
// Состояние — простые данные без классов и часов: одно семя даёт одну и ту же опись. Числа баланса — раздел marka в src/sim/balance.ts.
import type { C3Post, Circle, DealId, DeckPlace, ForceId, Outside, PlaceShare } from "../../data/deck";
import type { BiasTheme, Channel, HolderRole, Hold, PoleKey, ThreadId, Want } from "../../data/types";
import type { Clarity } from "../../data/threads";
import type { SecretId, SvedClarity, SvedPath } from "../../data/forces";
import { FORCES } from "../../data/forces";
import { PLACE_DEFS, placeShare, type PlaceStep } from "../../data/marka/places";
import { PRAVA, type EarPost, type NakazId, type PravoId, type PravoStep } from "../../data/marka/ramka";
import { FAME, SIDES, type FameId, type SideId, type Trust } from "../../data/marka/sides";
import type { TokenFail, TokenId, TokenRod, TokenState, TokenTo, TokenWord } from "../../data/marka/tokens";
import type { Derevnya, Zhivyot } from "../../data/marka/people";
import { GOD, type Pora, type SrokKak } from "../../data/marka/calendar";
import type { NaturaPerson } from "../natura";
import type { Health } from "../health";

export type PersonId = string;
export type DvorId = string;
// Ссылка на запись журнала причин — её номер.
export type Ref = number;

// ---------- 1. время: год акта, месяц дорожки года, декада, отрезок ----------
export const MESYATSEV = GOD.length, DEKAD = 3, OTREZKOV = 3;
export interface Kogda { god: number; mesyats: number; dekada: number; otrezok: number }
// Момент одним числом — для сравнения и сроков: отрезки от начала акта.
export const schyotKogda = (k: Kogda): number => (((k.god - 1) * MESYATSEV + (k.mesyats - 1)) * DEKAD + (k.dekada - 1)) * OTREZKOV + (k.otrezok - 1);
export const poraOf = (k: Kogda): Pora => GOD[k.mesyats - 1];
// Момент через столько-то отрезков: обратный счёт к schyotKogda.
export function cherezOtrezkov(k: Kogda, n: number): Kogda {
  const t = Math.max(0, schyotKogda(k) + n), vMesyatse = DEKAD * OTREZKOV, mes = Math.floor(t / vMesyatse), ost = t % vMesyatse;
  return { god: Math.floor(mes / MESYATSEV) + 1, mesyats: (mes % MESYATSEV) + 1, dekada: Math.floor(ost / OTREZKOV) + 1, otrezok: (ost % OTREZKOV) + 1 };
}
export const cherezDekad = (k: Kogda, n: number): Kogda => cherezOtrezkov(k, n * OTREZKOV);
export const cherezMesyatsev = (k: Kogda, n: number): Kogda => cherezOtrezkov(k, n * DEKAD * OTREZKOV);

// ---------- 3. места: ступень, кто ведёт, работы, освещено, гнездо лиха, доля ----------
// velel — запись журнала, где работу поставили; sdelano — сколько человеко-декад уже вложено; zheton — жетон, который ставит её со сроком.
// nado — сколько человеко-декад работа стоит (И37г1): тянется раз, когда работа встаёт в очередь. ruk — сколько рук на ней в эту декаду; oplacheno — серебро
// за работу уже ушло; stoit — почему работа стоит: не сезон, нет рук, нет серебра, нет мастера. kto — кто поставил, если не Сенешаль: ведущий сам (40.3).
// rukPo — чьи это руки, когда работу делают не одни: деревни и челядь (острог; И37г1з).
// smeta — цена работы в серебре, известная до веления (И37г1ж): тянется раз и не меняется; izSvoego — сколько из неё Сенешаль уже доплатил из кошеля — на веху испытания.
export interface Rabota {
  id: string; velel: Ref; derevnya?: Derevnya; sdelano: number; zheton?: number; nado: number; ruk?: number; oplacheno?: true; stoit?: string; kto?: PersonId; nachata?: true;
  seneschal?: true; smeta?: number; izSvoego?: number; rukPo?: Partial<Record<Derevnya | "chelyad", number>>;
  posleSmotra?: true;   // работа ждёт смотра: пока жетон «люди к смотру» лежит, её не начинают (И37ж)
}
// Руки, занятые до срока (поле исхода «руки»; svyazi.md, 40.4): чьи — деревни, служилых или челяди замка, сколько и до какого момента.
export interface RukiZanyaty { chyi: Derevnya | "sluzhilye" | "chelyad"; skolko: number; chto: string; do: Kogda; s: Ref }
// Что место даёт, просит и чем ему грозит беда — в данных места (PLACE_DEFS). nedostayot — что место просило в свой сезон и не получило;
// novoe — что на месте поставлено работами: вышка, дом жреца, гостиный двор.
// zhdyot — работа сделана, а ступень придёт позже: новые борти ждут пчёл (И37г1г). Пока ждёт, ту же работу не ставят.
export interface Mesto {
  stupen: PlaceStep; vedut: PersonId[]; dolya: PlaceShare; raboty: Rabota[]; osveshchenoDo?: Kogda; gnezdo?: true; novoe: string[]; nedostayot: string[];
  zhdyot?: { rabota: string; kogda: Kogda; s: Ref };
}

// ---------- 4. дворы: деревня, глава, кто в доме, достаток, льгота, ссуда и долги ----------
export type Dostatok = "krepkiy" | "seredniy" | "bednyy";
export const DOSTATOK_NAMES: Record<Dostatok, string> = { krepkiy: "крепкий", seredniy: "середний", bednyy: "бедный" };
// Слово двора: глава решает по своим весам (naselenie.md, 1.2). Слово деревни — сводка по дворам, не хранится (строка 5).
export type DvorSlovo = "derzhitsya" | "vorchit" | "sobiraetsya" | "ushyol";
export const DVOR_SLOVA: DvorSlovo[] = ["derzhitsya", "vorchit", "sobiraetsya", "ushyol"];
export interface Dolg { komu: PersonId; chto: string; monet: number }
// Руки и рты считаются по людям дома. lgotaDo — год акта, в котором льгота кончается; prichiny — причины ухода (VOICE_REASONS); pust — изба стоит пустой.
// Давления и дворы (И37г2): sobiraetsyaS — с какого момента двор собирается уйти: по нему считается срок до «Просит» и до ухода; ushyol — когда двор снялся:
// месяц после этого деревня зовётся «уходят»; zanyal — пустую избу занял новый двор (naselenie.md, 1.4): в счёт пустых изб она больше не идёт.
// Поля появляются с первым использованием.
export interface Dvor {
  id: DvorId; derevnya: Derevnya; glava?: PersonId; lyudi: PersonId[]; dostatok: Dostatok; lgotaDo?: number; ssuda?: string[]; dolgi: Dolg[];
  slovo: DvorSlovo; prichiny: string[]; nuzhdy: string[]; pust?: true; sobiraetsyaS?: Kogda; ushyol?: Kogda; zanyal?: DvorId;
  // snyato — причины ухода, что Сенешаль снял ответом на просьбу главы («Просит», 144): до срока двор их не считает (И37е). Поле появляется с первой снятой причиной.
  snyato?: { id: string; do: Kogda }[];
}

// ---------- 6–7. люди: у всех — зерно, возраст, двор, родство, происхождение, здоровье, круг; у развёрнутых — натура ----------
export type Dom = "glava" | "zhena" | "ditya" | "starik" | "rodich" | "rabotnik";
// Ядро человека: слова источника, полюса признаков и черты мешка, вокруг которых его растит генератор (svyazi.md, 48).
export interface Yadro { slovo: string; polyusa: PoleKey[]; cherty: string[] }
// zerno — зерно случайности человека: по нему натура разворачивается, когда человек понадобился (koncept-3.md, 8.4).
// rodilsya — год акта рождения (до старта — ноль и меньше). sluzhba — слот словаря ролей или имя службы: «служилый», «истопник»; pri — при каком месте.
// chey — чей он свой человек: первый помощник — советника; rep — представитель силы; storona — человек стороны; lor — человек лора.
// zhalovanye — на жалованье владения: ловчий держит двор в деревне, а кормит его замок (svyazi.md, 43.4).
// vernost и blizost — верность Сенешалю и близость к нему (строка 9): есть у развёрнутых. net — умер или ушёл из марки.
export interface Person {
  id: PersonId; zerno: string; imya: string; polnoe: string; zh?: true; rodilsya: number; gde: Zhivyot; dvor?: DvorId; dom?: Dom;
  otets?: PersonId; mat?: PersonId; suprug?: PersonId; origin: string; krug: Circle; zdorovye: Health; metka?: true;
  sluzhba?: string; pri?: DeckPlace; kon?: true; zhalovanye?: true; chey?: PersonId; sila?: ForceId; rep?: string; storona?: SideId; lor?: true;
  yadro?: Yadro; natura?: NaturaPerson; vernost?: number; blizost?: number;
  priskazka?: { pole: PoleKey; text: string }; // любимая присказка (golosa.md, 1.5): рамка сильнейшего полюса; появляется, когда человек впервые говорит на собрании
  slyogDo?: Kogda;             // слёг на срок (исход «здоровье»): до этого момента он в постели, дела сферы ведёт помощник
  net?: { chto: "umer" | "ushyol"; kogda: Kogda };
}

// ---------- 8. поправки весов: что сейчас сдвигает желания и удержки человека, с причиной и сроком ----------
export interface Popravka { u: PersonId; chto: Want | Hold; v: number; prichina: string; s?: Ref; do?: Kogda }

// ---------- 10. память поступков: кто, что сделал, добро или обида, вес, ссылка на журнал; rodu — крупное перешло роду ----------
export interface Pamyat { u: PersonId; kto: PersonId; chto: string; znak: "dobro" | "obida"; ves: number; s: Ref; kogda: Kogda; rodu?: true }

// ---------- 11. совет и помощники: должность → человек; до двух помощников; s — с какого времени на должности (нет — давно) ----------
export interface Seat { post: C3Post; derevnya?: Derevnya; kto?: PersonId; pomoshchniki: [PersonId | null, PersonId | null]; s?: Kogda }

// ---------- 12. рамка Сенешаля (svyazi.md, 25.6) ----------
// Ответы на вопросы права (24.3) — на одно дело: razresheno — «делай»: это дело советник решает сам, какая бы ступень права ни стояла; zaprety — «не делай»:
// названный вариант держит «правило»; koMne — «сам займусь»: дело идёт на стол, когда созреет. Поля появляются с первым ответом.
export interface Ramka {
  prava: Record<PravoId, PravoStep>;
  nakazy: { komu: PersonId; nakaz: NakazId; s: Ref }[];
  nadzor: { kto: PersonId; za: PersonId; s: Ref }[];
  uStola: PersonId[];
  zaGlavnogo?: PersonId;
  razresheno?: { kto: PersonId; card: string; s: Ref }[];
  zaprety?: { kto: PersonId; card: string; variant: number; s: Ref }[];
  koMne?: { card: string; s: Ref }[];
  // по каким родам дел рамка уже ответила (И37в4): ответом на вопрос права — этому советнику; правкой права — всем. Поле появляется с первым ответом.
  otvetila?: { pravo: PravoId; kto?: PersonId; s: Ref }[];
  // вопрос о руках (И37г1д): ведущий хотел работу, а наряд людей стоит «всё ко мне» — спросит на собрании; otkazanoRuk — отказ и до какого срока он держится
  prosyatRuk?: { kto: PersonId; rabota: string; pravo: PravoId }[];
  otkazanoRuk?: { rabota: string; do: Kogda }[];
}

// ---------- 13. свои уши: свой человек Сенешаля и где он служит (svyazi.md, 27) ----------
// smotrit — Сенешаль велел присмотреть (146): за кем, до какого срока и с какой записи журнала; пока присмотр стоит, следы о том человеке идут своему человеку ясными.
export interface Ukho { kto: PersonId; gde: EarPost; yasnost: "yasno" | "smutno"; smotrit?: { za: PersonId; do: Kogda; s: Ref } }

// ---------- 15. силы: шкалы словом, представители и агенты — люди, сведения, ход месяца ----------
// Сведение силы о марке: та же ссылка на журнал, что и след. То, что сила знала на старте, — без пути, ясности и записи.
// tayna — это тайна Сенешаля, что утекла (svyazi.md, 18); vPuti — сведение ещё в дороге: kogda — когда дойдёт, до того сила его не знает.
// Силы в движке (И37г4): rod — что это за факт: из окна силы (FAKTY), молва о решении Сенешаля или тайна; znak — решение, как его видит деревня: к добру или к худу;
// o — о ком; otKogo — сведение принесла другая сила: письмо Ратши в палату; doneseno — Ратша уже писал о нём; uchteno — сила уже взвесила дошедшее на своей шкале.
export interface SvedenieSily {
  fakt: string; yasnost?: SvedClarity; otkuda?: SvedPath; kogda?: Kogda; lozh?: true; s?: Ref; tayna?: SecretId; vPuti?: true;
  rod?: string; znak?: 1 | -1; o?: PersonId; otKogo?: ForceId; doneseno?: true; uchteno?: true;
}
// schyot — счёт поводов под ступенью шкалы (sily.md, 3.2): ступень меняется, когда поводов в одну сторону набралось marka.silaPovodov; povod — когда шкалу
// двигали в последний раз: без поводов сила остывает. khod — ход месяца: номер хода силы или опора и его декада; khody — что сыграно; vina у вскрывшегося —
// за что палата взыщет (слот {вина} у 106); otvecheno — на недоимку сила уже ответила ходом; dosrochno — сорван жетон палаты при расположении «на исходе»:
// запись, после которой выносят досрочный приговор; ukhod — у воеводы вышло трёхлетье (122). Новые поля появляются с первым использованием.
export interface SilaState {
  shkaly: Record<string, string>; lyudi: Record<string, PersonId>; agenty: PersonId[]; svedeniya: SvedenieSily[];
  khody: { n: number; kogda: Kogda; s: Ref; opora?: string }[]; khod?: { n: number; dekada: number; opora?: string; s?: Ref };
  vskrylos: { chto: string; s?: Ref; vina?: string }[]; dolgi: { chto: string; monet?: number; s?: Ref; otvecheno?: true; sryv?: true }[];
  schyot?: Record<string, number>; povod?: Record<string, Kogda>; dosrochno?: Ref;
}
// Приговор года (sily.md, 14.8): слово палаты по санному пути и запись журнала, где его читают у храма; досрочный — когда терпение палаты вышло.
export interface Prigovor { god: number; slovo: string; s: Ref; dvorov: number }
// Память деревни (И37г4; ответ автора на вопрос И37б, 3): что деревня помнит о решениях Сенешаля — молва о решении дошла до неё и легла добром или обидой.
// Ложится гирей на весы глав дворов (dvory.ts); гаснет, как память поступка.
export interface PamyatDerevni { derevnya: Derevnya; znak: 1 | -1; chto: string; s: Ref; kogda: Kogda }
// Соседи по Талице — сторона: люди лора и что у соседей сейчас (беда, пустые хутора, съезд, спор, просьба).
export type SosedChto = "beda" | "pustye_khutora" | "sezd" | "spor" | "prosba";
// zhretsEzdit — жрец союза ездит к нам (sily.md, 16; И37г1з): запись журнала, где об этом сговорились; поле есть, пока он ездит.
export interface Sosedi { lyudi: Record<string, PersonId>; dela: { chto: SosedChto; marka?: string; text?: string; do?: Kogda; s?: Ref }[]; zhretsEzdit?: { s: Ref } }

// ---------- 16. лихо: ступень, рука Сенешаля, скрытый запас при твёрдой руке, гнёзда, лица ----------
export type Ruka = "volnitsa" | "tikho" | "strogost" | "tvyordaya";
export const RUKA_NAMES: Record<Ruka, string> = { volnitsa: "вольница", tikho: "тихо", strogost: "строгость", tvyordaya: "твёрдая рука" };
// stupen — номер слова в STATE_WORDS.likho: тихо, шалят, воруют, лихие люди.
// ochki — мелкий счёт под ступенью: исход карточки двигает его на шаг, а ступень — когда счёт дошёл до порога (ручка marka.likhoPorog).
// bezPrismotra — сколько месяцев подряд место, где лихо может свить гнездо (корчма), стоит без присмотра (И37г2); поле появляется с первым таким месяцем.
export interface Likho { stupen: number; ruka: Ruka; zapas: number; ochki: number; gnyozda: DeckPlace[]; litsa: { rol: HolderRole; kto: PersonId }[]; bezPrismotra?: number }

// ---------- 17. кромка: натиск, укрытие каждой деревни, книга головных ----------
export type Ukrytie = "net" | "tyn" | "tyn_i_yamy" | "ostrog";
export const UKRYTIYA: { id: Ukrytie; name: string }[] = [
  { id: "net", name: "нет" }, { id: "tyn", name: "тын" }, { id: "tyn_i_yamy", name: "тын и ямы" }, { id: "ostrog", name: "острог или храм-убежище" },
];
// natisk — номер слова в STATE_WORDS.natisk. zver — зверь сдвинулся к деревне до срока (43.3). Головы пишутся записями журнала; здесь — долг казны по головным.
// tynGniyot — у каких деревень тын подгнил (43.2; И37г2): без починки через год упадёт; поле появляется с первым подгнившим тыном.
export interface Kromka { natisk: number; ukrytie: Record<Derevnya, Ukrytie>; dolgKazny: number; zver: { derevnya: Derevnya; do: Kogda; s?: Ref }[]; tynGniyot?: Derevnya[] }

// ---------- 18. жетоны (svyazi.md, 32.1) ----------
// komu — сторона, сила, гость, сам Сенешаль или человек. srok — год и пора календаря, где важно — декада; kak — срок по слову жетона:
// «к поре» — первый месяц поры, «до поры» — месяц перед ней, не задано — последний месяц поры. nado — что проверяется к сроку, числами.
// dolzhnik — у чужого слова Сенешалю: кто должен (32.4). poKartochke — о жетоне сказал исход карточки: «цел» — к сроку сойдётся, «под угрозой» — нет;
// слово карточки сильнее примерки по состоянию: коня заняли у соседа — смотр примет, хотя в книге служилых конный один (И37в).
export interface Zheton {
  id: number; vid: TokenId; chto: string; komu: TokenTo | { chelovek: PersonId }; polozhil: "kalendar" | "sila" | "igrok" | "chuzhoe"; slovo: TokenWord;
  srok: { god: number; pora: Pora; dekada?: number; kak?: SrokKak }; zakryt: TokenRod[]; nado?: Record<string, number>; sryv: TokenFail;
  sostoyanie: TokenState; prichina?: string; otkuda: Ref; sdvigali?: true; dolzhnik?: PersonId; poKartochke?: "tsel" | "ugroza";
  // vprityk — прогноз уплаты не сходится, но до срока ещё далеко: жетон лежит с пометой «впритык», причина — в prichina (И37г1а);
  // nedoimka — подать закрыта с малой недоимкой: столько монет записано в книгу и перешло в урок следующего года.
  vprityk?: true; nedoimka?: number;
  dolgVKnige?: number;   // в уроке этого года лежит недоимка прошлого: вторая подряд — уже срыв (И37г1б)
  vozvrat?: { chto: "khleb" | "seno"; v: number };   // долг двора Сенешалю: что дано из запаса в долг — закрыт жетон, оно вернулось в закрома (И37е)
}

// ---------- 19. ведомость авторитета: каждая прибавка и трата — строкой, с причиной и записью журнала ----------
// sgorelo — сколько сгорело сверх потолка; bezVesa — трата, на которую авторитета не хватило: приказ без веса (24.2).
export interface StrokaVedomosti { kogda: Kogda; v: number; chto: string; s?: Ref; sgorelo?: number; bezVesa?: true }

// ---------- 20. нити: у человека — нить, ступень, идёт или спит, декад на ступени, кто держит, кто знает, откуда ----------
export interface NitOtkuda { chto: "cherta" | "proiskhozhdenie" | "stsenariy" | "sobytie" | "likho" | "sila" | "nit"; id?: string; s?: Ref }
// Шаг нити (И37г3; niti.md, 1.3): shag — когда нить шагала в последний раз: на человека — одна ступень в месяц; bezPovoda — сколько декад подряд у ступени нет повода;
// uderzhali — сколько раз подряд удержки перевесили; kryuchok — нить спит под крючком Сенешаля и сама не просыпается; prosil — сколько раз хозяин ходил
// к Сенешалю с просьбой этой ступени (144). Поля появляются с первым шагом.
export interface Nit {
  u: PersonId; nit: ThreadId; stupen: number; vetv?: string; idyot: boolean; dekad: number; derzhit?: PersonId; znayut: PersonId[]; otkuda: NitOtkuda;
  shag?: Kogda; bezPovoda?: number; uderzhali?: number; kryuchok?: true; prosil?: number;
}

// ---------- 21. журнал причин (svyazi.md, 5): запись на каждое событие ----------
export type ZapisChto =
  | { rod: "kartochka"; card: string; n: number }
  | { rod: "nit"; nit: ThreadId; stupen: number }
  | { rod: "khod"; sila: ForceId; n: number }
  | { rod: "bez_kartochki"; vid: string };
export type Reshal = { kto: "igrok" } | { kto: "chelovek"; id: PersonId } | { kto: "nikto" };
export type Vidimost = "skryto" | "na_vidu" | "na_stole";
// kto — люди на ролях: слот → люди. vybor — что выбрал (i — номер варианта карточки) и две-три главные гири. izmenilos — перемены по строкам описи. izZa — одна-три ссылки на прежние записи.
// metki — слова повода, по которым запись находят условия «было раньше» без карточки: «наказан», «узнали», текст условия.
// Отложенный исход (svyazi.md, 10.2): запись с условием и сроком. Что именно отложено, лежит в карточке — её вариант и номер строки otlozhen;
// здесь — кто был на ролях, кто решал, с какого момента условие проверяется и до какого ждёт. s — запись журнала, где исход отложен.
export interface Otlozheno {
  id: number; s: Ref; card: string; variant: number; i: number; roli: Record<string, PersonId[]>; gde?: DeckPlace | Outside; reshal?: PersonId; glavnyy?: PersonId;
  s_kogda: Kogda; do: Kogda; zapas?: { chto: "khleb" | "seno"; v: 1 | -1; text: string };
}
export interface Zapis {
  n: Ref; kogda: Kogda; gde?: DeckPlace | Outside; chto: ZapisChto; text?: string; kto: Record<string, PersonId[]>; reshal: Reshal;
  vybor?: { variant: string; i?: number; giri: { chto: string; v: number }[]; neozhidanno?: true; neSoshlis?: true };
  izmenilos: { stroka: number; text: string }[]; izZa: Ref[]; vidimost: Vidimost; sledy: number[]; metki: string[];
  slova?: Record<string, string>; // слоты текста карточки, что не роли: {вина} у 106 — за что указ (И37г4); поле появляется с первым таким словом
}

// ---------- 22. следы: ссылка на запись журнала, канал, ясность, текст, где лежит, срок, дошёл ли ----------
// nositel — у кого или где след лежит (svyazi.md, 13.1). iskazhenie — неверная деталь молвы или доклада: Сенешаль её не видит, пока не раскроет причину;
// nastoyashchiy — у навета: о ком след на самом деле (o — на кого повесили).
// istochnik — откуда след (13.6): строка карточки, ступень нити, черта участника, знающий болтает, перемена на месте; сверх пяти — поле исхода «знание» и строка доклада;
// «khozyaystvo» — ведомость месяца: книга разошлась с докладом ключника (И37г1).
// nit — след о нити человека: два следа одной нити — об одном, даже когда записи журнала у нити нет (нить из предыстории). cherta — чья это строка: имя черты или полюса.
// gde — у молвы: куда она уже дошла (13.5); nositel.mesto — где родилась. pereskaz — дошёл через второго своего человека: на шаг смутнее.
// poTeme — меру беды в строке доклада назвало пристрастие по теме, а не главное (И37б2): узнаётся оно отдельно; iGlavnoe — в той же строке сработало и главное (И37б3).
// pogas — не взяли за срок или не лёг вовсе; pochemu — почему, для взгляда дизайнера; konets — когда погас. raskryt — причина раскрыта: искажение видно.
// «davlenie» — след давления и дворов (И37г2): что слышно на ступени лиха, двор заговорил об уходе.
// «reshenie» — молва о решении самого Сенешаля (И37г4): он её не «замечает» — он это знает; читают её деревня и силы. reshenie — как решение видит деревня
// (znak), суд ли это, и куда молва уже дошла (uchli); «sila» — след хода силы.
export type SledIstochnik = "kartochka" | "nit" | "cherta" | "boltaet" | "mesto" | "znanie" | "doklad" | "khozyaystvo" | "davlenie" | "reshenie" | "sila";
export interface Sled {
  id: number; zapis: Ref; kanal: Channel; yasnost: Clarity; text: string; nositel: { kto?: PersonId; mesto?: DeckPlace | Outside }; o?: PersonId;
  kogda: Kogda; do: Kogda; doshyol?: Kogda; iskazhenie?: { chto: "pribavil" | "poteryal" | "smenil_litso"; detal: string; nastoyashchiy?: PersonId }; pogas?: true;
  istochnik: SledIstochnik; nit?: { u: PersonId; nit: ThreadId }; cherta?: string; gde?: (DeckPlace | Outside)[]; pereskaz?: true;
  pochemu?: string; konets?: Kogda; raskryt?: true; poTeme?: BiasTheme; iGlavnoe?: true;
  reshenie?: { znak: 1 | -1 | 0; sud?: true; uchli: string[] };
}

// ---------- 23. записи Сенешаля (svyazi.md, 14): что он знает ----------
export type Znakomstvo = "chuzhoy" | "v_litso" | "znaet" | "znaet_khorosho";
export const ZNAKOMSTVA: { id: Znakomstvo; name: string }[] = [
  { id: "chuzhoy", name: "чужой" }, { id: "v_litso", name: "в лицо" }, { id: "znaet", name: "знает" }, { id: "znaet_khorosho", name: "знает хорошо" },
];
// lyudi — знакомство словом и что раскрыто сверх него: скрытые черты, пристрастие доклада; poTeme — вскрытые пристрастия по теме. Кого в списке нет — чужой.
// vstrechi — сколько раз Сенешаль был с человеком в деле: по ним растёт знакомство (15.1); zamknulsyaDo — не тот подход: до этого срока следов о нём меньше (145).
// Ссылок следа на запись журнала игрок не видит: связь открывает догадка или раскрытие. proverit — пометка игрока «проверить».
// Догадка (15.2): stupen — насколько близко к правде, 1–3; naLozhnom — стоит на навете: указывает не на того (игрок этого не видит);
// zaKem — догадка «за ним кто-то стоит»: ссылка раскрытой цепочки наружу (16.2).
export interface Dogadka { id: number; o?: PersonId; sledy: number[]; text: string; kogda: Kogda; proverit?: true; stupen?: number; naLozhnom?: true; zaKem?: Ref }
export interface Zapisi {
  sledy: { sled: number; otKogo?: PersonId; kogda: Kogda; proverit?: true }[];
  dogadki: Dogadka[];
  raskryto: Ref[];
  lyudi: Record<PersonId, { znakomstvo: Znakomstvo; otkryto: string[]; pristrastie?: true; poTeme?: BiasTheme[]; vstrechi?: number; zamknulsyaDo?: Kogda }>;
  mesta: Partial<Record<DeckPlace, Kogda>>;
  // otkuda — откуда слово шкалы: «по последним вестям» (sily.md, 3.4); поле появляется с первой вестью после старта
  sily: Record<string, { stupen: string; kogda: Kogda; otkuda?: string }>;
  // doklad — что о лихе в последний раз сказал десятник (И37г2): то же слово он не повторяет; поле появляется с первым его словом
  likho: { stupen: number; gnyozda: DeckPlace[]; kogda: Kogda; doklad?: number };
}

// ---------- 24. тайны Сенешаля: что это и кто знает; monet — сколько серебра умолчано ----------
export interface Tayna { id: SecretId; znayut: PersonId[]; monet?: number; s?: Ref }

// ---------- 25. Сенешаль: человек с портретом; где он и чем занят; кто с ним; тягота; план месяца ----------
// mesta — места владения, где Сенешаль в эту декаду: у объезда — деревня и её угодья; за пределами марки — пусто. gde — главное из них или место за пределами.
// plan — три дела по декадам: дело, место (деревня объезда, место работ) и кто едет с ним. poezdka — дело дольше декады (в Ваделу — шесть): сколько декад осталось.
// kDekade — дело, взятое на себя, назначено на декаду: свадьба, куда Сенешаль зван (И37е).
export interface PlanDela { dekada: number; delo: DealId; mesto?: DeckPlace; sNim?: PersonId[]; iz?: Ref; kDekade?: number }
export interface SeneschalState {
  kto: PersonId; gde: DeckPlace | Outside; mesta: DeckPlace[]; delo?: DealId; sNim: PersonId[]; tyagota: number; plan: PlanDela[]; poezdka?: { delo: DealId; ostalos: number };
}

// ---------- 26. хозяйство (svyazi.md, 44.1) ----------
export type Zapas = "khleb" | "seno" | "serebro" | "myod" | "vosk" | "shkury" | "lesnoe";
// Что и сколько спрятано, кем; khudoe — недостача, которую продали, а не запас на чёрный день.
export interface Spryatano { chto: Zapas; skolko: number; kem: PersonId; khudoe?: true; s?: Ref }
// Запас — по правде: хлеб в пудах, сено в возах, серебро в монетах, добро — мёд и воск в пудах, шкуры штуками, лесное добро возами.
// По докладу — правда минус спрятанное. urok — подать к торгу в счёт; rost — рост заимодавцу к торгу.
// koniKSmotru — кони к смотру сверх своих у служилых (И37в2): мерин старосты, занятый у соседа, зачёт воеводы (v: 1) и конь, которого не стало до конца смотра
// (v: -1). Живут до конца смотра: жетон «люди к смотру» закрыт или сорван — записи уходят. Купленный насовсем — конь служилого, а некому отдать — запись с nasovsem.
// Поле появляется с первым конём.
export interface KonKSmotru { chto: string; v: 1 | -1; nasovsem?: true; s: Ref }
// podatVklad — вклад в уплату подати сверх серебра и добра к сроку (И37г1; правило коня — srez.md, 26, ответ 2): мёд, что ушёл сборщице вперёд,
// серебро Сенешаля. Жетон подати считает остаток: урок минус вклады. podatZerno — зерно на подать смолото к сроку (66): запись журнала; без неё хлеб в подать не идёт.
// Оба поля живут до срока подати: жетон закрыт или сорван — уходят. Появляются с первым вкладом.
export interface PodatVklad { chto: string; monet: number; s: Ref }
export interface Khozyaystvo {
  khleb: number; seno: number; serebro: number; myod: number; vosk: number; shkury: number; lesnoe: number; spryatano: Spryatano[]; urok: number; rost: number;
  koniKSmotru?: KonKSmotru[]; podatVklad?: PodatVklad[]; podatZerno?: Ref;
  // rostVklad — вклад в рост заимодавцу: мёд по его цене (54); vPuti — выручка в пути: мёд уехал в Ваделу с обозом, серебро придёт в свой месяц (И37г1б).
  // dekada — выручка придёт среди месяца, на стыке этой декады: союз соседей вернулся из Ваделы (54.4; И37г1в); без неё — записью хозяйства в конце месяца
  rostVklad?: PodatVklad[]; vPuti?: { chto: string; monet: number; god: number; mesyats: number; dekada?: number; s: Ref }[];
  nedoimka?: number;   // недоимка в книге палаты — с прибавкой: ляжет в урок подати следующего года (И37г1а)
  // zapisano — за какой месяц приход и расход уже записаны: до конца этого месяца нужда считается со следующего (И37ж)
  zapisano?: { god: number; mesyats: number };
  // скот до травы (178; И37ж): vygon — коней выгнали до срока, сено ест одна скотина; soloma — кормят соломой и ветками; toshchiy — сена не хватило:
  // скот дотянет тощим, в сев пахать тяжелее; padyozh — сена не было совсем. Держится до конца сева.
  skot?: { vygon?: true; soloma?: true; toshchiy?: "toshchiy" | "padyozh" };
}

// ---------- 27. мир: погода, беды года, вести, указы, проезжие, дни, когда люди в сборе ----------
// text — слова повода: условие с теми же словами находит именно этот факт; без слов факт подходит любому условию своего рода.
export interface Fakt { text?: string; kogda: Kogda; do?: Kogda; s?: Ref }
export type Sbor = "prazdnik" | "svadba" | "pominki" | "skhod";
// Погода и урожай (И37г1): pogoda — погода нынешнего месяца; schyotUrozhaya — что погода года сделала с хлебом к жатве: плюс — к добру, минус — к худу;
// pokos — каким вышел покос; urozhay — урожай года, как он решился на жатве, и держится до следующей. vestiByli — когда весть приходила в последний раз;
// peredyshkaDo — до какого месяца мир не шлёт худых вестей. Поля появляются с первой погодой и первой вестью.
export interface Mir {
  pogoda: Fakt[]; bedy: Fakt[]; vesti: Fakt[]; ukazy: Fakt[]; proezzhie: (Fakt & { kto?: PersonId })[];
  // dekada — день назначен на декаду месяца (свадьба сценария, И37е): до неё люди ещё не в сборе; para — чья свадьба: её сыграют в конце этой декады
  dni: (Fakt & { chto: Sbor; gde?: DeckPlace; dekada?: number; para?: { zhenikh: PersonId; nevesta: PersonId } })[]; urozhay?: "dobryy" | "khudoy";
  schyotUrozhaya?: number; pokos?: 1 | -1; vestiByli?: Record<string, Kogda>; peredyshkaDo?: Kogda;
}

// ---------- 28. очередь стола (svyazi.md, 26): дела, ждущие Сенешаля ----------
// do — до какого срока дело ждёт: дольше — решается само и хуже (26); prinyos — кто принёс: он помнит «Сенешаль не принял».
// naSobranie — спор-пересечение: его решают при всех на ближайшем собрании совета (22.2), а не за столом в конце месяца; отложенный на собрании — уже за столом.
export interface DeloStola {
  id: number; otkuda: "okno" | "pravo" | "spor" | "vyshe" | "sled"; card?: string; zapis: Ref; polozheno: Kogda; zhdyot: boolean; do?: Kogda; reshitBezNego?: PersonId;
  prinyos?: PersonId; naSobranie?: true;
  nichyo?: true; // права на дело нет ни у кого: срок выйдет — оно уйдёт нерешённым, за главного его не решают (И37е)
}

// ---------- 29. счётчик ритма: что и когда выпадало, кто давно не шагал, тихие месяцы ----------
// vypadalo — когда и с кем в главной роли выпадала карточка; temy — когда выпадала тема; shagal — когда человек был в главной роли; glavnye — сколько раз за месяц.
// zhdut — карточки, которых позвала строка «дальше»: ждут своего повода, вес выше обычного (10.3). tikhiy — нынешний месяц тихий: бюджет вдвое меньше (8.4).
export interface Zhdut { card: string; s: Ref; roli: Record<string, PersonId[]> }
export interface Ritm {
  vypadalo: Record<string, { kogda: Kogda; kto?: PersonId }[]>; temy: Record<string, Kogda>; shagal: Record<PersonId, Kogda>; glavnye: Record<PersonId, number>;
  mesyats: { skrytykh: number; epizodov: number; vybrano: number; doshlo: number; naStole: number; vidimykh: number; dobrykh: number };
  tikhikh: number; tikhiy?: true; zhdut: Zhdut[];
  ramki?: Record<PersonId, string>; // какую рамку голоса человек сказал на прошлом собрании: два собрания подряд её не говорят (golosa.md, 1.4)
}

// ---------- 30. гости: помета «гость» у человека — чего и сколько ждёт ----------
export interface Gost { kto: PersonId; rod: "svoy" | "prishlyy" | "prislannyy" | "syuzhetnyy" | "volna" | "proezzhiy"; chego: string; gde: DeckPlace; s: Kogda; do?: Kogda; slot?: string }

// ---------- опись целиком ----------
export interface Marka {
  vremya: Kogda;                                // 1
  semya: string;                                // 2: семя партии; зерно человека — у него самого
  mesta: Record<DeckPlace, Mesto>;              // 3
  dvory: Dvor[];                                // 4; слово деревни (5) выводится
  rukiZanyaty?: RukiZanyaty[];                  // 4: руки, занятые до срока (svyazi.md, 40.4); поле появляется с первыми занятыми руками
  lyudi: Record<PersonId, Person>;              // 6 и 7
  popravki: Popravka[];                         // 8
  otnosheniya: Record<string, number>;          // 9: между развёрнутыми, −10…10; верность и близость к Сенешалю — у человека
  pamyat: Pamyat[];                             // 10
  pamyatDereven?: PamyatDerevni[];              // 10: память деревни о решениях Сенешаля (И37г4); поле появляется с первой молвой, что дошла до деревни
  sovet: Seat[];                                // 11
  ramka: Ramka;                                 // 12
  ushi: Ukho[];                                 // 13
  storony: Record<SideId, Trust | null>;        // 14
  doverieSchyot: Partial<Record<SideId, number>>; // 14: мелкий счёт под ступенью доверия — шаги исходов в одну сторону
  sily: Record<ForceId, SilaState>;             // 15
  sosedi: Sosedi;                               // 15: соседи — сторона
  prigovory?: Prigovor[];                       // 15: приговоры года и досрочный (sily.md, 14.8); поле появляется с первым приговором
  likho: Likho;                                 // 16
  kromka: Kromka;                               // 17
  zhetony: Zheton[];                            // 18
  avtoritet: number;                            // 19
  vedomost?: StrokaVedomosti[];                 // 19: ведомость авторитета — откуда и куда (svyazi.md, 33); появляется с первой строкой
  niti: Nit[];                                  // 20
  zhurnal: Zapis[];                             // 21
  otlozheno: Otlozheno[];                       // 21: отложенные исходы — записи с условием и сроком
  sledy: Sled[];                                // 22
  zapisi: Zapisi;                               // 23
  tayny: Tayna[];                               // 24
  seneschal: SeneschalState;                    // 25
  khozyaystvo: Khozyaystvo;                     // 26
  mir: Mir;                                     // 27
  stol: DeloStola[];                            // 28
  ritm: Ritm;                                   // 29
  gosti: Gost[];                                // 30
  slava: Record<FameId, number>;                // 31: −2 «худо» … +2 «добро»
  koshel: number;                               // 32: кошель Сенешаля — его собственные сбережения, монет: из него платят «из своего» (И37г1а)
  schyot: { lyudi: number; dvory: number; zhetony: number; sledy: number; dela: number; dogadki: number; otlozheno: number }; // выданные номера
}
// Строки описи (svyazi.md, 3; строка 32 — ответ автора на вопрос И37г1, 8): номер, имя и где строка лежит — поле хранилища или «выводится».
export const OPIS: { n: number; name: string; pole: (keyof Marka)[]; vyvoditsya?: string }[] = [
  { n: 1, name: "время", pole: ["vremya"] }, { n: 2, name: "случай", pole: ["semya", "lyudi"] }, { n: 3, name: "места", pole: ["mesta"] },
  { n: 4, name: "дворы", pole: ["dvory"] }, { n: 5, name: "слово деревни", pole: [], vyvoditsya: "slovoDerevni" },
  { n: 6, name: "люди — у всех", pole: ["lyudi"] }, { n: 7, name: "люди — развёрнутые", pole: ["lyudi"] }, { n: 8, name: "поправки весов", pole: ["popravki"] },
  { n: 9, name: "отношения", pole: ["otnosheniya", "lyudi"] }, { n: 10, name: "память поступков", pole: ["pamyat"] },
  { n: 11, name: "совет и помощники", pole: ["sovet"] }, { n: 12, name: "рамка Сенешаля", pole: ["ramka"] }, { n: 13, name: "свои уши", pole: ["ushi"] },
  { n: 14, name: "стороны", pole: ["storony", "doverieSchyot"] }, { n: 15, name: "силы", pole: ["sily", "sosedi"] }, { n: 16, name: "лихо", pole: ["likho"] },
  { n: 17, name: "кромка", pole: ["kromka"] }, { n: 18, name: "жетоны", pole: ["zhetony"] }, { n: 19, name: "авторитет", pole: ["avtoritet"] },
  { n: 20, name: "нити", pole: ["niti"] }, { n: 21, name: "журнал причин", pole: ["zhurnal", "otlozheno"] }, { n: 22, name: "следы", pole: ["sledy"] },
  { n: 23, name: "записи Сенешаля", pole: ["zapisi"] }, { n: 24, name: "тайны Сенешаля", pole: ["tayny"] }, { n: 25, name: "Сенешаль", pole: ["seneschal"] },
  { n: 26, name: "хозяйство", pole: ["khozyaystvo"] }, { n: 27, name: "мир", pole: ["mir"] }, { n: 28, name: "очередь стола", pole: ["stol"] },
  { n: 29, name: "счётчик ритма", pole: ["ritm"] }, { n: 30, name: "гости", pole: ["gosti"] }, { n: 31, name: "слава марки", pole: ["slava"] },
  { n: 32, name: "кошель Сенешаля", pole: ["koshel"] },
];

const START_VREMYA: Kogda = { god: 1, mesyats: 1, dekada: 1, otrezok: 1 };
const pustayaSila = (): SilaState => ({ shkaly: {}, lyudi: {}, agenty: [], svedeniya: [], khody: [], vskrylos: [], dolgi: [] });
// Пустая опись: все строки на месте, людей и событий ещё нет. Места — четырнадцать, со ступенью «как в данных»; права — «как повелось».
export function pustayaMarka(semya: string): Marka {
  const mesta = Object.fromEntries(PLACE_DEFS.map((p): [DeckPlace, Mesto] => [p.id, { stupen: p.start, vedut: [], dolya: placeShare(p), raboty: [], novoe: [], nedostayot: [] }]));
  return {
    vremya: { ...START_VREMYA }, semya, mesta: mesta as Record<DeckPlace, Mesto>, dvory: [], lyudi: {}, popravki: [], otnosheniya: {}, pamyat: [], sovet: [],
    ramka: { prava: Object.fromEntries(PRAVA.map((p) => [p.id, p.start])) as Record<PravoId, PravoStep>, nakazy: [], nadzor: [], uStola: [] },
    ushi: [], storony: Object.fromEntries(SIDES.map((s) => [s.id, s.start])) as Record<SideId, Trust | null>, doverieSchyot: {},
    sily: Object.fromEntries(FORCES.map((f) => [f.id, pustayaSila()])) as Record<ForceId, SilaState>, sosedi: { lyudi: {}, dela: [] },
    likho: { stupen: 0, ruka: "tikho", zapas: 0, ochki: 0, gnyozda: [], litsa: [] },
    kromka: { natisk: 0, ukrytie: { nizhnyaya: "net", verkhnyaya: "net" }, dolgKazny: 0, zver: [] },
    zhetony: [], avtoritet: 0, niti: [], zhurnal: [], otlozheno: [], sledy: [],
    zapisi: { sledy: [], dogadki: [], raskryto: [], lyudi: {}, mesta: {}, sily: {}, likho: { stupen: 0, gnyozda: [], kogda: { ...START_VREMYA } } },
    tayny: [], seneschal: { kto: "", gde: "zamok", mesta: ["zamok"], sNim: [], tyagota: 0, plan: [] },
    khozyaystvo: { khleb: 0, seno: 0, serebro: 0, myod: 0, vosk: 0, shkury: 0, lesnoe: 0, spryatano: [], urok: 0, rost: 0 },
    mir: { pogoda: [], bedy: [], vesti: [], ukazy: [], proezzhie: [], dni: [] }, stol: [],
    ritm: {
      vypadalo: {}, temy: {}, shagal: {}, glavnye: {}, mesyats: { skrytykh: 0, epizodov: 0, vybrano: 0, doshlo: 0, naStole: 0, vidimykh: 0, dobrykh: 0 }, tikhikh: 0, zhdut: [],
    },
    gosti: [], slava: Object.fromEntries(FAME.map((f) => [f.id, 0])) as Record<FameId, number>, koshel: 0,
    schyot: { lyudi: 0, dvory: 0, zhetony: 0, sledy: 0, dela: 0, dogadki: 0, otlozheno: 0 },
  };
}

// ---------- чтение из описи ----------
export const chelovek = (m: Marka, id: PersonId): Person => {
  const p = m.lyudi[id];
  if (!p) throw new Error(`В марке нет человека ${id}`);
  return p;
};
export const dvorById = (m: Marka, id: DvorId): Dvor => {
  const d = m.dvory.find((x) => x.id === id);
  if (!d) throw new Error(`В марке нет двора ${id}`);
  return d;
};
export const vozrast = (m: Marka, p: Person): number => m.vremya.god - p.rodilsya;
export const zhiv = (p: Person): boolean => !p.net;
// Все люди по порядку появления; zdes — только те, кто жив и не ушёл.
export const vseLyudi = (m: Marka): Person[] => Object.values(m.lyudi);
export const zdes = (m: Marka): Person[] => vseLyudi(m).filter(zhiv);
export const seneschal = (m: Marka): Person => chelovek(m, m.seneschal.kto);
// Места совета: у старосты — какой деревни.
export const seat = (m: Marka, post: C3Post, derevnya?: Derevnya): Seat | undefined => m.sovet.find((s) => s.post === post && (!derevnya || s.derevnya === derevnya));
export const seatOf = (m: Marka, id: PersonId): Seat | undefined => m.sovet.find((s) => s.kto === id);
export const helperOf = (m: Marka, id: PersonId): Seat | undefined => m.sovet.find((s) => s.pomoshchniki.includes(id));
// Ключ отношений пары: один счёт в обе стороны.
export const paraKey = (a: PersonId, b: PersonId): string => (a < b ? `${a}|${b}` : `${b}|${a}`);
export const otnoshenie = (m: Marka, a: PersonId, b: PersonId): number => m.otnosheniya[paraKey(a, b)] ?? 0;
export const nitiOf = (m: Marka, id: PersonId): Nit[] => m.niti.filter((x) => x.u === id);
export const znakomstvo = (m: Marka, id: PersonId): Znakomstvo => m.zapisi.lyudi[id]?.znakomstvo ?? "chuzhoy";
