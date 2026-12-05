// Доход мест, почерк ведущего и прогноз к сроку (задача И37г1; замысел — docs/design/svyazi.md, 39.3, 44.2, 45.3; srez.md, раздел 29).
// Здесь только чтение: что место даёт замку в свой месяц, на что замок тратит, сколько запаса будет к сроку жетона — и примерка жетона по этому прогнозу.
// Запись прихода и расхода в журнал и перемены запаса — khozyaystvo.ts; нужды мест, работы и руки — mesta.ts. Числа — ручки раздела marka.
import type { DeckPlace } from "../../data/deck";
import { GOD, STOYLO } from "../../data/marka/calendar";
import { DEREVNI, type Derevnya } from "../../data/marka/people";
import { POTOKI, POTOK_MERY, RASKHODY, type Potok, type RaskhodId } from "../../data/marka/potoki";
import { BALANCE as B } from "../balance";
import { isNotable, portrait, strengthWord } from "../portrait";
import type { Want } from "../../data/types";
import { placeDef } from "../../data/marka/places";
import { LIKHO_POTOKI, RUKA_SLOVA } from "../../data/marka/davleniya";
import { STATE_WORDS } from "../../data/conditions";
import { round1 } from "../util";
import { MESYATSEV, chelovek, schyotKogda, seat, zdes, zhiv, type Marka, type PersonId, type Zapas, type Zheton } from "./state";
import {
  DOBRO_K_TORGU, edokiZamka, estZhrets, golovZamka, iz, mesyatsevDoSroka, naLgote, nuzhda, poDokladu, rukiDerevni, skolko, smotr, srokZhetona, tsena, zhetonLezhit, zhilyeDvory,
} from "./derive";

const LIKHIE_LYUDI = STATE_WORDS.likho.indexOf("лихие люди");
// ---------- почерк ведущего (39.3) ----------
// С огоньком, как велено или без огонька: доводы «за» и «против» считаются по одному. За — верность крепка, порядок в натуре, место освещено делом Сенешаля;
// против — верность слаба, помнит обиду на Сенешаля, порядка не любит, слёг; желания: «место» и «деньги» при месте, что кормит, — за, «покой» — против. Ведущего нет — без огонька. У кого натура ещё не развёрнута, судят по верности и месту.
export type Pocherk = "s_ogonkom" | "kak_veleno" | "bez_ogonka";
export const POCHERK_SLOVA: Record<Pocherk, string> = { s_ogonkom: "с огоньком", kak_veleno: "как велено", bez_ogonka: "без огонька" };
export const osveshcheno = (m: Marka, mesto: DeckPlace): boolean => { const do_ = m.mesta[mesto].osveshchenoDo; return !!do_ && schyotKogda(do_) >= schyotKogda(m.vremya); };
// Место кормит ведущего — мастер при месте живёт с его доли и сбора: мельник, перевозчик, корчмарь, бортник.
const kormit = (mesto: DeckPlace): boolean => placeDef(mesto).vedyot.some((v) => !!v.master);
export function pocherk(m: Marka, kto: PersonId | undefined, mesto?: DeckPlace): { kak: Pocherk; dovody: string[] } {
  if (!kto || !zhiv(chelovek(m, kto))) return { kak: "bez_ogonka", dovody: ["ведущего нет"] };
  const p = chelovek(m, kto), M = B.marka, za: string[] = [], protiv: string[] = [], vernost = p.vernost ?? M.vernostStart, poryadok = p.natura?.signs.poryadok ?? 0;
  if (vernost >= M.vernostKrepka) za.push("верность крепка");
  if (vernost < M.vernostSlaba) protiv.push("верность слаба");
  if (isNotable(Math.max(0, poryadok))) za.push("любит порядок");
  if (isNotable(Math.max(0, -poryadok))) protiv.push("порядка не любит");
  if (mesto && osveshcheno(m, mesto)) za.push("Сенешаль был на месте");
  if (m.pamyat.some((x) => x.u === kto && x.kto === m.seneschal.kto && x.znak === "obida")) protiv.push("помнит обиду");
  // желания (ответ автора на вопрос И37г1, 10): «место» — хочет, чтобы заметили; «покой» — без огонька; «деньги» — когда место кормит его самого
  const khochet = (chto: Want): boolean => !!p.natura && strengthWord(portrait(p.natura).wants[chto]).includes("сильнее");
  if (khochet("mesto")) za.push("хочет места");
  if (khochet("pokoy")) protiv.push("хочет покоя");
  if (mesto && khochet("dengi") && kormit(mesto)) za.push("место кормит его самого");
  if (p.slyogDo) protiv.push("слёг");
  const schyot = za.length - protiv.length;
  // порог ровный: два довода сверх — в обе стороны; кто слёг — без огонька в любом случае (ответ автора на вопрос И37г1а, 1)
  return { kak: p.slyogDo ? "bez_ogonka" : schyot >= M.pocherkZa ? "s_ogonkom" : -schyot >= M.pocherkProtiv ? "bez_ogonka" : "kak_veleno", dovody: [...za, ...protiv] };
}
// Кто ведёт место: у полей и угодий двух деревень — староста своей деревни; иначе первый живой из ведущих.
export function vedushchiy(m: Marka, mesto: DeckPlace, derevnya?: Derevnya): PersonId | undefined {
  const zhivye = m.mesta[mesto].vedut.filter((id) => zhiv(chelovek(m, id))), starosta = derevnya ? seat(m, "starosta", derevnya)?.kto : undefined;
  return starosta && zhivye.includes(starosta) ? starosta : zhivye[0];
}

