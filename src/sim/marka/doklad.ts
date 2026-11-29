// Доклад с пристрастием (задача И37б; замысел — docs/design/svyazi.md, раздел 17; cherty-dannye.md, 1.5): в конце месяца советник пересказывает записи журнала,
// которые знает, — где решал сам, был участником или дело на виду в его сфере. О себе и своих нитях он не докладывает; исключение — черта «Как на духу».
// Пристрастие меняет строку: сгущает, преуменьшает, приукрашивает, прячет, выгораживает, чернит, видит знамения. Строка доклада — дошедший след канала «доклад»:
// искажение лежит у следа неверной деталью. Пристрастие узнаётся, когда доклад расходится с ясным следом или с другим докладом, — дальше доклады идут с пометой.
import type { CardOutcome, CardVariant, DeckPlace } from "../../data/deck";
import { CHANNEL_YASNOST, cardById } from "../../data/deck";
import type { Bias } from "../../data/types";
import { BIASES } from "../../data/portrait";
import { NAKAZY } from "../../data/marka/ramka";
import { zapasKuda } from "../../data/marka/iskhody";
import { K_DOBRU, PRIMETY, TYAZHEST, type Iskazhenie } from "../../data/marka/znanie";
import { Rng } from "../rng";
import { BALANCE as B } from "../balance";
import { clamp } from "../util";
import { chelovek, otnoshenie, schyotKogda, zhiv, type Kogda, type Marka, type PersonId, type Ref, type Seat, type Sled, type Zapis } from "./state";
import { poslednyaya, zapisat } from "./journal";
import { estCherta, portretOf, rodstvo } from "./people";
import { protivNakaza } from "./weigh";
import { dostavit, neTusklee, sdvinutYasnost, zapisO } from "./sledy";
import { ktoSlovo, poRodu } from "./events";

// Строка доклада: о какой записи, что сказано; pravda — как было на самом деле, если сказано иначе: её видит взгляд дизайнера.
export interface StrokaDoklada { sled: number; zapis: Ref; text: string; pravda?: string }
// kto — советник; govorit — кто докладывает: он сам или помощник за слёгшего; izvestno — пристрастие уже вскрыто: доклад идёт с пометой.
export interface Doklad { kto: PersonId; govorit: PersonId; pristrastie: Bias; izvestno: boolean; stroki: StrokaDoklada[]; umolchal: Ref[] }
export const biasName = (b: Bias): string => BIASES.find((x) => x.id === b)!.name;
const VID = "doklady";

// ---------- что было на самом деле ----------
// Ущерб исхода — сколько в нём беды и убытка: по нему слово тяжести; польза — исход добрый.
function ushcherb(o: Omit<CardOutcome, "text">): number {
  const vniz = (slovo?: string) => (slovo && zapasKuda(slovo) < 0 ? 1 : 0);
  return ((o.serebro ?? 0) < 0 ? -(o.serebro ?? 0) : 0) + vniz(o.khleb) + vniz(o.seno) + ((o.dvory ?? 0) < 0 ? 2 : 0) + (o.likho === 1 ? 1 : 0) + (o.slovo === -1 ? 1 : 0)
    + (o.zhetonHod?.chto === "sorvan" ? 2 : o.zhetonHod?.chto === "ugroza" ? 1 : 0) + ((o.mesto?.v ?? 0) < 0 ? 1 : 0) + (o.zdorovye ? 1 : 0) + ((o.dostatok?.v ?? 0) < 0 ? 1 : 0)
    + ((o.otnosheniya ?? []).some((r) => r.v < 0) ? 1 : 0);
}
const polza = (o: Omit<CardOutcome, "text">): boolean =>
  (o.serebro ?? 0) > 0 || (o.dvory ?? 0) > 0 || o.slovo === 1 || o.likho === -1 || (o.mesto?.v ?? 0) > 0 || (o.ukrytie?.v ?? 0) > 0 || (o.otnosheniya ?? []).some((r) => r.v > 0);
const variantOf = (z: Zapis): CardVariant | undefined => (z.chto.rod === "kartochka" && z.vybor?.i !== undefined ? cardById(z.chto.card).variants[z.vybor.i] : undefined);
const slovoTyazhesti = (t: number): string => TYAZHEST[clamp(t, 0, TYAZHEST.length - 1)];

