// Люди нового ядра (задача И36): ленивая натура по зерну человека, человек вокруг заданного ядра, портрет и весы, родство и свойство.
// Замысел — docs/design/koncept-3.md, 8.4 (население и ленивая натура); docs/design/naselenie.md, 3.3 (родство у всех); docs/design/svyazi.md, 48.
// Натуру растит готовый генератор (src/sim/natura.ts), портрет считает src/sim/portrait.ts: здесь только то, как ядро их зовёт.
import type { BagTrait, Hold, NatureDef, PoleKey, Sign, SignVec, Want } from "../../data/types";
import { BAG, NATURES, SENESCHAL } from "../../data/natura";
import { BACKSTORY } from "../../data/backstory";
import { HIDDEN_ORIGINS } from "../../data/origins";
import { NATURA_HEALTH } from "../../data/health";
import { CHELYAD, REDKO_KROME, REDKO_U_SOVETA } from "../../data/marka/people";
import { START } from "../../data/marka/start";
import { BALANCE as B } from "../balance";
import { Rng } from "../rng";
import { clamp, round1 } from "../util";
import { bagTrait, businessStar, growPerson, growSeneschal, inConflict, originById, signsOf, type NaturaPerson } from "../natura";
import { portrait, traitVis, type Portrait } from "../portrait";
import { chelovek, helperOf, seatOf, vseLyudi, type Marka, type Person, type PersonId } from "./state";

// Сила полюса у человека: плюс — признак на этой стороне.
export const polyus = (signs: Record<Sign, number>, pole: PoleKey): number => signs[pole.slice(0, -1) as Sign] * (pole.endsWith("+") ? 1 : -1);
export const estCherta = (p: Person, id: string): boolean => !!p.natura?.traits.some((t) => t.id === id);
// Возраст на начало акта: по нему растёт натура — когда бы человека ни развернули, он выйдет тем же.
const vozrastNaStarte = (p: Person): number => Math.max(0, 1 - p.rodilsya);

