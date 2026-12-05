// Сборщик событий (задача И37а; замысел — docs/design/svyazi.md, раздел 8): шаг часов «созревает» — какие события лягут на отрезок.
// Источники пока два: карточки колоды и события без карточки (отложенные исходы — outcome.ts). Шаги нитей, ходы сил, давления и назначенное придут с И37г:
// карточку хода силы и опоры сборщик не тянет — её ведёт ход месяца силы. Карточка ложится, если прошла три сита: повод, роли, ритм; из прошедших тянется по весу.
import type { DeckCard, DeckPlace, Outside } from "../../data/deck";
import { DECK, cardById } from "../../data/deck";
import { flatConds, type Cond, type CondRod } from "../../data/conditions";
import { threadDef } from "../../data/threads";
import { samNaMeste, znakKartochki } from "../../data/marka/razmetka";
import { izSledov } from "../../data/marka/znanie";
import { VOLNA_KARTOCHKA } from "../../data/marka/davleniya";
import { PROSIT_KARTOCHKA } from "../../data/marka/niti";
import { SENO_KARTOCHKA, SENO_SLUZHILYM } from "../../data/marka/potoki";
import { BALANCE as B } from "../balance";
import { Rng } from "../rng";
import { OTREZKOV, schyotKogda, type Kogda, type Marka, type PersonId, type Ref } from "./state";
import { poraSeychas } from "./derive";
import { sprosit } from "./ask";
import { vybrat } from "./gen";
import { postavit, type Postanovka } from "./cast";
import { reshaetStol, type Sobytie } from "./events";

// Где Сенешаль на этой декаде: места владения дела и то, что за пределами марки.
export interface GdeSeneshal { mesta: DeckPlace[]; vne: Outside[]; delo: string }

// ---------- что сборщик знает о карточке без состояния ----------
// Карточки, которые тянет сборщик: события, предание и весть; эпизод дела — только в своём деле (6.8). Ход силы и опора — не его источник.
// «Свои уши» и «По следу» кладёт слой знания: след, лежащий у своего человека, и пометка «проверить» сами становятся эпизодом окна (И37б).
// «У околицы» кладёт слой дворов — по семье волны пришлых на эпизод (И37г2).
// 161 «У околицы» кладёт слой дворов, 144 «Просит» — шаг нитей (И37г3), 178 «Сена до травы не хватит» — слой хозяйства (И37е): сборщик их не тянет.
// 63 «Сена служилым не дам» выходит следом за 178 — её тоже кладёт слой хозяйства (И37ж).
const SLOI: string[] = [VOLNA_KARTOCHKA, PROSIT_KARTOCHKA, SENO_KARTOCHKA, SENO_SLUZHILYM];
export const izKolody = (c: DeckCard): boolean =>
  (c.kind === "sobytie" || c.kind === "epizod" || c.kind === "predanie" || c.kind === "vest") && !izSledov(c.id) && !SLOI.includes(c.id);