// ---------- кто что знает ----------
const pomoshchniki = (s: Seat): PersonId[] => s.pomoshchniki.filter((x): x is PersonId => !!x);
// Записи, что советник знает: решал сам или его помощник, был участником, или дело на виду там, где он ведёт место.
function znaet(m: Marka, s: Seat, z: Zapis): boolean {
  const kto = s.kto!, reshal = z.reshal.kto === "chelovek" ? z.reshal.id : undefined, mesto = z.gde && z.gde in m.mesta ? m.mesta[z.gde as DeckPlace] : undefined;
  return reshal === kto || (!!reshal && pomoshchniki(s).includes(reshal)) || Object.values(z.kto).flat().includes(kto) || (z.vidimost === "na_vidu" && !!mesto?.vedut.includes(kto));
}
// О себе и своих нитях он не докладывает: личное, где решал сам, и карточка-ступень его нити. Исключение — «Как на духу».
function oSebe(m: Marka, kto: PersonId, z: Zapis): boolean {
  if (z.chto.rod !== "kartochka" || !(z.reshal.kto === "chelovek" && z.reshal.id === kto) || estCherta(chelovek(m, kto), "kak_na_dukhu")) return false;
  const card = cardById(z.chto.card);
  return card.level === "lichnoe" || !!card.thread || !!variantOf(z)?.outcome.nit;
}
// Свой для советника: его помощник, родня, человек его двора; у старосты — люди его деревни.
function svoy(m: Marka, s: Seat, id: PersonId): boolean {
  const p = chelovek(m, id), kto = chelovek(m, s.kto!);
  return id !== s.kto && (pomoshchniki(s).includes(id) || !!rodstvo(m, s.kto!, id) || (!!p.dvor && p.dvor === kto.dvor) || (s.post === "starosta" && p.gde === s.derevnya));
}
// Соперник — тот из совета, с кем у него хуже всего, если отношения ниже нуля.
function sopernik(m: Marka, kto: PersonId): PersonId | undefined {
  const drugie = m.sovet.map((x) => x.kto).filter((x): x is PersonId => !!x && x !== kto && zhiv(chelovek(m, x))).map((id) => ({ id, v: otnoshenie(m, kto, id) })).sort((a, b) => a.v - b.v)[0];
  return drugie && drugie.v < 0 ? drugie.id : undefined;
}

// ---------- строка доклада ----------
export interface Stroka { text: string; o?: PersonId; iskazhenie?: Sled["iskazhenie"]; pravda?: string }
// Пересказать запись с пристрастием: null — строки в докладе нет (прячет, мелочь пропала).
export function pereskazat(m: Marka, s: Seat, bias: Bias, z: Zapis, rng: Rng): Stroka | null {
  const kto = s.kto!, card = cardById((z.chto as { card: string }).card), v = variantOf(z), o = v?.outcome ?? { text: "" }, reshal = (z.reshal as { id: PersonId }).id, sam = reshal === kto;
  const poPravde = ushcherb(o), dobro = poPravde === 0 && polza(o), lyudi = Object.values(z.kto).flat();
  let t = poPravde, nazvan: PersonId | undefined = reshal, kDobru = dobro, primeta = "", chto: Iskazhenie | undefined, detal = "";
  const iskazil = (kak: Iskazhenie, slova: string) => { chto = kak; detal = slova; };
  switch (bias) {
    case "sgushchaet": if (poPravde >= 1) { t = poPravde + 1; iskazil("pribavil", "беду назвал на шаг больше"); } break;
    case "preumenshaet":
      if (poPravde >= 1) { t = poPravde - 1; iskazil("poteryal", "беду назвал на шаг меньше"); }
      if (t === 0 && !dobro) return null;
      break;
    case "priukrashivaet":
      if (sam && !dobro) { kDobru = true; iskazil("pribavil", "своё дело назвал добрым"); }
      else if (!sam && dobro) { nazvan = kto; iskazil("smenil_litso", "чужую заслугу взял себе"); }
      break;
    case "pryachet": {
      const nakazy = m.ramka.nakazy.filter((x) => x.komu === kto).map((x) => NAKAZY.find((n) => n.id === x.nakaz)!);
      if (sam && v && (!!v.derzhit?.length || v.likes.includes("dengi") || nakazy.some((n) => protivNakaza(n, v, { card })))) return null;
      break;
    }
    case "vygorazhivaet":
      if (poPravde >= 1 && svoy(m, s, reshal)) { nazvan = undefined; t = poPravde - 1; iskazil("poteryal", "своего не назвал, вину смягчил"); }
      break;
    case "chernit": {
      const vrag = sopernik(m, kto);
      if (vrag && poPravde >= 1 && reshal === vrag) { t = poPravde + 1; iskazil("pribavil", "вину соперника прибавил"); }
      else if (vrag && poPravde >= 1 && sam && lyudi.includes(vrag)) { nazvan = vrag; iskazil("smenil_litso", "вину перенёс на соперника"); }
      break;
    }
    case "znameniya": if (poPravde >= 1 || dobro) { primeta = rng.pick(PRIMETY); iskazil("pribavil", "причину объяснил приметой"); } break;
    default:
  }
  const reshil = nazvan === kto ? poRodu(m, kto, "решил сам", "решила сама") : nazvan ? `${poRodu(m, nazvan, "решал", "решала")} ${ktoSlovo(m, nazvan)}` : "решал один из наших";
  const slovo = kDobru ? K_DOBRU : slovoTyazhesti(t), pravda = dobro ? K_DOBRU : slovoTyazhesti(poPravde);
  const text = `«${card.name}»: ${reshil} — «${z.vybor!.variant}»; ${slovo}${primeta ? ` — это знак: ${primeta}` : ""}`;
  if (!chto) return { text, o: reshal };
  const iskazhenie: Sled["iskazhenie"] = { chto, detal, ...(chto === "smenil_litso" ? { nastoyashchiy: reshal } : {}) };
  return { text, ...(nazvan ? { o: nazvan } : {}), iskazhenie, pravda: `${detal}: по правде — ${ktoSlovo(m, reshal)}, ${pravda}` };
}
// След канала «доклад» или «ведомость», что лежал у советника: пристрастие ложится и на него.
function sPristrastiem(m: Marka, s: Seat, bias: Bias, sled: Sled): string | undefined {
  const o = sled.o, svoyChelovek = !!o && svoy(m, s, o);
  if (bias === "sgushchaet" || (bias === "chernit" && !!o && o === sopernik(m, s.kto!))) { sled.iskazhenie = { chto: "pribavil", detal: "в докладе беда больше" }; return sled.iskazhenie.detal; }
  if (bias === "preumenshaet") { sled.yasnost = sdvinutYasnost(sled.yasnost, -1); sled.iskazhenie = { chto: "poteryal", detal: "в докладе беда меньше" }; return sled.iskazhenie.detal; }
  if (bias === "vygorazhivaet" && svoyChelovek) { sled.iskazhenie = { chto: "poteryal", detal: "своего не назвал" }; return sled.iskazhenie.detal; }
  return undefined;
}