// ---------- рост натуры ----------
const sumVec = (list: SignVec[]): SignVec => {
  const out: SignVec = {};
  for (const v of list) for (const [k, x] of Object.entries(v)) out[k as Sign] = (out[k as Sign] ?? 0) + x;
  return out;
};
const protiv = (nature: NatureDef, target: SignVec): boolean => Object.entries(target).some(([k, v]) => (nature.core[k as Sign] ?? 0) * v < 0);
const sovpalo = (nature: NatureDef, target: SignVec): number => Object.entries(target).filter(([k, v]) => (nature.core[k as Sign] ?? 0) * v > 0).length;
// Натура под ядро: не спорит с ядром ни одним признаком; из таких — те, у кого с ядром совпало больше всего признаков.
function naturaPodYadro(rng: Rng, target: SignVec): NatureDef {
  const mirnye = NATURES.filter((n) => !protiv(n, target)), pool = mirnye.length ? mirnye : NATURES;
  const best = Math.max(...pool.map((n) => sovpalo(n, target)));
  return rng.pick(pool.filter((n) => sovpalo(n, target) === best));
}
// Черты, с которыми человек зовётся не тем, кто он есть, — только пришлому без родни в марке и с простым происхождением на людях:
// иначе у «беглого под чужим именем» в соседней избе жили бы отец и мать.
// У человека с ядром не растут и черты, что тянут против полюса ядра: «ловчий не лжёт» не «научился хитрить».
const protivPolyusa = (t: BagTrait, k: PoleKey): boolean => (t.vec[k.slice(0, -1) as Sign] ?? 0) * (k.endsWith("+") ? 1 : -1) < 0;
// Кого движок готовит на место советника (И37б3, И37б4): сам советник, его помощник и гость скамейки — тот, кто ждёт места. Им черты из списка редких
// ложатся не всегда: иначе при сменах в совете частота вернулась бы к прежней. Ключник и его помощник от правила свободны (REDKO_KROME): скупая ключница —
// самое читаемое место для «про запасы сгущает». Остальные люди марки растут как прежде. Правило читается, когда человека разворачивают:
// кого ставят на место уже развёрнутым, того оно не меняет.
export const MESTA_GOSTYA = "места";
export function gotovyatVSovet(m: Marka, id: PersonId): boolean {
  const mesto = seatOf(m, id) ?? helperOf(m, id);
  return mesto ? !REDKO_KROME.includes(mesto.post) : m.gosti.some((g) => g.kto === id && g.chego === MESTA_GOSTYA);
}
// sovetnik — человека готовят на место советника: черты из списка редких ему ложатся не всегда. Жребий — по зерну человека: один на все попытки вырастить его вокруг ядра.
const redkoe = (p: Person): string[] => REDKO_U_SOVETA.filter((id) => !p.yadro?.cherty.includes(id) && !new Rng(`${p.zerno}/редкая черта/${id}`).chance(B.marka.redkoUSoveta));
function zapret(p: Person, sovetnik = false): string[] {
  const plain = ["derevnya", "chelyad"].includes(originById(p.origin).mera);
  const taynoe = HIDDEN_ORIGINS.filter((r) => !!p.otets || !!p.mat || !plain || r.real.includes(p.origin)).map((r) => r.trait);
  const protivYadra = BAG.filter((t) => p.yadro?.polyusa.some((k) => protivPolyusa(t, k))).map((t) => t.id);
  return [...taynoe, ...protivYadra, ...(sovetnik ? redkoe(p) : [])];
}
// Полюса ядра Сенешаля — главный признак каждой из трёх черт его ядра: прямота, порядок, любопытство.
export const yadroSeneshalya = (): PoleKey[] => SENESCHAL.core.map((id) => {
  const [sign, v] = Object.entries(bagTrait(id).vec).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))[0];
  return `${sign}${v > 0 ? "+" : "-"}` as PoleKey;
});
// Чего Сенешалю не растёт (srez.md, 12, ответ 6): пороков, тёмного прошлого и скрытых черт-тайн — они спорят с ядром и предысторией честного хозяина.
// Правило то же, что у совета, — «против ядра не растёт»; сверх него — скрытые черты и те, что дают лиху прикрытие. Слабости остаются: вспыльчив, горд, «Обжёгся на молоке».
export function zapretSeneshalya(): string[] {
  const polyusa = yadroSeneshalya();
  return BAG.filter((t) => !t.seneschal && (traitVis(t) === "skrytaya" || (t.likho ?? 0) > 0 || polyusa.some((k) => protivPolyusa(t, k)))).map((t) => t.id);
}
// Нажитое до игры — у взрослого по счёту генератора; у ребёнка его нет, у отрока — одно событие.
function predystoriya(rng: Rng, age: number) {
  if (age >= B.natura.adultAge) return undefined;
  return age < B.marka.rabotnikOt ? [] : rng.fork("отрочество").shuffle(BACKSTORY).slice(0, 1);
}
function vyrastit(rng: Rng, p: Person, nature: NatureDef, sovetnik = false): NaturaPerson {
  const age = vozrastNaStarte(p);
  return growPerson(rng, nature, { age, origin: p.origin, ban: zapret(p, sovetnik), backstory: predystoriya(rng, age) });
}
// Черты ядра встают первыми; то, что с ними не уживается или повторяет их, уходит.
function vstavit(n: NaturaPerson, ids: string[]): NaturaPerson {
  const core = ids.map(bagTrait).filter((t, i, all) => all.indexOf(t) === i);
  const gone = n.traits.filter((t) => core.includes(t) || core.some((c) => inConflict(c, t)));
  n.traits = [...core, ...n.traits.filter((t) => !gone.includes(t))];
  for (const t of gone) { delete n.from[t.id]; delete n.via[t.id]; }
  n.anchors = n.anchors.filter((id) => !gone.some((t) => t.id === id));
  if (gone.some((t) => t.id === n.far)) n.far = "";
  if (gone.some((t) => t.id === n.contra)) n.contra = "";
  n.signs = signsOf(n.nature, n.traits);
  n.star = businessStar(n.signs);
  return n;
}
// Человек вокруг ядра: натура под полюса и черты ядра, черты ядра — у него; попытки идут по зерну, пока все полюса ядра не станут заметными.
// Не вышло за marka.yadroPopytok попыток — берётся та, где слабейший полюс ядра сильнее всего.
function vokrugYadra(p: Person, sovetnik: boolean): NaturaPerson {
  const y = p.yadro!, target = sumVec([...y.polyusa.map((k): SignVec => ({ [k.slice(0, -1)]: k.endsWith("+") ? 1 : -1 })), ...y.cherty.map((id) => bagTrait(id).vec)]);
  let best: NaturaPerson | undefined, bestScore = -Infinity;
  for (let i = 0; i < B.marka.yadroPopytok; i++) {
    const rng = new Rng(`${p.zerno}/натура/${i}`);
    const n = vstavit(vyrastit(rng, p, naturaPodYadro(rng, target), sovetnik), y.cherty);
    const score = Math.min(B.natura.portrait.notable, ...y.polyusa.map((k) => polyus(n.signs, k)));
    if (score >= B.natura.portrait.notable) return n;
    if (score > bestScore) { best = n; bestScore = score; }
  }
  return best!;
}
// Сенешаль: ядро задано сюжетом — три черты его мешка; натуру, происхождение и две-три черты сверх ядра даёт генератор (koncept-3.md, 13.1).
// Пороки и тайны общего мешка ему не растут; генератор натур сам этого не делает — запрет называет новое ядро.
// Сверх запрета — черты, которых нет только на старте (START.seneschal.neNaStarte): «Пойман на лжи» спорит с предысторией — авторитет его от честности, —
// а в партии может прийти по делу: всплыла «ложь в отписке», раскрылась тайна (datChertu).
export function vyrastitSeneshalya(zerno: string): NaturaPerson {
  const target = sumVec(SENESCHAL.core.map((id) => bagTrait(id).vec));
  return growSeneschal(`${zerno}/натура`, naturaPodYadro(new Rng(`${zerno}/натура-выбор`), target), [...zapretSeneshalya(), ...START.seneschal.neNaStarte]);
}

