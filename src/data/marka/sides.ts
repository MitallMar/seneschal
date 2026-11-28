// Стороны и слава марки — строки описи состояния 14 и 31 (задача И35; замысел — docs/design/svyazi.md, разделы 35 и 42, решено 28.11.2026).
// Сторона — группа, у которой одно доверие к Сенешалю, словом: косятся → терпят → ладят → заодно.
import { NEIGHBORS, type Force } from "../forces";
import type { DeckPlace } from "../deck";

export type Trust = "kosyatsya" | "terpyat" | "ladyat" | "zaodno";
export const TRUST_STEPS: { id: Trust; name: string }[] = [
  { id: "kosyatsya", name: "косятся" }, { id: "terpyat", name: "терпят" }, { id: "ladyat", name: "ладят" }, { id: "zaodno", name: "заодно" },
];
export type SideId = "nizhnyaya" | "verkhnyaya" | "sluzhilye" | "lesnye" | "zaimodavets" | "sosedi" | "khram" | "palata";
// start — доверие в первый день; null — стороны ещё нет (храм без жреца) или доверие ведёт шкала силы (палата: расположение «ждёт»).
// sila — сторона ещё и сила: её доверие — шкала расположения (sily.md, 3.1). izSosedey — желания и встречные требования берутся из NEIGHBORS, здесь не повторяются.
export interface SideDef {
  id: SideId; name: string; mesto?: DeckPlace;
  khochet: string[]; vstrechnye: string[];
  start: Trust | null; startNote?: string;
  kosyatsya?: string;
  sila?: Force["id"]; izSosedey?: true; kogda?: string;
}
const DEREVNYA_KHOCHET = ["тын и укрытие", "суд по правде", "семена в долг весной", "лёгкая служба"];
const DEREVNYA_VSTRECHNYE = ["руки в страду", "суд в её пользу", "сено в долг"];
export const SIDES: SideDef[] = [
  {
    id: "nizhnyaya", name: "нижняя деревня", mesto: "nizhnyaya", khochet: DEREVNYA_KHOCHET, vstrechnye: DEREVNYA_VSTRECHNYE, start: "ladyat",
    kosyatsya: "дворы уходят легче; руки на работы — вполсилы",
  },
  {
    id: "verkhnyaya", name: "верхняя деревня", mesto: "verkhnyaya", khochet: [...DEREVNYA_KHOCHET, "жрец — колокол треснул"], vstrechnye: DEREVNYA_VSTRECHNYE, start: "terpyat",
    kosyatsya: "дворы уходят легче; руки на работы — вполсилы; ближе к кромке — уходят первыми",
  },
  {
    id: "sluzhilye", name: "служилые", mesto: "zamok", khochet: ["жалованье", "конь", "доля в головных"], vstrechnye: ["сено коням", "доля", "отпуск в страду"], start: "terpyat",
    kosyatsya: "служат без огонька: смотр под угрозой, дозор дырявый",
  },
  {
    id: "lesnye", name: "лесные", mesto: "kromka", khochet: ["железо, ткань, зерно в обмен на лесное добро"], vstrechnye: ["железо и соль вперёд"], start: "terpyat",
    kosyatsya: "не приходят менять; о тварях не говорят",
  },
  {
    id: "zaimodavets", name: "заимодавец", khochet: ["рост в срок", "мёд только по своей цене"], vstrechnye: ["мёд по его цене", "залог"], start: "terpyat",
    kosyatsya: "требует досрочно, скупает долги людей — рычаг Ратши (sily.md, 15.6)",
  },
  {
    id: "sosedi", name: "соседи по Талице", khochet: [], vstrechnye: [], start: "terpyat", startNote: "sily.md, 16", izSosedey: true,
    kosyatsya: "косят «под руку», сманивают поселенцев; жрец союза перестаёт ездить",
  },
  {
    id: "khram", name: "храм", mesto: "chasovnya", khochet: ["дров и человека", "храм в порядке"], vstrechnye: ["дрова", "человек при храме", "дом для жреца"], start: null,
    startNote: "пока нет жреца", kogda: "храм становится стороной, когда в марке есть жрец — свой или жрец союза, пока ездит к нам",
  },
  {
    id: "palata", name: "воевода и палата", khochet: ["смотр", "дорога и перевоз", "подать в срок"], vstrechnye: [], start: null, startNote: "это сила: расположение «ждёт» (sily.md, 14.3)",
    sila: "svetlost",
  },
];
export const sideDef = (id: SideId): SideDef => {
  const s = SIDES.find((x) => x.id === id);
  if (!s) throw new Error(`Нет стороны ${id}`);
  return s;
};
// Чего хочет сторона и что просит встречным: у соседей — из записи стороны в forces.ts.
export const sideWants = (id: SideId): string[] => (sideDef(id).izSosedey ? NEIGHBORS.khotyat : sideDef(id).khochet);
export const sideAsks = (id: SideId): string[] => (sideDef(id).izSosedey ? NEIGHBORS.vstrechnye : sideDef(id).vstrechnye);

// ---------- слава марки (42): четыре стороны славы, каждая от «худо» до «добро» ----------
export type FameId = "prinimayut" | "slovo" | "pravda" | "ukryto";
export interface FameDef { id: FameId; dobrym: string; khudym: string; dvigaet: string; kartochki?: string[] }
export const FAME: FameDef[] = [
  { id: "prinimayut", dobrym: "здесь принимают", khudym: "здесь не принимают", dvigaet: "приём пришлых, ссуда, отказ у околицы (161)", kartochki: ["u_okolitsy"] },
  { id: "slovo", dobrym: "Сенешаль слово держит", khudym: "слову его не верь", dvigaet: "жетоны на виду: закрыт или сорван; как поступил с должником (32.4)" },
  { id: "pravda", dobrym: "суд по правде", khudym: "суд неправый", dvigaet: "суд, наказания, навет, который ударил по невиновному" },
  { id: "ukryto", dobrym: "здесь от зверя прячут", khudym: "здесь зверь ходит, как дома", dvigaet: "укрытие деревень, набеги (43)" },
];
// Кого какая слава ведёт к околице (42; naselenie.md, 2.1): происхождение пришлых → стороны славы.
export const FAME_PRISHLYE: { origin: string; slava: FameId[]; text: string }[] = [
  { origin: "beglyy_s_zakata", slava: ["prinimayut"], text: "беглые идут туда, где принимают" },
  { origin: "vtoroy_syn", slava: ["slovo", "pravda"], text: "вторые сыновья — где слово держат и суд по правде" },
  { origin: "byvaly", slava: ["ukryto"], text: "бывалые — где зверь, а значит, работа" },
];
