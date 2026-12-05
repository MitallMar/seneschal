// Жетоны на дорожке года — строка описи 18 (задача И37в; замысел — docs/design/svyazi.md, 31–32 и 36, решено 28.11.2026).
// На каждом стыке декад жетон примеряется к состоянию (dokhod.ts, primerit): не хватает — «под угрозой», с причиной словом. Вышел срок — сошлось: закрыт,
// слово сдержано — авторитет вверх; не сошлось: сорван — авторитет вниз и цена срыва по жетону. Сдвинуть — один раз, до срока, просьбой: доверие стороны
// или расположение силы на шаг вниз. Чужое слово Сенешалю (32.4) закрывает или срывает должник; авторитета оно не трогает: что делать с должником, решает Сенешаль.
import { GOD } from "../../data/marka/calendar";
import type { SideId } from "../../data/marka/sides";
import type { ForceId } from "../../data/deck";
import { ZHETONY_ISPYTANIYA, tokenDef, type TokenId } from "../../data/marka/tokens";
import type { Pora } from "../../data/marka/calendar";
import { BALANCE as B } from "../balance";
import type { Rng } from "../rng";
import { DEKAD, MESYATSEV, chelovek, dvorById, zdes, zhiv, type Marka, type PersonId, type Ref, type Zheton } from "./state";
import { zapisat } from "./journal";
import { DOBRO_K_TORGU, dobroMonet, konnykhText, mesyatsevDoSroka, poDokladu, srokZhetona, tsena, zhetonLezhit } from "./derive";
import { podatnyy, primerit, zernoVPodat } from "./dokhod";
import { POTOK_MERY } from "../../data/marka/potoki";
import { round1 } from "../util";
import { SIDE_NAMES, doverie, shkalaSily, slavaHod } from "./storony";
import { FORCES } from "../../data/forces";
import { SHKALY } from "../../data/marka/sily";
import { smotr } from "./derive";
import { utochnitSpryatannoe } from "./khozyaystvo";
import { avtoritetHod } from "./avtoritet";

type Peremena = { stroka: number; text: string };
const storonaOf = (z: Zheton): SideId | undefined => ("storona" in z.komu ? z.komu.storona : undefined);
const silaOf = (z: Zheton): ForceId | undefined => ("sila" in z.komu ? z.komu.sila : undefined);
export const UDAR_ZHETONA = "удар по испытанию";
// Срок вышел: месяц срока прошёл — или идёт, и кончилась декада срока (смотр — во второй), а без декады — последняя декада месяца.
export const srokVyshel = (m: Marka, z: Zheton): boolean => { const d = mesyatsevDoSroka(m, z); return d < 0 || (d === 0 && m.vremya.dekada >= (z.srok.dekada ?? DEKAD)); };
// Что слово Сенешаля стоит авторитету: сдержано — прибавка, сорвано — потеря (33.1). Чужое слово авторитета не трогает.
export const slovoZhetona = (z: Zheton, sderzhano: boolean): number => {
  const M = B.marka;
  if (z.slovo === "chuzhoe") return 0;
  return sderzhano ? (z.slovo === "bolshoe" ? M.avtSlovoBolshoe : M.avtSlovoMaloe) : -(z.slovo === "bolshoe" ? M.avtSryvBolshoe : M.avtSryvMaloe);
};

