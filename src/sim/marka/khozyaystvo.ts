// Хозяйство месяца (задача И37г1; замысел — docs/design/svyazi.md, разделы 44–45; srez.md, раздел 29): одна запись прихода и расхода в конце месяца,
// осенний торг, запас по правде и по докладу ключника, вклад в подать. Что место даёт и что будет к сроку, считает dokhod.ts; здесь запас меняется.
// Правда лежит в журнале скрытой записью; игрок видит доклад ключника — правда минус спрятанное, с его пристрастием. Разницу показывает ведомость («Книги и счёт»).
import type { Bias, BiasTheme } from "../../data/types";
import { cardById } from "../../data/deck";
import { GOD, STOYLO } from "../../data/marka/calendar";
import { POTOK_MERY, SENO_KARTOCHKA, SENO_NE_SLUZHILYM, SENO_SLUZHILYM } from "../../data/marka/potoki";
import { STATE_WORDS } from "../../data/conditions";
import { DEREVNI, type Derevnya } from "../../data/marka/people";
import { TRUST_STEPS } from "../../data/marka/sides";
import { BALANCE as B } from "../balance";
import { portrait } from "../portrait";
import { round1 } from "../util";
import { chelovek, cherezMesyatsev, schyotKogda, seat, zhiv, type Marka, type PersonId, type Ref, type Sled, type Zapas } from "./state";
import { poslednyaya, zapisat } from "./journal";
import { DOBRO_K_TORGU, nuzhdaSeychas, poDokladu, poraSeychas, slovoPoZapasu, tsena, zhetonLezhit } from "./derive";
import { postavit } from "./cast";
import { ktoSlovo, type Sobytie } from "./events";
import type { Rng } from "../rng";
import { ostatokUplaty, podatnyy, prikhodMesyatsa, raskhodMesyatsa, strokaText, type StrokaKhozyaystva } from "./dokhod";
import { MESYATS_NOVI, reshitUrozhay } from "./mir";
import { NEDOSTAYOT_ZHALOVANYE } from "./mesta";
import { dostavit, polozhit } from "./sledy";

type Peremena = { stroka: number; text: string };
export const VID_KHOZYAYSTVO = "khozyaystvo", VID_VYRUCHKA = "vyruchka", METKA_GOLOD = "голод в замке";
const TEMA_ZAPASOV: BiasTheme = "zapasy";
const chislo = (v: number): string => String(round1(v)).replace(".", ",");
const skolko = (chto: Zapas, v: number): string => `${chislo(v)} ${POTOK_MERY[chto].mera}`;
// Спрятанного не больше, чем есть: серебро ушло — умолчанного излишка тоже нет.
export function utochnitSpryatannoe(m: Marka): void {
  const ostalos: Partial<Record<Zapas, number>> = {};
  for (const s of m.khozyaystvo.spryatano) {
    const est = ostalos[s.chto] ?? Math.max(0, m.khozyaystvo[s.chto]);
    s.skolko = Math.min(s.skolko, est);
    ostalos[s.chto] = est - s.skolko;
  }
}

