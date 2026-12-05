// Дворы и население (задача И37г2; замысел — docs/design/naselenie.md, разделы 1–3; svyazi.md, 4.1, 4.5 и 42; srez.md, раздел 39).
// Двор уходит не по счётчику: причины ухода — зверь, негде спрятаться, голод, неправый суд, тяжёлая служба — ложатся на чаши желаний и удержек его главы;
// что держит — достаток, верность, доверие деревни, память добра. Тяга уйти даёт слово двора; двор, что собирается, сперва идёт просить (нить «уйти» у главы),
// а не услышан — уходит: целиком или частью. Весной и осенью у околиц встаёт волна пришлых: каждая семья — эпизод «У околицы» (161), приём — решение.
// Рождения и смерти у строк дворов — фоном; достаток двора двигают урожай, набег и разлив. Числа — ручки раздела marka.
import type { Hold, Want } from "../../data/types";
import { cardById } from "../../data/deck";
import { ORIGINS } from "../../data/origins";
import { GOD, PORA_SLOVA, STOYLO, type Pora } from "../../data/marka/calendar";
import { DEREVNI, DEREVNYA_NAMES, DVOR_LET, ORIGIN_SEMYI, SSUDA, type Derevnya } from "../../data/marka/people";
import { FAME_PRISHLYE } from "../../data/marka/sides";
import { VOICE_REASONS } from "../../data/marka/voices";
import {
  BEDA_DEREVNI, DOLG_V_NEDOROD, FON_SLOVA, PRICHINY_UKHODA, PROSBY_DVORA, SLAVA_POVODY, UKHOD_CHASTYU, VOLNA_KARTOCHKA, VOLNA_ORIGINS, VOLNA_SLOT, VOLNY, type ProsbaDvora,
} from "../../data/marka/davleniya";
import type { TokenId } from "../../data/marka/tokens";
import { STATE_WORDS } from "../../data/conditions";
import { BALANCE as B } from "../balance";
import { Rng } from "../rng";
import { ageDeathChance } from "../health";
import { placeWeight } from "../natura";
import { clamp, mean, round1, round2 } from "../util";
import {
  DEKAD, DOSTATOK_NAMES, MESYATSEV, OTREZKOV, chelovek, cherezMesyatsev, dvorById, helperOf, schyotKogda, seatOf, vozrast, zdes, zhiv, type Dostatok, type Dvor, type DvorSlovo,
  type Gost, type Kogda, type Marka, type Nit, type Person, type PersonId, type Ref,
} from "./state";
import { bylo, byloRanshe, zapis, zapisat } from "./journal";
import { vesy } from "./people";
import { estZemlya, gdeStoit, naLgote, poraSeychas, pustyeIzby, rtyDvora, rukiDerevni, zhetonLezhit, zhilyeDvory } from "./derive";
import { genSeychas, poselitDvor, ubyl, zavesti, dvorUkhodit } from "./newcomers";
import { monetka, vybrat } from "./gen";
import { postavit } from "./cast";
import type { GdeSeneshal } from "./collect";
import { imyaV, type Sobytie } from "./events";
import type { Gira } from "./weigh";
import { polozhit, sledMesta, zapisPoNiti } from "./sledy";
import { SIDE_NAMES, doverie, slavaHod } from "./storony";
import { METKA_GOLOD, VID_KHOZYAYSTVO, type KhronikaKhozyaystva } from "./khozyaystvo";
import { NEDOSTAYOT_ZHALOVANYE } from "./mesta";
import { MESYATS_NOVI, pogodaSeychas } from "./mir";
import { nabegPomnyat, obednel } from "./kromka";
import { DELO_SUDA, VID_YADRO_DELA } from "./likho";
import { UDAR_PO_ISPYTANIYU } from "./znanie";

type Peremena = { stroka: number; text: string };
export const VID_DVORY = "dvory", VID_DVOR_USHYOL = "dvor_ushyol", VID_DVOR_CHASTYU = "dvor_chastyu", VID_VOLNA = "volna", VID_DOSTATOK = "dostatok", VID_BEDA_DVOROV = "beda_dvorov";
export const VID_NUZHDA_ZAMKA = "nuzhda_zamka", VID_SLAVA = "slava", METKA_DVOR_USHYOL = "двор ушёл", METKA_BEGLYE = "беглые приняты";
const NIT_UYTI = "uyti" as const, TESNO = 0, SOBIRAETSYA = 1, PROSIT = 2;
const VORUYUT = STATE_WORDS.likho.indexOf("воруют"), U_SYOL = STATE_WORDS.natisk.indexOf("зверь у сёл"), LIKHIE = STATE_WORDS.likho.indexOf("лихие люди");
const prichinaDef = (id: string) => VOICE_REASONS.find((r) => r.id === id)!;
const chislo = (v: number): string => String(v).replace(".", ",");
const DOSTATKI: Dostatok[] = ["krepkiy", "seredniy", "bednyy"];
const konetsMesyatsa = (god: number, mesyats: number): Kogda => ({ god, mesyats, dekada: DEKAD, otrezok: OTREZKOV });
const mesyatsevS = (m: Marka, k: Kogda): number => Math.floor((schyotKogda(m.vremya) - schyotKogda(k)) / (DEKAD * OTREZKOV));
const nazad = (m: Marka, mesyatsev: number): Kogda => cherezMesyatsev({ ...m.vremya, dekada: 1, otrezok: 1 }, -mesyatsev);