// ---------- уплата: что отдано к сроку ----------
// Подати — сперва вклады, что уже легли в опись (мёд сборщице вперёд, серебро Сенешаля), и зачёт долга казны по головным (43.4); остаток — серебром,
// а чего не хватило — добром по цене, по которой его берут в уплату, ниже торговой: мёд, воск, шкуры, лесное добро; подати — ещё и зерном, если его смололи
// к сроку (66). Сено и хлеб долга — возами и пудами. Возвращает, что отдано, словами. Платит тем же, чем примерка считала «хватит» (platyozh в dokhod.ts).
interface Otdano { text: string; nedoimka: number }
function uplatit(m: Marka, z: Zheton): Otdano {
  const kh = m.khozyaystvo, n = z.nado ?? {}, out: string[] = [], dolya = B.marka.podatDobromDolya;
  let ostalos = n.monet ?? 0;
  if (n.monet) {
    if (z.vid === "rost_zaimodavtsu") { for (const v of kh.rostVklad ?? []) { ostalos -= v.monet; out.push(`в счёт — ${v.chto}: ${v.monet} мон.`); } delete kh.rostVklad; }
    if (podatnyy(z)) {
      for (const v of kh.podatVklad ?? []) { ostalos -= v.monet; out.push(`в счёт — ${v.chto}: ${v.monet} мон.`); }
      const zachyot = Math.min(m.kromka.dolgKazny, Math.max(0, ostalos));
      if (zachyot > 0) { m.kromka.dolgKazny -= zachyot; ostalos -= zachyot; out.push(`зачтён долг казны по головным — ${zachyot} мон.`); }
    }
    const serebrom = Math.min(kh.serebro, Math.max(0, ostalos));
    kh.serebro = round1(kh.serebro - serebrom); ostalos -= serebrom;
    if (serebrom) out.push(`серебром ${Math.round(serebrom)} мон.`);
    for (const chto of DOBRO_K_TORGU) {
      const za = tsena(chto) * dolya, mera = ostalos > 0 && za > 0 ? Math.min(kh[chto], Math.ceil(ostalos / za)) : 0;
      if (mera <= 0) continue;
      kh[chto] = round1(kh[chto] - mera); ostalos -= mera * za;
      out.push(`${POTOK_MERY[chto].name} — ${String(mera).replace(".", ",")} ${POTOK_MERY[chto].mera} на ${Math.round(mera * za)} мон.`);
    }
    const zaPud = tsena("khleb") * dolya, zerna = podatnyy(z) && ostalos > 0 && zaPud > 0 ? Math.min(zernoVPodat(m, kh, srokZhetona(z).mesyats), Math.ceil(ostalos / zaPud)) : 0;
    if (zerna > 0) { kh.khleb = round1(kh.khleb - zerna); ostalos -= zerna * zaPud; out.push(`зерном ${zerna} пуд. на ${Math.round(zerna * zaPud)} мон.`); }
  }
  for (const [chto, slovo] of [["seno", "сена"], ["khleb", "хлеба"]] as const) if (n[chto]) { kh[chto] = Math.max(0, kh[chto] - n[chto]); out.push(`${slovo} ${n[chto]}`); }
  utochnitSpryatannoe(m);
  return { text: out.join(", "), nedoimka: Math.max(0, Math.ceil(ostalos)) };
}
// Срок подати вышел — вклады и смолотое зерно этого года уходят вместе с жетоном.
function konetsPodati(m: Marka, z: Zheton): void {
  if (!podatnyy(z)) return;
  delete m.khozyaystvo.podatVklad; delete m.khozyaystvo.podatZerno;
}

