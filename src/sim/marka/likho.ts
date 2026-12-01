// Лихо — строка описи 16, упрощённо (задача И37г2; замысел — docs/design/likho.md; srez.md, раздел 4 и раздел 39): давление изнутри и с дорог.
// Одна шкала на марку: тихо → шалят → воруют → лихие люди. На стыке месяцев чаши сверяются — что растит и что сбивает (likho.md, 3) — и месяц двигает
// мелкий счёт под ступенью в сторону тяжёлой; тот же счёт двигают исходы карточек. Рука Сенешаля (likho.md, 7) — вольница, тихо, строгость, твёрдая — лежит
// на чашах и на следах. Корчма без присмотра — гнездо (ответ автора на вопрос И37г1, 5). Лихо — скрытая сила: его записи скрыты, игрок видит следы
// и слово десятника в докладе. Гнёзда и лица подробно, вербовка, облава и «Доля» — позже (srez.md, 4). Числа — ручки раздела marka.
import type { DeckPlace } from "../../data/deck";
import { CHANNEL_YASNOST } from "../../data/deck";
import type { Bias } from "../../data/types";
import { STATE_WORDS } from "../../data/conditions";
import { EAR_POSTS } from "../../data/marka/ramka";
import { MESTA_ISPYTANIYA, WORKS } from "../../data/marka/places";
import {
  GNEZDO_MESTO, LIKHO_BYOT, LIKHO_RASTIT, LIKHO_SBIVAET, LIKHO_SLEDY, RUKA_SLOVA, SLAVA_POVODY, type LikhoRastit, type LikhoSbivaet, type Sila,
} from "../../data/marka/davleniya";
import { BALANCE as B } from "../balance";
import type { Rng } from "../rng";
import { portrait } from "../portrait";
import { clamp, round1 } from "../util";
import { DEKAD, MESYATSEV, OTREZKOV, chelovek, cherezMesyatsev, schyotKogda, seat, zdes, zhiv, type Marka, type PersonId, type Ref, type Ruka } from "./state";
import { bylo, zapis, zapisat } from "./journal";
import { estZhrets, poraSeychas, pustyeIzby, slovoDerevni, zapasSlovo } from "./derive";
import { pocherk } from "./dokhod";
import { NEDOSTAYOT_ZHALOVANYE, sdvinutStupen } from "./mesta";
import { METKA_GOLOD, VID_KHOZYAYSTVO } from "./khozyaystvo";
import { polozhit } from "./sledy";
import { slavaHod } from "./storony";
import { UDAR_PO_ISPYTANIYU } from "./znanie";

type Peremena = { stroka: number; text: string };
export const VID_LIKHO = "likho", VID_KRAZHA = "krazha", VID_RUKA = "ruka", VID_LIKHO_BYOT = "likho_byot", DELO_SUDA = "sud_i_skhod", VID_YADRO_DELA = "yadro_dela";
const KRAY = STATE_WORDS.likho.length - 1, VORUYUT = STATE_WORDS.likho.indexOf("воруют"), LIKHIE = STATE_WORDS.likho.indexOf("лихие люди");
export const likhoSlovo = (n: number): string => STATE_WORDS.likho[clamp(n, 0, KRAY)];
const SILA: Record<Sila, "likhoSlegka" | "likhoZametno" | "likhoSilno"> = { slegka: "likhoSlegka", zametno: "likhoZametno", silno: "likhoSilno" };
const ves = (sila: Sila): number => B.marka[SILA[sila]];
const mesyatsevPartii = (m: Marka): number => (m.vremya.god - 1) * MESYATSEV + m.vremya.mesyats - 1;

// ---------- счёт под ступенью ----------
// Сдвинуть счёт лиха на v шагов: дошёл до порога — ступень на шаг. Так лихо двигают и исходы карточек, и месяц. Возвращает слово новой ступени, если она сменилась.
export function dvinutLikho(m: Marka, v: number): string | null {
  const l = m.likho, bylo_ = l.stupen;
  l.ochki += v;
  if (Math.abs(l.ochki) >= B.marka.likhoPorog) { l.stupen = clamp(l.stupen + Math.sign(l.ochki), 0, KRAY); l.ochki = 0; }
  return l.stupen !== bylo_ ? likhoSlovo(l.stupen) : null;
}