// ---------- выручка в пути (54; И37г1б, И37г1в) ----------
type VPuti = NonNullable<Marka["khozyaystvo"]["vPuti"]>[number];
function ubratVPuti(m: Marka, kakie: (x: VPuti) => boolean): void {
  const kh = m.khozyaystvo;
  if (!kh.vPuti) return;
  kh.vPuti = kh.vPuti.filter((x) => !kakie(x));
  if (!kh.vPuti.length) delete kh.vPuti;
}
// Когда вернётся выручка за мёд, что уехал в Ваделу. Свой обоз идёт по санному пути: серебро — записью хозяйства в первый его месяц. Союз соседей возит сам
// и оборачивается за месяц: серебро — на стыке той же декады следующего месяца (ответ автора на вопрос И37г1б, 2). И то и другое — позже срока подати.
export function kogdaVernyotsya(m: Marka, kak: "vadela" | "sosedi"): { god: number; mesyats: number; dekada?: number } {
  let k = cherezMesyatsev({ ...m.vremya, otrezok: 1 }, 1);
  if (kak === "sosedi") return { god: k.god, mesyats: k.mesyats, dekada: k.dekada };
  while (GOD[k.mesyats - 1] !== "sanny_put") k = cherezMesyatsev(k, 1);
  return { god: k.god, mesyats: k.mesyats };
}
// Стык декады: выручка, что возвращается среди месяца, легла в казну — союз вернулся из Ваделы. Запись на виду; раньше жетонов: они примерят уже новое серебро.
export function vyruchkaVernulas(m: Marka): Ref[] {
  const kh = m.khozyaystvo, { god, mesyats, dekada } = m.vremya, out: Ref[] = [];
  const prishla = (x: VPuti): boolean => x.dekada !== undefined && (x.god < god || (x.god === god && (x.mesyats < mesyats || (x.mesyats === mesyats && x.dekada <= dekada))));
  for (const x of (kh.vPuti ?? []).filter(prishla)) {
    kh.serebro = round1(kh.serebro + x.monet);
    out.push(zapisat(m, {
      chto: { rod: "bez_kartochki", vid: VID_VYRUCHKA }, text: `союз вернулся из Ваделы: серебро за мёд — ${chislo(x.monet)} мон.`, reshal: { kto: "nikto" }, vidimost: "na_vidu",
      gde: "zamok", izZa: [x.s], metki: ["хозяйство"], izmenilos: [{ stroka: 26, text: `приход: ${x.chto} — ${chislo(x.monet)} мон.` }],
    }));
  }
  ubratVPuti(m, prishla);
  return out;
}