// ---------- конь к смотру (И37в2; ответ автора на вопрос И37в, 2) ----------
// Вариант карточки кладёт недостающее в опись, а не слово о жетоне: мерин старосты, занятый у соседа, зачёт воеводы — до конца смотра; купленный — насовсем,
// конём пешего служилого. Жетон «люди к смотру» примеряет коня сам и сразу: хватило — цел, коня не стало — снова под угрозой, с настоящей причиной.
export const METKA_KON = "конь к смотру";
export function konKSmotru(m: Marka, o: { chto: string; v: 1 | -1; nasovsem?: true }, s: Ref): Peremena[] {
  const peshiy = o.nasovsem && o.v > 0 ? zdes(m).find((p) => p.sluzhba === "служилый" && p.zdorovye.state === "ok" && !p.kon) : undefined;
  if (peshiy) peshiy.kon = true;
  else (m.khozyaystvo.koniKSmotru ??= []).push({ chto: o.chto, v: o.v, ...(o.nasovsem ? { nasovsem: true as const } : {}), s });
  const out: Peremena[] = [{ stroka: 26, text: `${o.chto}${peshiy ? ` — под ${peshiy.imya}, насовсем` : o.v > 0 ? " — до конца смотра" : ""}: ${konnykhText(m)}` }];
  return [...out, ...primeritSeychas(m, "lyudi_k_smotru")];
}
// Примерить жетон сейчас, не дожидаясь стыка декад: состояние изменилось на глазах. Слово карточки о жетоне (poKartochke) примерка не перебивает.
export function primeritSeychas(m: Marka, vid: Zheton["vid"]): Peremena[] {
  const z = m.zhetony.find((x) => x.vid === vid && zhetonLezhit(x)), p = z && !z.poKartochke ? primerit(m, z) : null;
  if (!z || !p) return [];
  const stalo = otmetit(z, p);
  return stalo ? [{ stroka: 18, text: stalo === "tsel" ? `жетон «${z.chto}» — цел: хватает` : `жетон «${z.chto}» — ${stalo === "vprityk" ? "впритык" : "под угрозой"}: ${p.prichina ?? "не хватает"}` }] : [];
}
// Пометить жетон по примерке: не сходится — «под угрозой» или, пока до срока уплаты далеко, «впритык» (жетон лежит, причина при нём); сошлось — цел.
// Возвращает, чем жетон стал, если помета или причина изменились: «tsel», «vprityk», «ugroza»; novaya — помета другая, а не только причина.
export function otmetit(z: Zheton, p: { khvatit: boolean; prichina?: string; vprityk?: true }): "tsel" | "vprityk" | "ugroza" | null {
  const bylo = z.sostoyanie === "ugroza" ? "ugroza" : z.vprityk ? "vprityk" : "tsel", stalo = p.khvatit ? "tsel" : p.vprityk ? "vprityk" : "ugroza";
  if (bylo === stalo && (stalo === "tsel" || z.prichina === p.prichina)) return null;
  z.sostoyanie = stalo === "ugroza" ? "ugroza" : z.sdvigali ? "sdvinut" : "lezhit";
  if (stalo === "vprityk") z.vprityk = true; else delete z.vprityk;
  if (stalo === "tsel") delete z.prichina; else z.prichina = p.prichina;
  return stalo;
}
// Конец смотра: кони, взятые на время, возвращаются — мерин пашет, заёмный идёт к соседу; купленный остаётся.
function konetsSmotra(m: Marka, z: Zheton): Peremena[] {
  const koni = m.khozyaystvo.koniKSmotru ?? [], vremennye = koni.filter((x) => !x.nasovsem);
  if (z.vid !== "lyudi_k_smotru" || !vremennye.length) return [];
  const ostalos = koni.filter((x) => x.nasovsem);
  if (ostalos.length) m.khozyaystvo.koniKSmotru = ostalos; else delete m.khozyaystvo.koniKSmotru;
  const vernulis = vremennye.filter((x) => x.v > 0).map((x) => x.chto);
  return vernulis.length ? [{ stroka: 26, text: `смотр кончился — ${vernulis.join(", ")}: больше не в счёт` }] : [];
}