// ---------- причины ухода (naselenie.md, 1.2) ----------
// Причины двора сейчас — из состояния марки: tyazhyolaya — причина весит больше: зверь после набега на этот двор, голод в недород или когда замок сам недоедает.
export interface PrichinaDvora { id: string; tyazhyolaya?: true }
const golodVZamke = (m: Marka): boolean => bylo(m, { vid: VID_KHOZYAYSTVO, metka: METKA_GOLOD, posle: nazad(m, 1) });
export function prichinyDvora(m: Marka, d: Dvor): PrichinaDvora[] {
  const out: PrichinaDvora[] = [], k = m.kromka, glava = d.glava, verkh = d.derevnya === "verkhnyaya", ruka = m.likho.ruka;
  if (k.ukrytie[d.derevnya] === "net") out.push({ id: "negde_spryatatsya" });
  const pomnit = !!glava && nabegPomnyat(m, glava), sdvinut = k.zver.some((z) => z.derevnya === d.derevnya && schyotKogda(z.do) > schyotKogda(m.vremya));
  // верхняя деревня — у опушки: ей хватает и «зверя у кромки»; нижней — когда зверь уже у сёл
  if (pomnit || sdvinut || k.natisk >= (verkh ? 1 : U_SYOL)) out.push({ id: "zver", ...(pomnit ? { tyazhyolaya: true as const } : {}) });
  const nedorod = m.mir.urozhay === "khudoy";
  if (d.dostatok === "bednyy") out.push({ id: "golod", ...(nedorod || golodVZamke(m) ? { tyazhyolaya: true as const } : {}) });
  else if (nedorod && d.dostatok === "seredniy") out.push({ id: "golod" });
  // неправда: лихо доросло до «воруют», а о суде Сенешаля доброго не говорят, — или о нём говорят худо
  if (m.slava.pravda < 0 || (m.likho.stupen >= VORUYUT && m.slava.pravda <= 0)) out.push({ id: "nepravyy_sud" });
  if (rukiDerevni(m, d.derevnya).nekhvatka > 0 || ruka === "strogost" || ruka === "tvyordaya") out.push({ id: "tyazhyolaya_sluzhba" });
  if (d.lgotaDo !== undefined && d.lgotaDo === m.vremya.god && d.dostatok === "bednyy") out.push({ id: "lgota_vyshla" });
  if (m.storony.sosedi === "kosyatsya" && naLgote(m, d)) out.push({ id: "slukh_o_zemle" });
  if (glava && m.pamyat.some((x) => x.u === glava && x.kto === m.seneschal.kto && x.znak === "obida")) out.push({ id: "obida" });
  // причину, что Сенешаль снял ответом на просьбу главы, двор до срока не считает (И37е)
  return out.filter((p) => !snyata(m, d, p.id));
}
const snyata = (m: Marka, d: Dvor, id: string): boolean => !!d.snyato?.some((x) => x.id === id && schyotKogda(x.do) >= schyotKogda(m.vremya));

// ---------- просьба уходящего двора (ответ автора по сверке И37д, 1) ----------
// Что глава назовёт Сенешалю: первая по таблице причина из тех, что у двора есть сейчас; сено просят, пока скот в стойле. nazvana — причина, что уже названа
// в просьбе, которая ждала стола: её и снимают, если она ещё есть.
export function prosbaDvora(m: Marka, d: Dvor, nazvana?: string): ProsbaDvora | undefined {
  const est = new Set(prichinyDvora(m, d).map((p) => p.id)), vStoyle = STOYLO.includes(poraSeychas(m));
  const goditsya = PROSBY_DVORA.filter((x) => est.has(x.prichina) && (!x.vStoylo || vStoyle));
  return goditsya.find((x) => x.prichina === nazvana) ?? goditsya[0];
}
// Двор просителя: он глава жилого двора, что может уйти.
export const dvorGlavy = (m: Marka, glava: PersonId): Dvor | undefined => m.dvory.find((d) => d.glava === glava && !d.pust && !privyazan(m, d));
// Чей долг: у вдовьего двора — «долг вдовы», как в бумажном месяце.
export const strokaZhetonaDvora = (m: Marka, d: Dvor, pd: ProsbaDvora): string => {
  const g = d.glava ? chelovek(m, d.glava) : undefined;
  return g?.zh && !g.suprug ? pd.zheton.replace("двора", "вдовы").replace("двор остаётся", "вдова остаётся") : pd.zheton;
};
// Сенешаль дал, о чём просили: причина снята до конца названной поры. Что это стоит замку — по таблице: сено и хлеб из запаса, льгота ещё на год, слово с жетоном.
// vDolg — «дать с условием»: сено и хлеб даны в долг — жетон главы помнит, что вернуть. polozhit — как слово Сенешаля ложится жетоном: его даёт слой исходов.
// snyata — причина снята; нет — дать было нечего: закрома пусты.
export function snyatPrichinu(
  m: Marka, d: Dvor, pd: ProsbaDvora, s: Ref, vDolg: boolean, polozhit: (zheton: string, vid: TokenId, derevnya: Derevnya) => Peremena[],
): { peremeny: Peremena[]; snyata: boolean } {
  const M = B.marka, kh = m.khozyaystvo, out: Peremena[] = [], glava = d.glava ? chelovek(m, d.glava).polnoe : d.id, pora = pd.srok;
  let dano = "";
  if (pd.dat === "seno" || pd.dat === "khleb") {
    const v = Math.min(pd.dat === "seno" ? M.prosbaDvoraSeno : M.prosbaDvoraKhleb, Math.floor(kh[pd.dat])), chto = pd.dat === "seno" ? "сено" : "хлеб", mera = pd.dat === "seno" ? "воз." : "пуд.";
    kh[pd.dat] -= v;
    out.push({ stroka: 26, text: `${chto}: двору ${vDolg ? "в долг" : "даром"} — −${chislo(v)} ${mera}` });
    dano = v ? `${chto} из закромов замка ${vDolg ? "в долг" : "даром"} — ${chislo(v)} ${mera}; ` : `в закромах пусто — ${pd.dat === "seno" ? "сена" : "хлеба"} двор не получил; `;
    const dolg = vDolg ? m.zhetony.find((z) => z.otkuda === s && z.dolzhnik === d.glava) : undefined;
    if (dolg && v) dolg.vozvrat = { chto: pd.dat, v };
    // дать было нечего — причина не снята: двор остаётся при своём
    if (!v) return { peremeny: [...out, { stroka: 4, text: `${glava}: ${dano}причина ухода осталась — ${prichinaDef(pd.prichina).prichina}` }], snyata: false };
  }
  if (pd.dat === "lgota") { d.lgotaDo = m.vremya.god + 1; dano = `льгота продлена — до года ${d.lgotaDo}; `; }
  if (pd.slovo && !m.zhetony.some((z) => zhetonLezhit(z) && z.vid === pd.slovo!.vid && z.chto === pd.slovo!.zheton && "storona" in z.komu && z.komu.storona === d.derevnya)) {
    out.push(...polozhit(pd.slovo.zheton, pd.slovo.vid, d.derevnya));
  }
  const god = GOD.lastIndexOf(pora) + 1 >= m.vremya.mesyats ? m.vremya.god : m.vremya.god + 1;
  d.snyato = [...(d.snyato ?? []).filter((x) => x.id !== pd.prichina), { id: pd.prichina, do: konetsMesyatsa(god, GOD.lastIndexOf(pora) + 1) }];
  out.push({ stroka: 4, text: `${glava}: ${dano}причина ухода снята до конца поры «${PORA_SLOVA[pora]}» — ${prichinaDef(pd.prichina).prichina}` });
  return { peremeny: out, snyata: true };
}
// Причины фразой — как их назовёт сосед: «волк третий раз в хлеву; тына нет, прятаться негде».
export const prichinyFrazoy = (list: { id: string }[]): string => list.map((p) => prichinaDef(p.id).fraza).join("; ") || "без причины";