// ---------- запись месяца (44.2) ----------
// Что случилось с запасом за месяц: приход и расход строками; чего не хватило; что продано на торгу.
export interface KhronikaKhozyaystva { zapis: Ref; prikhod: StrokaKhozyaystva[]; raskhod: StrokaKhozyaystva[]; nekhvatilo: string[]; prodano: string[] }
const NE_KHVATILO: Record<string, string> = {
  prokorm: "хлеба не хватило: замок недоедает", stoylo: "сена не хватило: скот дотянет до травы тощим", zhalovanye: "жалованье не выплачено: серебра нет",
};
const SENA_NET = "сена нет совсем: падёж в замке", SENA_MALO_SOLOMA = "сена не хватило: скот на соломе и ветках — к траве тощий, молока мало";
// Конец месяца: урожай года решается к жатве; потоки мест ложатся в запас; замок ест, кормит скот и платит жалованье; на торгу продаётся добро, что осталось
// после подати и роста. Запись — одна, скрытая: это правда. Расходится доклад с правдой — у писаря ложится след «ведомость».
export function khozyaystvoMesyatsa(m: Marka): KhronikaKhozyaystva {
  const kh = m.khozyaystvo, mesyats = m.vremya.mesyats, pora = poraSeychas(m), stroki: Peremena[] = [], nekhvatilo: string[] = [], prodano: string[] = [];
  const urozhay = mesyats === MESYATS_NOVI ? reshitUrozhay(m) : null;
  if (urozhay) stroki.push(urozhay);
  const prikhod = prikhodMesyatsa(m, mesyats), raskhod = raskhodMesyatsa(m, mesyats);
  for (const x of prikhod) { kh[x.chto] = round1(kh[x.chto] + x.v); stroki.push({ stroka: 26, text: `приход: ${strokaText(x)}` }); }
  for (const x of raskhod) {
    const otdano = Math.min(kh[x.chto], x.v);
    kh[x.chto] = round1(kh[x.chto] - otdano);
    stroki.push({ stroka: 26, text: `расход: ${strokaText(x)}${otdano < x.v ? ` — хватило на ${skolko(x.chto, otdano)}` : ""}` });
    if (otdano < x.v && x.id !== "stoylo") nekhvatilo.push(NE_KHVATILO[x.id]);
    // сена не хватило (ответ автора по И37е, 1): скот дотянет до травы тощим — на соломе и ветках; падёж — только когда сена нет совсем
    if (otdano < x.v && x.id === "stoylo") {
      const padyozh = otdano <= 0;
      kh.skot = { ...kh.skot, toshchiy: padyozh || kh.skot?.toshchiy === "padyozh" ? "padyozh" : "toshchiy" };
      nekhvatilo.push(padyozh ? SENA_NET : kh.skot.soloma ? SENA_MALO_SOLOMA : NE_KHVATILO.stoylo);
    }
  }
  // тощий скот бьёт по севу — по образцу пашни без рук: счёт урожая вниз; скот на траве — выгон до срока, солома и худоба позади
  if (kh.skot && !STOYLO.includes(pora)) {
    const M = B.marka, vniz = kh.skot.toshchiy === "padyozh" ? M.padyozhUrozhay : kh.skot.toshchiy ? M.toshchiySkotUrozhay : 0;
    if (pora === "sev" && vniz > 0) {
      m.mir.schyotUrozhaya = (m.mir.schyotUrozhaya ?? 0) - vniz;
      stroki.push({ stroka: 27, text: kh.skot.toshchiy === "padyozh" ? "после падежа пахать не на чем: сев тяжёлый — нови будет меньше" : "скот к севу тощий: пахали тяжело — нови будет меньше" });
    }
    delete kh.skot;
  }
  kh.zapisano = { god: m.vremya.god, mesyats };
  // жалованье — просьба замка (39.2): не выплачено — замок не получил своего
  const zamok = m.mesta.zamok, bezZhalovanya = nekhvatilo.includes(NE_KHVATILO.zhalovanye);
  zamok.nedostayot = [...zamok.nedostayot.filter((x) => x !== NEDOSTAYOT_ZHALOVANYE), ...(bezZhalovanya ? [NEDOSTAYOT_ZHALOVANYE] : [])];
  // осенний торг: подать и рост уже ушли на стыке декады; остаток добра продаётся дома по цене скупщика — ниже той, по какой добро берут в подать;
  // полная торговая цена — только когда Сенешаль в этом месяце сам везёт добро в Ваделу (ответ автора на вопрос И37г1, 4)
  const vVadele = m.seneschal.delo === "v_vadelu" || m.seneschal.poezdka?.delo === "v_vadelu";
  if (pora === "torg" && mesyats === GOD.lastIndexOf(pora) + 1) {
    for (const chto of DOBRO_K_TORGU) {
      const n = Math.floor(kh[chto] * B.marka.torgProdano), monet = round1(n * tsena(chto) * (vVadele ? 1 : B.marka.torgSkupshchik));
      if (n <= 0) continue;
      kh[chto] = round1(kh[chto] - n); kh.serebro = round1(kh.serebro + monet);
      prodano.push(`${POTOK_MERY[chto].name} — ${skolko(chto, n)} за ${chislo(monet)} мон.${vVadele ? " в Ваделе" : ""}`);
    }
  }
  for (const t of nekhvatilo) stroki.push({ stroka: 26, text: t });
  for (const t of prodano) stroki.push({ stroka: 26, text: `продано на торгу: ${t}` });
  // выручка в пути пришла: мёд, что уехал в Ваделу с обозом. Та, что возвращается среди месяца (с декадой), легла на стыке декады — vyruchkaVernulas
  const prishla = (x: VPuti): boolean => x.dekada === undefined && x.god === m.vremya.god && x.mesyats === mesyats;
  for (const x of (kh.vPuti ?? []).filter(prishla)) { kh.serebro = round1(kh.serebro + x.monet); stroki.push({ stroka: 26, text: `приход: ${x.chto} — ${chislo(x.monet)} мон.` }); }
  ubratVPuti(m, prishla);
  // кошель Сенешаля — малая прибавка в месяц: его собственное, не казна
  if (B.marka.koshelMesyats > 0) { m.koshel = round1(m.koshel + B.marka.koshelMesyats); stroki.push({ stroka: 32, text: `кошель Сенешаля: +${chislo(B.marka.koshelMesyats)} мон.; стало ${chislo(m.koshel)}` }); }
  utochnitSpryatannoe(m);
  const itog = (list: StrokaKhozyaystva[]): string => list.map((x) => `${x.name} ${skolko(x.chto, x.v)}`).join(", ") || "ничего";
  const zapis = zapisat(m, {
    chto: { rod: "bez_kartochki", vid: VID_KHOZYAYSTVO }, text: `хозяйство за месяц: приход — ${itog(prikhod)}; расход — ${itog(raskhod)}`, reshal: { kto: "nikto" }, vidimost: "skryto",
    gde: "zamok", metki: ["хозяйство", ...(nekhvatilo.includes(NE_KHVATILO.prokorm) ? [METKA_GOLOD] : [])], izmenilos: stroki,
  });
  vedomost(m, zapis);
  return { zapis, prikhod, raskhod, nekhvatilo, prodano };
}

