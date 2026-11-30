// Хозяйство месяца (задача И37г1; замысел — docs/design/svyazi.md, разделы 44–45; srez.md, раздел 29): одна запись прихода и расхода в конце месяца,
// осенний торг, запас по правде и по докладу ключника, вклад в подать. Что место даёт и что будет к сроку, считает dokhod.ts; здесь запас меняется.
// Правда лежит в журнале скрытой записью; игрок видит доклад ключника — правда минус спрятанное, с его пристрастием. Разницу показывает ведомость («Книги и счёт»).
import type { Bias, BiasTheme } from "../../data/types";
import { GOD } from "../../data/marka/calendar";
import { POTOK_MERY } from "../../data/marka/potoki";
import { STATE_WORDS } from "../../data/conditions";
import { BALANCE as B } from "../balance";
import { portrait } from "../portrait";
import { round1 } from "../util";
import { chelovek, cherezMesyatsev, schyotKogda, seat, zhiv, type Marka, type PersonId, type Ref, type Sled, type Zapas } from "./state";
import { poslednyaya, zapisat } from "./journal";
import { DOBRO_K_TORGU, poDokladu, poraSeychas, slovoPoZapasu, tsena, zhetonLezhit } from "./derive";
import { ostatokUplaty, podatnyy, prikhodMesyatsa, raskhodMesyatsa, strokaText, type StrokaKhozyaystva } from "./dokhod";
import { MESYATS_NOVI, reshitUrozhay } from "./mir";
import { NEDOSTAYOT_ZHALOVANYE } from "./mesta";
import { dostavit, polozhit } from "./sledy";

type Peremena = { stroka: number; text: string };
export const VID_KHOZYAYSTVO = "khozyaystvo", METKA_GOLOD = "голод в замке";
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

// ---------- запись месяца (44.2) ----------
// Что случилось с запасом за месяц: приход и расход строками; чего не хватило; что продано на торгу.
export interface KhronikaKhozyaystva { zapis: Ref; prikhod: StrokaKhozyaystva[]; raskhod: StrokaKhozyaystva[]; nekhvatilo: string[]; prodano: string[] }
const NE_KHVATILO: Record<string, string> = {
  prokorm: "хлеба не хватило: замок недоедает", stoylo: "сена не хватило: кони и скот голодают", zhalovanye: "жалованье не выплачено: серебра нет",
};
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
    if (otdano < x.v) nekhvatilo.push(NE_KHVATILO[x.id]);
  }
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
  // выручка в пути пришла: мёд, что уехал в Ваделу с обозом
  for (const x of kh.vPuti ?? []) if (x.god === m.vremya.god && x.mesyats === mesyats) { kh.serebro = round1(kh.serebro + x.monet); stroki.push({ stroka: 26, text: `приход: ${x.chto} — ${chislo(x.monet)} мон.` }); }
  if (kh.vPuti) { kh.vPuti = kh.vPuti.filter((x) => !(x.god === m.vremya.god && x.mesyats === mesyats)); if (!kh.vPuti.length) delete kh.vPuti; }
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

// ---------- запас по правде и по докладу (44.3) ----------
const klyuchnikOf = (m: Marka): PersonId | undefined => { const kto = seat(m, "klyuchnik")?.kto; return kto && zhiv(chelovek(m, kto)) ? kto : undefined; };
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
// вклад в жетон роста, к сроку он закроется сам. С соседями — полная цена за вычетом их доли, серебро сразу.
export function myodNaTorgu(m: Marka, kak: "skupshchik" | "vadela" | "rost" | "sosedi", s: Ref): Peremena[] {
  const kh = m.khozyaystvo, M = B.marka, pudov = Math.floor(kh.myod), polnaya = tsena("myod");
  if (pudov <= 0) return [{ stroka: 26, text: "мёда к торгу нет: продавать нечего" }];
  if (kak === "rost") {
    const z = m.zhetony.filter((x) => x.vid === "rost_zaimodavtsu" && zhetonLezhit(x)).at(-1), egoTsena = polnaya * M.torgSkupshchik;
    if (!z || egoTsena <= 0) return [{ stroka: 18, text: "рост заимодавцу: жетона на дорожке нет — отдавать не за что" }];
    const nado = Math.min(pudov, Math.ceil(ostatokUplaty(m, z) / egoTsena)), monet = Math.min(ostatokUplaty(m, z), Math.floor(nado * egoTsena));
    if (monet <= 0) return [{ stroka: 18, text: "рост заимодавцу уже покрыт" }];
    kh.myod = round1(kh.myod - nado);
    (kh.rostVklad ??= []).push({ chto: `мёд заимодавцу по его цене — ${nado} пуд.`, monet, s });
    return [{ stroka: 26, text: `в счёт роста: мёд заимодавцу по его цене — ${nado} пуд. на ${monet} мон.; остаток — ${ostatokUplaty(m, z)} мон.` }];
  }
  kh.myod = round1(kh.myod - pudov);
  if (kak === "vadela") {
    let k = cherezMesyatsev({ ...m.vremya, dekada: 1, otrezok: 1 }, 1);
    while (GOD[k.mesyats - 1] !== "sanny_put") k = cherezMesyatsev(k, 1);
    const monet = round1(pudov * polnaya);
    (kh.vPuti ??= []).push({ chto: `мёд в Ваделу с обозом — ${pudov} пуд.`, monet, god: k.god, mesyats: k.mesyats, s });
    return [{ stroka: 26, text: `мёд — ${pudov} пуд. придержан и уедет в Ваделу с обозом: ${chislo(monet)} мон. придут по санному пути, позже срока подати` }];
  }
  const monet = round1(pudov * polnaya * (kak === "skupshchik" ? M.torgSkupshchik : 1 - M.myodSosedyamDolya));
  kh.serebro = round1(kh.serebro + monet);
  return [{ stroka: 26, text: `мёд — ${pudov} пуд. ${kak === "skupshchik" ? "продан скупщику по его цене" : "ушёл в Ваделу с соседями, доля — им"}: ${chislo(monet)} мон.` }];
}
