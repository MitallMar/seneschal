// Событие и хроника месяца (задача И37а; замысел — docs/design/svyazi.md, 4.3 и 5): общие типы движка месяца.
// Созревшее событие — карточка, у которой уже есть место, люди на ролях и уровень, а решения ещё нет. Хроника — что движок отдаёт наружу за месяц:
// по ней печатается «месяц текстом» и считаются мерки; в описи она не хранится — всё, что случилось, лежит в журнале причин.
import type { DealId, DeckCard, DeckPlace, Outside } from "../../data/deck";
import { DECK_PLACES, DOLZHNOSTI_PO_RODU, OUTSIDE, cardDecider } from "../../data/deck";
import type { Approach } from "../../data/types";
import type { Derevnya } from "../../data/marka/people";
import type { Gira, SlovoVarianta } from "./weigh";
import type { Doklad } from "./doklad";
import type { Predvestie } from "./znanie";
import type { OtvetNaVopros, Replika } from "./sobranie";
import type { OtvetORukakh } from "./velit";
import type { SporItog } from "./spor";
import type { KhronikaKhozyaystva } from "./khozyaystvo";
import type { KhronikaDvorov } from "./dvory";
import { chelovek, seatOf, type Kogda, type Marka, type Person, type PersonId, type PlanDela, type Ref, type Ritm } from "./state";
import { padezhPosle, sklonit, type Padezh } from "../names";
import { postSlovo } from "./derive";

// kto решает: слоты карточки — люди на них; «стол» — Сенешаль; glavnyy — главная роль: о ком карточка, если повод роль не назвал.
// ves — почему сборщик положил это: вес и что его подняло. pozvana — запись, чья строка «дальше» позвала карточку. okno — событие добрано под окно дела.
export interface Sobytie {
  n: number; card: DeckCard; gde?: DeckPlace | Outside; derevnya?: Derevnya; roli: Record<string, PersonId[]>; glavnyy?: PersonId; reshayut: PersonId[];
  stol: boolean; neZhdyot: boolean; izZa: Ref[]; ves: { v: number; pochemu: string[] }; pozvana?: Ref; okno?: true; delo?: number;
  slova?: Record<string, string>; // слоты текста карточки, что не роли: {вина} у 106 (И37г4)
  srokDo?: Kogda; // у дела свой срок: семья у околицы ждёт до конца волны — на столе дело лежит до него (И37е)
}
// Что стало с событием на отрезке: решил игрок; решили сами; легло в очередь стола; участники не сошлись — на стол; прошло мимо — за пределами марки Сенешаль не взял.
export type Itog = "igrok" | "sami" | "na_stol" | "ne_soshlis" | "mimo";
// semi — остальные семьи волны у той же околицы: дело «У околицы» одно на волну и деревню, ответ по каждой семье — внутри него (И37ж).
export interface Razygrano {
  ev: Sobytie; itog: Itog; zapis: Ref; vOkne: boolean; vybran: boolean; slova?: { i: number; slovo: SlovoVarianta; tyaga: number }[]; podkhod?: Approach; semi?: Razygrano[];
}
// Отрезок: где Сенешаль и чем занят; что показало окно; что разыгралось; строки без выбора (ядро дела, отклик) — записями журнала; заметки сборщика.
// sledy — следы, что на отрезке легли у носителей или не легли (номера в описи); doshlo — что дошло до Сенешаля (И37б).
// davleniya — записи без карточки, что на отрезке положили давления (И37г2): набег с кромки, голова в книгу головных.
// posle — строки, что случились после ответа Сенешаля в окне: смотр прошёл (И37е).
export interface KhronikaOtrezka {
  kogda: Kogda; gde: (DeckPlace | Outside)[]; delo: DealId; razygrano: Razygrano[]; stroki: Ref[]; posle?: Ref[]; sborshchik: string[]; tikho: boolean; sledy: number[]; doshlo: number[];
  davleniya: Ref[];
}
// sledy и pogasli — следы стыка декады: что легло от нитей и болтунов и что погасло невзятым.
// osmotr — что Сенешаль велел на месте в деле «Осмотр работ» (И37г1д)
export interface KhronikaDekady { dekada: number; plan: PlanDela; otrezki: KhronikaOtrezka[]; styk: Ref[]; sledy: number[]; pogasli: number[]; osmotr?: Ref }
// Знание месяца (И37б): что замечено на собрании; доклады; строка своих ушей в конце месяца; новые и подросшие догадки; раскрытое; что нового о людях;
// чьё пристрастие вскрылось; что помечено «проверить»; счёт предвестия; сколько следов ждёт у своих людей.
export interface KhronikaZnaniya {
  sobranie: number[]; doklady: Doklad[]; ushi: number[]; dogadki: number[]; raskryto: Ref[]; lyudi: string[]; pristrastiya: string[]; pometki: string[];
  predvestie: Predvestie; uUshey: number;
}
// Собрание совета (И37в): слово советников; споры, что решены при всех; споры, где участники сошлись сами; вопросы права; правка рамки.
// obyavleno — сколько раз участники сошлись сами и объявили итог: согласие — в soshlis, перерешённое — в spory с ответом «перерешил» (И37в2).
// byl — собрание было: Сенешаль не в отлучке; zhdut — споров в очереди, что на это собрание не поместились.
// ruka — Сенешаль сменил руку против лиха (И37г2).
export interface KhronikaSobraniya {
  byl: boolean; repliki: Replika[]; spory: SporItog[]; soshlis: Razygrano[]; obyavleno: number; voprosy: OtvetNaVopros[]; ramka?: Ref; zhdut: number; ruki?: OtvetORukakh[]; raboty?: Ref;
  ruka?: Ref;
  zovut?: Razygrano[]; // приглашения, принесённые на собрание: 159 «Посаженный отец» от советника (И37е)
}
// vKontse — что решено в конце месяца сверх стола: вскрывшиеся ослушания, дела, пролежавшие дольше срока, «оказался прав».
// mesta — что случилось с местами в конце месяца: недосмотр, беда погоды, ведущий сам поставил работу; khozyaystvo — запись прихода и расхода (И37г1).
export interface KhronikaMesyatsa {
  god: number; mesyats: number; styk: Ref[]; plan: { zapis: Ref; dela: PlanDela[]; zaGlavnogo?: PersonId }; dekady: KhronikaDekady[];
  stol: Razygrano[]; zhdutStola: number; konets: Ref[]; byudzhet: Ritm["mesyats"]; tikhiy: boolean; zametki: string[]; znanie: KhronikaZnaniya;
  sobranie: KhronikaSobraniya; vKontse: Ref[]; avtoritetBylo: number; mesta: Ref[]; khozyaystvo?: KhronikaKhozyaystva;
  // давления и дворы (И37г2): davleniya — скрытые записи стыка месяцев: лихо пересчитало ступень; dvory — что случилось с дворами в конце месяца
  davleniya: Ref[]; dvory?: KhronikaDvorov;
  // силы (И37г4): скрытые записи стыка месяцев — какой ход выбрала каждая сила и почему
  sily: Ref[];
}