// ---------- сена до травы не хватает — это приходит делом (И37е, ошибка «л») ----------
// Пока скот в стойле: запаса по докладу меньше, чем кони и скот съедят до травы, — ключник несёт это Сенешалю: 178 «Сена до травы не хватит».
// Раз в месяц — в тот отрезок, когда запаса стало мало; пока дело лежит на столе, второй раз не приходит. Сенешаль в замке — эпизод в окне; нет — решит хозяин права выдачи.
export function epizodSena(m: Marka, rng: Rng, schyot: { n: number }): Sobytie[] {
  const card = cardById(SENO_KARTOCHKA), byli = m.ritm.vypadalo[card.id] ?? [];
  if (!STOYLO.includes(poraSeychas(m)) || poDokladu(m, "seno") >= nuzhdaSeychas(m, "seno")) return [];
  if (byli.some((x) => x.kogda.god === m.vremya.god && x.kogda.mesyats === m.vremya.mesyats) || m.stol.some((d) => d.card === card.id)) return [];
  const r = postavit(m, card, rng, schyot.n + 1, { mesta: ["zamok"], bezRitma: true, povtor: true });
  if ("net" in r) return [];
  r.ev.n = ++schyot.n; r.ev.ves = { v: 1, pochemu: ["сена до травы не хватает: ключник несёт это Сенешалю"] };
  // «занять у деревни» — у той, чьё доверие выше: ей и жетон, и её доверие вниз (И37ж)
  const stupen = (d: Derevnya): number => TRUST_STEPS.findIndex((x) => x.id === m.storony[d]);
  r.ev.derevnya ??= [...DEREVNI].sort((a, b) => stupen(b) - stupen(a))[0];
  return [r.ev];
}

// Следом за делом о сене (ответ автора по И37е, 2): служилым сена не досталось — замок занял у деревни, выгнал коней до срока или кормит соломой, —
// десятник идёт просить сена у деревни, а староста, что помнит ему обиду, отказывает: 63 «Сена служилым не дам». Место — деревня обиженного старосты.
// Нет обиды — нет и карточки. Один раз на каждое решённое дело о сене; месяц года не читается: дело о сене бывает и зимой.
export function epizodSenaSluzhilym(m: Marka, rng: Rng, schyot: { n: number }): Sobytie[] {
  const card = cardById(SENO_SLUZHILYM), desyatnik = seat(m, "desyatnik")?.kto;
  const delo = m.zhurnal.filter((z) => z.chto.rod === "kartochka" && z.chto.card === SENO_KARTOCHKA && z.vidimost !== "na_stole" && z.vybor?.i !== undefined).at(-1);
  if (!delo || !desyatnik || !SENO_NE_SLUZHILYM.includes((delo.vybor?.i ?? -1) + 1)) return [];
  if ((m.ritm.vypadalo[card.id] ?? []).some((x) => schyotKogda(x.kogda) >= schyotKogda(delo.kogda)) || m.stol.some((d) => d.card === card.id)) return [];
  const obizhen = m.sovet.find((s) => s.post === "starosta" && !!s.kto && !!s.derevnya && m.pamyat.some((x) => x.u === s.kto && x.kto === desyatnik && x.znak === "obida"));
  if (!obizhen) return [];
  const r = postavit(m, card, rng, schyot.n + 1, { mesta: [obizhen.derevnya!], roli: { "староста": [obizhen.kto!], "десятник": [desyatnik] }, bezMesyatsev: true, bezRitma: true, povtor: true });
  if ("net" in r) return [];
  r.ev.n = ++schyot.n; r.ev.ves = { v: 1, pochemu: ["служилым сена не досталось, а староста помнит десятнику обиду"] };
  return [r.ev];
}