// ---------- отдача места (39.3) ----------
const STUPEN_RUCHKA = { brosheno: "otdachaBrosheno", zapushcheno: "otdachaZapushcheno", ispravno: "otdachaIspravno", krepko: "otdachaKrepko" } as const;
const STUPEN_SLOVA = { brosheno: "брошено", zapushcheno: "запущено", ispravno: "", krepko: "крепко" } as const;
// Множитель отдачи и из чего он сложился: ступень, доля, почерк ведущего, недосмотр. Слова — только то, что отличает место от «исправно, как велено».
export function otdacha(m: Marka, mesto: DeckPlace, kto: PersonId | undefined): { v: number; pochemu: string[] } {
  const x = m.mesta[mesto], M = B.marka, p = pocherk(m, kto, mesto), pochemu: string[] = [];
  let v = M[STUPEN_RUCHKA[x.stupen]];
  if (STUPEN_SLOVA[x.stupen]) pochemu.push(STUPEN_SLOVA[x.stupen]);
  if (x.dolya === "popolam") { v *= M.otdachaPopolam; pochemu.push("пополам с соседом"); }
  if (p.kak !== "kak_veleno") { v *= p.kak === "s_ogonkom" ? M.pocherkOgonyok : M.pocherkBez; pochemu.push(`${kto ? chelovek(m, kto).imya : "ведущий"} — ${POCHERK_SLOVA[p.kak]}`); }
  if (x.nedostayot.length) { v *= M.otdachaNedosmotr; pochemu.push(`место просит: ${x.nedostayot.join(", ")}`); }
  return { v, pochemu };
}

