// Сборщик событий (задача И37а; замысел — docs/design/svyazi.md, раздел 8): шаг часов «созревает» — какие события лягут на отрезок.
// Источники пока два: карточки колоды и события без карточки (отложенные исходы — outcome.ts). Шаги нитей, ходы сил, давления и назначенное придут с И37г:
// карточку хода силы и опоры сборщик не тянет — её ведёт ход месяца силы. Карточка ложится, если прошла три сита: повод, роли, ритм; из прошедших тянется по весу.
import type { DeckCard, DeckPlace, Outside } from "../../data/deck";
import { DECK, cardById } from "../../data/deck";
import { flatConds, type Cond, type CondRod } from "../../data/conditions";
import { threadDef } from "../../data/threads";
import type { ThreadId } from "../../data/types";
import { BALANCE as B } from "../balance";
import type { Rng } from "../rng";
import { schyotKogda, type Kogda, type Marka, type PersonId, type Ref } from "./state";
import { poraSeychas } from "./derive";
import { sprosit } from "./ask";
import { vybrat } from "./gen";
import { postavit, type Postanovka } from "./cast";
import { reshaetStol, type Sobytie } from "./events";

// Где Сенешаль на этой декаде: места владения дела и то, что за пределами марки.
export interface GdeSeneshal { mesta: DeckPlace[]; vne: Outside[]; delo: string }

// ---------- что сборщик знает о карточке без состояния ----------
// Карточки, которые тянет сборщик: события, предание и весть; эпизод дела — только в своём деле (6.8). Ход силы и опора — не его источник.
const izKolody = (c: DeckCard): boolean => c.kind === "sobytie" || c.kind === "epizod" || c.kind === "predanie" || c.kind === "vest";
// Доброе — карточка доброй нити (niti.md, 1.11): её ступень или карточка, чей повод прямо, не развилкой «или», называет добрую нить. Другого знака у карточек в данных нет.
const dobrayaNit = (nit: ThreadId): boolean => threadDef(nit).sign === "dobraya";
export const dobraya = (c: DeckCard): boolean =>
  (c.thread ? dobrayaNit(c.thread.nit) : c.usl.some((x) => !("ili" in x) && x.rod === "nit" && !!x.nit && dobrayaNit(x.nit)));
// Рядом с целью игрока — условием испытания или жетоном: исход двигает дворы или жетон, повод спрашивает о жетоне, испытании или дворе.
const TSEL_RODY: CondRod[] = ["zheton", "ispytanie", "dvor"];
export const uTseli = (c: DeckCard): boolean =>
  flatConds(c.usl).some((x) => TSEL_RODY.includes(x.rod)) || c.variants.some((v) => !!v.outcome.dvory || !!v.outcome.zheton || !!v.outcome.zhetonHod);
// Условия, ответ на которые не зависит от людей на ролях: по ним карточка отсеивается раньше, чем на неё ищут людей.
const BEZ_LYUDEY: Partial<Record<CondRod, string[]>> = {
  vremya: ["mesyatsy", "god", "chasto", "strada"], likho: ["stupen", "gnezdo"], sila: ["stupen", "svedenie", "vskrylos", "khod", "dolg"],
  sosed: ["beda", "pustye_khutora", "sezd", "spor", "prosba"], ispytanie: ["uslovie"], zheton: ["lezhit", "srok_blizko", "sorvan"],
  khozyaystvo: ["khleb", "seno", "nuzhda_pered_podatyu", "nedostacha", "dobro", "dolgi", "urozhay"], mir: ["beda", "vest", "pogoda", "ukaz"], seneschal: ["tayna", "slovo"],
};
const bezLyudey = (c: Cond): boolean => !c.rol && !c.k && !!BEZ_LYUDEY[c.rod]?.includes(c.chto);
const mesyatsevS = (m: Marka, k: Kogda): number => Math.floor((schyotKogda(m.vremya) - schyotKogda(k)) / 9);