// ---------- запас по правде и по докладу (44.3) ----------
export const klyuchnikOf = (m: Marka): PersonId | undefined => { const kto = seat(m, "klyuchnik")?.kto; return kto && zhiv(chelovek(m, kto)) ? kto : undefined; };
// Пристрастие ключника — как он называет запас: пристрастие по теме «про запасы и зиму», если оно есть, иначе главное (И37б3: в деле своей темы меру
// называет оно). У кого натура не развёрнута, тот говорит как есть.
export function pristrastieZapasov(m: Marka): { bias: Bias; poTeme: boolean } {
  const kto = klyuchnikOf(m), n = kto ? chelovek(m, kto).natura : undefined;
  if (!n) return { bias: "bez", poTeme: false };
  const golos = portrait(n).voice, poTeme = golos.poTeme.find((x) => x.tema === TEMA_ZAPASOV);
  return poTeme ? { bias: poTeme.bias, poTeme: poTeme.bias !== golos.bias } : { bias: golos.bias, poTeme: false };
}
export const pristrastieKlyuchnika = (m: Marka): Bias => pristrastieZapasov(m).bias;
// Запас, как его назовёт ключник: правда минус спрятанное от Сенешаля, а дальше — пристрастие. Кто преуменьшает и сгущает — называет меньше; кто приукрашивает —
// больше; кто прячет — прибавляет там, где хлеба или сена не «хватит»: беду не видно.
export function zapasPoKlyuchniku(m: Marka, chto: Zapas): number {
  const est = poDokladu(m, chto), bias = pristrastieKlyuchnika(m), d = B.marka.dokladZapasDolya;
  if (bias === "preumenshaet" || bias === "sgushchaet") return est * (1 - d);
  if (bias === "priukrashivaet") return est * (1 + d);
  return bias === "pryachet" && (chto === "khleb" || chto === "seno") && slovoPoZapasu(m, chto, est) > 0 ? est * (1 + d) : est;
}
// Строка заставки о запасах: это слово ключника — так она и подписана (И37е); ключника нет — запас называют книги.
export function zapasyZastavki(m: Marka): string {
  const kto = klyuchnikOf(m), slova = `хлеб — «${zapasKlyuchnikaText(m, "khleb")}», сено — «${zapasKlyuchnikaText(m, "seno")}»`;
  const slovo = kto ? ktoSlovo(m, kto) : "";
  // пристрастие ключника по запасам уже раскрыто в записях Сенешаля — у слова помета (И37ж): слово то же, а читать его надо с поправкой
  const pz = pristrastieZapasov(m), zap = kto ? m.zapisi.lyudi[kto] : undefined;
  const raskryto = pz.bias !== "bez" && (pz.poTeme ? !!zap?.poTeme?.includes(TEMA_ZAPASOV) : !!zap?.pristrastie);
  return kto ? `${slovo[0].toUpperCase()}${slovo.slice(1)} о запасах${raskryto ? " (по записям — с пристрастием)" : ""}: ${slova}.` : `Запасы по книгам: ${slova}.`;
}
// Ключник о запасе говорит на собрании то же, что назвал в заставке: по его слову запаса «хватит» — тревогу о нём он не поднимает.
export const klyuchnikTrevozhitsya = (m: Marka, chto: "khleb" | "seno"): boolean => slovoPoZapasu(m, chto, zapasPoKlyuchniku(m, chto)) > 0;
export const zapasKlyuchnikaText = (m: Marka, chto: "khleb" | "seno"): string => STATE_WORDS.zapas[slovoPoZapasu(m, chto, zapasPoKlyuchniku(m, chto))];
// Строка ключника в докладе конца месяца: запасы числом и словом. pravda — чем она расходится с закромами: это видит взгляд дизайнера.
export interface DokladZapasov { kto: PersonId; zapis: Ref; text: string; pravda?: string; iskazhenie?: Sled["iskazhenie"]; poTeme?: BiasTheme }
export function dokladKlyuchnika(m: Marka): DokladZapasov | null {
  const kto = klyuchnikOf(m), z = poslednyaya(m, { vid: VID_KHOZYAYSTVO }), kh = m.khozyaystvo;
  if (!kto || !z || z.kogda.god !== m.vremya.god || z.kogda.mesyats !== m.vremya.mesyats) return null;
  const n = (chto: Zapas): number => Math.round(zapasPoKlyuchniku(m, chto)), dobro = DOBRO_K_TORGU.filter((chto) => n(chto) > 0).map((chto) => `${POTOK_MERY[chto].name} — ${skolko(chto, n(chto))}`);
  const text = `запасы: хлеба ${n("khleb")} пуд. — «${zapasKlyuchnikaText(m, "khleb")}»; сена ${n("seno")} воз. — «${zapasKlyuchnikaText(m, "seno")}»; серебра ${n("serebro")} мон.`
    + `${dobro.length ? `; к торгу: ${dobro.join(", ")}` : ""}`;
  const sdvig = Math.sign(n("khleb") - Math.round(poDokladu(m, "khleb"))) || Math.sign(n("seno") - Math.round(poDokladu(m, "seno")));
  const spryatano = (["khleb", "seno", "serebro"] as Zapas[]).filter((chto) => Math.round(kh[chto]) !== Math.round(poDokladu(m, chto))).map((chto) => `${POTOK_MERY[chto].name} ${skolko(chto, Math.round(kh[chto]))}`);
  const pravda = [...(sdvig ? [`назвал ${sdvig < 0 ? "меньше" : "больше"}, чем есть: хлеба ${Math.round(poDokladu(m, "khleb"))} пуд., сена ${Math.round(poDokladu(m, "seno"))} воз.`] : []),
    ...(spryatano.length ? [`в закромах по правде: ${spryatano.join(", ")}`] : [])];
  return {
    kto, zapis: z.n, text, ...(pravda.length ? { pravda: pravda.join("; ") } : {}), ...(sdvig && pristrastieZapasov(m).poTeme ? { poTeme: TEMA_ZAPASOV } : {}),
    ...(sdvig ? { iskazhenie: { chto: sdvig < 0 ? "poteryal" as const : "pribavil" as const, detal: sdvig < 0 ? "запас назвал меньше, чем есть" : "запас назвал больше, чем есть" } } : {}),
  };
}
// Ведомость месяца: книга знает правду. Когда доклад ключника с ней расходится — спрятано от Сенешаля или пристрастие сдвинуло запас, — у писаря ложится след:
// он несёт его в свой доклад намёком, а правду числом покажет дело «Книги и счёт» (sveritZapasy). След кладётся не чаще раза в marka.vedomostMesyatsev месяцев;
// пристрастие ключника уже вскрыто и ничего не спрятано — намекать не о чем.
const SLED_VEDOMOSTI = "книга и доклад ключника о запасах расходятся";
function vedomost(m: Marka, zapis: Ref): void {
  const kto = klyuchnikOf(m), kh = m.khozyaystvo;
  if (!kto) return;
  const spryatano = kh.spryatano.some((s) => s.kem !== m.seneschal.kto && s.skolko > 0), sdvinuto = (["khleb", "seno"] as const).some((chto) => Math.round(zapasPoKlyuchniku(m, chto)) !== Math.round(poDokladu(m, chto)));
  const z = m.zapisi.lyudi[kto], vskryto = pristrastieZapasov(m).poTeme ? !!z?.poTeme?.includes(TEMA_ZAPASOV) : !!z?.pristrastie;
  if (!spryatano && (!sdvinuto || vskryto)) return;
  const svezhiy = m.sledy.some((s) => s.text === SLED_VEDOMOSTI && schyotKogda(cherezMesyatsev(s.kogda, B.marka.vedomostMesyatsev)) > schyotKogda(m.vremya));
  if (!svezhiy) polozhit(m, { zapis, kanal: "vedomost", yasnost: "zametno", rovno: true, text: SLED_VEDOMOSTI, istochnik: "khozyaystvo", o: kto, mesto: "zamok" });
}
// Дело «Книги и счёт» (44.3): ведомость показывает правду — закрома по книге, числом. След ясный и доходит сразу; с докладом ключника о той же записи он
// расходится сам, если ключник назвал иначе: так узнаётся пристрастие (17). Записи хозяйства ещё не было — сверять не с чем.
export function sveritZapasy(m: Marka): Sled | null {
  const z = poslednyaya(m, { vid: VID_KHOZYAYSTVO }), kh = m.khozyaystvo;
  if (!z) return null;
  const text = `закрома по книге: хлеба ${skolko("khleb", Math.round(kh.khleb))}, сена ${skolko("seno", Math.round(kh.seno))}, серебра ${skolko("serebro", Math.round(poDokladu(m, "serebro")))}`;
  return dostavit(m, polozhit(m, { zapis: z.n, kanal: "vedomost", yasnost: "yasno", rovno: true, naverno: true, text, istochnik: "khozyaystvo", mesto: "zamok" }));
}