// ---------- чаши: что растит и что сбивает (likho.md, 3) ----------
// Суд был недавно: дело «Суд и сход» за последние n месяцев.
export const sudByl = (m: Marka, mesyatsev: number): boolean => bylo(m, { vid: VID_YADRO_DELA, metka: DELO_SUDA, posle: cherezMesyatsev({ ...m.vremya, dekada: 1, otrezok: 1 }, -mesyatsev) });
// Порок с прикрытием у советника или помощника (likho.md, 5): поле «лихо» портрета; ради счёта людей не разворачивают.
const prikryvaet = (m: Marka, id: PersonId | null | undefined): boolean => { const n = id ? chelovek(m, id).natura : undefined; return !!n && zhiv(chelovek(m, id!)) && portrait(n).likho > 0; };
export interface Chasha<T> { id: T; name: string; v: number }
export interface ChashiLikha { rastit: Chasha<LikhoRastit>[]; sbivaet: Chasha<LikhoSbivaet>[] }
export function chashiLikha(m: Marka): ChashiLikha {
  const M = B.marka, pora = poraSeychas(m), ruka = m.likho.ruka, bezZhalovanya = m.mesta.zamok.nedostayot.includes(NEDOSTAYOT_ZHALOVANYE);
  const sovet = m.sovet.flatMap((s) => [s.kto, ...s.pomoshchniki]), porokov = Math.min(M.likhoPorokovDo, sovet.filter((id) => prikryvaet(m, id)).length);
  const golod = zapasSlovo(m, "khleb") === STATE_WORDS.zapas.indexOf("не хватит") || bylo(m, { vid: VID_KHOZYAYSTVO, metka: METKA_GOLOD, posle: cherezMesyatsev({ ...m.vremya, dekada: 1, otrezok: 1 }, -1) });
  const zhdut = m.gosti.some((g) => (g.rod === "volna" || g.rod === "prishlyy") && schyotKogda(m.vremya) - schyotKogda(g.s) >= DEKAD * OTREZKOV);
  const rastit: Record<LikhoRastit, number> = {
    golod: golod ? 1 : 0, bez_nadela: zhdut ? 1 : 0,
    suda_net: mesyatsevPartii(m) >= M.likhoSudMesyatsev && !sudByl(m, M.likhoSudMesyatsev) ? 1 : 0,
    korchma: m.likho.gnyozda.includes(GNEZDO_MESTO) ? 1 : 0, pustye: pustyeIzby(m).length ? 1 : 0, torg: pora === "torg" || pora === "sanny_put" ? 1 : 0,
    poroki: porokov, bez_zhalovanya: bezZhalovanya ? 1 : 0, volnitsa: ruka === "volnitsa" ? 1 : 0,
  };
  // стража: десятник на месте и служилые при нём; без жалованья, без огонька или у «косящихся» служилых — вполсилы; порочный десятник — ещё слабее (likho.md, 5)
  const desyatnik = seat(m, "desyatnik")?.kto, naMeste = !!desyatnik && zhiv(chelovek(m, desyatnik)) && !chelovek(m, desyatnik).slyogDo;
  const estStrazha = naMeste && zdes(m).some((p) => p.sluzhba === "служилый" && p.zdorovye.state === "ok");
  const vpolsily = bezZhalovanya || m.storony.sluzhilye === "kosyatsya" || pocherk(m, desyatnik).kak === "bez_ogonka";
  const strazha = estStrazha ? Math.max(0, (vpolsily ? ves("slegka") : ves("zametno")) - (prikryvaet(m, desyatnik) ? 1 : 0)) : 0;
  // суд без острога работает вполсилы: пойманного некуда посадить (likho.md, 3)
  const sud = sudByl(m, 1) ? (m.mesta.zamok.stupen === "krepko" ? ves("zametno") : ves("slegka")) : 0;
  const sbivaet: Record<LikhoSbivaet, number> = {
    strazha, sud, syty: slovoDerevni(m, "nizhnyaya") === 0 && slovoDerevni(m, "verkhnyaya") === 0 ? ves("slegka") : 0, khram: estZhrets(m) ? ves("slegka") : 0,
    strogost: ruka === "strogost" ? ves("slegka") : 0, tvyordaya: ruka === "tvyordaya" ? ves("zametno") : 0,
  };
  return {
    rastit: LIKHO_RASTIT.map((x) => ({ id: x.id, name: x.name, v: rastit[x.id] * ves(x.sila) })).filter((x) => x.v > 0),
    sbivaet: LIKHO_SBIVAET.map((x) => ({ id: x.id, name: x.name, v: sbivaet[x.id] })).filter((x) => x.v > 0),
  };
}
const summa = (list: { v: number }[]): number => list.reduce((a, x) => a + x.v, 0);
const chashaText = (list: Chasha<string>[]): string => list.map((x) => `${x.name} ${x.v}`).join(", ") || "ничего";