// ---------- ленивая натура ----------
function blizostNaStarte(m: Marka, p: Person): number {
  if (p.sluzhba === "воспитанник") return B.marka.blizostVospitannik;
  if (seatOf(m, p.id)) return B.marka.blizostSovet;
  return p.gde === "zamok" && CHELYAD.some((c) => c.name === p.sluzhba) && !helperOf(m, p.id) ? B.marka.blizostChelyad : B.marka.blizostProchie;
}
// Развернуть человека: натура достраивается по его зерну и тому, что о нём известно с начала партии, — возрасту, происхождению, родне, ядру.
// Развёрнутому ставятся верность Сенешалю и близость к нему (строка описи 9) и пороки, что сказываются на здоровье.
export function razvernut(m: Marka, id: PersonId): NaturaPerson {
  const p = chelovek(m, id);
  if (p.natura) return p.natura;
  if (id === m.seneschal.kto) p.natura = vyrastitSeneshalya(p.zerno);
  else if (p.yadro) p.natura = vokrugYadra(p, gotovyatVSovet(m, id));
  else {
    const rng = new Rng(`${p.zerno}/натура`);
    p.natura = vyrastit(rng, p, rng.pick(NATURES), gotovyatVSovet(m, id));
  }
  if (id !== m.seneschal.kto) {
    const por = portrait(p.natura);
    p.vernost = round1(clamp(B.marka.vernostStart + por.holds.vernost + (p.origin === "zamkovy_sirota" ? B.marka.vernostSirota : 0), 0, 10));
    p.blizost = blizostNaStarte(m, p);
  }
  p.zdorovye.vices = p.natura.traits.map((t) => t.id).filter((x) => NATURA_HEALTH[x]);
  return p.natura;
}
export const razvyornut = (p: Person): boolean => !!p.natura;
export const portretOf = (m: Marka, id: PersonId): Portrait => portrait(razvernut(m, id));
// Дать человеку черту мешка поверх натуры: сценарием старта или событием. Признаки пересчитываются.
export function datChertu(m: Marka, id: PersonId, trait: string): BagTrait {
  const n = razvernut(m, id), t = bagTrait(trait);
  if (!n.traits.includes(t)) { n.traits.push(t); n.signs = signsOf(n.nature, n.traits); n.star = businessStar(n.signs); }
  return t;
}
// Снять черту: развязка нити забирает её («Остепенился» — уходит «Чарка»). Признаки пересчитываются.
export function snyatChertu(m: Marka, id: PersonId, trait: string): void {
  const n = razvernut(m, id);
  if (!n.traits.some((t) => t.id === trait)) return;
  n.traits = n.traits.filter((t) => t.id !== trait); n.signs = signsOf(n.nature, n.traits); n.star = businessStar(n.signs);
}
// Весы человека сейчас: желания и удержки портрета с поправками весов, у которых срок не вышел (строка описи 8).
export function vesy(m: Marka, id: PersonId): { wants: Record<Want, number>; holds: Record<Hold, number> } {
  const por = portretOf(m, id), wants = { ...por.wants }, holds = { ...por.holds };
  for (const x of m.popravki) {
    if (x.u !== id) continue;
    if (x.chto in wants) wants[x.chto as Want] += x.v;
    else holds[x.chto as Hold] += x.v;
  }
  return { wants, holds };
}