// ---------- слова для текста и журнала ----------
export const mestoName = (gde?: DeckPlace | Outside): string => (gde ? (DECK_PLACES.find((p) => p.id === gde)?.name ?? OUTSIDE[gde as Outside]) : "марка");
// Как человека назвать в строке: должность и имя у набольшего, служба и имя у остальных.
export function ktoSlovo(m: Marka, id: PersonId): string {
  const p: Person = chelovek(m, id), s = seatOf(m, id);
  if (id === m.seneschal.kto) return `Сенешаль ${p.imya}`;
  if (s) return `${postSlovo(m, s)} ${p.imya}`;
  // у людей лора служба уже несёт имя («барон Ратибор»), а воевода зовётся по должности
  if (p.sluzhba && (p.sluzhba.includes(p.imya) || p.sluzhba === p.polnoe)) return p.sluzhba;
  return p.sluzhba ? `${p.sluzhba} ${p.polnoe}` : p.polnoe;
}
// Имя в падеже — для строк движка: «у Ладана», «во двор Баласа», «за Майреном» (И37ж). Должность перед именем в косвенном падеже не пишется: склоняется только имя.
export const imyaV = (m: Marka, id: PersonId, padezh: Padezh): string => { const p = chelovek(m, id); return sklonit(p.imya, !!p.zh, padezh); };
// Завязка и варианты со слотами: «{староста}» → имя человека на роли; слот без человека остаётся словом.
// Вставка по роду человека на слоте (И39б): «[ребёнок:сын|дочь]» — первая форма у мужчины и когда на слоте никого нет, вторая — у женщины.
export const VSTAVKA_PO_RODU = /\[([^\]:|]+):([^\]|]*)\|([^\]]*)\]/g;
// Слово должности по роду человека на роли (И39в): «ключник в обиде» → «ключница в обиде», когда на слоте «ключник» женщина. Таблица форм — DOLZHNOSTI_PO_RODU.
// Слово ищется целиком и только в единственном числе; первая буква сохраняет регистр. Человека с этой должностью на ролях нет — слово как есть.
const SLOVA_DOLZHNOSTEY = new Map(DOLZHNOSTI_PO_RODU.flatMap((d) => d.formy.map(([muzh, zhen]): [string, { zhen: string; slots: string[] }] => [muzh, { zhen, slots: d.slots }])));
const DOLZHNOST = new RegExp(`(?<![а-яёА-ЯЁ])(${[...SLOVA_DOLZHNOSTEY.keys()].sort((a, b) => b.length - a.length).join("|")})(?![а-яёА-ЯЁ])`, "gi");
const sBolshoy = (obrazets: string, slovo: string): string => (obrazets[0] !== obrazets[0].toLowerCase() ? slovo[0].toUpperCase() + slovo.slice(1) : slovo);
// Слово как есть — «[=десятника]»: оно о другом человеке, а не о том, кто на роли («узнал своего бывшего [=десятника]»), и по роду не меняется.
// Текст разбирается по кускам: вставка даёт форму, которую написал автор, — её движок не трогает; слот даёт имя; в остальном тексте слова должностей идут по роду.
const KUSOK = /\[=([^\]]*)\]|\[([^\]:|]+):([^\]|]*)\|([^\]]*)\]|\{([^}]+)\}/g;
// rod — все слова в одном роде, кто бы ни стоял на ролях: так файл выборов узнаёт название варианта в любой форме.
export function sTekstom(m: Marka, text: string, roli: Record<string, PersonId[]>, rod?: "m" | "zh"): string {
  const zhenshchina = (slot: string): boolean => (rod ? rod === "zh" : !!roli[slot]?.length && !!chelovek(m, roli[slot][0]).zh);
  const imya = (slot: string): string => (roli[slot]?.length ? roli[slot].map((id) => chelovek(m, id).imya).join(" и ") : slot);
  const poRodu = (kusok: string): string => kusok.replace(DOLZHNOST, (slovo: string) => {
    const d = SLOVA_DOLZHNOSTEY.get(slovo.toLowerCase())!, slot = d.slots.find((s) => roli[s]?.length);
    return (rod ? rod === "zh" : !!slot && zhenshchina(slot)) ? sBolshoy(slovo, d.zhen) : slovo;
  });
  let out = "", konets = 0;
  for (const x of text.matchAll(KUSOK)) {
    out += poRodu(text.slice(konets, x.index));
    if (x[1] !== undefined) out += x[1];
    else if (x[2] !== undefined) out += (zhenshchina(x[2]) ? x[4] : x[3]).replace(/\{([^}]+)\}/g, (_, slot: string) => imya(slot));
    else {
      // имя склоняется по слову перед слотом: «У {советник}» → «У Ладана» (И37ж)
      const pered = /([А-Яа-яёЁ-]+) $/.exec(text.slice(0, x.index))?.[1], padezh = pered ? padezhPosle(pered) : undefined;
      out += padezh && roli[x[5]]?.length ? roli[x[5]].map((id) => imyaV(m, id, padezh)).join(" и ") : imya(x[5]);
    }
    konets = x.index + x[0].length;
  }
  return out + poRodu(text.slice(konets));
}
// Слоты текста, что не роли (И37г4): {вина} у 106 — слово из события; подставляется раньше имён.
// Текст для игрока (И37е): слова автора — ссылки на документы замысла, номера карточек, «на картинке», «по лору», пометы ясности — игроку не показывают.
// В данных колоды и нитей они остаются: взгляд дизайнера и документы читают их как есть.
const SLUZHEBNOE: [RegExp, string][] = [
  [/\s*\((?:[^()]*?[a-z0-9-]+\.md[^()]*|зацепка[^()]*|заметно|смутно|ясно)\)/g, ""],
  [/(^|[\s(—])\d{1,3}(?:\.\d+)? («)/g, "$1$2"],
  [/,? видно на картинке|на картинке (?=видно)| на картинке/g, ""],
];
// «Нить» — слово движка: до игрока оно не доходит (ответ автора по И37ж, 3; задача И38). Оборот без имени нити переводится словом игрока по смыслу —
// таблица NIT_SLOVAMI: «нить засыпает» — «на том и затихло». Остальное — с именем нити или её ступени — правилом не выходит: из строки игрока уходит
// кусок о нити, от запятой или тире перед ним до следующей запятой; хвост «ступень …» и «на «…»» уходит с ним. Что так режется в колоде, — списком
// к добору (koloda.md, 24): там нужен текст автора. В данных колоды и нитей слово остаётся: взгляд дизайнера читает его как есть.
const NIT = /(?<![а-яёА-ЯЁ])нит(?:ью|ями|ям|ях|ей|ь|и)(?![а-яёА-ЯЁ])(?![^{}]*\})/i;
const NIT_SLOVAMI: [RegExp, string][] = [
  [/ и нить засыпает/g, ", на том и затихло"],
  [/(?:(?:его|её) )?нить засыпает/g, "на том и затихло"],
  [/нить(?: писаря)? спит, пока/g, "дело ждёт, пока"],
  [/нить(?: писаря)? спит/g, "на том и затихло"],
  [/нить стоит(?! на «)/g, "всё остаётся как было"],
  [/нить идёт дальше/g, "дело идёт дальше"],
  [/нить идёт к доброй развязке/g, "дело идёт к добру"],
  [/нить назад(?![,а-яё])/g, "всё по-старому"],
];
const PERED_NITYU = [", ", " — ", ": "], KHVOST_NITI = /^(?:ступень |на «)/;
function kusokBezNiti(kusok: string): string {
  for (let krug = 0; krug < 4 && NIT.test(kusok); krug++) {
    const gde = NIT.exec(kusok)!.index, pered = PERED_NITYU.map((r) => ({ r, i: kusok.lastIndexOf(r, gde) })).filter((x) => x.i >= 0).sort((a, b) => b.i - a.i)[0];
    const posle = kusok.indexOf(", ", gde), khvost = posle >= 0 ? kusok.slice(posle + 2) : "", nachalo = pered ? kusok.slice(0, pered.i) : "";
    const dalshe = KHVOST_NITI.test(khvost) ? "" : khvost;
    kusok = nachalo && dalshe ? `${nachalo}${pered!.r === ": " ? ": " : pered!.r}${dalshe}` : nachalo || dalshe;
  }
  return kusok;
}
export function bezNiti(text: string): string {
  if (!NIT.test(text)) return text;
  const slovami = NIT_SLOVAMI.reduce((t, [chto, na]) => t.replace(chto, na), text);
  if (!NIT.test(slovami)) return slovami;
  const otstup = /^\s*(?:→ )?/.exec(slovami)![0];
  return otstup + slovami.slice(otstup.length).split("; ").map(kusokBezNiti).filter((x) => x.trim()).join("; ");
}
// «По лору» в начале фразы уходит вместе с заглавной буквой — она переходит следующему слову.
export const igroku = (text: string): string =>
  bezNiti(SLUZHEBNOE.reduce((t, [chto, na]) => t.replace(chto, na), text).replace(/([Пп])о лору,? (.)/g, (_, p: string, bukva: string) => (p === "П" ? bukva.toUpperCase() : bukva)));