// ---------- приход и расход месяца (44.2) ----------
// Строка прихода или расхода: что, сколько и почему столько — что отличает месяц от обычного.
export interface StrokaKhozyaystva { id: string; name: string; chto: Zapas; v: number; pochemu: string[] }
const okruglit = (chto: Zapas, v: number): number => (chto === "serebro" || chto === "vosk" ? round1(v) : Math.round(v));
// Идёт ли поток в этот месяц года: пора и какой её месяц.
export function potokIdyot(p: Potok, mesyats: number): boolean {
  const pora = GOD[mesyats - 1];
  if (p.pory === "vsegda") return true;
  if (!p.pory.includes(pora)) return false;
  return p.mesyats === "kazhdyy" || mesyats === (p.mesyats === "pervyy" ? GOD.indexOf(pora) : GOD.lastIndexOf(pora)) + 1;
}
// Вес двора в оброке — по достатку; двор на льготе и пустой не платит.
const vesDvora = (dostatok: "krepkiy" | "seredniy" | "bednyy"): number => (dostatok === "krepkiy" ? B.marka.obrokKrepkiy : dostatok === "bednyy" ? B.marka.obrokBednyy : 1);
// Погода в потоке: урожай года — в хлебе с пашни, покос — в сене. В прогнозе погода обычная: её ещё нет.
function pogodaPotoka(m: Marka, p: Potok, prognoz: boolean): { v: number; slovo?: string } {
  const M = B.marka;
  if (prognoz || !p.pogoda) return { v: 1 };
  if (p.pogoda === "urozhay") return m.mir.urozhay === "dobryy" ? { v: M.urozhayDobryy, slovo: "добрый урожай" } : m.mir.urozhay === "khudoy" ? { v: M.urozhayKhudoy, slovo: "недород" } : { v: 1 };
  return m.mir.pokos === 1 ? { v: M.pokosVyodro, slovo: "покос в вёдро" } : m.mir.pokos === -1 ? { v: M.pokosDozhdi, slovo: "покос в дожди" } : { v: 1 };
}
// Приход месяца года: потоки мест, чья пора пришла. prognoz — на будущий месяц: ступени, доли и почерк — как сейчас, погода — обычная.
export function prikhodMesyatsa(m: Marka, mesyats: number, prognoz = false): StrokaKhozyaystva[] {
  const out: StrokaKhozyaystva[] = [];
  for (const p of POTOKI) {
    if (!potokIdyot(p, mesyats)) continue;
    const baza = B.marka[p.ruchka], pogoda = pogodaPotoka(m, p, prognoz), pochemu = new Set<string>(pogoda.slovo ? [pogoda.slovo] : []);
    let v = 0;
    if (p.sDvora) {
      for (const d of DEREVNI) {
        const mesto = p.mesto === "derevnya" ? d : p.mesto, o = otdacha(m, mesto, vedushchiy(m, mesto, d));
        const dvory = zhilyeDvory(m, d).filter((x) => !naLgote(m, x)).reduce((a, x) => a + vesDvora(x.dostatok), 0);
        v += baza * dvory * o.v;
        for (const s of o.pochemu) pochemu.add(s);
      }
    } else if (p.mesto !== "derevnya") {
      const o = otdacha(m, p.mesto, vedushchiy(m, p.mesto));
      v = baza * o.v;
      for (const s of o.pochemu) pochemu.add(s);
    }
    // «лихие люди» — купцы объезжают марку: мыто и сбор тощают (likho.md, 8; И37г2)
    const likhie = m.likho.stupen >= LIKHIE_LYUDI && LIKHO_POTOKI.includes(p.id);
    if (likhie) pochemu.add("лихие люди: купцы объезжают");
    out.push({ id: p.id, name: p.name, chto: p.chto, v: okruglit(p.chto, v * pogoda.v * (likhie ? B.marka.likhoTorg : 1)), pochemu: [...pochemu] });
  }
  return out.filter((x) => x.v > 0);
}
// Кто на жалованье владения: служилые и те, кого замок кормит серебром (ловчий — svyazi.md, 43.4).
export const naZhalovanye = (m: Marka): number => zdes(m).filter((p) => p.sluzhba === "служилый" || p.zhalovanye).length;
// Рука против лиха (likho.md, 7): при строгости и твёрдой руке стража дороже — жалованье множится (И37г2).
export const strazhaDorozhe = (m: Marka): number => (m.likho.ruka === "strogost" ? B.marka.rukaStrogostStrazha : m.likho.ruka === "tvyordaya" ? B.marka.rukaTvyordayaStrazha : 1);
// Расход месяца года: прокорм замка, сено в стойловый месяц, жалованье.
export function raskhodMesyatsa(m: Marka, mesyats: number): StrokaKhozyaystva[] {
  const M = B.marka, skolko: Record<RaskhodId, number> = {
    prokorm: edokiZamka(m).length * M.khlebNaEdoka, stoylo: STOYLO.includes(GOD[mesyats - 1]) ? golovZamka(m) * M.senoNaGolovu : 0,
    zhalovanye: naZhalovanye(m) * M.zhalovanyeMesyats * strazhaDorozhe(m),
  };
  const pochemu = (id: RaskhodId): string[] => (id === "zhalovanye" && strazhaDorozhe(m) !== 1 ? [`рука — ${RUKA_SLOVA[m.likho.ruka].name}: стража дороже`] : []);
  return RASKHODY.map((r) => ({ id: r.id, name: r.name, chto: r.chto, v: okruglit(r.chto, skolko[r.id]), pochemu: pochemu(r.id) })).filter((x) => x.v > 0);
}
export const strokaText = (x: StrokaKhozyaystva): string =>
  `${x.name} — ${String(x.v).replace(".", ",")} ${POTOK_MERY[x.chto].mera}${x.pochemu.length ? ` (${x.pochemu.join("; ")})` : ""}`;

