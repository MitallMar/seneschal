// Жетоны на дорожке года — строка описи 18 (задача И37в; замысел — docs/design/svyazi.md, 31–32 и 36, решено 28.11.2026).
// На каждом стыке декад жетон примеряется к состоянию (derive.ts, primerit): не хватает — «под угрозой», с причиной словом. Вышел срок — сошлось: закрыт,
// слово сдержано — авторитет вверх; не сошлось: сорван — авторитет вниз и цена срыва по жетону. Сдвинуть — один раз, до срока, просьбой: доверие стороны
// или расположение силы на шаг вниз. Чужое слово Сенешалю (32.4) закрывает или срывает должник; авторитета оно не трогает: что делать с должником, решает Сенешаль.
import { GOD } from "../../data/marka/calendar";
import type { SideId } from "../../data/marka/sides";
import type { ForceId } from "../../data/deck";
import { ZHETONY_ISPYTANIYA } from "../../data/marka/tokens";
import { BALANCE as B } from "../balance";
import type { Rng } from "../rng";
import { DEKAD, MESYATSEV, chelovek, dvorById, zdes, zhiv, type Marka, type PersonId, type Ref, type Zheton } from "./state";
import { zapisat } from "./journal";
import { dobroMonet, konnykhText, mesyatsevDoSroka, poDokladu, primerit, zhetonLezhit } from "./derive";
import { SIDE_NAMES, doverie, shkalaSily, slavaHod } from "./storony";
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
// Серебром, а чего не хватило — добром по ценам лора: мёд, воск, шкуры. Сено и хлеб долга — возами и пудами. Возвращает, что отдано, словами.
function uplatit(m: Marka, z: Zheton): string {
  const kh = m.khozyaystvo, n = z.nado ?? {}, out: string[] = [];
  if (n.monet) {
    const serebrom = Math.min(kh.serebro, n.monet);
    let ostalos = n.monet - serebrom;
    kh.serebro -= serebrom;
    if (serebrom) out.push(`серебром ${serebrom} мон.`);
    const dobro: [keyof typeof kh & ("myod" | "vosk" | "shkury"), number, string][] = [
      ["myod", B.marka.pudMyoda, "мёдом"], ["vosk", (B.marka.pudVoskaOt + B.marka.pudVoskaDo) / 2, "воском"], ["shkury", B.marka.shkura, "шкурами"],
    ];
    for (const [chto, tsena, slovo] of dobro) {
      if (ostalos <= 0 || tsena <= 0) continue;
      const mera = Math.min(kh[chto], Math.ceil(ostalos / tsena));
      if (!mera) continue;
      kh[chto] -= mera; ostalos -= mera * tsena;
      out.push(`${slovo} на ${Math.round(mera * tsena)} мон.`);
    }
  }
  for (const [chto, slovo] of [["seno", "сена"], ["khleb", "хлеба"]] as const) if (n[chto]) { kh[chto] = Math.max(0, kh[chto] - n[chto]); out.push(`${slovo} ${n[chto]}`); }
  return out.join(", ");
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
  if (!p.khvatit && (z.sostoyanie !== "ugroza" || z.prichina !== p.prichina)) {
    z.sostoyanie = "ugroza"; z.prichina = p.prichina;
    return [{ stroka: 18, text: `жетон «${z.chto}» — под угрозой: ${p.prichina ?? "не хватает"}` }];
  }
  if (p.khvatit && z.sostoyanie === "ugroza") { z.sostoyanie = z.sdvigali ? "sdvinut" : "lezhit"; delete z.prichina; return [{ stroka: 18, text: `жетон «${z.chto}» — цел: хватает` }]; }
  return [];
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
  const otdano = kak.platit ? uplatit(m, z) : "", storona = storonaOf(z), out: Peremena[] = [];
  z.sostoyanie = "zakryt"; delete z.prichina;
  out.push({ stroka: 18, text: `жетон «${z.chto}» закрыт${kak.dosrochno ? " досрочно" : " в срок"}${otdano ? `: отдано ${otdano}` : ""}` }, ...konetsSmotra(m, z));
  if (z.slovo === "chuzhoe") return out;
  out.push(avtoritetHod(m, slovoZhetona(z, true) + (kak.dosrochno ? B.marka.avtDosrochno : 0), `слово сдержано — «${z.chto}»${kak.dosrochno ? ", досрочно" : ""}`, s));
  const vverkh = storona ? doverie(m, storona, 1) : null;
  if (storona && vverkh) out.push({ stroka: 14, text: `${SIDE_NAMES[storona]}: ${vverkh}` });
  out.push({ stroka: 31, text: slavaHod(m, "slovo", 1) });
  return out;
}
// Сорван: срок вышел, условие не сошлось. Цена — по жетону: доверие стороны, расположение силы, недоимка в книгу; авторитет — по слову.
export function sorvatZheton(m: Marka, z: Zheton, s: Ref): Peremena[] {
  const out: Peremena[] = [{ stroka: 18, text: `жетон «${z.chto}» сорван${z.prichina ? `: ${z.prichina}` : ""} — ${z.sryv.text}` }], sila = silaOf(z);
  z.sostoyanie = "sorvan";
  out.push(...konetsSmotra(m, z));
  if (z.slovo === "chuzhoe") return out;
  out.push(avtoritetHod(m, slovoZhetona(z, false), `слово сорвано — «${z.chto}»`, s));
  const tsena = z.sryv.doverie, komu = tsena?.storona === "komu" ? storonaOf(z) : tsena?.storona;
  // «на два» и срыв большого слова двигают ступень сразу, малое — шаг мелкого счёта (35.2)
  const upalo = tsena && komu ? doverie(m, komu, tsena.v, { srazu: tsena.v < -1 || z.slovo === "bolshoe" }) : null;
  if (komu && upalo) out.push({ stroka: 14, text: `${SIDE_NAMES[komu]}: ${upalo}` });
  if (sila && z.sryv.raspolozhenie) out.push({ stroka: 15, text: shkalaSily(m, sila, "raspolozhenie", z.sryv.raspolozhenie) });
  if (sila && z.sryv.nedoimka) { m.sily[sila].dolgi.push({ chto: `недоимка: ${z.chto}`, ...(z.nado?.monet ? { monet: z.nado.monet } : {}), s }); out.push({ stroka: 15, text: "недоимка записана в книгу" }); }
  out.push({ stroka: 31, text: slavaHod(m, "slovo", -1) });
  return out;
}
// Сдвинуть (32.3): один раз, до срока, просьбой к тому, кому должен. Подать палате так не сдвигают — только отсрочкой у сборщицы; чужое слово сдвигает не Сенешаль.
export const mozhnoSdvinut = (m: Marka, z: Zheton): boolean =>
  zhetonLezhit(z) && !z.sdvigali && z.slovo !== "chuzhoe" && !srokVyshel(m, z) && z.vid !== "podat" && z.vid !== "otsrochka_podati" && (!!storonaOf(z) || !!silaOf(z));