// ---------- доклады конца месяца ----------
const sProshlogo = (m: Marka): Kogda => poslednyaya(m, { vid: VID })?.kogda ?? { god: 1, mesyats: 1, dekada: 1, otrezok: 1 };
// Доложить: каждый советник — о том, что знает с прошлого доклада; не больше marka.dokladStrokDo строк — своё решение и что тяжелее идут первыми.
// Строка ложится в записи Сенешаля дошедшим следом; что спрятано — остаётся в описи погасшим следом: по нему потом узнаётся «прячет».
export function dolozhit(m: Marka): { doklady: Doklad[]; zapis: Ref } {
  const s0 = schyotKogda(sProshlogo(m)), pervyy = !poslednyaya(m, { vid: VID }), doklady: Doklad[] = [];
  const novaya = (z: Zapis): boolean => (pervyy ? schyotKogda(z.kogda) >= s0 : schyotKogda(z.kogda) > s0);
  const zapisi = m.zhurnal.filter((z) => z.chto.rod === "kartochka" && !!z.vybor && z.reshal.kto === "chelovek" && z.vidimost !== "na_stole" && novaya(z));
  const sled = (kto: PersonId, z: Ref, x: Omit<Sled, "id" | "zapis" | "kanal" | "yasnost" | "nositel" | "kogda" | "do" | "istochnik">): Sled => {
    const novyy: Sled = { id: ++m.schyot.sledy, zapis: z, kanal: "doklad", yasnost: CHANNEL_YASNOST.doklad, nositel: { kto }, kogda: { ...m.vremya }, do: { ...m.vremya }, istochnik: "doklad", ...x };
    m.sledy.push(novyy);
    return novyy;
  };
  for (const s of m.sovet) {
    if (!s.kto || !zhiv(chelovek(m, s.kto))) continue;
    const kto = s.kto, govorit = chelovek(m, kto).slyogDo ? pomoshchniki(s).find((x) => zhiv(chelovek(m, x))) ?? kto : kto, bias = portretOf(m, kto).voice.bias;
    const d: Doklad = { kto, govorit, pristrastie: bias, izvestno: !!m.zapisi.lyudi[kto]?.pristrastie, stroki: [], umolchal: [] };
    const sam = (z: Zapis): number => Number(z.reshal.kto === "chelovek" && z.reshal.id === kto), tyazhest = (z: Zapis): number => ushcherb(variantOf(z)?.outcome ?? { text: "" });
    const svoi = zapisi.filter((z) => znaet(m, s, z) && !oSebe(m, kto, z)).sort((a, b) => sam(b) - sam(a) || tyazhest(b) - tyazhest(a) || b.n - a.n).slice(0, B.marka.dokladStrokDo);
    for (const z of svoi.sort((a, b) => a.n - b.n)) {
      const x = pereskazat(m, s, bias, z, new Rng(`${m.semya}/доклад/${kto}/${z.n}`));
      if (!x) { d.umolchal.push(z.n); sled(kto, z.n, { text: `о «${cardById((z.chto as { card: string }).card).name}» в докладе ни слова`, pogas: true, pochemu: `умолчал: ${biasName(bias)}`, konets: { ...m.vremya } }); continue; }
      // строка доклада ложится в записи, но в счёт дошедших следов не идёт: доклад — пересказ записей, а не след (счёт следов — svyazi.md, 8.4)
      const novyy = sled(kto, z.n, { text: x.text, doshyol: { ...m.vremya }, ...(x.o ? { o: x.o } : {}), ...(x.iskazhenie ? { iskazhenie: x.iskazhenie } : {}) });
      m.zapisi.sledy.push({ sled: novyy.id, otKogo: govorit, kogda: { ...m.vremya } });
      d.stroki.push({ sled: novyy.id, zapis: z.n, text: x.text, ...(x.pravda ? { pravda: x.pravda } : {}) });
    }
    // следы, что советник унёс в доклад (13.5): канал «доклад» — у него или его помощника; книги — у писаря. О себе писарь книг не открывает.
    const nosit = [kto, ...pomoshchniki(s)];
    for (const x of m.sledy.filter((y) => !y.pogas && !y.doshyol && !!y.nositel.kto && nosit.includes(y.nositel.kto) && (y.kanal === "doklad" || y.kanal === "vedomost") && y.o !== kto)) {
      const pravda = sPristrastiem(m, s, bias, x);
      dostavit(m, x, { otKogo: govorit });
      const oKom = x.o && x.iskazhenie?.chto !== "poteryal" ? `${ktoSlovo(m, x.o)} — ` : "";
      d.stroki.push({ sled: x.id, zapis: x.zapis, text: `${oKom}${x.text}${x.kanal === "vedomost" ? " (по книгам)" : ""}`, ...(pravda ? { pravda } : {}) });
    }
    if (d.stroki.length || d.umolchal.length) doklady.push(d);
  }
  const strok = doklady.reduce((n, d) => n + d.stroki.length, 0), text = `доклады совета: строк ${strok}`;
  return { doklady, zapis: zapisat(m, { chto: { rod: "bez_kartochki", vid: VID }, text, reshal: { kto: "nikto" }, vidimost: "na_vidu", izmenilos: [{ stroka: 23, text }] }) };
}