// ---------- тяга уйти: весы главы ----------
// Двор, что не уходит: его глава сидит в совете или ведёт место — мельник, перевозчик, корчмарь, бортник. Слово у такого двора — не дальше «ворчит».
export const privyazan = (m: Marka, d: Dvor): boolean => { const g = d.glava ? chelovek(m, d.glava) : undefined; return !g || !!seatOf(m, g.id) || !!helperOf(m, g.id) || !!g.pri; };
const nitUyti = (m: Marka, id: PersonId | undefined) => (id ? m.niti.find((n) => n.u === id && n.nit === NIT_UYTI) : undefined);
// Тяга уйти и из чего она: причины — каждая по чашам главы; что держит — всякий двор, достаток, верность, доверие деревни, добро Сенешаля;
// молва — ушли соседи; гиря сценария — двор, что с первого дня говорит об уходе: он собирается, пока его причина не снята.
export function tyagaUyti(m: Marka, d: Dvor, prichiny: PrichinaDvora[] = prichinyDvora(m, d)): { v: number; giri: Gira[] } {
  const M = B.marka, glava = d.glava ? chelovek(m, d.glava) : undefined, ves = glava?.natura ? vesy(m, glava.id) : undefined, giri: Gira[] = [];
  const chasha = (c: Want | Hold): number => (ves ? (c in ves.wants ? ves.wants[c as Want] : ves.holds[c as Hold]) : 0);
  for (const p of prichiny) {
    const def = PRICHINY_UKHODA.find((x) => x.id === p.id)!;
    giri.push({ chto: prichinaDef(p.id).prichina, v: (p.tyazhyolaya ? M.dvorPrichinaTyazhyolaya : M.dvorPrichina) * Math.max(0, 1 + M.dvorChasha * mean(def.chashi.map(chasha))) });
  }
  giri.push({ chto: "двор держит", v: -M.dvorDerzhit });
  if (d.dostatok === "krepkiy") giri.push({ chto: "есть что терять", v: -M.dvorKrepkiy });
  if (glava?.vernost !== undefined) giri.push({ chto: glava.vernost >= M.vernostStart ? "верность" : "верность слаба", v: -(glava.vernost - M.vernostStart) * M.dvorVernost });
  const dov = m.storony[d.derevnya];
  if (dov === "zaodno") giri.push({ chto: "деревня заодно", v: -M.dvorDoverie }); else if (dov === "kosyatsya") giri.push({ chto: "деревня косится", v: M.dvorDoverie });
  if (glava && m.pamyat.some((x) => x.u === glava.id && x.kto === m.seneschal.kto && x.znak === "dobro")) giri.push({ chto: "помнит добро", v: -M.dvorDobro });
  // память деревни (И37г4): что деревня помнит о решениях Сенешаля — молва о них дошла: добро держит, обида гонит
  const pam = Math.max(-M.pamyatDerevniDo, Math.min(M.pamyatDerevniDo, (m.pamyatDereven ?? []).filter((x) => x.derevnya === d.derevnya).reduce((a, x) => a + x.znak, 0)));
  if (pam) giri.push({ chto: pam > 0 ? "деревня помнит добро Сенешаля" : "деревня помнит обиду", v: -M.dvorPamyatDerevni * pam });
  const ushli = Math.min(M.dvorMolvaDo, m.dvory.filter((x) => x.derevnya === d.derevnya && !!x.ushyol && mesyatsevS(m, x.ushyol) < M.dvorMolvaMesyatsev).length);
  if (ushli > 0) giri.push({ chto: "ушли соседи", v: M.dvorMolva * ushli });
  // двор сценария старта собирается уйти, пока его причина не снята: гиря добирает тягу до порога «собирается»
  const nit = nitUyti(m, d.glava), poka = giri.reduce((a, g) => a + g.v, 0);
  // причина снята — и та, что глава назвал Сенешалю сам («Просит», И37е): тогда двор сценария считает тягу, как все
  const snyali = !!d.snyato?.some((x) => schyotKogda(x.do) >= schyotKogda(m.vremya));
  if (nit?.otkuda.chto === "stsenariy" && !snyali && prichiny.some((p) => p.id === nit.otkuda.id) && poka < M.dvorSobiraetsyaPri) giri.push({ chto: "говорит об уходе с зимы", v: M.dvorSobiraetsyaPri - poka });
  const chistye = giri.map((g) => ({ chto: g.chto, v: round2(g.v) })).filter((g) => g.v !== 0);
  return { v: round2(chistye.reduce((a, g) => a + g.v, 0)), giri: chistye };
}
export function slovoPoTyage(m: Marka, d: Dvor, v: number): DvorSlovo {
  const M = B.marka;
  return v >= M.dvorSobiraetsyaPri && !privyazan(m, d) ? "sobiraetsya" : v >= M.dvorVorchitPri ? "vorchit" : "derzhitsya";
}
// Нить «уйти» у главы идёт за словом двора: ворчит — «Тесно», собирается — «Собирается», а собирается дольше срока — «Просит»: глава идёт к Сенешалю (144).
// Двор успокоился — нить засыпает. Общий шаг нитей придёт с И37г3; нить главы двора ведёт слой дворов.
function nitZaSlovom(m: Marka, d: Dvor, s: Ref): void {
  const glava = d.glava, n = nitUyti(m, glava);
  // нить, что уже на «Уходит» (отказ на просьбу, 144), слой дворов назад не тянет: развязку сыграет шаг нитей (И37г3)
  if (!glava || privyazan(m, d) || (n && n.stupen > PROSIT)) return;
  if (d.slovo === "derzhitsya") { if (n?.idyot) { n.idyot = false; n.stupen = TESNO; n.dekad = 0; } return; }
  // глава дал слово остаться до срока («дать с условием») — нить спит под словом: слой дворов её не будит
  if (n && !n.idyot && dalSlovo(m, glava)) return;
  // двор собрался — глава идёт просить сам: сразу или через marka.dvorPrositMesyatsev месяцев (ответ автора по сверке И37д, 1)
  const zhdat = B.marka.dvorPrositMesyatsev, prosit = d.slovo === "sobiraetsya" && (zhdat <= 0 || (!!d.sobiraetsyaS && mesyatsevS(m, d.sobiraetsyaS) >= zhdat));
  const stupen = d.slovo === "vorchit" ? TESNO : prosit ? PROSIT : SOBIRAETSYA;
  if (!n) { m.niti.push({ u: glava, nit: NIT_UYTI, stupen, idyot: true, dekad: 0, znayut: [], otkuda: { chto: "sobytie", s } }); return; }
  if (n.stupen !== stupen || !n.idyot) { n.dekad = 0; delete n.prosil; }
  n.stupen = stupen; n.idyot = true;
}

