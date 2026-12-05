// Доклад с пристрастием (задача И37б; замысел — docs/design/svyazi.md, раздел 17; cherty-dannye.md, 1.5): в конце месяца советник пересказывает записи журнала,
// которые знает, — где решал сам, был участником или дело на виду в его сфере. О себе и своих нитях он не докладывает; исключение — черта «Как на духу».
// Пристрастие меняет строку: сгущает, преуменьшает, приукрашивает, прячет, выгораживает, чернит, видит знамения. Строка доклада — дошедший след канала «доклад»:
// искажение лежит у следа неверной деталью. Пристрастие узнаётся, когда доклад расходится с ясным следом или с другим докладом, — дальше доклады идут с пометой.
// И37б2 и И37б3 (srez.md, 22 и 23): доклад скуп — одна-две строки о самом тяжёлом; у черты бывает пристрастие по теме — «про зверя и кромку сгущает»:
// в делах своей темы оно называет меру беды вместо главного, а главное другого рода — вина, заслуга, примета — работает в той же строке; узнаются они отдельно.
import type { CardOutcome, CardVariant, DeckPlace } from "../../data/deck";
import { CHANNEL_YASNOST, cardById } from "../../data/deck";
import type { Bias, BiasTheme, MeraBias, ThemedBias } from "../../data/types";
import { BIASES, BIAS_THEMES } from "../../data/portrait";
import { NAKAZY } from "../../data/marka/ramka";
import { zapasKuda } from "../../data/marka/iskhody";
import { K_DOBRU, PRIMETY, TEMA_DELA, TYAZHEST, type Iskazhenie } from "../../data/marka/znanie";
import { Rng } from "../rng";
import { BALANCE as B } from "../balance";
import { clamp } from "../util";
import { chelovek, otnoshenie, schyotKogda, seatOf, zhiv, type Kogda, type Marka, type PersonId, type Ref, type Seat, type Sled, type Zapis } from "./state";
import { poslednyaya, zapis, zapisat } from "./journal";
import { estCherta, portretOf, rodstvo } from "./people";
import { protivNakaza } from "./weigh";
import { dostavit, molchun, neTusklee, obshchitelen, sdvinutYasnost, zapisO } from "./sledy";
import { imyaV, ktoSlovo, poRodu } from "./events";
import { dokladKlyuchnika } from "./khozyaystvo";
import { VID_LIKHO, slovoDesyatnika } from "./likho";

// Строка доклада: о какой записи, что сказано; pravda — как было на самом деле, если сказано иначе: её видит взгляд дизайнера.
export interface StrokaDoklada { sled: number; zapis: Ref; text: string; pravda?: string }
// kto — советник; govorit — кто докладывает: он сам или помощник за слёгшего; izvestno — пристрастие уже вскрыто: доклад идёт с пометой.
// poTeme — его пристрастия по теме и вскрыто ли каждое; strokDo — сколько строк пересказа ему положено.
export interface Doklad {
  kto: PersonId; govorit: PersonId; pristrastie: Bias; izvestno: boolean; poTeme: (ThemedBias & { izvestno: boolean })[]; strokDo: number; stroki: StrokaDoklada[]; umolchal: Ref[];
}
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
// Исход добрый: без беды и убытка и с пользой. По нему же считается «оказался прав» — решил против совета, и вышло хорошо (33.1).
export const iskhodDobryy = (o: Omit<CardOutcome, "text">): boolean => ushcherb(o) === 0 && polza(o);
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
export function sopernikOf(m: Marka, kto: PersonId): PersonId | undefined {
  const drugie = m.sovet.map((x) => x.kto).filter((x): x is PersonId => !!x && x !== kto && zhiv(chelovek(m, x))).map((id) => ({ id, v: otnoshenie(m, kto, id) })).sort((a, b) => a.v - b.v)[0];
  return drugie && drugie.v < 0 ? drugie.id : undefined;
}