// ---------- прогноз к сроку ----------
const ZAPASY: Zapas[] = ["khleb", "seno", "serebro", "myod", "vosk", "shkury", "lesnoe"];
// Запас, как его знает Сенешаль: правда минус то, что спрятали от него.
export const zapasSeychas = (m: Marka): Record<Zapas, number> => Object.fromEntries(ZAPASY.map((chto) => [chto, poDokladu(m, chto)])) as Record<Zapas, number>;
// Запас к началу месяца срока: нынешний плюс приход и минус расход месяцев от нынешнего до срока. Нынешний месяц считается: его приход ещё не записан —
// запись идёт в конце месяца. Срок в этом месяце или раньше — запас как есть.
export function prognoz(m: Marka, srok: { god: number; mesyats: number }): Record<Zapas, number> {
  const z = zapasSeychas(m);
  let god = m.vremya.god, mesyats = m.vremya.mesyats;
  while (god < srok.god || (god === srok.god && mesyats < srok.mesyats)) {
    for (const x of prikhodMesyatsa(m, mesyats, true)) z[x.chto] += x.v;
    for (const x of raskhodMesyatsa(m, mesyats)) z[x.chto] = Math.max(0, z[x.chto] - x.v);
    // выручка в пути — мёд, что уехал в Ваделу с обозом или с соседями: придёт серебром в свой месяц
    for (const x of m.khozyaystvo.vPuti ?? []) if (x.god === god && x.mesyats === mesyats) z.serebro += x.monet;
    if (++mesyats > MESYATSEV) { mesyats = 1; god++; }
  }
  // выручка, что вернётся среди месяца срока — на стыке декады, раньше жетонов (54.4): к сроку она уже в казне
  for (const x of m.khozyaystvo.vPuti ?? []) if (x.dekada !== undefined && x.god === srok.god && x.mesyats === srok.mesyats) z.serebro += x.monet;
  return z;
}

// ---------- уплата: серебром и добром (45.3) ----------
// Остаток подати: урок минус вклады, что уже легли в опись, и долг казны по головным — его зачитывают (43.4).
export const vkladyVPodat = (m: Marka): number => (m.khozyaystvo.podatVklad ?? []).reduce((a, x) => a + x.monet, 0);
export const podatnyy = (z: Zheton): boolean => z.vid === "podat" || z.vid === "otsrochka_podati";
// У роста заимодавцу — свой вклад: мёд, отданный в рост по его цене (54).
export const vkladyVRost = (m: Marka): number => (m.khozyaystvo.rostVklad ?? []).reduce((a, x) => a + x.monet, 0);
export const ostatokUplaty = (m: Marka, z: Zheton): number =>
  Math.max(0, (z.nado?.monet ?? 0) - (podatnyy(z) ? vkladyVPodat(m) + m.kromka.dolgKazny : z.vid === "rost_zaimodavtsu" ? vkladyVRost(m) : 0));
// Зерно в счёт подати — только если его смололи к сроку (66): излишек хлеба сверх зимы — сверх того, с чем запас до нови ещё зовётся «хватит»,
// считая от месяца срока.
export const zernoVPodat = (m: Marka, zapas: Record<Zapas, number>, mesyats: number): number =>
  (m.khozyaystvo.podatZerno ? Math.max(0, Math.floor(zapas.khleb - nuzhda(m, "khleb", mesyats) * B.marka.slovoKhvatit)) : 0);
// Чем платить из этого запаса: серебро и добро по цене, по которой его берут в уплату, — ниже торговой; подати — ещё и смолотое зерно.
export function platyozh(m: Marka, z: Zheton, zapas: Record<Zapas, number>): number {
  const dolya = B.marka.podatDobromDolya, dobro = DOBRO_K_TORGU.reduce((a, chto) => a + zapas[chto] * tsena(chto) * dolya, 0);
  const zerno = podatnyy(z) ? zernoVPodat(m, zapas, srokZhetona(z).mesyats) * tsena("khleb") * dolya : 0;
  return Math.floor(zapas.serebro + dobro + zerno);
}