// ---------- родство: родители и супруг записаны у каждого, остальное выводится ----------
export type Rodstvo = "suprug" | "roditel" | "ditya" | "brat" | "ded" | "vnuk" | "svoystvo";
export const RODSTVO_NAMES: Record<Rodstvo, string> = {
  suprug: "супруги", roditel: "родитель", ditya: "дитя", brat: "брат или сестра", ded: "дед или бабка", vnuk: "внук или внучка", svoystvo: "свойство",
};
const roditeli = (p: Person): PersonId[] => [p.otets, p.mat].filter((x): x is PersonId => !!x);
export const deti = (m: Marka, id: PersonId): Person[] => vseLyudi(m).filter((x) => x.otets === id || x.mat === id);
// Кровное родство a к b: «родитель» — a родитель b.
function krov(m: Marka, a: Person, b: Person): Rodstvo | null {
  if (roditeli(b).includes(a.id)) return "roditel";
  if (roditeli(a).includes(b.id)) return "ditya";
  if (roditeli(a).some((x) => roditeli(b).includes(x))) return "brat";
  if (roditeli(b).some((x) => roditeli(chelovek(m, x)).includes(a.id))) return "ded";
  if (roditeli(a).some((x) => roditeli(chelovek(m, x)).includes(b.id))) return "vnuk";
  return null;
}
// Родство a к b: супруги, кровное или свойство — кровная родня супруга и супруги кровной родни.
export function rodstvo(m: Marka, aId: PersonId, bId: PersonId): Rodstvo | null {
  if (aId === bId) return null;
  const a = chelovek(m, aId), b = chelovek(m, bId);
  if (a.suprug === bId) return "suprug";
  const k = krov(m, a, b);
  if (k) return k;
  const cherezSupruga = (x: Person, y: Person) => !!x.suprug && !!krov(m, chelovek(m, x.suprug), y);
  return cherezSupruga(a, b) || cherezSupruga(b, a) ? "svoystvo" : null;
}
export const rodnya = (m: Marka, id: PersonId): { kto: PersonId; kak: Rodstvo }[] =>
  vseLyudi(m).flatMap((x) => { const kak = rodstvo(m, id, x.id); return kak ? [{ kto: x.id, kak }] : []; });
// Свойство между дворами: пары дворов, где у людей есть родство. Считается по родителям и супругам, без перебора всех пар.
export function rodnyaDvorov(m: Marka): { a: string; b: string; kto: [PersonId, PersonId] }[] {
  const out = new Map<string, { a: string; b: string; kto: [PersonId, PersonId] }>();
  const link = (x: Person, y: Person) => {
    if (!x.dvor || !y.dvor || x.dvor === y.dvor) return;
    const [a, b] = x.dvor < y.dvor ? [x, y] : [y, x], key = `${a.dvor}|${b.dvor}`;
    if (!out.has(key)) out.set(key, { a: a.dvor!, b: b.dvor!, kto: [a.id, b.id] });
  };
  const all = vseLyudi(m), poRoditelyu = new Map<PersonId, Person[]>();
  for (const p of all) for (const r of roditeli(p)) poRoditelyu.set(r, [...(poRoditelyu.get(r) ?? []), p]);
  for (const p of all) for (const r of roditeli(p)) link(p, chelovek(m, r));
  for (const kids of poRoditelyu.values()) for (const x of kids) for (const y of kids) if (x.id < y.id) link(x, y);
  return [...out.values()];
}