// Спор на собрании совета (22.2): карточка-пересечение, чьё место — собрание. В декадах сборщик её не тянет: её собирает проход собрания (sobratSpory).
export const naSobranii = (c: DeckCard): boolean => c.level === "peresechenie" && c.whereNote === "собрание совета";
// Доброе — по знаку карточки (src/data/marka/razmetka.ts): завязка — радость, удача, помощь, свадьба, находка, гость с добром.
export const dobraya = (c: DeckCard): boolean => znakKartochki(c) === "dobroe";
// Рядом с целью игрока — условием испытания или жетоном: исход двигает дворы или жетон, повод спрашивает о жетоне, испытании или дворе.
const TSEL_RODY: CondRod[] = ["zheton", "ispytanie", "dvor"];
export const uTseli = (c: DeckCard): boolean =>
  flatConds(c.usl).some((x) => TSEL_RODY.includes(x.rod)) || c.variants.some((v) => !!v.outcome.dvory || !!v.outcome.zheton || !!v.outcome.zhetonHod || !!v.outcome.kon);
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
// Повтор (8.5): с другими людьми карточка — не раньше срока повтора. Карточка-ступень нити годового запрета не знает, когда её тянет нить: у кого-то в марке
// нить идёт на ступени карточки, а сам он в этой карточке ещё не был, — тогда карточка ложится только с ним в главной роли. Карточка-ступень, что легла по поводу
// первого дня и сама открыла нить (И39), — обычная: срок повтора действует, и открытая ею нить карточку снова не зовёт.
export const vypadalaVMesyatse = (m: Marka, card: string): boolean => (m.ritm.vypadalo[card] ?? []).some((x) => x.kogda.god === m.vremya.god && x.kogda.mesyats === m.vremya.mesyats);
const nedavno = (m: Marka, c: DeckCard): boolean => {
  const poslednee = m.ritm.vypadalo[c.id]?.at(-1);
  return !!poslednee && mesyatsevS(m, poslednee.kogda) < B.marka.povtorMesyatsev;
};
function khozyaevaNiti(m: Marka, c: DeckCard): PersonId[] {
  const t = c.thread, step = t?.step?.toLowerCase(), byli = m.ritm.vypadalo[c.id] ?? [];
  if (!t) return [];
  return m.niti.filter((n) => n.nit === t.nit && n.idyot && !byli.some((x) => x.kto === n.u) && (!step || !!threadDef(n.nit).steps[n.stupen]?.name.toLowerCase().startsWith(step))).map((n) => n.u);
}
// «По случаю» в поводе карточки — жребий (И39б; ответ автора на вопрос И39а, 1): случай выпадает с шансом marka.sluchayShans, один на все такие карточки.
// Бросается раз в месяц на карточку — побочным рядом от семени, месяца и карточки: сборщик зовётся на каждый отрезок, и жребий на каждую попытку
// умножил бы шанс за месяц; основной ряд сборщика жребий не сдвигает. «По случаю» внутри группы «или» и в отложенных исходах — не жребий сборщика.
export const poSluchayu = (c: DeckCard): boolean => c.usl.some((x) => !("ili" in x) && x.rod === "mir" && x.chto === "sluchay" && !x.net);
// Свой жребий карточки (И37в3; ответ автора на вопрос И37в2, 3): беда, что случается каждый раз, становится расписанием — у такой карточки своя ручка шанса.
const SVOY_ZHREBIY: Record<string, "konZakhromal"> = { kon_zakhromal: "konZakhromal" };
export const sluchayVypal = (m: Marka, c: DeckCard): boolean => {
  const svoy = SVOY_ZHREBIY[c.id];
  return (!poSluchayu(c) && !svoy) || new Rng(`${m.semya}/случай/${m.vremya.god}.${m.vremya.mesyats}/${c.id}`).chance(svoy ? B.marka[svoy] : B.marka.sluchayShans);
};
// Кандидат: карточка, которой сейчас может прийти время. pozvana — запись, чья строка «дальше» её позвала.
// tolko — карточку в срок повтора тянет нить: главная роль — только её хозяин.
interface Kandidat { card: DeckCard; pozvana?: { s: Ref; roli: Record<string, PersonId[]> }; vneSezona: boolean; tolko?: PersonId[] }
function kandidaty(m: Marka, gde: GdeSeneshal, sobranie = false): Kandidat[] {
  const out: Kandidat[] = [];
  for (const card of DECK) {
    if (!izKolody(card) || !card.variants.length || naSobranii(card) !== sobranie) continue;
    if (card.kind === "epizod" && card.delo !== gde.delo) continue;
    if (card.outside && !gde.vne.includes(card.outside)) continue;
    // конь хромает в дороге к смотру, а в последний отрезок Сенешаль уже перед воеводой: у одного смотра — один исход (ответ автора по сверке И37д, 3)
    if (card.id === "kon_zakhromal" && gde.delo === "smotr_po_ledokhodu" && m.vremya.otrezok === OTREZKOV) continue;
    // одна карточка — не больше раза за месяц, с кем бы ни была (И37е): нить, что тянет карточку в срок повтора, ждёт следующего месяца
    if (vypadalaVMesyatse(m, card.id)) continue;
    const zov = m.ritm.zhdut.find((z) => z.card === card.id), vremya = poVremeni(m, card, !!zov);
    const tolko = nedavno(m, card) ? khozyaevaNiti(m, card) : undefined;
    if (!vremya.da || (tolko && !tolko.length) || !sluchayVypal(m, card)) continue;
    const proverit = flatConds(card.usl.filter((x) => !("ili" in x))).filter((x) => bezLyudey(x) && !(vremya.vneSezona && x.chto === "mesyatsy"));
    if (!proverit.every((x) => sprosit(m, x, { card: card.id }))) continue;
    out.push({ card, vneSezona: vremya.vneSezona, ...(zov ? { pozvana: { s: zov.s, roli: zov.roli } } : {}), ...(tolko ? { tolko } : {}) });
  }
  return out;
}