// ---------- гнездо (ответ автора на вопрос И37г1, 5) ----------
// Место под присмотром в прошлом месяце: Сенешаль был там делом или рядом служит свой человек.
function bylPrismotr(m: Marka, mesto: DeckPlace): boolean {
  const byl = m.zapisi.mesta[mesto];
  return (!!byl && schyotKogda(m.vremya) - schyotKogda(byl) <= DEKAD * OTREZKOV) || m.ushi.some((u) => EAR_POSTS.find((e) => e.id === u.gde)?.mesto === mesto);
}
// Корчма без присмотра marka.likhoGnezdoMesyatsev месяцев подряд — в ней гнездо; присмотр вернулся — гнездо уходит.
function gnezdo(m: Marka): string | null {
  const l = m.likho, mesto = m.mesta[GNEZDO_MESTO], bylo_ = l.gnyozda.includes(GNEZDO_MESTO);
  if (mesto.stupen === "brosheno" || bylPrismotr(m, GNEZDO_MESTO)) {
    delete l.bezPrismotra;
    if (!bylo_) return null;
    l.gnyozda = l.gnyozda.filter((x) => x !== GNEZDO_MESTO); delete mesto.gnezdo;
    return "гнездо ушло из корчмы: за ней смотрят";
  }
  l.bezPrismotra = (l.bezPrismotra ?? 0) + 1;
  if (bylo_ || l.bezPrismotra < B.marka.likhoGnezdoMesyatsev) return null;
  l.gnyozda.push(GNEZDO_MESTO); mesto.gnezdo = true;
  return "в корчме без присмотра завелось гнездо";
}