// ---------- строка доклада ----------
// poTeme — меру беды в строке назвало пристрастие по теме; iGlavnoe — в той же строке сработало и главное: вина, заслуга или примета (И37б3).
export interface Stroka { text: string; o?: PersonId; iskazhenie?: Sled["iskazhenie"]; pravda?: string; poTeme?: BiasTheme; iGlavnoe?: true }
// Строки в докладе нет: спрятал или счёл мелочью; poTeme — мелочью её счло пристрастие по теме.
interface Umolchal { umolchal: true; poTeme?: BiasTheme }
// Пристрастие по теме словами: «про зверя и кромку сгущает».
export const biasPoTeme = (x: ThemedBias): string => `${BIAS_THEMES.find((t) => t.id === x.tema)!.name} ${biasName(x.bias)}`;
// Пересказ по осям (И37б3). «Прячет» — раньше всех: спрятанную строку искажать нечего. Мера беды — одна ось: в деле своей темы её называет
// пристрастие по теме, а главное «сгущает» и «преуменьшает» молчит; вне темы — главное. Вина, заслуга и примета — другие оси: «чернит», «выгораживает»,
// «приукрашивает» и «видит знамения» работают в той же строке рядом, но меру беды в деле темы не трогают.
function pereskaz(m: Marka, s: Seat, bias: Bias, z: Zapis, rng: Rng, tema?: ThemedBias): Stroka | Umolchal {
  const kto = s.kto!, card = cardById((z.chto as { card: string }).card), v = variantOf(z), o = v?.outcome ?? { text: "" }, reshal = (z.reshal as { id: PersonId }).id, sam = reshal === kto;
  const poPravde = ushcherb(o), dobro = poPravde === 0 && polza(o), lyudi = Object.values(z.kto).flat();
  if (bias === "pryachet") {
    const nakazy = m.ramka.nakazy.filter((x) => x.komu === kto).map((x) => NAKAZY.find((n) => n.id === x.nakaz)!);
    if (sam && v && (!!v.derzhit?.length || v.likes.includes("dengi") || nakazy.some((n) => protivNakaza(n, v, { card })))) return { umolchal: true };
  }
  let t = poPravde, nazvan: PersonId | undefined = reshal, kDobru = dobro, primeta = "", chto: Iskazhenie | undefined, detal = "", meraChto: Iskazhenie | undefined, meraDetal = "";
  const iskazil = (kak: Iskazhenie, slova: string) => { chto = kak; detal = slova; };
  // мера беды
  const mera = tema ? tema.bias : bias === "sgushchaet" || bias === "preumenshaet" ? bias : undefined, poTeme = tema ? { poTeme: tema.tema } : {};
  if (mera && poPravde >= 1) {
    t = poPravde + (mera === "sgushchaet" ? 1 : -1);
    meraChto = mera === "sgushchaet" ? "pribavil" : "poteryal"; meraDetal = mera === "sgushchaet" ? "беду назвал на шаг больше" : "беду назвал на шаг меньше";
  }
  if (mera === "preumenshaet" && t === 0 && !dobro) return { umolchal: true, ...poTeme };
  // вина, заслуга, примета
  switch (bias) {
    case "priukrashivaet":
      if (sam && !dobro && !tema) { kDobru = true; iskazil("pribavil", "своё дело назвал добрым"); }
      else if (!sam && dobro) { nazvan = kto; iskazil("smenil_litso", "чужую заслугу взял себе"); }
      break;
    case "vygorazhivaet":
      if (poPravde >= 1 && svoy(m, s, reshal)) { nazvan = undefined; if (!tema) t = poPravde - 1; iskazil("poteryal", tema ? "своего не назвал" : "своего не назвал, вину смягчил"); }
      break;
    case "chernit": {
      const vrag = sopernikOf(m, kto);
      if (vrag && poPravde >= 1 && reshal === vrag && !tema) { t = poPravde + 1; iskazil("pribavil", "вину соперника прибавил"); }
      else if (vrag && poPravde >= 1 && sam && lyudi.includes(vrag)) { nazvan = vrag; iskazil("smenil_litso", "вину перенёс на соперника"); }
      break;
    }
    case "znameniya": if (poPravde >= 1 || dobro) { primeta = rng.pick(PRIMETY); iskazil("pribavil", "причину объяснил приметой"); } break;
    default:
  }
  const reshil = nazvan === kto ? poRodu(m, kto, "решил сам", "решила сама") : nazvan ? `${poRodu(m, nazvan, "решал", "решала")} ${ktoSlovo(m, nazvan)}` : "решал один из наших";
  const slovo = kDobru ? K_DOBRU : slovoTyazhesti(t), pravda = dobro ? K_DOBRU : slovoTyazhesti(poPravde);
  const text = `«${card.name}»: ${reshil} — «${z.vybor!.variant}»; ${slovo}${primeta ? ` — это знак: ${primeta}` : ""}`;
  if (!chto && !meraChto) return { text, o: reshal };
  // искажение у следа — одно: главное, если оно сработало (в нём — кто на самом деле), иначе мера беды; чьё оно — говорят poTeme и iGlavnoe
  const oba = !!tema && !!meraChto && !!chto, slova = [tema && meraChto ? `${biasPoTeme(tema)} — ${meraDetal}` : meraDetal, oba ? `${biasName(bias)} — ${detal}` : detal].filter(Boolean).join("; ");
  const iskazhenie: Sled["iskazhenie"] = { chto: chto ?? meraChto!, detal: [meraDetal, detal].filter(Boolean).join("; "), ...(chto === "smenil_litso" ? { nastoyashchiy: reshal } : {}) };
  return {
    text, ...(nazvan ? { o: nazvan } : {}), iskazhenie, pravda: `${slova}: по правде — ${ktoSlovo(m, reshal)}, ${pravda}`,
    ...(tema && meraChto ? { poTeme: tema.tema, ...(chto ? { iGlavnoe: true as const } : {}) } : {}),
  };
}
// Пересказать запись с пристрастием: null — строки в докладе нет (прячет, мелочь пропала). tema — пристрастие по теме, если дело — его темы.
export function pereskazat(m: Marka, s: Seat, bias: Bias, z: Zapis, rng: Rng, tema?: ThemedBias): Stroka | null {
  const x = pereskaz(m, s, bias, z, rng, tema);
  return "umolchal" in x ? null : x;
}
// Пристрастие по теме, что совпало с главным, отдельным не считается: кто сгущает всегда, тот сгущает и про зверя — узнавать тут нечего.
export const poTemeOf = (m: Marka, kto: PersonId): ThemedBias[] => { const golos = portretOf(m, kto).voice; return golos.poTeme.filter((x) => x.bias !== golos.bias); };
// Пристрастие по теме в этом деле: первое из тех, чья тема — тема карточки. Вне темы его нет: строку правит главное.
const temaDela = (m: Marka, kto: PersonId, z?: Zapis): ThemedBias | undefined => {
  const card = z?.chto.rod === "kartochka" ? cardById(z.chto.card) : undefined;
  return card ? poTemeOf(m, kto).find((x) => TEMA_DELA[x.tema](card)) : undefined;
};
// Сколько строк пересказа у того, кто докладывает: marka.dokladStrokDo; болтливому и общительному — на строку больше, молчуну — на строку меньше, не меньше одной.
export const strokDoklada = (m: Marka, govorit: PersonId): number => {
  const p = chelovek(m, govorit);
  return Math.max(1, B.marka.dokladStrokDo + (obshchitelen(m, p) ? 1 : molchun(m, p) ? -1 : 0));
};
// След канала «доклад» или «ведомость», что лежал у советника: пристрастие ложится и на него — по теме дела, если она у советника есть.
function sPristrastiem(m: Marka, s: Seat, glavnoe: Bias, sled: Sled): string | undefined {
  const o = sled.o, svoyChelovek = !!o && svoy(m, s, o), poTeme = temaDela(m, s.kto!, sled.zapis > 1 ? zapis(m, sled.zapis) : undefined);
  const bias = poTeme?.bias ?? glavnoe;
  if (poTeme) sled.poTeme = poTeme.tema;
  if (bias === "sgushchaet" || (bias === "chernit" && !!o && o === sopernikOf(m, s.kto!))) { sled.iskazhenie = { chto: "pribavil", detal: "в докладе беда больше" }; return sled.iskazhenie.detal; }
  if (bias === "preumenshaet") { sled.yasnost = sdvinutYasnost(sled.yasnost, -1); sled.iskazhenie = { chto: "poteryal", detal: "в докладе беда меньше" }; return sled.iskazhenie.detal; }
  if (bias === "vygorazhivaet" && svoyChelovek) { sled.iskazhenie = { chto: "poteryal", detal: "своего не назвал" }; return sled.iskazhenie.detal; }
  return undefined;
}