// ---------- закрыт, сорван, сдвинут ----------
// Закрыт: слово сдержано. dosrochno — раньше месяца срока: ещё и сверху (33.1). Сторона, которой слово дано, — доверие вверх; слава «слово держит».
export function zakrytZheton(m: Marka, z: Zheton, s: Ref, kak: { dosrochno?: boolean; platit?: boolean } = {}): Peremena[] {
  const otdano = kak.platit ? uplatit(m, z).text : "", storona = storonaOf(z), out: Peremena[] = [];
  z.sostoyanie = "zakryt"; delete z.prichina; delete z.vprityk;
  konetsPodati(m, z);
  out.push({ stroka: 18, text: `жетон «${z.chto}» закрыт${kak.dosrochno ? " досрочно" : " в срок"}${otdano ? `: отдано ${otdano}` : ""}` }, ...konetsSmotra(m, z));
  // долг двора вернулся в закрома: сено или хлеб, что Сенешаль дал в долг просителю (144; И37е)
  if (z.vozvrat) {
    m.khozyaystvo[z.vozvrat.chto] += z.vozvrat.v;
    out.push({ stroka: 26, text: `${z.vozvrat.chto === "seno" ? "сено" : "хлеб"}: долг вернули — +${String(z.vozvrat.v).replace(".", ",")} ${z.vozvrat.chto === "seno" ? "воз." : "пуд."}` });
  }
  if (z.slovo === "chuzhoe") return out;
  out.push(avtoritetHod(m, slovoZhetona(z, true) + (kak.dosrochno ? B.marka.avtDosrochno : 0), `слово сдержано — «${z.chto}»${kak.dosrochno ? ", досрочно" : ""}`, s));
  const vverkh = storona ? doverie(m, storona, 1) : null, sila = silaOf(z);
  if (storona && vverkh) out.push({ stroka: 14, text: `${SIDE_NAMES[storona]}: ${vverkh}` });
  // жетон силы закрыт в срок — её расположение вверх; досрочно — сильнее (sily.md, 3.2)
  // большое слово двигает ступень сразу, малое — повод под ступенью: как у доверия сторон (svyazi.md, 35.2)
  if (sila && FORCES.find((f) => f.id === sila)!.scales.some((x) => x.id === "raspolozhenie")) {
    out.push({ stroka: 15, text: shkalaSily(m, sila, "raspolozhenie", kak.dosrochno ? 2 : 1, { srazu: z.slovo === "bolshoe" }) });
  }
  out.push({ stroka: 31, text: slavaHod(m, "slovo", 1) });
  return out;
}
// Сорван: срок вышел, условие не сошлось. Цена — по жетону: доверие стороны, расположение силы, недоимка в книгу; авторитет — по слову.
// platit — срок уплаты вышел, а на всё не хватило (И37г1): что есть, уходит в счёт — серебро и добро, — а недоимкой пишется остаток.
export function sorvatZheton(m: Marka, z: Zheton, s: Ref, kak: { otdano?: Otdano } = {}): Peremena[] {
  const otdano = kak.otdano, skolko = otdano ? otdano.nedoimka : z.nado?.monet;
  delete z.vprityk;
  const out: Peremena[] = [{ stroka: 18, text: `жетон «${z.chto}» сорван${z.prichina ? `: ${z.prichina}` : ""} — ${z.sryv.text}` }], sila = silaOf(z);
  if (otdano?.text) out.push({ stroka: 26, text: `в счёт ушло: ${otdano.text}${otdano.nedoimka ? ` — не хватило ${otdano.nedoimka} мон.` : ""}` });
  z.sostoyanie = "sorvan";
  konetsPodati(m, z);
  out.push(...konetsSmotra(m, z));
  if (z.slovo === "chuzhoe") return out;
  out.push(avtoritetHod(m, slovoZhetona(z, false), `слово сорвано — «${z.chto}»`, s));
  const tsena = z.sryv.doverie, komu = tsena?.storona === "komu" ? storonaOf(z) : tsena?.storona;
  // «на два» и срыв большого слова двигают ступень сразу, малое — шаг мелкого счёта (35.2)
  const upalo = tsena && komu ? doverie(m, komu, tsena.v, { srazu: tsena.v < -1 || z.slovo === "bolshoe" }) : null;
  if (komu && upalo) out.push({ stroka: 14, text: `${SIDE_NAMES[komu]}: ${upalo}` });
  // сорван жетон палаты при расположении «на исходе» — досрочный приговор (sily.md, 14.8): его вынесет ход силы на этом же стыке
  if (sila && z.sryv.raspolozhenie && naIskhode(m, sila)) m.sily[sila].dosrochno = s;
  if (sila && z.sryv.raspolozhenie) out.push({ stroka: 15, text: shkalaSily(m, sila, "raspolozhenie", z.sryv.raspolozhenie, { srazu: z.sryv.raspolozhenie < -1 || z.slovo === "bolshoe" }) }, ...posleSryva(m, sila));
  if (sila && z.sryv.nedoimka) { m.sily[sila].dolgi.push({ chto: `недоимка: ${z.chto}`, ...(skolko ? { monet: skolko } : {}), s, ...(podatnyy(z) ? { sryv: true as const } : {}) }); out.push({ stroka: 15, text: `недоимка записана в книгу${skolko ? ` — ${skolko} мон.` : ""}` }); }
  out.push({ stroka: 31, text: slavaHod(m, "slovo", -1) });
  return out;
}
// Сорван жетон силы или недоимка легла в книгу (sily.md, 3.2 и 15.3): её своя шкала — повод вверх, «повод присмотреться»; сорван жетон палаты — вес Ратши
// в палате растёт, а напор падает: Сенешаль слабеет сам — Ратше выгодно ждать.
const naIskhode = (m: Marka, sila: ForceId): boolean => { const steps = FORCES.find((f) => f.id === sila)!.scales.find((x) => x.id === "raspolozhenie")?.steps; return !!steps && m.sily[sila].shkaly.raspolozhenie === steps.at(-1)!.name; };
function posleSryva(m: Marka, sila: ForceId): Peremena[] {
  const out: Peremena[] = [{ stroka: 15, text: shkalaSily(m, sila, SHKALY[sila].svoya, 1) }];
  if (sila === "svetlost") out.push({ stroka: 15, text: `Ратша: ${shkalaSily(m, "ratsha", "ves", 1)}` }, { stroka: 15, text: `Ратша: ${shkalaSily(m, "ratsha", "napor", -1)}` });
  return out;
}
// Малая недоимка подати (ответ автора на вопрос И37г1, 3): всё, что было, ушло в счёт, а не хватило немного — до marka.malayaNedoimka урока. Это не срыв:
// недоимка пишется в книгу палаты и с прибавкой переходит в урок следующего года; расположение палаты — на шаг вниз, авторитет — на marka.avtNedoimka.
// Жетон закрыт с пометой недоимки; доверие и слава «слово держит» не двигаются — слово сдержано не до конца.
// Один раз палата терпит: если в уроке уже лежит недоимка прошлого года, новая — срыв, каким бы малым ни был остаток (ответ автора на вопрос И37г1а, 3).
export const malaya = (z: Zheton, nedoimka: number): boolean => podatnyy(z) && !z.dolgVKnige && nedoimka > 0 && nedoimka <= (z.nado?.monet ?? 0) * B.marka.malayaNedoimka;
export function nedoimkaVKnigu(m: Marka, z: Zheton, s: Ref, otdano: Otdano): Peremena[] {
  const sila = silaOf(z), dolg = Math.ceil(otdano.nedoimka * (1 + B.marka.nedoimkaPribavka));
  z.sostoyanie = "zakryt"; z.nedoimka = otdano.nedoimka; delete z.prichina; delete z.vprityk;
  konetsPodati(m, z);
  m.khozyaystvo.nedoimka = (m.khozyaystvo.nedoimka ?? 0) + dolg;
  const out: Peremena[] = [
    { stroka: 18, text: `жетон «${z.chto}» — недоимка в книгу: отдано ${otdano.text}; не хватило ${otdano.nedoimka} мон.` },
    { stroka: 26, text: `недоимка ${otdano.nedoimka} мон. записана в книгу палаты: в урок следующего года — ${dolg} мон.` },
    avtoritetHod(m, -B.marka.avtNedoimka, `недоимка в книгу — «${z.chto}»`, s),
  ];
  if (sila) { m.sily[sila].dolgi.push({ chto: `недоимка в книгу: ${z.chto}`, monet: dolg, s }); out.push({ stroka: 15, text: shkalaSily(m, sila, "raspolozhenie", -1, { srazu: true }) }, ...posleSryva(m, sila)); }
  return out;
}
// Сдвинуть (32.3): один раз, до срока, просьбой к тому, кому должен. Подать палате так не сдвигают — только отсрочкой у сборщицы; чужое слово сдвигает не Сенешаль.
// Указ силы (И37г4) о сроке не просят: на него отвечают — исполнить или отказать — карточкой хода.
export const mozhnoSdvinut = (m: Marka, z: Zheton): boolean =>
  zhetonLezhit(z) && !z.sdvigali && z.slovo !== "chuzhoe" && !srokVyshel(m, z) && z.vid !== "podat" && z.vid !== "otsrochka_podati" && z.vid !== "ukaz" && (!!storonaOf(z) || !!silaOf(z));