// ---------- стык месяцев: лихо пересчитывает ступень (4.1, пункт 5) ----------
// Одна скрытая запись: гнездо, чаши, шаг счёта, ступень; на ступени не ниже «шалят» — след, не ниже «воруют» — кража из кладовых и беда у перевоза.
// При твёрдой руке лихо копится скрыто (likho.md, 7): каждый месяц, когда есть чему расти, — в запас.
export function stykLikha(m: Marka, rng: Rng): Ref {
  const M = B.marka, l = m.likho, izm: Peremena[] = [], g = gnezdo(m);
  if (g) izm.push({ stroka: 16, text: g });
  const ch = chashiLikha(m), raznitsa = summa(ch.rastit) - summa(ch.sbivaet), pereves = Math.abs(raznitsa);
  // чаши почти равны — месяц счёт не двигает; перевес велик — двигает вдвое
  const shag = pereves < M.likhoRovno ? 0 : Math.sign(raznitsa) * M.likhoMesyats * (pereves >= M.likhoRazryv ? 2 : 1);
  if (l.ruka === "tvyordaya" && ch.rastit.length) l.zapas += 1;
  const stalo = shag ? dvinutLikho(m, shag) : null;
  izm.push({ stroka: 16, text: `растит: ${chashaText(ch.rastit)}; сбивает: ${chashaText(ch.sbivaet)}; счёт ${shag > 0 ? "+" : ""}${shag} — ${l.ochki} из ${M.likhoPorog}${l.zapas ? `; скрыто под твёрдой рукой — ${l.zapas}` : ""}` });
  if (stalo) izm.push({ stroka: 16, text: `лихо — «${stalo}»` });
  const n = zapisat(m, {
    chto: { rod: "bez_kartochki", vid: VID_LIKHO }, text: `лихо: «${likhoSlovo(l.stupen)}»${stalo ? " — ступень сменилась" : ""}`, reshal: { kto: "nikto" }, vidimost: "skryto",
    metki: ["лихо"], izmenilos: izm,
  });
  // лихо доросло до «воруют» — о суде Сенешаля говорят худо (42)
  if (stalo && l.stupen === VORUYUT && raznitsa > 0) izm.push({ stroka: 31, text: slavaHod(m, SLAVA_POVODY.voruyut.storona, SLAVA_POVODY.voruyut.v, SLAVA_POVODY.voruyut.slovo) });
  sledLikha(m, rng.fork("след"), n);
  if (l.stupen >= VORUYUT) { krazha(m, rng.fork("кража"), n); likhoByot(m, rng.fork("беда"), n); }
  return n;
}
// След ступени (likho.md, 6): молва, жалоба, строка книг — что слышно на этой ступени; чаще — строка самой ступени.
function sledLikha(m: Marka, rng: Rng, s: Ref): void {
  const l = m.likho, stroki = LIKHO_SLEDY.filter((x) => x.stupen === l.stupen), nizhe = LIKHO_SLEDY.filter((x) => x.stupen < l.stupen && x.stupen > 0);
  if (!stroki.length || !rng.chance(B.marka.likhoSledMesyats)) return;
  const x = rng.pick(nizhe.length && rng.int(0, 2) === 0 ? nizhe : stroki);
  polozhit(m, { zapis: s, yasnost: CHANNEL_YASNOST[x.gde[0]], text: x.text, istochnik: "davlenie", mesto: x.mesto, likho: true }, x.gde);
}
// Кража из кладовых: хлеба меньше, чем по книге, — строка ведомости у писаря.
function krazha(m: Marka, rng: Rng, s: Ref): void {
  const M = B.marka, kh = m.khozyaystvo, propalo = Math.round(kh.khleb * M.likhoKrazhaDolya);
  if (propalo <= 0 || !rng.chance(M.likhoKrazha)) return;
  kh.khleb = round1(kh.khleb - propalo);
  zapis(m, s).izmenilos.push({ stroka: 26, text: `кража из кладовых: хлеба — ${propalo} пуд.` });
  zapis(m, s).metki.push("кража");
  polozhit(m, { zapis: s, kanal: "vedomost", yasnost: "zametno", text: "в кладовых недостача: хлеба меньше, чем по книге", istochnik: "davlenie", mesto: "zamok", likho: true });
}
// Угроза «лихо» у места (39.2): при «воруют» и выше перевоз могут обнести — место на ступень вниз; при «лихих людях» — вдвое вернее. Запись на виду.
function likhoByot(m: Marka, rng: Rng, s: Ref): void {
  for (const x of LIKHO_BYOT) {
    const mesto = m.mesta[x.mesto], shans = B.marka.ugrozaLikho * (m.likho.stupen >= LIKHIE ? 2 : 1);
    if (mesto.stupen === "brosheno" || !WORKS.some((w) => w.mesto === x.mesto && (!!w.dayot.stupen || !!w.dayot.derzhit)) || !rng.fork(x.mesto).chance(shans)) continue;
    const n = zapisat(m, {
      chto: { rod: "bez_kartochki", vid: VID_LIKHO_BYOT }, text: `беда: ${x.slovo}`, reshal: { kto: "nikto" }, vidimost: "na_vidu", gde: x.mesto, izZa: [s],
      metki: ["беда", "лихо", ...(MESTA_ISPYTANIYA.includes(x.mesto) ? [UDAR_PO_ISPYTANIYU] : [])],
    }), t = sdvinutStupen(m, x.mesto, -1, n);
    if (t) zapis(m, n).izmenilos.push({ stroka: 3, text: t });
  }
}
// Записи, что лихо оставило на виду в этом месяце, — для текста месяца.
export const bedyLikha = (m: Marka, god: number, mesyats: number): Ref[] =>
  m.zhurnal.filter((z) => z.chto.rod === "bez_kartochki" && z.chto.vid === VID_LIKHO_BYOT && z.kogda.god === god && z.kogda.mesyats === mesyats).map((z) => z.n);