// Старт партии: двор, что с первого дня собирается уйти, уже у ворот — нить главы встаёт по тому же правилу, что и в конце каждого месяца.
export function nitiDvorovNaStarte(m: Marka): void {
  for (const d of zhilyeDvory(m)) if (d.slovo === "sobiraetsya") nitZaSlovom(m, d, 1);
}

// ---------- уход: целиком или частью (naselenie.md, 1.3–1.4) ----------
// Из-за чего ушли (И38а): запись, с которой двор заговорил об уходе, — на ней лежит след «собирается уйти» (доклад старосты или молва деревни).
const izZaUkhoda = (m: Marka, glava?: Person): Ref[] => { const n = glava ? zapisPoNiti(m, glava.id, NIT_UYTI) : undefined; return n ? [n] : []; };
function ukhodTselikom(m: Marka, d: Dvor, prichiny: PrichinaDvora[]): Ref {
  const glava = d.glava ? chelovek(m, d.glava) : undefined, imya = glava?.polnoe ?? "двор", gde = DEREVNYA_NAMES[d.derevnya];
  const n = zapisat(m, {
    chto: { rod: "bez_kartochki", vid: VID_DVOR_USHYOL }, text: `двор ушёл: ${imya}, ${gde} — ${prichinyFrazoy(prichiny)}`, ...(glava ? { kto: { "глава": [glava.id] } } : {}),
    reshal: glava ? { kto: "chelovek", id: glava.id } : { kto: "nikto" }, vidimost: "na_vidu", gde: d.derevnya, metki: [METKA_DVOR_USHYOL, UDAR_PO_ISPYTANIYU, ...prichiny.map((p) => p.id)],
    izmenilos: [{ stroka: 4, text: `двор ушёл: ${imya}, ${gde}; изба пуста — осталась владетелю` }], izZa: izZaUkhoda(m, glava),
  });
  dvorUkhodit(m, d);
  sledMesta(m, d.derevnya, `пустой двор с заколоченной дверью: ${imya}`, n);
  return n;
}
// Кто уходит из двора частью: взрослый сын, дочь или младший брат главы — без семьи и службы.
const mozhetUyti = (m: Marka, d: Dvor): Person[] => d.lyudi.map((id) => chelovek(m, id))
  .filter((p) => zhiv(p) && (p.dom === "ditya" || p.dom === "rodich") && !p.suprug && !p.sluzhba && vozrast(m, p) >= B.marka.rabotnikOt && !seatOf(m, p.id) && !helperOf(m, p.id) && !m.ushi.some((u) => u.kto === p.id));
function ukhodChastyu(m: Marka, d: Dvor, p: Person, prichiny: PrichinaDvora[]): Ref {
  const glava = d.glava ? chelovek(m, d.glava) : undefined, kak = p.zh ? UKHOD_CHASTYU.doch : UKHOD_CHASTYU.syn;
  const n = zapisat(m, {
    chto: { rod: "bez_kartochki", vid: VID_DVOR_CHASTYU }, text: `двор ${glava ? imyaV(m, glava.id, "r") : ""} слабеет: ${p.imya} ${kak}; причина — ${prichinyFrazoy(prichiny)}`,
    kto: { "ушёл": [p.id], ...(glava ? { "глава": [glava.id] } : {}) }, reshal: glava ? { kto: "chelovek", id: glava.id } : { kto: "nikto" }, vidimost: "na_vidu", gde: d.derevnya,
    metki: ["ушёл из двора", ...prichiny.map((x) => x.id)], izmenilos: [{ stroka: 4, text: `двор ${glava ? imyaV(m, glava.id, "r") : d.id}: рук меньше — ${p.imya} ${p.zh ? "ушла" : "ушёл"}; двор стоит` }],
    izZa: izZaUkhoda(m, glava),
  });
  ubyl(m, p.id, "ushyol");
  // двор остался и по-прежнему собирается: срок до ухода пошёл заново
  d.sobiraetsyaS = { ...m.vremya };
  return n;
}
// Слово держит: глава дал Сенешалю слово остаться до срока («Просит», «дать с условием») — пока жетон лежит, двор не уходит.
const dalSlovo = (m: Marka, glava: PersonId | undefined): boolean => !!glava && m.zhetony.some((z) => zhetonLezhit(z) && z.dolzhnik === glava);