export function sdvinutZheton(m: Marka, z: Zheton): Peremena[] {
  const i = GOD.lastIndexOf(z.srok.pora), pora = GOD[(i + 1) % MESYATSEV], storona = storonaOf(z), sila = silaOf(z);
  z.srok = { god: z.srok.god + (i + 1 >= MESYATSEV ? 1 : 0), pora };
  z.sostoyanie = "sdvinut"; z.sdvigali = true; delete z.prichina;
  const out: Peremena[] = [{ stroka: 18, text: `жетон «${z.chto}» сдвинут просьбой: новый срок — следующая пора` }];
  const upalo = storona ? doverie(m, storona, -1) : null;
  if (storona && upalo) out.push({ stroka: 14, text: `${SIDE_NAMES[storona]}: ${upalo}` });
  if (sila) out.push({ stroka: 15, text: shkalaSily(m, sila, "raspolozhenie", -1) });
  return out;
}

// ---------- стык декад: примерка и срок ----------
// Должник закроет ли чужое слово: шанс — ручка; у бедного двора — доля этого шанса.
function dolzhnikZakroet(m: Marka, z: Zheton, rng: Rng): boolean {
  const p = z.dolzhnik ? chelovek(m, z.dolzhnik) : undefined, bednyy = !!p?.dvor && dvorById(m, p.dvor).dostatok === "bednyy";
  return !!p && zhiv(p) && rng.chance(B.marka.chuzhoeSlovo * (bednyy ? B.marka.chuzhoeBednyy : 1));
}
// Что стало с жетонами на стыке: записи журнала — «под угрозой», «закрыт», «сорван»; dolzhniki — сорванные чужие слова: простить или взыскать, решит Сенешаль.
export function stykZhetonov(m: Marka, rng: Rng): { zapisi: Ref[]; dolzhniki: Zheton[] } {
  const zapisi: Ref[] = [], dolzhniki: Zheton[] = [];
  const zapis = (z: Zheton, text: string, metki: string[] = []): Ref => zapisat(m, {
    chto: { rod: "bez_kartochki", vid: "zheton" }, text, reshal: { kto: "nikto" }, vidimost: "na_vidu", izZa: z.otkuda > 1 ? [z.otkuda] : [], metki: ["жетон", z.chto, ...metki],
  });
  for (const z of m.zhetony.filter(zhetonLezhit)) {
    const p = primerit(m, z);
    if (srokVyshel(m, z)) {
      const chuzhoe = z.slovo === "chuzhoe", soshlos = chuzhoe ? dolzhnikZakroet(m, z, rng) : p ? p.khvatit : true;
      if (p && !p.khvatit && p.prichina) z.prichina = p.prichina;
      const udar = !soshlos && ZHETONY_ISPYTANIYA.includes(z.vid) ? [UDAR_ZHETONA] : [];
      const n = zapis(z, soshlos ? `срок вышел: жетон «${z.chto}» закрыт` : `срок вышел: жетон «${z.chto}» сорван`, udar);
      m.zhurnal.at(-1)!.izmenilos.push(...(soshlos ? zakrytZheton(m, z, n, { platit: !chuzhoe && z.zakryt.includes("uplata") }) : sorvatZheton(m, z, n)));
      if (chuzhoe && !soshlos) dolzhniki.push(z);
      zapisi.push(n);
    } else if (p && !p.khvatit && (z.sostoyanie !== "ugroza" || z.prichina !== p.prichina)) {
      const novaya = z.sostoyanie !== "ugroza";
      z.sostoyanie = "ugroza"; z.prichina = p.prichina;
      if (novaya) { const n = zapis(z, `жетон «${z.chto}» под угрозой: ${p.prichina ?? "не хватает"}`); m.zhurnal.at(-1)!.izmenilos.push({ stroka: 18, text: `жетон «${z.chto}» — под угрозой: ${p.prichina ?? "не хватает"}` }); zapisi.push(n); }
    } else if (p?.khvatit && z.sostoyanie === "ugroza") { z.sostoyanie = z.sdvigali ? "sdvinut" : "lezhit"; delete z.prichina; }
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