// ---------- вес (8.2) ----------
// Вес выше: у события рядом с целью игрока; у темы, которая давно не выпадала; у доброго, пока доброго среди видимого меньше трети; у карточки, которую позвала строка «дальше».
// Свой вес карточки («чаще — реже» по условию) — её поле ves; строка без условия действует всегда: находка и весть — «реже».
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
  for (const x of c.ves ?? []) if (!x.esli || sprosit(m, x.esli, { card: c.id })) mnozh(Math.max(0, 1 + x.v * M.vesKartochki), "вес карточки");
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
      // карточка, где Сенешаль сам слушает или сидит с людьми, встаёт только там, где он (И37е)
      const r = postavit(m, vybor.k.card, rng, schyot.n + 1, {
        ...kuda, ...(samNaMeste(vybor.k.card) ? { mesta: gde.mesta } : {}), ...(vybor.k.pozvana ? { roli: vybor.k.pozvana.roli, pozvana: vybor.k.pozvana.s } : {}), bezMesyatsev: vybor.k.vneSezona, ...(vybor.k.tolko ? { tolko: vybor.k.tolko } : {}),
      });
      if ("net" in r) { neSoshlos++; continue; }
      const ev = r.ev;
      ev.n = ++schyot.n; ev.ves = vybor.ves;
      if (okno) ev.okno = true;
      uchest(m, ev);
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
// Проход собрания (22.2): споры, чьё место — собрание совета. Те же три сита, что у декады; кладётся не больше skolko. Люди — на своих ролях в замке.
export function sobratSpory(m: Marka, rng: Rng, schyot: { n: number }, skolko: number): Sobytie[] {
  const out: Sobytie[] = [];
  for (const k of kandidaty(m, { mesta: ["zamok"], vne: [], delo: "sobranie" }, true)) {
    if (out.length >= skolko) break;
    const r = postavit(m, k.card, rng, schyot.n + 1, { mesta: ["zamok"], ...(k.pozvana ? { roli: k.pozvana.roli, pozvana: k.pozvana.s } : {}), bezMesyatsev: k.vneSezona, ...(k.tolko ? { tolko: k.tolko } : {}) });
    if ("net" in r) continue;
    r.ev.n = ++schyot.n; r.ev.ves = ves(m, k);
    uchest(m, r.ev);
    out.push(r.ev);
  }
  return out;
}

// Счётчик ритма: карточка выпала — когда, с кем в главной роли, какая тема; зов строки «дальше» погашен. Так же учитывается эпизод, который положил слой знания.
export function uchest(m: Marka, ev: Sobytie): void {
  const r = m.ritm, kogda = { ...m.vremya };
  (r.vypadalo[ev.card.id] ??= []).push({ kogda, ...(ev.glavnyy ? { kto: ev.glavnyy } : {}) });
  r.temy[ev.card.theme] = kogda;
  if (ev.glavnyy) { r.shagal[ev.glavnyy] = kogda; r.glavnye[ev.glavnyy] = (r.glavnye[ev.glavnyy] ?? 0) + 1; }
  r.zhdut = r.zhdut.filter((z) => z.card !== ev.card.id);
}
// Карточка легла на отрезок, но её не было: Сенешаль сам в ней слушает или сидит с людьми, а в окно она не поместилась (И37е). Счёт выпадений её не помнит — случай придёт в другой раз.
export function neVypala(m: Marka, ev: Sobytie): void {
  const r = m.ritm, byli = r.vypadalo[ev.card.id];
  if (byli?.length) { byli.pop(); if (!byli.length) delete r.vypadalo[ev.card.id]; }
  if (ev.glavnyy && r.glavnye[ev.glavnyy]) { r.glavnye[ev.glavnyy]--; if (!r.glavnye[ev.glavnyy]) delete r.glavnye[ev.glavnyy]; }
}
// Строка «дальше» зовёт карточку: она ждёт своего повода, вес у неё выше обычного (10.3). Ход силы и опору зовёт только сила — их сборщик не ждёт.
export function pozvat(m: Marka, card: string, s: Ref, roli: Record<string, PersonId[]>): void {
  const c = cardById(card);
  if (!izKolody(c) || m.ritm.zhdut.some((z) => z.card === card)) return;
  // люди зовущей карточки идут на те же слоты позванной, если такие слоты у неё есть
  const svoi = Object.fromEntries(Object.entries(roli).filter(([slot]) => c.who.some((w) => w.slot === slot)));
  m.ritm.zhdut.push({ card, s, roli: svoi });
}