// ---------- достаток: урожай и беда погоды ----------
// К жатве урожай года двигает достаток (naselenie.md, 1.1): в добрый год доля дворов поднимается на ступень, в недород — опускается.
function dostatokOtUrozhaya(m: Marka, rng: Rng): Ref | null {
  const dobryy = m.mir.urozhay === "dobryy";
  if (m.vremya.mesyats !== MESYATS_NOVI || !m.mir.urozhay) return null;
  const mozhno = zhilyeDvory(m).filter((d) => d.dostatok !== (dobryy ? "krepkiy" : "bednyy")), dvory = rng.shuffle(mozhno).slice(0, Math.round(mozhno.length * B.marka.dostatokUrozhay));
  if (!dvory.length) return null;
  for (const d of dvory) d.dostatok = DOSTATKI[clamp(DOSTATKI.indexOf(d.dostatok) + (dobryy ? -1 : 1), 0, DOSTATKI.length - 1)];
  const imena = dvory.map((d) => `${d.glava ? chelovek(m, d.glava).imya : d.id} — ${DOSTATOK_NAMES[d.dostatok]}`).join(", ");
  const n = zapisat(m, {
    chto: { rod: "bez_kartochki", vid: VID_DOSTATOK }, text: dobryy ? `добрый урожай: дворов поднялось — ${dvory.length}` : `недород: дворов обеднело — ${dvory.length}`, reshal: { kto: "nikto" },
    vidimost: "na_vidu", metki: ["достаток", dobryy ? "добрый урожай" : "недород"], izmenilos: [{ stroka: 4, text: `достаток дворов: ${imena}` }],
  });
  // недород и долг (И38а): двору, что должен, отдавать теперь нечем — в деревне об этом говорят, а заимодавец жалуется. След ждёт у носителя: его ещё надо взять
  if (!dobryy) for (const d of zhilyeDvory(m).filter((x) => x.dolgi.length > 0 && !!x.glava)) {
    const dolg = d.dolgi[0], glava = chelovek(m, d.glava!);
    polozhit(m, { zapis: n, yasnost: "zametno", text: `${glava.polnoe} ${DOLG_V_NEDOROD.replace("{долг}", dolg.chto)}`, istochnik: "davlenie",
      o: glava.id, mesto: d.derevnya, lyudi: [glava.id, dolg.komu], nositel: dolg.komu }, ["molva", "zhaloba"]);
  }
  return n;
}
// Беда погоды бьёт деревню по дворам (ответ автора на вопрос И37г1, 6): разлив — дворы у реки; ступени деревня не теряет.
function bedaDvorov(m: Marka, rng: Rng): Ref[] {
  const out: Ref[] = [], pogoda = pogodaSeychas(m);
  for (const b of BEDA_DEREVNI) {
    if (!pogoda?.ugrozy?.includes(b.ugroza) || !rng.fork(`беда/${b.derevnya}`).chance(B.marka.bedaShans)) continue;
    const dvory = rng.shuffle(zhilyeDvory(m, b.derevnya).filter((d) => gdeStoit(m, d) === b.gde)).slice(0, B.marka.bedaDvorov);
    if (!dvory.length) continue;
    const n = zapisat(m, {
      chto: { rod: "bez_kartochki", vid: VID_BEDA_DVOROV }, text: `беда: ${b.slovo} — ${DEREVNYA_NAMES[b.derevnya]} (${pogoda.text})`, reshal: { kto: "nikto" }, vidimost: "na_vidu", gde: b.derevnya,
      kto: { "двор": dvory.map((d) => d.glava).filter((x): x is PersonId => !!x) }, metki: ["беда", b.ugroza],
    });
    for (const d of dvory) { const t = obednel(d), imya = d.glava ? imyaV(m, d.glava, "r") : d.id; zapis(m, n).izmenilos.push({ stroka: 4, text: t ? `двор ${imya}: достаток — ${t}` : `двор ${imya}: беднее некуда` }); }
    sledMesta(m, b.derevnya, b.slovo, n);
    out.push(n);
  }
  return out;
}

// ---------- конец месяца: дворы (4.5, пункт 5) ----------
// Что случилось с дворами: naVidu — записи, что видны всем: двор ушёл, обеднел, волна схлынула; skryto — сводка перемен слов, с гирями: взгляд дизайнера.
export interface KhronikaDvorov { naVidu: Ref[]; skryto?: Ref }
export function dvoryVKontse(m: Marka, rng: Rng): KhronikaDvorov {
  const M = B.marka, naVidu: Ref[] = [], pora = poraSeychas(m), vesna = pora === "ledokhod" || pora === "sev", izm: Peremena[] = [];
  const ushlo: Record<Derevnya, number> = { nizhnyaya: 0, verkhnyaya: 0 };
  const urozhay = dostatokOtUrozhaya(m, rng.fork("урожай"));
  if (urozhay) naVidu.push(urozhay);
  naVidu.push(...bedaDvorov(m, rng));
  const svodka = zapisat(m, { chto: { rod: "bez_kartochki", vid: VID_DVORY }, text: "", reshal: { kto: "nikto" }, vidimost: "skryto", metki: ["дворы"] });
  for (const d of zhilyeDvory(m)) {
    const prichiny = prichinyDvora(m, d), tyaga = tyagaUyti(m, d, prichiny), bylo_ = d.slovo, slovo = slovoPoTyage(m, d, tyaga.v), glava = d.glava ? chelovek(m, d.glava) : undefined;
    d.prichiny = prichiny.map((p) => p.id);
    d.slovo = slovo;
    if (slovo === "sobiraetsya") d.sobiraetsyaS ??= { ...m.vremya }; else delete d.sobiraetsyaS;
    nitZaSlovom(m, d, svodka);
    if (slovo !== bylo_) {
      const giri = tyaga.giri.map((g) => `${g.chto} ${g.v > 0 ? "+" : "−"}${chislo(Math.abs(g.v))}`).join(", "), kto = `${glava?.polnoe ?? d.id} (${DEREVNYA_NAMES[d.derevnya]})`;
      izm.push({ stroka: 4, text: `двор ${kto}: «${SLOVA_DVORA[bylo_]}» → «${SLOVA_DVORA[slovo]}» — тяга ${chislo(tyaga.v)}: ${giri}` });
      // двор заговорил об уходе — это слышно: староста несёт в доклад, деревня — молвой (naselenie.md, 1.2: игрок видит причину)
      if (slovo === "sobiraetsya" && glava) {
        const text = `${glava.polnoe} собирается уйти — ${prichinyFrazoy(prichiny)}`, oKom = { o: glava.id, mesto: d.derevnya, lyudi: [glava.id], nit: { u: glava.id, nit: NIT_UYTI } };
        polozhit(m, { zapis: svodka, yasnost: "zametno", text, istochnik: "davlenie", ...oKom }, ["doklad", "molva"]);
      }
    }
    // собирается дольше срока — уходит: весной вдвое вернее, зимой не уходят; дал слово остаться — держит его; из деревни за месяц — не больше меры
    if (slovo !== "sobiraetsya" || !d.sobiraetsyaS || mesyatsevS(m, d.sobiraetsyaS) < M.dvorUkhoditMesyatsev || pora === "zima" || dalSlovo(m, d.glava)) continue;
    const r = rng.fork(`уход/${d.id}`);
    if (ushlo[d.derevnya] >= M.dvorUkhodZaMesyats || !r.chance(M.dvorUkhodShans * (vesna ? 2 : 1))) continue;
    const chastyu = r.chance(M.dvorChastyu) ? mozhetUyti(m, d) : [];
    if (!chastyu.length) ushlo[d.derevnya]++;
    naVidu.push(chastyu.length ? ukhodChastyu(m, d, r.pick(chastyu), prichiny) : ukhodTselikom(m, d, prichiny));
  }
  naVidu.push(...volnaVKontse(m, rng.fork("волна")));
  const slava = slavaSuda(m);
  if (slava) naVidu.push(slava);
  const z = zapis(m, svodka);
  z.text = `дворы: жилых ${zhilyeDvory(m).length}; слово сменили — ${izm.length}`;
  z.izmenilos.push(...izm);
  return { naVidu, skryto: svodka };
}
// Нить «уйти» у главы жилого двора ведёт слой дворов — до ступени «Уходит»: её общий шаг нитей не шагает и не будит (И37г3).
export const dvorVedyotNit = (m: Marka, n: Nit): boolean =>
  n.nit === NIT_UYTI && n.stupen <= PROSIT && m.dvory.some((d) => d.glava === n.u && !d.pust && !privyazan(m, d));