// То же для текста исхода: в нём номер карточки или раздела стоит и голым, в скобках — «(88)», «(как у 100.2)», «(карточка 29)».
export const iskhodIgroku = (text: string): string => igroku(text).replace(/\s*\((?:карточка |как у )?\d{1,3}(?:\.\d+)?\)/g, "");
export const sSlovami = (text: string, slova?: Record<string, string>): string => (slova ? text.replace(/\{([^}]+)\}/g, (x, slot: string) => slova[slot] ?? x) : text);
// Название варианта во всех формах: как печатается сейчас, как записано в колоде, целиком в мужском и целиком в женском роде.
export const formyTeksta = (m: Marka, text: string, roli: Record<string, PersonId[]>): string[] =>
  [...new Set([sTekstom(m, text, roli), text, sTekstom(m, text, roli, "m"), sTekstom(m, text, roli, "zh")])];
// Слово о человеке по его роду — в строках движка: «решал — решала», «продавил — продавила» (И39г).
export const poRodu = (m: Marka, id: PersonId | undefined, muzh: string, zhen: string): string => (id && chelovek(m, id).zh ? zhen : muzh);
export const reshaetStol = (card: DeckCard): boolean => cardDecider(card).kto === "seneschal";
export const giriText = (giri: Gira[]): string => giri.map((g) => `${g.chto} ${g.v > 0 ? "+" : "−"}${Math.abs(g.v).toFixed(1).replace(".", ",")}`).join(", ");