// ---------- доклады конца месяца ----------
const sProshlogo = (m: Marka): Kogda => poslednyaya(m, { vid: VID })?.kogda ?? { god: 1, mesyats: 1, dekada: 1, otrezok: 1 };
// Доложить: каждый советник — о том, что знает с прошлого доклада. Доклад скуп (И37б2): строк пересказа — не больше strokDoklada, о самом тяжёлом;
// при равной тяжести своё решение первым. Длина доклада о пристрастии не говорит (И37б3): на место спрятанной строки встаёт следующее дело. Что по счёту строк не вошло — не «умолчал»: следа о нём нет, Сенешалю оно неизвестно, светят о нём только следы.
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
  // что стоит в докладе решавшего: его решения по тяжести, сколько строк у него в докладе
  const tyazhestZ = (z: Zapis): number => ushcherb(variantOf(z)?.outcome ?? { text: "" }), uReshavshego = new Set<Ref>();
  for (const s of m.sovet) {
    if (!s.kto || !zhiv(chelovek(m, s.kto))) continue;
    const kto = s.kto, govorit = chelovek(m, kto).slyogDo ? pomoshchniki(s).find((x) => zhiv(chelovek(m, x))) ?? kto : kto;
    const ego = zapisi.filter((z) => z.reshal.kto === "chelovek" && z.reshal.id === kto && !oSebe(m, kto, z)).sort((a, b) => tyazhestZ(b) - tyazhestZ(a) || b.n - a.n);
    for (const z of ego.slice(0, strokDoklada(m, govorit))) uReshavshego.add(z.n);
  }
  for (const s of m.sovet) {
    if (!s.kto || !zhiv(chelovek(m, s.kto))) continue;
    const kto = s.kto, govorit = chelovek(m, kto).slyogDo ? pomoshchniki(s).find((x) => zhiv(chelovek(m, x))) ?? kto : kto, bias = portretOf(m, kto).voice.bias;
    const izvestnye = m.zapisi.lyudi[kto]?.poTeme ?? [], poTeme = poTemeOf(m, kto).map((x) => ({ bias: x.bias, tema: x.tema, izvestno: izvestnye.includes(x.tema) }));
    const d: Doklad = { kto, govorit, pristrastie: bias, izvestno: !!m.zapisi.lyudi[kto]?.pristrastie, poTeme, strokDo: strokDoklada(m, govorit), stroki: [], umolchal: [] };
    const sam = (z: Zapis): number => Number(z.reshal.kto === "chelovek" && z.reshal.id === kto), tyazhest = (z: Zapis): number => ushcherb(variantOf(z)?.outcome ?? { text: "" });
    // дело стоит в докладе у того, кто его решал (И37ж): своё решение идёт первым, а чужое — решение другого советника — участник пересказывает,
    // только если оно стоит и в докладе решавшего; не вошло у того по счёту строк — в чужой доклад оно не попадает.
    const chuzhoe = (z: Zapis): boolean => z.reshal.kto === "chelovek" && z.reshal.id !== kto && !!seatOf(m, z.reshal.id) && !uReshavshego.has(z.n);
    const svoi = zapisi.filter((z) => znaet(m, s, z) && !oSebe(m, kto, z) && !chuzhoe(z)).sort((a, b) => sam(b) - sam(a) || tyazhest(b) - tyazhest(a) || b.n - a.n);
    for (const z of svoi) {
      // счёт строк полон — остальное в доклад не вошло. Спрятанная строка места не занимает (И37б3): кто прячет, говорит о другом — о следующем по тяжести деле
      if (d.stroki.length >= d.strokDo) break;
      const tema = temaDela(m, kto, z), x = pereskaz(m, s, bias, z, new Rng(`${m.semya}/доклад/${kto}/${z.n}`), tema);
      if ("umolchal" in x) {
        const pochemu = `умолчал: ${x.poTeme ? biasPoTeme(tema!) : biasName(bias)}`;
        d.umolchal.push(z.n);
        sled(kto, z.n, { text: `о «${cardById((z.chto as { card: string }).card).name}» в докладе ни слова`, pogas: true, pochemu, konets: { ...m.vremya }, ...(x.poTeme ? { poTeme: x.poTeme } : {}) });
        continue;
      }
      // строка доклада ложится в записи, но в счёт дошедших следов не идёт: доклад — пересказ записей, а не след (счёт следов — svyazi.md, 8.4)
      const chyo = { ...(x.poTeme ? { poTeme: x.poTeme } : {}), ...(x.iGlavnoe ? { iGlavnoe: x.iGlavnoe } : {}) };
      const novyy = sled(kto, z.n, { text: x.text, doshyol: { ...m.vremya }, ...(x.o ? { o: x.o } : {}), ...(x.iskazhenie ? { iskazhenie: x.iskazhenie, ...chyo } : {}) });
      m.zapisi.sledy.push({ sled: novyy.id, otKogo: govorit, kogda: { ...m.vremya } });
      d.stroki.push({ sled: novyy.id, zapis: z.n, text: x.text, ...(x.pravda ? { pravda: x.pravda } : {}) });
    }
    // следы, что советник унёс в доклад (13.5): канал «доклад» — у него или его помощника; книги — у писаря. О себе писарь книг не открывает.
    const nosit = [kto, ...pomoshchniki(s)];
    for (const x of m.sledy.filter((y) => !y.pogas && !y.doshyol && !!y.nositel.kto && nosit.includes(y.nositel.kto) && (y.kanal === "doklad" || y.kanal === "vedomost") && y.o !== kto)) {
      const pravda = sPristrastiem(m, s, bias, x);
      dostavit(m, x, { otKogo: govorit });
      const oKom = x.o && x.iskazhenie?.chto !== "poteryal" ? `${ktoSlovo(m, x.o)} — ` : "";
      // строка книги — фразой (И37ж): кто записал, о ком и что; обрывок «ловчий — у ключницы в книге «впритык» (по книгам)» игрок не читает
      const imya = x.o && x.iskazhenie?.chto !== "poteryal" ? imyaV(m, x.o, "p") : "", oKomKniga = imya ? ` ${/^[АЕИОУЫЭ]/.test(imya) ? "об" : "о"} ${imya}` : "";
      const text = x.kanal === "vedomost" ? `${poRodu(m, govorit, "записал", "записала")} в книгу${oKomKniga}: ${x.text}` : `${oKom}${x.text}`;
      d.stroki.push({ sled: x.id, zapis: x.zapis, text, ...(pravda ? { pravda } : {}) });
    }
    // ключник — о запасах (44.3): правда минус спрятанное, с его пристрастием; строка сверх счёта пересказа — это его служба, а не дело месяца
    const zapasy = s.post === "klyuchnik" ? dokladKlyuchnika(m) : null;
    if (zapasy) {
      const chyo = zapasy.poTeme ? { poTeme: zapasy.poTeme } : {};
      const novyy = sled(kto, zapasy.zapis, { text: zapasy.text, doshyol: { ...m.vremya }, ...(zapasy.iskazhenie ? { iskazhenie: zapasy.iskazhenie, o: kto, ...chyo } : {}) });
      m.zapisi.sledy.push({ sled: novyy.id, otKogo: govorit, kogda: { ...m.vremya } });
      d.stroki.push({ sled: novyy.id, zapis: zapasy.zapis, text: zapasy.text, ...(zapasy.pravda ? { pravda: zapasy.pravda } : {}) });
    }
    // десятник — о порядке (likho.md, 6; И37г2): ступень лиха словом и с его пристрастием; говорит, когда слово новое. Строка сверх счёта пересказа — его служба
    const poryadok = s.post === "desyatnik" ? slovoDesyatnika(m, bias) : null;
    if (poryadok) {
      const izZa = poslednyaya(m, { vid: VID_LIKHO })?.n ?? 1;
      const chto = poryadok.stupen > m.likho.stupen ? "pribavil" as const : "poteryal" as const;
      const novyy = sled(kto, izZa, { text: poryadok.text, doshyol: { ...m.vremya }, ...(poryadok.pravda ? { iskazhenie: { chto, detal: poryadok.pravda }, o: kto } : {}) });
      m.zapisi.sledy.push({ sled: novyy.id, otKogo: govorit, kogda: { ...m.vremya } });
      d.stroki.push({ sled: novyy.id, zapis: izZa, text: poryadok.text, ...(poryadok.pravda ? { pravda: poryadok.pravda } : {}) });
    }
    if (d.stroki.length || d.umolchal.length) doklady.push(d);
  }
  const strok = doklady.reduce((n, d) => n + d.stroki.length, 0), text = `доклады совета: строк ${strok}`;
  return { doklady, zapis: zapisat(m, { chto: { rod: "bez_kartochki", vid: VID }, text, reshal: { kto: "nikto" }, vidimost: "na_vidu", izmenilos: [{ stroka: 23, text }] }) };
}