export const SLOVA_DVORA: Record<DvorSlovo, string> = { derzhitsya: "держится", vorchit: "ворчит", sobiraetsya: "собирается уйти", ushyol: "ушёл" };
// Суд Сенешаля слышен (42): в месяц, когда он сам держал «Суд и сход», слава «суд по правде» растёт — не чаще раза в marka.likhoSudMesyatsev месяцев.
function slavaSuda(m: Marka): Ref | null {
  const sud = byloRanshe(m, { vid: VID_YADRO_DELA, metka: DELO_SUDA, posle: nazad(m, 0) }).at(-1);
  if (!sud || bylo(m, { vid: VID_SLAVA, metka: "суд", posle: nazad(m, B.marka.likhoSudMesyatsev) })) return null;
  const p = SLAVA_POVODY.sud;
  return zapisat(m, {
    chto: { rod: "bez_kartochki", vid: VID_SLAVA }, text: `о марке говорят: ${p.slovo}`, reshal: { kto: "nikto" }, vidimost: "na_vidu", izZa: [sud.n], metki: ["слава", "суд"],
    izmenilos: [{ stroka: 31, text: slavaHod(m, p.storona, p.v, p.slovo) }],
  });
}

// ---------- волна пришлых (naselenie.md, 2.1; 4.1, пункт 4) ----------
const volnaSeychas = (m: Marka) => VOLNY.find((v) => v.pora === poraSeychas(m) && m.vremya.mesyats === (v.mesyats === "pervyy" ? GOD.indexOf(v.pora) : GOD.lastIndexOf(v.pora)) + 1);
export const zhdutUOkolits = (m: Marka): Gost[] => m.gosti.filter((g) => g.rod === "volna");
const godPory = (m: Marka, pora: Pora): number => (GOD.lastIndexOf(pora) + 1 >= m.vremya.mesyats ? m.vremya.god : m.vremya.god + 1);
// Сколько семей и каких — от славы места, вестей и года (naselenie.md, 2.1; svyazi.md, 42): «здесь принимают» прибавляет семей, голод за рекой гонит беглых,
// при «лихих людях» пришлые не идут. Кого ведёт какая слава — FAME_PRISHLYE; бывалые идут туда, где зверь.
export function volnaPrishla(m: Marka, rng: Rng): Peremena[] {
  const M = B.marka, v = volnaSeychas(m);
  if (!v) return [];
  const vesti = new Set([...m.mir.vesti, ...m.mir.ukazy].map((f) => f.text)), golod = VOLNA_ORIGINS.some((o) => !!o.vest && vesti.has(o.vest));
  const syraya = rng.int(M.volnaOt, Math.max(M.volnaOt, M.volnaDo)) + m.slava.prinimayut * M.volnaSlava + (golod ? M.volnaGolod : 0);
  const skolko = Math.max(0, Math.round(syraya * (m.likho.stupen >= LIKHIE ? M.volnaLikhie : 1)));
  if (!skolko) return [{ stroka: 30, text: `У околиц — ${v.name}: в этот раз никто не пришёл.` }];
  const g = genSeychas(m), do_ = konetsMesyatsa(godPory(m, v.do), GOD.lastIndexOf(v.do) + 1), schyot = new Map<string, number>();
  const ves = (o: (typeof VOLNA_ORIGINS)[number]): number => {
    const slava = FAME_PRISHLYE.find((x) => x.origin === o.origin)?.slava.reduce((a, id) => a + m.slava[id], 0) ?? 0;
    const gonit = (o.vest && vesti.has(o.vest) ? 2 : 1) * (o.natisk && m.kromka.natisk >= U_SYOL ? 2 : 1);
    return placeWeight(ORIGINS.find((x) => x.id === o.origin)!, "priyom") * Math.max(0, 1 + M.volnaSlavaVes * slava) * gonit;
  };
  for (let i = 0; i < skolko; i++) {
    const r = rng.fork(`семья/${i}`), o = vybrat(r, VOLNA_ORIGINS, ves) ?? VOLNA_ORIGINS[0], derevnya: Derevnya = o.natisk ? "verkhnyaya" : r.pick(DEREVNI);
    const p = zavesti(g, { vozrast: r.int(M.volnaGlavaOt, Math.max(M.volnaGlavaOt, M.volnaGlavaDo)), gde: "stavka", origin: o.origin, krug: "vidnye" });
    m.gosti.push({ kto: p.id, rod: "volna", chego: "двора", gde: derevnya, s: { ...m.vremya }, do: do_, slot: VOLNA_SLOT });
    schyot.set(o.mnogo, (schyot.get(o.mnogo) ?? 0) + 1);
  }
  return [{ stroka: 30, text: `У околиц — ${v.name}: семей ${skolko} (${[...schyot].map(([slovo, n]) => `${slovo} — ${n}`).join(", ")}); ждут ${v.zhdut}.` }];
}
// Семьи волны, что ждут у околицы этой деревни и ответа ещё не получили: о них дело «У околицы» ещё не говорило.
export const zhdutOtveta = (m: Marka, derevnya: Gost["gde"]): Gost[] => zhdutUOkolits(m).filter((g) => g.gde === derevnya && !bylo(m, { card: VOLNA_KARTOCHKA, kto: g.kto }));
// Отрезок: волна подходит к околице — одно дело «У околицы» на волну и деревню (ответ автора по И37е, 3): на роли — первая семья, ответ по каждой
// следующей — внутри того же дела, следом за первой (semiVolny в month.ts). Дело на волну в деревне одно: пока оно лежит на столе, нового нет.
// Карточку кладёт слой дворов, а не сборщик: срока повтора у неё нет. rng — ряд постановки: люди на остальные роли.
export function epizodyVolny(m: Marka, rng: Rng, gde: GdeSeneshal, schyot: { n: number }): Sobytie[] {
  // за декаду дело о волне приходит в marka.volnaZaDekadu отрезков, что выпали жребием декады
  const otrezki = new Rng(`${m.semya}/волна/${m.vremya.god}.${m.vremya.mesyats}.${m.vremya.dekada}`).shuffle(Array.from({ length: OTREZKOV }, (_, i) => i + 1)).slice(0, B.marka.volnaZaDekadu);
  if (!otrezki.includes(m.vremya.otrezok)) return [];
  const out: Sobytie[] = [];
  for (const derevnya of DEREVNI) {
    const zhdut = zhdutOtveta(m, derevnya);
    if (!zhdut.length || m.stol.some((d) => d.card === VOLNA_KARTOCHKA && zapis(m, d.zapis).gde === derevnya)) continue;
    const g = zhdut[0], r = postavit(m, cardById(VOLNA_KARTOCHKA), rng.fork(derevnya), schyot.n + 1, { mesta: [g.gde], vne: gde.vne, roli: { [VOLNA_SLOT]: [g.kto] }, povtor: true });
    if ("net" in r) continue;
    r.ev.n = ++schyot.n; r.ev.ves = { v: 1, pochemu: [`волна пришлых: у околицы семей — ${zhdut.length}`] };
    // семьи ждут до конца своей волны: Сенешаль не взял в окне — дело лежит на столе до этого срока (И37е)
    if (g.do) r.ev.srokDo = { ...g.do };
    out.push(r.ev);
  }
  return out;
}
// Что стало с семьёй после «У околицы»: сел двором — ссуда по ряду, пустая изба занята, право на беглых, слава; отказали — семья уходит дальше;
// «на пробу до осени» — живут в деревне без двора до конца торга. Зовётся сразу за исходом карточки, на ту же запись.
export function posleOkolitsy(m: Marka, ev: Pick<Sobytie, "card" | "roli" | "derevnya">, variant: number, n: Ref): void {
  if (ev.card.id !== VOLNA_KARTOCHKA) return;
  const M = B.marka, kto = ev.roli[VOLNA_SLOT]?.[0], o = ev.card.variants[variant].outcome, z = zapis(m, n);
  if (!kto) return;
  const p = chelovek(m, kto), g = m.gosti.find((x) => x.kto === kto);
  if ((o.dvory ?? 0) > 0 && p.dvor) {
    const d = dvorById(m, p.dvor), izba = pustyeIzby(m, d.derevnya)[0], def = VOLNA_ORIGINS.find((x) => x.origin === p.origin);
    if (o.khleb) d.ssuda = [...SSUDA];
    if (izba) { izba.zanyal = d.id; z.izmenilos.push({ stroka: 4, text: `новый двор занял пустую избу: ${DEREVNYA_NAMES[d.derevnya]}` }); }
    // слава «здесь принимают» — за каждый приём с ссудой, как худая — за каждый отказ (42)
    if (o.khleb) z.izmenilos.push({ stroka: 31, text: slavaHod(m, SLAVA_POVODY.prinyali.storona, SLAVA_POVODY.prinyali.v, SLAVA_POVODY.prinyali.slovo) });
    // право на беглых (naselenie.md, 2.2): сверх нескольких в год — ссора с тем, от кого бежали
    if (def?.beglyy) {
      z.metki.push(METKA_BEGLYE);
      const zaGod = m.zhurnal.filter((x) => x.kogda.god === m.vremya.god && x.metki.includes(METKA_BEGLYE)).length;
      if (zaGod > M.beglykhVGod) { const t = doverie(m, "sosedi", -1); z.izmenilos.push({ stroka: 14, text: `беглых принято больше, чем позволяет право, — ${zaGod}: ${SIDE_NAMES.sosedi} — ${t ?? "в обиде"}` }); }
    }
    return;
  }
  if (!g) return;
  if (o.slava && o.slava.v < 0) {
    m.gosti = m.gosti.filter((x) => x !== g);
    ubyl(m, kto, "ushyol");
    z.izmenilos.push({ stroka: 30, text: `${p.polnoe} с семьёй ${p.zh ? "ушла" : "ушёл"} дальше` });
    return;
  }
  // на пробу: до конца ближайшего торга
  g.rod = "prishlyy"; g.do = konetsMesyatsa(godPory(m, "torg"), GOD.lastIndexOf("torg") + 1); p.gde = g.gde === "verkhnyaya" ? "verkhnyaya" : "nizhnyaya";
  z.izmenilos.push({ stroka: 30, text: `${p.polnoe} с семьёй живёт на пробу — до конца торга, без ссуды` });
}
// Конец месяца: волна, чей срок вышел, уходит дальше; принятый «на пробу» к концу торга садится двором без ссуды или уходит.
function volnaVKontse(m: Marka, rng: Rng): Ref[] {
  const out: Ref[] = [], seychas = schyotKogda(m.vremya), vyshel = (g: Gost): boolean => !!g.do && schyotKogda(g.do) <= seychas;
  const ushli = zhdutUOkolits(m).filter(vyshel);
  if (ushli.length) {
    const n = zapisat(m, {
      chto: { rod: "bez_kartochki", vid: VID_VOLNA }, text: `волна схлынула: семей не дождалось ответа и ушло дальше — ${ushli.length}`, reshal: { kto: "nikto" }, vidimost: "na_vidu",
      kto: { "пришлые": ushli.map((g) => g.kto) }, metki: ["волна", "ушли"], izmenilos: [{ stroka: 30, text: `у околиц больше никто не ждёт: ушло семей — ${ushli.length}` }],
    });
    m.gosti = m.gosti.filter((g) => !ushli.includes(g));
    for (const g of ushli) ubyl(m, g.kto, "ushyol");
    out.push(n);
  }
  for (const g of m.gosti.filter((x) => x.rod === "prishlyy" && x.chego === "двора" && vyshel(x))) {
    const p = chelovek(m, g.kto), derevnya: Derevnya = g.gde === "verkhnyaya" ? "verkhnyaya" : "nizhnyaya";
    const syadet = (estZemlya(m) || pustyeIzby(m, derevnya).length > 0) && rng.fork(`проба/${g.kto}`).chance(B.marka.probaPrizhilsya);
    const n = zapisat(m, {
      chto: { rod: "bez_kartochki", vid: VID_VOLNA }, text: syadet ? `${p.polnoe} прижился: сел двором без ссуды — ${DEREVNYA_NAMES[derevnya]}` : `${p.polnoe} не прижился: ушёл по первому снегу`,
      kto: { "пришлые": [g.kto] }, reshal: { kto: "chelovek", id: g.kto }, vidimost: "na_vidu", gde: derevnya, metki: ["волна", syadet ? "прижился" : "ушли"],
    });
    if (syadet) {
      const d = poselitDvor(m, derevnya, p), izba = pustyeIzby(m, derevnya)[0];
      d.dostatok = "bednyy";
      if (izba) izba.zanyal = d.id;
      zapis(m, n).izmenilos.push({ stroka: 4, text: `двор сел на землю: ${p.polnoe}, ${DEREVNYA_NAMES[derevnya]}, на льготе, без ссуды` });
    } else { m.gosti = m.gosti.filter((x) => x !== g); ubyl(m, g.kto, "ushyol"); }
    out.push(n);
  }
  return out;
}