// ---------- вклад в подать (правило коня; srez.md, 26, ответ 2) ----------
// Вариант карточки кладёт в опись свой вклад, жетон подати считает остаток. Мёд уходит сборщице сейчас и по её цене — ниже той, по какой добро берут к сроку:
// разница и есть цена варианта. Серебро Сенешаля — то, что вариант уже потратил, — идёт в счёт подати. Зерно на подать смолото к сроку — излишек хлеба
// сверх зимы пойдёт в уплату; без этого хлеб в подать не берут.
export function vkladVPodat(m: Marka, o: { chto: "myod" | "svoyo" | "zerno" }, potracheno: number, s: Ref): Peremena[] {
  const kh = m.khozyaystvo, z = m.zhetony.filter((x) => podatnyy(x) && zhetonLezhit(x)).at(-1);
  if (!z) return [{ stroka: 18, text: "подать: жетона на дорожке нет — вклад класть некуда" }];
  if (o.chto === "zerno") {
    kh.podatZerno = s;
    return [{ stroka: 26, text: "зерно на подать смолото к сроку: излишек хлеба сверх зимы пойдёт в счёт подати" }];
  }
  let chto = "серебро Сенешаля", monet = Math.round(potracheno);
  if (o.chto === "myod") {
    const tsenaEyo = tsena("myod") * B.marka.podatMyodomDolya, pudov = tsenaEyo > 0 ? Math.min(Math.floor(kh.myod), Math.ceil(ostatokUplaty(m, z) / tsenaEyo)) : 0;
    monet = Math.min(ostatokUplaty(m, z), Math.floor(pudov * tsenaEyo));
    kh.myod = round1(kh.myod - pudov);
    chto = `мёд сборщице по её цене — ${pudov} пуд.`;
  }
  if (monet <= 0) return [{ stroka: 26, text: `в счёт подати: ${o.chto === "myod" ? "мёда нет" : "серебра нет"} — вклада нет` }];
  (kh.podatVklad ??= []).push({ chto, monet, s });
  utochnitSpryatannoe(m);
  return [{ stroka: 26, text: `в счёт подати: ${chto} — ${monet} мон.; остаток урока — ${ostatokUplaty(m, z)} мон.` }];
}