// ---------- примерка жетона (32.3) ----------
// Примерка жетона к состоянию: хватит ли к сроку, и причина словом. null — примерять нечем.
// Состояние — примеряется как есть: люди к смотру, жрец, укрытие деревни, гость на месте. Уплата и руки — по прогнозу к сроку (И37г1; srez.md, 27, ответ 2):
// запас и свободные руки, какими они будут к месяцу срока, если ничего не менять. Воздержание сходится, пока его не нарушил исход карточки.
// Чужое слово Сенешалю не примеряется: его закрывает или срывает должник (32.4).
// vprityk — уплата не сходится, а до срока больше marka.ugrozaUplatyMesyatsev месяцев: это ещё не угроза, а «впритык» (И37г1а).
export function primerit(m: Marka, z: Zheton): { khvatit: boolean; prichina?: string; vprityk?: true } | null {
  if (z.slovo === "chuzhoe") return null;
  const net = (prichina: string) => ({ khvatit: false, prichina }), da = { khvatit: true };
  const neSkhoditsya = (prichina: string) => ({ ...net(prichina), ...(mesyatsevDoSroka(m, z) > B.marka.ugrozaUplatyMesyatsev ? { vprityk: true as const } : {}) });
  // о жетоне сказала карточка: её слово сильнее примерки по состоянию
  if (z.poKartochke) return z.poKartochke === "tsel" ? da : net(z.prichina ?? "под угрозой");
  if (z.vid === "lyudi_k_smotru") {
    const s = smotr(m);
    if (s.estLyudey < s.nadoLyudey) return net(`людей ${skolko(s.estLyudey)} из ${iz(s.nadoLyudey)}`);
    return s.estKonnykh < s.nadoKonnykh ? net(`конных ${skolko(s.estKonnykh)} из ${iz(s.nadoKonnykh)}`) : da;
  }
  if (z.vid === "zhrets_k_pokosu") return estZhrets(m) ? da : net("жреца в марке нет");
  if (z.vid === "slovo_derevnyam") return da;
  const derevnya = "storona" in z.komu && (z.komu.storona === "nizhnyaya" || z.komu.storona === "verkhnyaya") ? z.komu.storona : undefined;
  if (z.vid === "ukrytie_k_sroku") return derevnya ? (m.kromka.ukrytie[derevnya] !== "net" ? da : net("тына нет")) : null;
  if (z.vid === "mesto_gostyu") {
    const gost = "chelovek" in z.komu ? z.komu.chelovek : undefined;
    return gost ? (m.sovet.some((s) => s.kto === gost || s.pomoshchniki.includes(gost)) ? da : net("гость без места")) : null;
  }
  const srok = srokZhetona(z), kSroku = mesyatsevDoSroka(m, z) > 0 ? "к сроку " : "";
  if (z.zakryt.includes("uplata")) {
    const n = z.nado ?? {}, pr = prognoz(m, srok);
    // рост платят после подати: что останется от серебра и добра, когда урок уйдёт палате
    const podat = podatnyy(z) ? [] : m.zhetony.filter((x) => podatnyy(x) && zhetonLezhit(x) && mesyatsevDoSroka(m, x) <= mesyatsevDoSroka(m, z));
    const est = platyozh(m, z, pr) - podat.reduce((a, x) => a + ostatokUplaty(m, x), 0), nado = ostatokUplaty(m, z);
    if (n.monet && est < nado) return neSkhoditsya(`${kSroku}серебра и добра ${Math.max(0, est)} мон. из ${nado}`);
    if (n.seno && pr.seno < n.seno) return neSkhoditsya(`${kSroku}сена ${Math.round(pr.seno)} воз. из ${n.seno}`);
    if (n.khleb && pr.khleb < n.khleb) return neSkhoditsya(`${kSroku}хлеба ${Math.round(pr.khleb)} пуд. из ${n.khleb}`);
    return n.monet || n.seno || n.khleb ? da : null;
  }
  if (z.zakryt.includes("ruki")) {
    const svobodnykh = Math.max(...DEREVNI.map((x) => rukiDerevni(m, x, mesyatsevDoSroka(m, z) > 0 ? srok : undefined).svobodnykh));
    return svobodnykh >= B.marka.zhetonRuk ? da : net(`${kSroku}свободных рук ${svobodnykh} из ${B.marka.zhetonRuk}`);
  }
  return z.zakryt.includes("vozderzhanie") ? da : null;
}