// ---------- как пристрастие узнаётся (17) ----------
// Доклад разошёлся с ясным следом или с другим докладом о той же записи — в записях о человеке появляется его пристрастие.
// Умолчанное вскрывается, когда о спрятанной записи до Сенешаля дошёл ясный след. Возвращает тех, чьё пристрастие вскрылось сейчас.
export function vskrytPristrastiya(m: Marka): { kto: PersonId; pristrastie: Bias }[] {
  const out: { kto: PersonId; pristrastie: Bias }[] = [], doshli = m.sledy.filter((s) => !!s.doshyol);
  for (const s of m.sovet) {
    const kto = s.kto;
    if (!kto || m.zapisi.lyudi[kto]?.pristrastie || !chelovek(m, kto).natura) continue;
    const svoi = m.sledy.filter((x) => x.istochnik === "doklad" && x.nositel.kto === kto && (!!x.iskazhenie || !!x.pochemu?.startsWith("умолчал")));
    const raskhoditsya = svoi.some((x) => doshli.some((y) => y.id !== x.id && y.zapis === x.zapis && y.zapis > 1 && !y.iskazhenie
      && ((y.kanal !== "doklad" && neTusklee(y.yasnost, "yasno")) || (y.istochnik === "doklad" && y.nositel.kto !== kto && !x.pogas))));
    if (!raskhoditsya) continue;
    zapisO(m, kto).pristrastie = true;
    out.push({ kto, pristrastie: portretOf(m, kto).voice.bias });
  }
  return out;
}