// ---------- рождения и смерти фоном (naselenie.md, 3.5) ----------
// Раз в четверть года у строк дворов — тех, кто в круге «остальные»: смерть — по шансу модуля здоровья для возраста, рождение — у замужней женщины.
// Сводкой, одной строкой заставки; у видных и ближних — событием, не здесь.
export function fonNaseleniya(m: Marka, rng: Rng): Peremena[] {
  const M = B.marka, rodilis: string[] = [], umerli: string[] = [];
  if ((m.vremya.mesyats - 1) % (MESYATSEV / 4) !== 0) return [];
  let g: ReturnType<typeof genSeychas> | undefined;
  for (const d of zhilyeDvory(m)) {
    for (const p of d.lyudi.map((id) => chelovek(m, id)).filter((x) => zhiv(x) && x.krug === "ostalnye")) {
      const r = rng.fork(p.id), let_ = vozrast(m, p);
      if (r.chance(ageDeathChance(p.zdorovye, let_))) {
        ubyl(m, p.id, "umer"); p.zdorovye.cause = "старость";
        umerli.push(`${p.polnoe} (${let_})`);
        continue;
      }
      const muzh = p.zh && p.suprug ? chelovek(m, p.suprug) : undefined;
      if (!muzh || !zhiv(muzh) || let_ < DVOR_LET.zhenaOt || let_ > DVOR_LET.materDo || rtyDvora(m, d) >= M.dvorEdokovDo || !r.fork("рождение").chance(M.rozhdenieKvartal)) continue;
      g ??= genSeychas(m);
      const doch = monetka(r.fork("кто")), origin = ORIGIN_SEMYI[muzh.origin] ?? muzh.origin;
      const ditya = zavesti(g, { vozrast: 0, gde: d.derevnya, origin, zh: doch, dvor: d.id, dom: "ditya", otets: muzh.id, mat: p.id });
      ditya.rodilsya = m.vremya.god;
      d.lyudi.push(ditya.id);
      rodilis.push(`у ${imyaV(m, muzh.id, "r")} — ${doch ? FON_SLOVA.doch : FON_SLOVA.syn} ${ditya.imya}`);
    }
  }
  if (!rodilis.length && !umerli.length) return [];
  return [{ stroka: 6, text: `В деревнях: ${[rodilis.length ? `родились — ${rodilis.join(", ")}` : "", umerli.length ? `умерли — ${umerli.join(", ")}` : ""].filter(Boolean).join("; ")}.` }];
}
// Стык месяцев: население (4.1, пункт 4) — рождения и смерти фоном, волна пришлых. Возвращает строки заставки.
export const stykNaseleniya = (m: Marka, rng: Rng): Peremena[] => [...fonNaseleniya(m, rng.fork("фон")), ...volnaPrishla(m, rng.fork("волна"))];