export function sdvinutZheton(m: Marka, z: Zheton): Peremena[] {
  const i = GOD.lastIndexOf(z.srok.pora), pora = GOD[(i + 1) % MESYATSEV], storona = storonaOf(z), sila = silaOf(z);
  z.srok = { god: z.srok.god + (i + 1 >= MESYATSEV ? 1 : 0), pora };
  z.sostoyanie = "sdvinut"; z.sdvigali = true; delete z.prichina;
  const out: Peremena[] = [{ stroka: 18, text: `жетон «${z.chto}» сдвинут просьбой: новый срок — следующая пора` }];
  const upalo = storona ? doverie(m, storona, -1) : null;
  if (storona && upalo) out.push({ stroka: 14, text: `${SIDE_NAMES[storona]}: ${upalo}` });
  if (sila) out.push({ stroka: 15, text: shkalaSily(m, sila, "raspolozhenie", -1, { srazu: true }) });
  return out;
}

// ---------- стык декад: примерка и срок ----------
// Должник закроет ли чужое слово: шанс — ручка; у бедного двора — доля этого шанса.
function dolzhnikZakroet(m: Marka, z: Zheton, rng: Rng): boolean {
  const p = z.dolzhnik ? chelovek(m, z.dolzhnik) : undefined, bednyy = !!p?.dvor && dvorById(m, p.dvor).dostatok === "bednyy";
  return !!p && zhiv(p) && rng.chance(B.marka.chuzhoeSlovo * (bednyy ? B.marka.chuzhoeBednyy : 1));
}
const zapisZhetona = (m: Marka, z: Zheton, text: string, metki: string[] = []): Ref => zapisat(m, {
  chto: { rod: "bez_kartochki", vid: "zheton" }, text, reshal: { kto: "nikto" }, vidimost: "na_vidu", izZa: z.otkuda > 1 ? [z.otkuda] : [], metki: ["жетон", z.chto, ...metki],
});
// Срок жетона вышел: закрыт, недоимка в книгу или сорван — своей записью. dolzhnik — сорвано чужое слово: простить или взыскать, решит Сенешаль.
function podvesti(m: Marka, z: Zheton, rng: Rng, kogda = "срок вышел"): { n: Ref; dolzhnik: boolean } {
  const p = primerit(m, z), chuzhoe = z.slovo === "chuzhoe", soshlos = chuzhoe ? dolzhnikZakroet(m, z, rng) : p ? p.khvatit : true;
  if (p && !p.khvatit && p.prichina) z.prichina = p.prichina;
  // срок уплаты вышел, а на всё не хватило: что есть, уходит в счёт. О жетоне сказала карточка — он сорван её словом, а не нехваткой: платить вдогонку нечего
  const platit = !chuzhoe && z.zakryt.includes("uplata"), otdano = !soshlos && platit && !z.poKartochke ? uplatit(m, z) : undefined, vKnigu = !!otdano && malaya(z, otdano.nedoimka);
  const udar = !soshlos && !vKnigu && ZHETONY_ISPYTANIYA.includes(z.vid) ? [UDAR_ZHETONA] : [];
  const n = zapisZhetona(m, z, soshlos ? `${kogda}: жетон «${z.chto}» закрыт` : vKnigu ? `${kogda}: жетон «${z.chto}» — недоимка в книгу` : `${kogda}: жетон «${z.chto}» сорван`, udar);
  m.zhurnal.at(-1)!.izmenilos.push(...(soshlos ? zakrytZheton(m, z, n, { platit }) : vKnigu ? nedoimkaVKnigu(m, z, n, otdano!) : sorvatZheton(m, z, n, { otdano })));
  return { n, dolzhnik: chuzhoe && !soshlos };
}
// Смотр прошёл (ответ автора по сверке И37д, 3): у одного смотра — один исход, и он последний. Жетон «люди к смотру» подводится в момент смотра, а не на стыке
// декад: что случится в марке после — вода прибыла, конь пал на обратной дороге, — смотра уже не переменит. Срок сдвинут просьбой — жетон лежит дальше.
export function itogSmotra(m: Marka, rng: Rng): Ref | undefined {
  const z = m.zhetony.find((x) => x.vid === "lyudi_k_smotru" && zhetonLezhit(x));
  return z && srokVyshel(m, z) ? podvesti(m, z, rng, "смотр прошёл").n : undefined;
}
// Что стало с жетонами на стыке: записи журнала — «под угрозой», «закрыт», «сорван»; dolzhniki — сорванные чужие слова: простить или взыскать, решит Сенешаль.
export function stykZhetonov(m: Marka, rng: Rng): { zapisi: Ref[]; dolzhniki: Zheton[] } {
  const zapisi: Ref[] = [], dolzhniki: Zheton[] = [];
  const zapis = (z: Zheton, text: string): Ref => zapisZhetona(m, z, text);
  for (const z of m.zhetony.filter(zhetonLezhit)) {
    const p = primerit(m, z);
    if (srokVyshel(m, z)) {
      const itog = podvesti(m, z, rng);
      if (itog.dolzhnik) dolzhniki.push(z);
      zapisi.push(itog.n);
    } else if (p) {
      // запись — когда помета новая: стал «впритык» или «под угрозой»; сменилась только причина — без записи
      const bylo = z.sostoyanie === "ugroza" ? "ugroza" : z.vprityk ? "vprityk" : "tsel", stalo = otmetit(z, p);
      if (stalo && stalo !== "tsel" && stalo !== bylo) {
        const slovo = stalo === "vprityk" ? "впритык" : "под угрозой", n = zapis(z, `жетон «${z.chto}» ${slovo}: ${p.prichina ?? "не хватает"}`);
        m.zhurnal.at(-1)!.izmenilos.push({ stroka: 18, text: `жетон «${z.chto}» — ${slovo}: ${p.prichina ?? "не хватает"}` }); zapisi.push(n);
      }
    }
  }
  return { zapisi, dolzhniki };
}
// Должник не вернул (32.4): простить — он помнит добро, слава «здесь принимают»; взыскать — по правде, но двор в обиде и может уйти.
export function reshitDolzhnika(m: Marka, z: Zheton, kak: "prostit" | "vzyskat", pomnit: (u: PersonId, znak: "dobro" | "obida", chto: string, s: Ref) => string): Ref {
  const p = z.dolzhnik ? chelovek(m, z.dolzhnik) : undefined, kto = p ? p.polnoe : "должник";
  const n = zapisat(m, {
    chto: { rod: "bez_kartochki", vid: "dolzhnik" }, text: `долг «${z.chto}» не вернули: ${kto} — Сенешаль ${kak === "prostit" ? "простил" : "взыскал"}`,
    ...(p ? { kto: { "должник": [p.id] } } : {}), reshal: { kto: "igrok" }, vidimost: "na_vidu", izZa: z.otkuda > 1 ? [z.otkuda] : [], metki: [kak === "prostit" ? "простил" : "взыскал"],
  });
  const out = m.zhurnal.at(-1)!.izmenilos;
  if (p) out.push({ stroka: 10, text: pomnit(p.id, kak === "prostit" ? "dobro" : "obida", kak === "prostit" ? "простил долг" : "взыскал долг", n) });
  out.push({ stroka: 31, text: kak === "prostit" ? slavaHod(m, "prinimayut", 1, "здесь прощают") : slavaHod(m, "pravda", 1, "здесь взыскивают") });
  return n;
}
// Через сколько месяцев срок — словами дорожки.
export const srokText = (m: Marka, z: Zheton): string => { const d = mesyatsevDoSroka(m, z); return d <= 0 ? "в этом месяце" : d === 1 ? "через месяц" : `через ${d} мес.`; };
export const estCemPlatit = (m: Marka): number => Math.round(poDokladu(m, "serebro")) + dobroMonet(m);