// ---------- сито времени и повторов ----------
// «Когда» (8.6): срок — карточка привязана к дорожке года и вне её не бывает; сезон — обычно тогда, но повод сильнее: нить или строка «дальше» зовут её в любой месяц.
// Условие «выпадает и в эти месяцы» расширяет «когда». vneSezona — карточка пойдёт вне сезона: условие месяцев при постановке не читается.
function poVremeni(m: Marka, c: DeckCard, pozvana: boolean): { da: boolean; vneSezona: boolean } {
  const pora = poraSeychas(m), mes = flatConds(c.usl).find((x) => x.rod === "vremya" && x.chto === "mesyatsy")?.mesyatsy;
  if (c.when === "lyuboy" || c.when === pora || mes?.includes(pora) || mes?.includes("lyuboy")) return { da: true, vneSezona: false };
  const silnee = c.kogda === "sezon" && (pozvana || !!c.thread);
  return { da: silnee, vneSezona: silnee };
}
// Повтор (8.5): с другими людьми карточка — не раньше срока повтора; карточка-ступень нити повторяется по своей нити — её держит только правило «с теми же людьми».
function ranoPovtoryat(m: Marka, c: DeckCard): boolean {
  const poslednee = m.ritm.vypadalo[c.id]?.at(-1);
  return !!poslednee && !c.thread && mesyatsevS(m, poslednee.kogda) < B.marka.povtorMesyatsev;
}
// Кандидат: карточка, которой сейчас может прийти время. pozvana — запись, чья строка «дальше» её позвала.
interface Kandidat { card: DeckCard; pozvana?: { s: Ref; roli: Record<string, PersonId[]> }; vneSezona: boolean }
function kandidaty(m: Marka, gde: GdeSeneshal): Kandidat[] {
  const out: Kandidat[] = [];
  for (const card of DECK) {
    if (!izKolody(card) || !card.variants.length) continue;
    if (card.kind === "epizod" && card.delo !== gde.delo) continue;
    if (card.outside && !gde.vne.includes(card.outside)) continue;
    const zov = m.ritm.zhdut.find((z) => z.card === card.id), vremya = poVremeni(m, card, !!zov);
    if (!vremya.da || ranoPovtoryat(m, card)) continue;
    const proverit = flatConds(card.usl.filter((x) => !("ili" in x))).filter((x) => bezLyudey(x) && !(vremya.vneSezona && x.chto === "mesyatsy"));
    if (!proverit.every((x) => sprosit(m, x, { card: card.id }))) continue;
    out.push({ card, vneSezona: vremya.vneSezona, ...(zov ? { pozvana: { s: zov.s, roli: zov.roli } } : {}) });
  }
  return out;
}

// ---------- вес (8.2) ----------
// Вес выше: у события рядом с целью игрока; у темы, которая давно не выпадала; у доброго, пока доброго среди видимого меньше трети; у карточки, которую позвала строка «дальше».
// Свой вес карточки («чаще — реже» по условию) — её поле ves.
function ves(m: Marka, k: Kandidat): { v: number; pochemu: string[] } {
  const M = B.marka, c = k.card, pochemu: string[] = [];
  let v = 1;
  const mnozh = (x: number, slovo: string) => { if (x !== 1) { v *= x; pochemu.push(`${slovo} ×${x.toFixed(2).replace(/\.?0+$/, "").replace(".", ",")}`); } };
  if (uTseli(c)) mnozh(M.vesTsel, "рядом с целью");
  const tema = m.ritm.temy[c.theme], tishina = Math.min(M.vesDavnoMesyatsev, tema ? mesyatsevS(m, tema) : M.vesDavnoMesyatsev);
  mnozh(1 + M.vesDavno * tishina, "тема давно не выпадала");
  const r = m.ritm.mesyats;
  if (dobraya(c) && r.dobrykh < M.dobroeDolya * Math.max(1, r.vidimykh)) mnozh(M.vesDobroe, "доброго мало");
  if (k.pozvana) mnozh(M.vesDalshe, "позвала строка «дальше»");
  for (const x of c.ves ?? []) if (sprosit(m, x.esli, { card: c.id })) mnozh(Math.max(0, 1 + x.v * M.vesKartochki), "вес карточки");
  return { v, pochemu };
}