// ---------- что И37г1 оставила записью: голод в замке и жалованье (srez.md, 29, «Чего нет») ----------
// Замок недоедает — верность тех, кого он кормит, падает; жалованье не выплачено — верность служилых и тех, кто на жалованье, и доверие служилых вниз.
// Стража без жалованья слабее против лиха, а бедному двору помочь нечем — это читают чаши лиха и причины дворов.
export function posledstviyaNuzhdy(m: Marka, kh: KhronikaKhozyaystva): Ref | null {
  const M = B.marka, golod = zapis(m, kh.zapis).metki.includes(METKA_GOLOD), bezZhalovanya = m.mesta.zamok.nedostayot.includes(NEDOSTAYOT_ZHALOVANYE), izm: Peremena[] = [];
  if (!golod && !bezZhalovanya) return null;
  const vniz = (lyudi: Person[], v: number): number => { for (const p of lyudi) p.vernost = round1(clamp(p.vernost! - v, 0, 10)); return lyudi.length; };
  const sVernostyu = zdes(m).filter((p) => p.vernost !== undefined && p.id !== m.seneschal.kto);
  if (golod) izm.push({ stroka: 9, text: `замок недоедает: верность вниз у тех, кого он кормит, — ${vniz(sVernostyu.filter((p) => p.gde === "zamok"), M.golodVernost)} чел.` });
  if (bezZhalovanya) {
    izm.push({ stroka: 9, text: `жалованье не выплачено: верность вниз у служилых и тех, кто на жалованье, — ${vniz(sVernostyu.filter((p) => p.sluzhba === "служилый" || !!p.zhalovanye), M.bezZhalovanyaVernost)} чел.` });
    const t = doverie(m, "sluzhilye", -1);
    if (t) izm.push({ stroka: 14, text: `${SIDE_NAMES.sluzhilye}: ${t}` });
  }
  const text = [golod ? "челядь и служилые ропщут: замок недоедает" : "", bezZhalovanya ? "служилые без жалованья: служат без охоты" : ""].filter(Boolean).join("; ");
  return zapisat(m, { chto: { rod: "bez_kartochki", vid: VID_NUZHDA_ZAMKA }, text, reshal: { kto: "nikto" }, vidimost: "na_vidu", gde: "zamok", izZa: [kh.zapis], metki: ["нужда замка"], izmenilos: izm });
}