// ---------- мёд марки на торгу (54 «Мёд по своей цене»; ответ автора на вопрос И37г1а, 4) ----------
// Четыре пути полями, по правилу коня. Скупщик берёт дома по своей цене — серебро сразу. В Ваделу с обозом — полная цена, но мёд уезжает сейчас, а серебро
// придёт в первый месяц санного пути: к сроку подати его нет, и прогноз сам ставит жетон под угрозу. Заимодавцу в рост — по его цене, той же, что у скупщика:
// вклад в жетон роста, к сроку он закроется сам. С соседями — полная цена за вычетом их доли; серебро — через месяц, когда союз вернётся из Ваделы:
// позже срока подати, раньше своего обоза (ответ автора на вопрос И37г1б, 2). Сразу платит только скупщик. Пятый путь — отказать скупщику: мёд ждёт сборщицу
// (ответ автора на вопрос И37г1в, 2).
// Счёт пути без перемен в описи: сколько пудов уйдёт, сколько серебра придёт сразу, сколько — позже и когда, сколько ляжет в счёт роста. По нему продаёт
// myodNaTorgu и примеряет Сенешаль-автомат: сойдётся ли подать после варианта (myodMimoPodati в player.ts).
export type MyodKak = "skupshchik" | "vadela" | "rost" | "sosedi" | "zhdyot";
export interface MyodPut { pudov: number; srazu: number; pozzhe?: { monet: number; god: number; mesyats: number; dekada?: number }; vRost?: number }
export function myodPut(m: Marka, kak: MyodKak): MyodPut {
  const M = B.marka, pudov = Math.floor(m.khozyaystvo.myod), polnaya = tsena("myod");
  if (pudov <= 0 || kak === "zhdyot") return { pudov: 0, srazu: 0 };
  if (kak === "rost") {
    const z = m.zhetony.filter((x) => x.vid === "rost_zaimodavtsu" && zhetonLezhit(x)).at(-1), egoTsena = polnaya * M.torgSkupshchik;
    if (!z || egoTsena <= 0) return { pudov: 0, srazu: 0 };
    const nado = Math.min(pudov, Math.ceil(ostatokUplaty(m, z) / egoTsena)), monet = Math.min(ostatokUplaty(m, z), Math.floor(nado * egoTsena));
    return monet > 0 ? { pudov: nado, srazu: 0, vRost: monet } : { pudov: 0, srazu: 0 };
  }
  if (kak === "skupshchik") return { pudov, srazu: round1(pudov * polnaya * M.torgSkupshchik) };
  return { pudov, srazu: 0, pozzhe: { monet: round1(pudov * polnaya * (kak === "sosedi" ? 1 - M.myodSosedyamDolya : 1)), ...kogdaVernyotsya(m, kak) } };
}
export function myodNaTorgu(m: Marka, kak: MyodKak, s: Ref): Peremena[] {
  const kh = m.khozyaystvo, put = myodPut(m, kak), pudov = put.pudov;
  if (Math.floor(kh.myod) <= 0) return [{ stroka: 26, text: "мёда к торгу нет: продавать нечего" }];
  // отказать скупщику (54.5): мёд остаётся в закромах и к сроку уйдёт сборщице по цене уплаты
  if (kak === "zhdyot") return [{ stroka: 26, text: `мёд — ${Math.floor(kh.myod)} пуд. остаётся в закромах: к сроку уйдёт в подать по цене уплаты` }];
  if (kak === "rost") {
    const z = m.zhetony.filter((x) => x.vid === "rost_zaimodavtsu" && zhetonLezhit(x)).at(-1);
    if (!z || tsena("myod") * B.marka.torgSkupshchik <= 0) return [{ stroka: 18, text: "рост заимодавцу: жетона на дорожке нет — отдавать не за что" }];
    if (!put.vRost) return [{ stroka: 18, text: "рост заимодавцу уже покрыт" }];
    kh.myod = round1(kh.myod - pudov);
    (kh.rostVklad ??= []).push({ chto: `мёд заимодавцу по его цене — ${pudov} пуд.`, monet: put.vRost, s });
    return [{ stroka: 26, text: `в счёт роста: мёд заимодавцу по его цене — ${pudov} пуд. на ${put.vRost} мон.; остаток — ${ostatokUplaty(m, z)} мон.` }];
  }
  kh.myod = round1(kh.myod - pudov);
  if (!put.pozzhe) {
    kh.serebro = round1(kh.serebro + put.srazu);
    return [{ stroka: 26, text: `мёд — ${pudov} пуд. продан скупщику по его цене: ${chislo(put.srazu)} мон.` }];
  }
  const sosedi = kak === "sosedi", monet = put.pozzhe.monet;
  (kh.vPuti ??= []).push({ chto: `мёд в Ваделу ${sosedi ? "с соседями" : "с обозом"} — ${pudov} пуд.`, ...put.pozzhe, s });
  return [{ stroka: 26, text: sosedi
    ? `мёд — ${pudov} пуд. ушёл в Ваделу с соседями, доля — им: ${chislo(monet)} мон. придут через месяц, когда союз вернётся, — позже срока подати`
    : `мёд — ${pudov} пуд. придержан и уедет в Ваделу с обозом: ${chislo(monet)} мон. придут по санному пути, позже срока подати` }];
}