// ---------- созревает ----------
export interface Sbor { sobytiya: Sobytie[]; zametki: string[] }
// Положить события на отрезок. Первый проход — марка: от sobytiyOt до sobytiyDo событий где угодно. Второй — окно: если там, где Сенешаль, дел стола
// созрело меньше, чем окно старается собрать, сборщик добирает их из дел стола на его месте. Тихий месяц — бюджет вдвое меньше.
// schyot — счётчик событий месяца: номер события — для текста и файла выборов.
export function sozrevaet(m: Marka, rng: Rng, gde: GdeSeneshal, schyot: { n: number }, vOkne: (ev: Sobytie) => boolean): Sbor {
  const M = B.marka, tikho = m.ritm.tikhiy ? M.tikhiyByudzhet : 1, zametki: string[] = [], sobytiya: Sobytie[] = [];
  let pool = kandidaty(m, gde);
  const vsego = pool.length;
  let neSoshlos = 0;
  const tyanut = (skolko: number, tolko: (k: Kandidat) => boolean, kuda: Postanovka, okno: boolean) => {
    let polozheno = 0;
    while (polozheno < skolko) {
      const godnye = pool.filter(tolko).map((k) => ({ k, ves: ves(m, k) }));
      const vybor = vybrat(rng, godnye, (x) => x.ves.v);
      if (!vybor) break;
      pool = pool.filter((k) => k !== vybor.k);
      const r = postavit(m, vybor.k.card, rng, schyot.n + 1, {
        ...kuda, ...(vybor.k.pozvana ? { roli: vybor.k.pozvana.roli, pozvana: vybor.k.pozvana.s } : {}), bezMesyatsev: vybor.k.vneSezona,
      });
      if ("net" in r) { neSoshlos++; continue; }
      const ev = r.ev;
      ev.n = ++schyot.n; ev.ves = vybor.ves;
      if (okno) ev.okno = true;
      polozhit(m, ev);
      sobytiya.push(ev);
      polozheno++;
    }
    return polozheno;
  };
  const marka = Math.round(rng.int(M.sobytiyOt, Math.max(M.sobytiyOt, M.sobytiyDo)) * tikho);
  tyanut(marka, () => true, { vne: gde.vne }, false);
  const tsel = Math.round(rng.int(M.oknoOt, Math.max(M.oknoOt, M.oknoDo)) * tikho), uzhe = sobytiya.filter(vOkne).length;
  const dobrano = tsel > uzhe ? tyanut(tsel - uzhe, (k) => reshaetStol(k.card) || k.card.level === "peresechenie", { mesta: gde.mesta, vne: gde.vne }, true) : 0;
  zametki.push(`сборщик: по времени и повторам прошло ${vsego} карточек; на отрезок легло ${sobytiya.length} (марка — ${sobytiya.length - dobrano}, добрано под окно — ${dobrano}); не сошлись люди или повод у ${neSoshlos}`);
  return { sobytiya, zametki };
}
// Счётчик ритма: карточка выпала — когда, с кем в главной роли, какая тема; зов строки «дальше» погашен.
function polozhit(m: Marka, ev: Sobytie): void {
  const r = m.ritm, kogda = { ...m.vremya };
  (r.vypadalo[ev.card.id] ??= []).push({ kogda, ...(ev.glavnyy ? { kto: ev.glavnyy } : {}) });
  r.temy[ev.card.theme] = kogda;
  if (ev.glavnyy) { r.shagal[ev.glavnyy] = kogda; r.glavnye[ev.glavnyy] = (r.glavnye[ev.glavnyy] ?? 0) + 1; }
  r.zhdut = r.zhdut.filter((z) => z.card !== ev.card.id);
}
// Строка «дальше» зовёт карточку: она ждёт своего повода, вес у неё выше обычного (10.3). Ход силы и опору зовёт только сила — их сборщик не ждёт.
export function pozvat(m: Marka, card: string, s: Ref, roli: Record<string, PersonId[]>): void {
  const c = cardById(card);
  if (!izKolody(c) || m.ritm.zhdut.some((z) => z.card === card)) return;
  // люди зовущей карточки идут на те же слоты позванной, если такие слоты у неё есть
  const svoi = Object.fromEntries(Object.entries(roli).filter(([slot]) => c.who.some((w) => w.slot === slot)));
  m.ritm.zhdut.push({ card, s, roli: svoi });
}