// ---------- как пристрастие узнаётся (17) ----------
// Доклад разошёлся с ясным следом или с другим докладом о той же записи — в записях о человеке появляется его пристрастие.
// Умолчанное вскрывается, когда о спрятанной записи до Сенешаля дошёл ясный след. Пристрастие по теме узнаётся отдельно от главного — по строкам,
// что исказило оно: кто знает, что десятник преуменьшает, ещё не знает, что про зверя он сгущает. Возвращает тех, чьё пристрастие вскрылось сейчас.
export interface Vskryto { kto: PersonId; pristrastie: Bias; tema?: BiasTheme }
export function vskrytPristrastiya(m: Marka): Vskryto[] {
  const out: Vskryto[] = [], doshli = m.sledy.filter((s) => !!s.doshyol);
  for (const s of m.sovet) {
    const kto = s.kto;
    if (!kto || !chelovek(m, kto).natura) continue;
    const svoi = m.sledy.filter((x) => x.istochnik === "doklad" && x.nositel.kto === kto && (!!x.iskazhenie || !!x.pochemu?.startsWith("умолчал")));
    // по оси расхождения (И37б3): строка разошлась мерой беды, что назвало пристрастие по теме, — вскрыто оно; виной, заслугой, приметой или умолчанием — главное
    const raskhoditsya = (tema?: BiasTheme): boolean => svoi.filter((x) => (tema ? x.poTeme === tema : !x.poTeme || !!x.iGlavnoe)).some((x) => doshli.some((y) => y.id !== x.id && y.zapis === x.zapis && y.zapis > 1 && !y.iskazhenie
      && ((y.kanal !== "doklad" && neTusklee(y.yasnost, "yasno")) || (y.istochnik === "doklad" && y.nositel.kto !== kto && !x.pogas))));
    if (!m.zapisi.lyudi[kto]?.pristrastie && raskhoditsya()) {
      zapisO(m, kto).pristrastie = true;
      out.push({ kto, pristrastie: portretOf(m, kto).voice.bias });
    }
    for (const t of poTemeOf(m, kto)) {
      if (m.zapisi.lyudi[kto]?.poTeme?.includes(t.tema) || !raskhoditsya(t.tema)) continue;
      (zapisO(m, kto).poTeme ??= []).push(t.tema);
      out.push({ kto, pristrastie: t.bias, tema: t.tema });
    }
  }
  return out;
}
export const vskrytoSlovo = (x: Vskryto): string => (x.tema ? biasPoTeme({ bias: x.pristrastie as MeraBias, tema: x.tema }) : biasName(x.pristrastie));