// ---------- рука Сенешаля (likho.md, 7) ----------
// Сменить руку — на собрании, словом. Ослабил твёрдую руку — скрытое лихо всплывает разом: запас уходит в счёт.
export function smenitRuku(m: Marka, ruka: Ruka): Ref | null {
  const l = m.likho, bylo_ = l.ruka;
  if (ruka === bylo_) return null;
  l.ruka = ruka;
  const izm: Peremena[] = [{ stroka: 16, text: `рука Сенешаля: ${RUKA_SLOVA[ruka].name} — ${RUKA_SLOVA[ruka].chto}` }];
  if (bylo_ === "tvyordaya" && l.zapas > 0) {
    const vsplylo = l.zapas, stalo = dvinutLikho(m, vsplylo);
    l.zapas = 0;
    izm.push({ stroka: 16, text: `хватка ослабла — скрытое всплыло: счёт +${vsplylo}${stalo ? `; лихо — «${stalo}»` : ""}` });
  }
  return zapisat(m, {
    chto: { rod: "bez_kartochki", vid: VID_RUKA }, text: `рука Сенешаля — ${RUKA_SLOVA[ruka].name} (была — ${RUKA_SLOVA[bylo_].name})`, reshal: { kto: "igrok" }, vidimost: "na_vidu", gde: "zamok",
    metki: ["рука", ruka], izmenilos: izm,
  });
}

// ---------- что Сенешаль знает о лихе (likho.md, 6) ----------
// Слово десятника в докладе — с его пристрастием: кто сгущает, называет ступень выше; кто преуменьшает или прячет — ниже. Говорит, когда его слово новое:
// то же, что в прошлый раз, он не повторяет, и то, что Сенешаль видел сам, старым словом не перебивает.
// Точно Сенешаль знает, когда сам был в корчме в этом месяце: присутствие (11.2).
export function slovoDesyatnika(m: Marka, bias: Bias): { stupen: number; text: string; pravda?: string } | null {
  const l = m.likho, zn = m.zapisi.likho, sam = !!m.zapisi.mesta[GNEZDO_MESTO] && schyotKogda(m.vremya) - schyotKogda(m.zapisi.mesta[GNEZDO_MESTO]!) < DEKAD * OTREZKOV;
  const sdvig = bias === "sgushchaet" ? 1 : bias === "preumenshaet" || bias === "pryachet" ? -1 : 0, slovo = clamp(l.stupen + sdvig, 0, KRAY);
  if (sam) {
    const novoe = zn.stupen !== l.stupen || zn.gnyozda.length !== l.gnyozda.length;
    m.zapisi.likho = { ...zn, stupen: l.stupen, gnyozda: [...l.gnyozda], kogda: { ...m.vremya } };
    return novoe ? { stupen: l.stupen, text: `о порядке: в марке «${likhoSlovo(l.stupen)}» — Сенешаль сам видел корчму${l.gnyozda.length ? ": в ней гнездо" : ""}` } : null;
  }
  if (slovo === (zn.doklad ?? 0)) return null;
  m.zapisi.likho = { ...zn, stupen: slovo, doklad: slovo, kogda: { ...m.vremya } };
  return { stupen: slovo, text: `о порядке: в марке «${likhoSlovo(slovo)}»`, ...(slovo !== l.stupen ? { pravda: `по правде — «${likhoSlovo(l.stupen)}»` } : {}) };
}