// ---------- календарь: жетоны нового года (31, слой 1) ----------
// Что календарь кладёт на дорожку каждый год: подать к торгу, люди к смотру, рост заимодавцу — если на марке долг. На старте их кладёт сценарий;
// с каждым новым годом — заново, тем же счётом. Жетон прошлого года, что ещё лежит, остаётся: он сорвётся или закроется своим сроком.
export function kalendarnyeZhetony(m: Marka, vidy: { vid: TokenId; pora: Pora }[], otkuda: Ref): Zheton[] {
  const nado = (vid: TokenId): Record<string, number> | undefined => {
    if (vid === "lyudi_k_smotru") { const s = smotr(m); return { lyudey: s.nadoLyudey, konnykh: s.nadoKonnykh }; }
    // недоимка прошлого года в книге палаты — с прибавкой в урок этого года (И37г1а)
    if (vid === "podat") return { monet: m.khozyaystvo.urok + (m.khozyaystvo.nedoimka ?? 0) };
    return vid === "rost_zaimodavtsu" ? { monet: m.khozyaystvo.rost } : undefined;
  };
  const out: Zheton[] = [];
  for (const x of vidy) {
    if (x.vid === "rost_zaimodavtsu" && m.khozyaystvo.rost <= 0) continue; // рост кладётся, если на марке долг
    const def = tokenDef(x.vid), n = nado(x.vid);
    // смотр — во второй декаде ледохода, как в бумажном месяце
    const srok = { god: m.vremya.god, pora: x.pora, ...(x.vid === "lyudi_k_smotru" ? { dekada: 2 } : {}), ...(def.srokKak ? { kak: def.srokKak } : {}) };
    const z: Zheton = {
      id: ++m.schyot.zhetony, vid: x.vid, chto: def.name, komu: def.komu[0], polozhil: "kalendar", slovo: def.slovo, srok, zakryt: def.zakryt, sryv: def.sryv,
      sostoyanie: "lezhit", otkuda, ...(n ? { nado: n } : {}),
    };
    if (x.vid === "podat" && m.khozyaystvo.nedoimka) { z.dolgVKnige = m.khozyaystvo.nedoimka; delete m.khozyaystvo.nedoimka; }
    m.zhetony.push(z); out.push(z);
  }
  // первая примерка: хватит ли к сроку (32.3)
  for (const z of out) { const p = primerit(m, z); if (p) otmetit(z, p); }
  return out;
}
