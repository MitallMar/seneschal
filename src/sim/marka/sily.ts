// Силы и молва о решениях Сенешаля — строки описи 15 и 10 (задача И37г4; замысел — docs/design/sily.md, разделы 3, 6, 7, 9, 14 и 15; svyazi.md, 4.1, 13.5, 18 и 42;
// srez.md, раздел 41). Раз в месяц сила делает ход: на стыке месяцев проходит пять шагов — забота поры, ступени шкал, знание, ответ, «ждёт» — и выбирает ход и его
// декаду. В свою декаду ход ложится карточкой колоды (95–118): открытый — событием туда, где его встретят: в окно дела Сенешаля или на стол, а без него — тому,
// на кого он оставил марку; скрытый — немой ход: вариантов у игрока нет, как он лёг, решают весы человека из «Исполнения», а что он делает с состоянием — таблица ниже.
// Опоры выпадают в свой срок: приговор года, главный ход Ратши, счёт дворов, новое трёхлетье воеводы. Сила знает о марке столько, сколько до неё дошло: сведения —
// из её окна, из утёкших тайн, из писем другой силы и из молвы о решениях Сенешаля. Что Сенешаль решил сам, идёт молвой: её читают память деревни и силы.
// Числа — ручки раздела marka, группа «силы и молва о решениях».
import type { CardOutcome, DeckCard, DeckPlace, ForceId, Outside } from "../../data/deck";
import { cardById } from "../../data/deck";
import type { Usl } from "../../data/conditions";
import { FORCES, SVED_CLARITY, SVED_PATHS, type ForceMove, type SvedClarity, type SvedPath } from "../../data/forces";
import { GOD } from "../../data/marka/calendar";
import { DEREVNI, DEREVNYA_NAMES, coreDef, type Derevnya } from "../../data/marka/people";
import { tokenDef } from "../../data/marka/tokens";
import { GROUP_SIDES } from "../../data/marka/iskhody";
import { VEST_O_KHODE } from "../../data/marka/znanie";
import {
  BEZ_MOLVY, BEZ_POVTORA, FAKTY, GDE_KHOD, GLAVNYY_KHOD, KALENDARNYE, MOLVA_RESHENIE, NEMYE, OPORY, OTVET_NA_NEDOIMKU, PRIGOVOR, PRIGOVOR_KHUDOE, RESHENIE_SUDA,
  SCHYOT_DVOROV, SEREDINA, SHKALY, SILA_V_ZAPISYAKH, SLOT_VINA, SOSED_V_GOSTYAKH_S, TRYOKHLETYE, UKAZ_NE_ISPOLNEN, UKAZY, VINA_PO_UMOLCHANIYU, VINY, ZNANIE_KHODA, faktDef,
  type FaktId, type NemoyKhod, type Okno, type PrigovorSlovo, type Vina,
} from "../../data/marka/sily";
import { BALANCE as B } from "../balance";
import { Rng } from "../rng";
import { mean, round2 } from "../util";
import { isNotable } from "../portrait";
import {
  DEKAD, OTREZKOV, chelovek, cherezMesyatsev, schyotKogda, zdes, zhiv, znakomstvo, type Kogda, type Marka, type PersonId, type Ref, type Reshal, type Sled,
  type SvedenieSily, type Zheton,
} from "./state";
import { bylo, zaMesyats, zapis, zapisat } from "./journal";
import { polyus, razvernut } from "./people";
import { poraSeychas, smotr, vekhi, zhetonLezhit, zhilyeDvory } from "./derive";
import { povod as povodUsl } from "./ask";
import { naRoli } from "./roles";
import { vybrat } from "./gen";
import { postavit } from "./cast";
import { pozvat, uchest } from "./collect";
import { vkladMetki, type Gira } from "./weigh";
import { dvinutNit, ktoIz, proveritOtlozhennoe, zapomnit, zhdyotSmotra } from "./outcome";
import { dvorUkhodit, genSeychas, privesti, ubyl, zavesti } from "./newcomers";
import { boltaet, domOf, polozhit, sledyKartochki } from "./sledy";
import { SIDE_NAMES, doverie, shkalaName, shkalaSily, slavaHod } from "./storony";
import { itogSmotra, sorvatZheton, zakrytZheton } from "./zhetony";
import { avtoritetHod } from "./avtoritet";
import { dvinutLikho } from "./likho";
import { dozorEst, zashchity } from "./kromka";
import { METKA_GOLOD, VID_KHOZYAYSTVO } from "./khozyaystvo";
import { NEDOSTAYOT_ZHALOVANYE } from "./mesta";
import { ktoSlovo, poRodu, sTekstom, type KhronikaMesyatsa, type Sobytie } from "./events";

type Peremena = { stroka: number; text: string };
export const VID_VYBOR = "vybor_khoda", VID_SVEDENIE = "svedenie_doshlo", VID_SLUZHILYE = "sluzhilye_v_stavke", VID_MOLVA = "molva_o_resheniyakh", VID_OPORA = "opora";
export const METKA_KHOD = "ход силы", METKA_PRIGOVOR = "приговор года", METKA_SLUZHILYE = "служилые марки в корчме ставки", METKA_NE_SLOZHILSYA = "ход не сложился";
const LIKHIE = 3, CHESTNYY = "честный управитель";
const silaDef = (id: ForceId) => FORCES.find((f) => f.id === id)!;
const seychas = (m: Marka): number => schyotKogda(m.vremya);
const mesyatsevS = (m: Marka, k: Kogda): number => Math.floor((seychas(m) - schyotKogda(k)) / (DEKAD * OTREZKOV));
const stupeni = (sila: ForceId, scale: string): string[] => silaDef(sila).scales.find((x) => x.id === scale)!.steps.map((x) => x.name);
// Номер ступени шкалы: чем больше, тем дальше сила зашла; у расположения — тем хуже она смотрит на Сенешаля.
const nomer = (m: Marka, sila: ForceId, scale: string): number => stupeni(sila, scale).indexOf(m.sily[sila].shkaly[scale]);
// Повод шкале — строкой перемены: чья шкала, куда и из-за чего.
export const povod = (m: Marka, sila: ForceId, scale: string, v: number, chto: string, kak: { srazu?: boolean; do_?: string } = {}): Peremena =>
  ({ stroka: 15, text: `${silaDef(sila).name}: ${shkalaSily(m, sila, scale, v, kak)} — ${chto}` });

// ---------- что сила может узнать о марке (sily.md, 7.1–7.2) ----------
// Правда ли факт сейчас; у факта о человеке — о ком.
const nedavno = (m: Marka, mesyatsev: number): Kogda => cherezMesyatsev({ ...m.vremya, dekada: 1, otrezok: 1 }, -mesyatsev);
const PRAVDA: Record<FaktId, (m: Marka) => boolean | PersonId | undefined> = {
  yamy: (m) => !zashchity(m).find((z) => z.id === "yamy")?.est,
  konnykh_malo: (m) => { const s = smotr(m); return s.estKonnykh < s.nadoKonnykh || (m.khozyaystvo.koniKSmotru ?? []).some((x) => x.v > 0 && !x.nasovsem); },
  tyn: (m) => DEREVNI.some((d) => m.kromka.ukrytie[d] === "net"),
  zhalovanye: (m) => m.mesta.zamok.nedostayot.includes(NEDOSTAYOT_ZHALOVANYE),
  golod: (m) => bylo(m, { vid: VID_KHOZYAYSTVO, metka: METKA_GOLOD, posle: nedavno(m, 1) }),
  dvory_ukhodyat: (m) => m.dvory.some((d) => (d.slovo === "sobiraetsya" && !d.pust) || (!!d.ushyol && mesyatsevS(m, d.ushyol) < B.marka.silaSvedenieSvezhee)),
  nedoimka: (m) => m.sily.svetlost.dolgi.length > 0 || (m.khozyaystvo.nedoimka ?? 0) > 0,
  likho: (m) => m.likho.stupen > 0,
  dolgi: (m) => m.dvory.some((d) => !d.pust && d.dolgi.length > 0),
  obizhennyy: (m) => m.pamyat.find((x) => x.kto === m.seneschal.kto && x.znak === "obida" && zhiv(chelovek(m, x.u)))?.u,
  legko: (m) => m.mir.urozhay === "khudoy" && m.zhetony.some((z) => z.vid === "podat" && z.srok.god === m.vremya.god && z.sostoyanie === "zakryt" && !z.nedoimka),
};
// Что видно через окно: факты, что сейчас правда.
export function faktyMarki(m: Marka, okno: Okno[]): { id: FaktId; text: string; protiv: boolean; o?: PersonId }[] {
  return FAKTY.filter((f) => f.okno.some((o) => okno.includes(o))).flatMap((f) => {
    const pravda = PRAVDA[f.id](m);
    return pravda ? [{ id: f.id, text: f.text, protiv: !!f.protiv, ...(typeof pravda === "string" ? { o: pravda } : {}) }] : [];
  });
}
// Сведение против Сенешаля: им можно ударить — факт с такой пометой или его тайна. Молва о худом решении — не улика: с ней ищут обиженных, а не пишут в палату.
const protiv = (sv: SvedenieSily): boolean => !!sv.tayna || !!FAKTY.find((f) => f.id === sv.rod)?.protiv;
// Что сила знает сейчас: дошедшее и ещё свежее. Знание первого дня — без рода и срока — в счёт не идёт: это не то, по чему бьют.
export const svezhie = (m: Marka, sila: ForceId): SvedenieSily[] =>
  m.sily[sila].svedeniya.filter((s) => !!s.rod && !s.vPuti && !!s.kogda && mesyatsevS(m, s.kogda) < B.marka.silaSvedenieSvezhee);
// Сила узнала: сведение ложится, если такого же свежего у неё нет. Возвращает его — или ничего.
export function uznala(m: Marka, sila: ForceId, sv: Omit<SvedenieSily, "kogda"> & { kogda?: Kogda }): SvedenieSily | undefined {
  const st = m.sily[sila], est = st.svedeniya.find((x) => x.rod === sv.rod && x.fakt === sv.fakt && (x.vPuti || (!!x.kogda && mesyatsevS(m, x.kogda) < B.marka.silaSvedenieSvezhee)));
  if (est) return undefined;
  const novoe: SvedenieSily = { ...sv, kogda: sv.kogda ?? { ...m.vremya } };
  st.svedeniya.push(novoe);
  return novoe;
}
const yasnostSlovo = (y?: SvedClarity): string => (y ? SVED_CLARITY[y] : "как есть");

// ---------- стык месяцев: сила выбирает ход (sily.md, 6.1) ----------
const pervyyMesyatsPory = (m: Marka): boolean => m.vremya.mesyats === GOD.indexOf(poraSeychas(m)) + 1;
const godOpory = (m: Marka, god?: number | "posledniy"): boolean => god === undefined || m.vremya.god === (god === "posledniy" ? B.marka.ispytanieLet : god);
// Испытание кончено: палата сказала последнее слово — утвердила владетелем или отдала марку просителю. Опор и приговоров дальше нет.
const KONETS: string[] = [PRIGOVOR.vladetel, PRIGOVOR.prositelyu, PRIGOVOR.dosrochno];
export const ispytanieKoncheno = (m: Marka): boolean => !!m.prigovory?.some((p) => KONETS.includes(p.slovo));
const oporaMesyatsa = (m: Marka, sila: ForceId) => OPORY.filter((o) => !ispytanieKoncheno(m) && o.sila === sila && o.pora === poraSeychas(m) && pervyyMesyatsPory(m) && godOpory(m, o.god)
  && !m.sily[sila].khody.some((k) => k.opora === o.card && k.kogda.god === m.vremya.god));
// Условия карточки хода, что не называют роли, — о марке, а не о человеке силы, который пришёл с ходом: «в марке двор собирается уйти», «лихо — лихие люди».
// Их спрашивает сила, выбирая ход; постановке остаются условия о ролях. Месяцы сверены по ходу силы.
const oRoli = (x: Usl): boolean => ("ili" in x ? x.ili : [x]).some((c) => !!c.rol || !!c.k);
const oMesyatsakh = (x: Usl): boolean => !("ili" in x) && x.rod === "vremya" && x.chto === "mesyatsy";
export const povodMarki = (m: Marka, card: DeckCard): boolean => povodUsl(m, card.usl.filter((x) => !oRoli(x) && !oMesyatsakh(x)), { card: card.id, sluchay: true });
// Чего ход просит сверх своей карточки: донос — сведения, о котором Ратша ещё не писал; вербовка — свободного места в агентах; книга — пока её не исправили.
const estODonos = (m: Marka): SvedenieSily[] => svezhie(m, "ratsha").filter((s) => protiv(s) && !s.doneseno);
const MOZHNO: Record<string, (m: Marka, sila: ForceId) => boolean> = {
  pismo_v_palatu: (m) => estODonos(m).length > 0,
  ishchut_kto_napishet: (m, sila) => m.sily[sila].agenty.length < B.marka.silaAgentovDo,
  nayti_obizhennogo: (m, sila) => m.sily[sila].agenty.length < B.marka.silaAgentovDo && obizhennye(m).length > 0,
  kniga_protiv_dela: (m) => !m.sily.svetlost.svedeniya.some((s) => s.fakt === "дворы"),
  sosed_v_gostyakh: (m) => nomer(m, "ratsha", "napor") >= stupeni("ratsha", "napor").indexOf(SOSED_V_GOSTYAKH_S),
  podderzhat_togo_kto_metit: (m, sila) => m.sily[sila].agenty.length < B.marka.silaAgentovDo && m.niti.some((n) => n.nit === "podsidet" && n.idyot && zhiv(chelovek(m, n.u)) && !!domOf(m, n.u)),
  smanit_dvor: (m) => m.dvory.some((d) => d.derevnya === "verkhnyaya" && d.slovo === "sobiraetsya" && !d.pust && !!d.glava),
  skupit_dolgi: (m) => m.dvory.some((d) => !d.pust && d.dolgi.length > 0 && !!d.glava && !m.niti.some((n) => n.u === d.glava && n.nit === "dolg" && n.stupen >= NA_KRYUCHKE)),
};
const NA_KRYUCHKE = 2;
// Обиженные на Сенешаля, к кому Ратша может подойти: люди марки, не люди сил и сторон и не те, кто уже чей-то агент.
const obizhennye = (m: Marka): PersonId[] => [...new Set(m.pamyat.filter((x) => x.kto === m.seneschal.kto && x.znak === "obida").map((x) => x.u))].filter((id) => {
  const p = chelovek(m, id);
  return zhiv(p) && !!domOf(m, id) && !p.sila && !p.storona && !FORCES.some((f) => m.sily[f.id].agenty.includes(id));
});
interface Kandidat { mv: ForceMove; v: number; pochemu: string[]; otvet: boolean }
function kandidaty(m: Marka, sila: ForceId): Kandidat[] {
  const M = B.marka, f = silaDef(sila), st = m.sily[sila], pora = poraSeychas(m), znaet = svezhie(m, sila), nedoimka = st.dolgi.some((d) => !d.otvecheno);
  const out: Kandidat[] = [], verbovali = st.khody.filter((k) => !k.opora && !!NEMYE[f.moves.find((x) => x.n === k.n)?.id ?? ""]?.agent).at(-1);
  for (const mv of f.moves) {
    const card = cardById(mv.id), posledniy = st.khody.filter((k) => k.n === mv.n && !k.opora).at(-1);
    if (KALENDARNYE.includes(mv.id) || !(mv.when.includes("lyuboy") || mv.when.includes(pora)) || !povodMarki(m, card) || MOZHNO[mv.id]?.(m, sila) === false) continue;
    // открытый ход — та же завязка на столе: возвращается не раньше, чем карточка колоды; скрытый — по своему сроку
    if (posledniy && !BEZ_POVTORA.includes(mv.id) && mesyatsevS(m, posledniy.kogda) < (card.variants.length ? M.povtorMesyatsev : M.silaPovtorMesyatsev)) continue;
    // вербуют не чаще срока повтора, каким бы ходом ни вербовали
    if (NEMYE[mv.id]?.agent && verbovali && mesyatsevS(m, verbovali.kogda) < M.silaPovtorMesyatsev) continue;
    const pochemu: string[] = [];
    let v = 1;
    const mnozh = (x: number, slovo: string): void => { v *= x; pochemu.push(slovo); };
    if (!mv.when.includes("lyuboy")) mnozh(M.silaZabota, "забота поры");
    if (ZNANIE_KHODA[mv.id]?.some((rod) => znaet.some((s) => (rod === "tayna" ? !!s.tayna : s.rod === rod)))) mnozh(M.silaZnanie, "знает слабое место");
    if (NEMYE[mv.id]?.uznat && znaet.length <= M.silaUznatPri) mnozh(M.silaUznat, "знает мало");
    // ответ (шаг 4): вскрывшееся — пеня; недоимка в книге — палата присматривается
    const otvet = (mv.id === "penya_i_vygovor" && st.vskrylos.length > 0) || (sila === "svetlost" && nedoimka && OTVET_NA_NEDOIMKU.includes(mv.id));
    if (otvet) mnozh(M.silaOtvet, "ответ");
    out.push({ mv, v, pochemu, otvet });
  }
  return out;
}
// Без поводов сила остывает (3.2): расположение — на шаг счёта к середине, своя шкала — вниз. У Ратши напор не остывает: растёт его долг (15.3).
function ostyvaet(m: Marka, sila: ForceId): Peremena[] {
  const M = B.marka, st = m.sily[sila], sh = SHKALY[sila], out: Peremena[] = [];
  const davno = (scale: string): boolean => mesyatsevS(m, st.povod?.[scale] ?? { god: 1, mesyats: 1, dekada: 1, otrezok: 1 }) >= M.silaOstyvaetMesyatsev;
  if (sh.raspolozhenie && davno(sh.raspolozhenie)) {
    const k = nomer(m, sila, sh.raspolozhenie) - stupeni(sila, sh.raspolozhenie).indexOf(SEREDINA);
    if (k !== 0) out.push(povod(m, sila, sh.raspolozhenie, Math.sign(k), "поводов давно нет: сила остывает"));
  }
  if (sila === "svetlost" && davno(sh.svoya) && nomer(m, sila, sh.svoya) > 0) out.push(povod(m, sila, sh.svoya, -1, "поводов давно нет"));
  if (sila === "ratsha" && m.vremya.mesyats % M.ratshaDolgMesyatsev === 0) out.push(povod(m, sila, sh.svoya, 1, "долг Ратши растёт — он торопится"));
  return out;
}
// Служилые марки в ставке (107): по ледоходу — на смотре, по торгу — с обозом. Запись календаря: по ней сходится повод «Поить служилых».
function sluzhilyeVStavke(m: Marka): Ref | null {
  const pora = poraSeychas(m), sluzhilye = zdes(m).filter((p) => p.sluzhba === "служилый").map((p) => p.id);
  if (!(pora === "ledokhod" || pora === "torg") || !pervyyMesyatsPory(m) || !sluzhilye.length) return null;
  return zapisat(m, {
    chto: { rod: "bez_kartochki", vid: VID_SLUZHILYE }, text: `служилые марки в ставке: ${pora === "ledokhod" ? "идут к смотру" : "идут с обозом на торг"}`, kto: { "служилый": sluzhilye },
    reshal: { kto: "nikto" }, vidimost: "skryto", gde: "stavka", metki: [METKA_SLUZHILYE],
  });
}
// Стык месяцев: старое гаснет, шкалы остывают, каждая сила выбирает ход месяца и его декаду. Запись скрыта: выбор силы игрок не видит.
export function stykSil(m: Marka, rng: Rng): Ref[] {
  const M = B.marka, out: Ref[] = [], sluzhilye = sluzhilyeVStavke(m);
  if (sluzhilye) out.push(sluzhilye);
  if (m.pamyatDereven) m.pamyatDereven = m.pamyatDereven.filter((x) => mesyatsevS(m, x.kogda) < M.pamyatDerevniMesyatsev);
  for (const f of FORCES) {
    const st = m.sily[f.id], r = rng.fork(f.id), peremeny = ostyvaet(m, f.id), opory = oporaMesyatsa(m, f.id);
    st.svedeniya = st.svedeniya.filter((s) => !s.kogda || s.vPuti || mesyatsevS(m, s.kogda) < M.silaSvedenieMesyatsev);
    // сорванная подать — недоимка, за которую палата взыщет: пеня — её ответ (svyazi.md, 36)
    for (const d of st.dolgi.filter((x) => x.sryv && !x.otvecheno)) { d.otvecheno = true; st.vskrylos.push({ chto: "недоимка", vina: "nedoimka", ...(d.s ? { s: d.s } : {}) }); }
    delete st.khod;
    const kand = opory.length ? [] : kandidaty(m, f.id), otvechat = kand.some((k) => k.otvet);
    const vybor = kand.length && (otvechat || !r.chance(M.silaTikhiy)) ? vybrat(r, kand, (k) => k.v) : undefined;
    if (vybor) {
      st.khod = { n: vybor.mv.n, dekada: r.int(1, DEKAD) };
      if (vybor.otvet && OTVET_NA_NEDOIMKU.includes(vybor.mv.id)) for (const d of st.dolgi) d.otvecheno = true;
    }
    const zabota = f.agenda.zabota.find((z) => z.when === poraSeychas(m))?.text ?? f.agenda.zabota.find((z) => z.when === "lyuboy")?.text ?? "своя";
    const chto = opory.length ? `опора — ${opory.map((o) => `«${cardById(o.card).name}»`).join(", ")}` : vybor ? `«${vybor.mv.name}», декада ${st.khod!.dekada}` : "ждёт";
    const ves = kand.map((k) => `«${k.mv.name}» ×${String(round2(k.v)).replace(".", ",")}${k.pochemu.length ? ` (${k.pochemu.join(", ")})` : ""}`).join("; ");
    const s = zapisat(m, {
      chto: { rod: "bez_kartochki", vid: VID_VYBOR }, text: `${f.name}: ход месяца — ${chto}`, reshal: { kto: "nikto" }, vidimost: "skryto", metki: [METKA_KHOD, f.id],
      izmenilos: [...peremeny, { stroka: 15, text: `забота поры: ${zabota}; из чего выбирала: ${ves || "ходить нечем"}` }],
    });
    out.push(s);
    // вести о ходе (И38а; svyazi.md, 13.1 и 19.1): открытый ход — указ или гонец — выбран сейчас, а ляжет в свою декаду. В ставке о нём говорят раньше:
    // молва оттуда идёт в замок шагом в декаду, с обычным шансом лечь. Скрытый ход вестей не даёт: его следы — после дела.
    if (vybor && st.khod) {
      st.khod.s = s;
      if (cardById(vybor.mv.id).variants.length > 0) polozhit(m, { zapis: s, kanal: "molva", yasnost: "zametno", text: VEST_O_KHODE.replace("{ход}", vybor.mv.name), istochnik: "sila", mesto: "stavka" });
    }
  }
  return out;
}

// ---------- немой ход: весы исполнителя (sily.md, 4 и 6.3) ----------
// Что лежит на чаше: полюс, желание, удержка — как у вариантов карточек; память обиды или добра — есть она или нет.
function naChashe(m: Marka, kto: PersonId, metki: NonNullable<NemoyKhod["vverkh"]>): Gira[] {
  return metki.map((x) => {
    if (x === "obida" || x === "dobro") return { chto: x === "obida" ? "помнит обиду" : "помнит добро", v: m.pamyat.some((p) => p.u === kto && p.znak === x) ? 1 : 0 };
    return vkladMetki(m, kto, x, {});
  });
}
export function naVesakh(m: Marka, kto: PersonId, def: NemoyKhod, rng: Rng): { da: boolean; giri: Gira[] } {
  razvernut(m, kto);
  const za = naChashe(m, kto, def.vverkh ?? []), protiv_ = naChashe(m, kto, def.stop ?? []), s = round2(rng.gauss() * B.marka.silaSluchay);
  const sredn = (g: Gira[]): number => (g.length ? mean(g.map((x) => x.v)) : 0), schyot = sredn(za) - sredn(protiv_) + s;
  const giri: Gira[] = [
    ...za.map((g) => ({ chto: g.chto, v: round2(g.v / za.length) })), ...protiv_.map((g) => ({ chto: `держит ${g.chto}`, v: round2(-g.v / protiv_.length) })),
    ...(s ? [{ chto: "случай", v: s }] : []),
  ].filter((g) => g.v !== 0).sort((a, b) => Math.abs(b.v) - Math.abs(a.v)).slice(0, 4);
  return { da: schyot > 0, giri };
}
interface Khod { sila: ForceId; mv: ForceMove; ev: Sobytie; n: Ref; da: boolean; kto?: PersonId; rng: Rng }
const imya = (m: Marka, id: PersonId): string => chelovek(m, id).imya;
// Сила выносит из марки факты своего окна: сколько — ручка; ясность — по тому, кто говорил.
function vynesti(m: Marka, x: Khod, okno: Okno[], yasnost: SvedClarity, otkuda: SvedPath): Peremena[] {
  // что сила вынесла своим ходом, она взвесила тут же: на шкалу второй раз не ложится
  const novye = faktyMarki(m, okno).map((f) => uznala(m, x.sila, { fakt: f.text, rod: f.id, yasnost, otkuda, s: x.n, uchteno: true, ...(f.o ? { o: f.o } : {}) })).filter((s): s is SvedenieSily => !!s)
    .slice(0, B.marka.silaFaktovDo);
  // лишнее, что легло сверх меры, сила не унесла
  const st = m.sily[x.sila];
  st.svedeniya = st.svedeniya.filter((s) => s.s !== x.n || novye.includes(s));
  return novye.length ? [{ stroka: 15, text: `${silaDef(x.sila).name} узнаёт: ${novye.map((s) => `«${s.fakt}» (${yasnostSlovo(s.yasnost)})`).join("; ")}` }] : [{ stroka: 15, text: "нового не узнали" }];
}
// Вербовка: у человека марки открывается нить, через которую сила его держит; у силы — агент.
function zaverbovat(m: Marka, x: Khod, nit: "soglyadatay" | "mest" | "podsidet", step: string | undefined, derzhit?: PersonId): Peremena[] {
  const kto = x.kto!, out: Peremena[] = [{ stroka: 20, text: dvinutNit(m, kto, { nit, ...(step ? { step } : {}) }, x.n) }], n = m.niti.find((y) => y.u === kto && y.nit === nit);
  if (n) { n.otkuda = { chto: "sila", id: x.sila, s: x.n }; if (derzhit) { n.derzhit = derzhit; if (!n.znayut.includes(derzhit)) n.znayut.push(derzhit); } }
  if (!m.sily[x.sila].agenty.includes(kto)) m.sily[x.sila].agenty.push(kto);
  out.push({ stroka: 15, text: `${silaDef(x.sila).name}: агент в марке — ${ktoSlovo(m, kto)}` });
  return out;
}
// Что скрытый ход делает с состоянием — по ходу. da — человек из «Исполнения» взялся: сказал, взял, согласился.
const DELAET: Record<string, (m: Marka, x: Khod) => Peremena[]> = {
  rassprosy_na_torgu: (m, x) => {
    if (!x.da) return [{ stroka: 15, text: "расспросы ничего не дали" }];
    const out = vynesti(m, x, NEMYE[x.mv.id].okno!, "zametno", "predstavitel");
    if (m.tayny.some((t) => t.id === "lozh_v_otpiske")) out.push(povod(m, x.sila, "podozrenie", 1, "ложь в отписке совпала с расспросами"));
    return out;
  },
  ishchut_kto_napishet: (m, x) => {
    if (x.da) return zaverbovat(m, x, "soglyadatay", "пишет", m.sily.svetlost.lyudi.podyachiy);
    // верный откажет — и скажет Сенешалю: след ляжет у него и пойдёт в доклад
    if ((chelovek(m, x.kto!).vernost ?? 0) >= B.marka.vernostKrepka) {
      polozhit(m, { zapis: x.n, kanal: "doklad", yasnost: "yasno", text: "подьячий палаты звал писать о делах замка", istochnik: "sila", nositel: x.kto!, lyudi: [x.kto!], naverno: true, rovno: true });
      return [{ stroka: 22, text: `${imya(m, x.kto!)} ${poRodu(m, x.kto, "отказал", "отказала")} и скажет Сенешалю` }];
    }
    return [{ stroka: 15, text: `${imya(m, x.kto!)} ${poRodu(m, x.kto, "отказал", "отказала")}` }];
  },
  poit_sluzhilykh: (m, x) => {
    if (!x.da) return [{ stroka: 15, text: `${imya(m, x.kto!)} ${poRodu(m, x.kto, "промолчал", "промолчала")}: Ратша ничего не узнал` }];
    const out = vynesti(m, x, NEMYE[x.mv.id].okno!, boltaet(m, x.kto!) ? "yasno" : "zametno", "pyanyy_yazyk");
    // что служилый знает из тайн Сенешаля, за чаркой уходит тем же языком
    for (const t of m.tayny.filter((y) => y.znayut.includes(x.kto!) && silaDef("ratsha").tayny.some((z) => z.id === y.id))) {
      const name = silaDef("ratsha").tayny.find((z) => z.id === t.id)!.text;
      if (uznala(m, "ratsha", { fakt: name, rod: "tayna", tayna: t.id, yasnost: "zametno", otkuda: "pyanyy_yazyk", s: x.n })) out.push({ stroka: 24, text: `тайна Сенешаля ушла к Ратше: ${name}` });
    }
    return out;
  },
  pismo_v_palatu: (m, x) => {
    const RANG: SvedClarity[] = ["smutno", "zametno", "yasno"], sv = [...estODonos(m)].sort((a, b) => Number(!!b.tayna) - Number(!!a.tayna) || RANG.indexOf(b.yasnost ?? "smutno") - RANG.indexOf(a.yasnost ?? "smutno"))[0];
    if (!sv) return [{ stroka: 15, text: "писать не о чем" }];
    sv.doneseno = true;
    const doydyot = cherezMesyatsev(m.vremya, x.rng.int(B.marka.pismoMesyatsevOt, Math.max(B.marka.pismoMesyatsevOt, B.marka.pismoMesyatsevDo)));
    m.sily.svetlost.svedeniya.push({
      fakt: sv.fakt, ...(sv.yasnost ? { yasnost: sv.yasnost } : {}), otkuda: "drugie_sily", kogda: doydyot, s: x.n, vPuti: true, otKogo: "ratsha",
      ...(sv.rod ? { rod: sv.rod } : {}), ...(sv.tayna ? { tayna: sv.tayna } : {}), ...(sv.o ? { o: sv.o } : {}), ...(sv.znak ? { znak: sv.znak } : {}),
    });
    return [{ stroka: 15, text: `донос в палату: «${sv.fakt}» (${yasnostSlovo(sv.yasnost)}) — письмо дойдёт к месяцу ${doydyot.mesyats} года ${doydyot.god}` }];
  },
  dary_pistsam: (m, x) => {
    // честный писец дар вернёт — и запомнит; берущий станет рычагом (109)
    const out = [povod(m, "ratsha", "napor", 1, "дары — в долг: Ратша торопится")];
    if (!x.da || !x.kto) return out;
    out.push({ stroka: 20, text: dvinutNit(m, x.kto, { nit: "posuly" }, x.n) }, povod(m, "ratsha", "ves", 1, `${ktoSlovo(m, x.kto)} берёт: у Ратши рычаг в палате`));
    const n = m.niti.find((y) => y.u === x.kto && y.nit === "posuly");
    if (n) { n.derzhit = m.sily.ratsha.lyudi.ratsha; n.otkuda = { chto: "sila", id: "ratsha", s: x.n }; }
    return out;
  },
  skupit_dolgi: (m, x) => {
    const zaim = m.sily.ratsha.lyudi.zaimodavets, out: Peremena[] = [];
    const dolzhniki = m.dvory.filter((d) => !d.pust && d.dolgi.length > 0 && !!d.glava && zhiv(chelovek(m, d.glava)) && !m.niti.some((n) => n.u === d.glava && n.nit === "dolg" && n.stupen >= NA_KRYUCHKE));
    for (const d of x.rng.shuffle(dolzhniki).slice(0, B.marka.dolgovSkupayut)) {
      for (const dolg of d.dolgi) dolg.komu = zaim;
      out.push({ stroka: 20, text: dvinutNit(m, d.glava!, { nit: "dolg", step: "на крючке" }, x.n) });
      const n = m.niti.find((y) => y.u === d.glava && y.nit === "dolg");
      if (n) { n.derzhit = zaim; if (!n.znayut.includes(zaim)) n.znayut.push(zaim); }
    }
    if (out.length) uznala(m, "ratsha", { fakt: faktDef("dolgi").text, rod: "dolgi", yasnost: "yasno", otkuda: "agenty", s: x.n });
    return out.length ? out : [{ stroka: 15, text: "скупать нечего" }];
  },
  kormit_likho: (m, x) => {
    // служилые на дороге — ход бьёт слабее (sily.md, 15.8)
    const v = Math.max(1, (x.da ? B.marka.likhoKormyat : 1) - (dozorEst(m) ? 1 : 0)), stalo = dvinutLikho(m, v);
    return [{ stroka: 16, text: `лихо растёт${stalo ? ` — «${stalo}»` : ""}: вожак ${x.da ? "шалит сверх уговора" : "шалит с оглядкой"}${dozorEst(m) ? "; дозор на дороге мешает" : ""}` }];
  },
  priezzhiy_igrok: (m, x) => {
    const def = NEMYE[x.mv.id], seli: PersonId[] = [];
    const sluzhilye = x.rng.shuffle(zdes(m).filter((p) => p.sluzhba === "служилый" && !m.niti.some((n) => n.u === p.id && n.nit === "azart"))).slice(0, B.marka.igrokSluzhilykh);
    for (const p of sluzhilye) if (naVesakh(m, p.id, def, x.rng.fork(p.id)).da) { dvinutNit(m, p.id, { nit: "azart" }, x.n); seli.push(p.id); }
    if (seli.length) x.ev.roli["служилый"] = seli;
    return [{ stroka: 20, text: seli.length ? `сели играть: ${seli.map((id) => imya(m, id)).join(", ")} — нить «азарт»` : "служилые играть не сели" }];
  },
  pustit_slukh: (m, x) => {
    pozvat(m, "pustye_marki_prodayut_grafam", x.n, {});
    return [{ stroka: 31, text: slavaHod(m, "slovo", -1, "марку всё равно отдадут") }];
  },
  nayti_obizhennogo: (m, x) => (x.da ? zaverbovat(m, x, "mest", undefined, m.sily.ratsha.lyudi.ego_chelovek) : [{ stroka: 15, text: `${imya(m, x.kto!)} ${poRodu(m, x.kto, "отказал", "отказала")}` }]),
  podderzhat_togo_kto_metit: (m, x) => (x.da ? zaverbovat(m, x, "podsidet", "копает", m.sily.ratsha.lyudi.ratsha) : [{ stroka: 15, text: `${imya(m, x.kto!)} ${poRodu(m, x.kto, "отказался", "отказалась")}` }]),
  lovushka_s_doley: (m, x) => { pozvat(m, "dolya", x.n, {}); return [{ stroka: 15, text: "Ратша ждёт: возьмёт Сенешаль долю — будет донос с уликой" }]; },
};

// ---------- декада: ход ложится (svyazi.md, 4.3) ----------
// Кого ход называет раньше постановки: вожака лиха сила приводит сама; двор, что сманивают, — из верхней деревни, как в завязке.
function roliKhoda(m: Marka, mv: ForceMove): Record<string, PersonId[]> {
  if (mv.id === "kormit_likho" || mv.id === "lovushka_s_doley") {
    let vozhak = m.likho.litsa.find((l) => l.rol === "vozhak" && zhiv(chelovek(m, l.kto)))?.kto;
    if (!vozhak) { vozhak = privesti(m, "вожак", GDE_KHOD[mv.id]).p.id; m.likho.litsa.push({ rol: "vozhak", kto: vozhak }); }
    return { "вожак": [vozhak] };
  }
  if (mv.id === "nayti_obizhennogo") return { "обиженный": obizhennye(m).slice(0, 1) };
  if (mv.id === "smanit_dvor") {
    const d = m.dvory.find((x) => x.derevnya === "verkhnyaya" && x.slovo === "sobiraetsya" && !x.pust && !!x.glava);
    return d ? { "двор": [d.glava!] } : {};
  }
  return {};
}
function ukaz(m: Marka, card: DeckCard, s: Ref): Peremena[] {
  // срок указа — по словам карточки, а без них — до конца поры, что идёт в следующем месяце: указ, пришедший в конце месяца, не срывается раньше ответа
  const uk = UKAZY[card.id], def = tokenDef("ukaz"), pora = uk.pora ?? GOD[cherezMesyatsev(m.vremya, 1).mesyats - 1];
  const god = GOD.lastIndexOf(pora) + 1 >= m.vremya.mesyats ? m.vremya.god : m.vremya.god + 1;
  const z: Zheton = {
    id: ++m.schyot.zhetony, vid: "ukaz", chto: uk.zheton, komu: def.komu[0], polozhil: "sila", slovo: def.slovo, srok: { god, pora }, zakryt: def.zakryt, sryv: def.sryv,
    sostoyanie: "lezhit", prichina: UKAZ_NE_ISPOLNEN, poKartochke: "ugroza", otkuda: s,
  };
  m.zhetony.push(z);
  return [{ stroka: 18, text: `жетон «${uk.zheton}» лёг на дорожку: указ` }];
}
export interface KhodyDekady { sobytiya: Sobytie[]; skryto: Ref[]; naVidu: Ref[] }
// Положить ход силы: люди на роли и повод — как у всякой карточки; запись хода — скрытая. Открытый ход отдаёт событие часам: окно или стол;
// скрытый разыгрывается здесь же. Не сложился — люди не нашлись или повод ушёл: сила в этом месяце ждёт.
// vybor — запись стыка месяца, где сила выбрала этот ход: на неё ложатся вести о ходе (И38а).
function polozhitKhod(m: Marka, sila: ForceId, mv: ForceMove, rng: Rng, schyot: { n: number }, out: KhodyDekady, vybor?: Ref): void {
  const f = silaDef(sila), st = m.sily[sila], card = cardById(mv.id), gde = GDE_KHOD[mv.id], def = NEMYE[mv.id];
  // повод о марке сила сверила сама: постановке — условия о ролях
  const r = povodMarki(m, card) ? postavit(m, { ...card, usl: card.usl.filter(oRoli) }, rng.fork("постановка"), schyot.n + 1, { roli: roliKhoda(m, mv), povtor: true }) : { net: "повод ушёл" };
  if ("net" in r) {
    out.skryto.push(zapisat(m, { chto: { rod: "khod", sila, n: mv.n }, text: `${f.name}: «${mv.name}» — ход не сложился: ${r.net}`, reshal: { kto: "nikto" }, vidimost: "skryto", metki: [METKA_NE_SLOZHILSYA, sila, mv.id] }));
    return;
  }
  const ev = r.ev, otkryt = card.variants.length > 0;
  ev.card = card;
  if (gde) ev.gde = gde;
  // чьи весы решают немой ход, если карточка не дала ему слота: кого расспросили на торгу
  if (def?.reshaet && !ev.roli[def.reshaet] && mv.id !== "priezzhiy_igrok") { const k = naRoli(m, def.reshaet, {}).filter((id) => zhiv(chelovek(m, id))); if (k.length) ev.roli[def.reshaet] = [rng.fork("кто").pick(k)]; }
  const n = zapisat(m, {
    chto: { rod: "khod", sila, n: mv.n }, text: `${f.name}: «${mv.name}» — ${sTekstom(m, card.chtoDelaet ?? mv.text, ev.roli)}`, kto: ev.roli, reshal: { kto: "nikto" }, vidimost: "skryto",
    ...(gde ? { gde } : {}), metki: [METKA_KHOD, sila, mv.id], izZa: [...ev.izZa, ...(vybor ? [vybor] : [])],
  }), z = zapis(m, n);
  st.khody.push({ n: mv.n, kogda: { ...m.vremya }, s: n });
  m.ritm.mesyats.skrytykh++;
  out.skryto.push(n);
  if (otkryt) {
    if (UKAZY[card.id]) z.izmenilos.push(...ukaz(m, card, n));
    if (card.vstavki?.includes(SLOT_VINA)) { const v = st.vskrylos[0]?.vina as Vina | undefined; ev.slova = { [SLOT_VINA]: (v ? VINY[v] : undefined) ?? VINA_PO_UMOLCHANIYU }; }
    ev.izZa = [n]; ev.n = ++schyot.n; ev.ves = { v: 1, pochemu: [`ход силы: ${f.name}`] };
    uchest(m, ev);
    out.sobytiya.push(ev);
    return;
  }
  const kto = def?.reshaet ? ev.roli[def.reshaet]?.[0] : undefined, ves = kto && (def.vverkh || def.stop) ? naVesakh(m, kto, def, rng.fork("весы")) : undefined;
  // свободного места в агентах нет — вербовать некуда
  const da = (ves?.da ?? true) && !(def?.agent && st.agenty.length >= B.marka.silaAgentovDo);
  if (kto && ves) { z.reshal = { kto: "chelovek", id: kto }; z.vybor = { variant: da ? def.da : def.net, giri: ves.giri }; }
  z.izmenilos.push(...(DELAET[mv.id]?.(m, { sila, mv, ev, n, da, ...(kto ? { kto } : {}), rng: rng.fork("дело") }) ?? []));
  // следы хода — строки карточки с каналом: без канала дело «на виду», а скрытый ход на виду не бывает. Письмо следов не кладёт: слух пойдёт, когда оно дойдёт
  if (da && mv.id !== "pismo_v_palatu") {
    const oKom = kto ?? ev.glavnyy, mesto = (oKom ? domOf(m, oKom) : undefined) ?? gde;
    sledyKartochki(m, { card: { ...card, traces: card.traces.filter((t) => t.gde.length > 0) }, roli: ev.roli, ...(mesto ? { gde: mesto } : {}), ...(oKom ? { glavnyy: oKom } : {}) }, n, kto);
  }
}
// Смотр по ледоходу (103) — ход по календарю, в момент смотра: последний отрезок декады срока жетона «люди к смотру» (ответ автора по сверке И37д, 3).
// У одного смотра — один исход. Сначала кончается дорога: «конь может пасть» решается до смотра, а не после. Сенешаль на смотре — воевода спрашивает его самого:
// жребий «на смотре решит воевода» не тянется, а при жетоне под угрозой ход ложится ему в окно, и исход — по его ответу. Сенешаля на смотре нет — тянется жребий;
// тянуть нечего, а жетон под угрозой — ход встречает тот, кто привёл людей. Зовётся в каждый отрезок, раньше окна.
export const DELO_SMOTR = "smotr_po_ledokhodu", KARTOCHKA_SMOTRA = "smotr_po_ledokhodu";
function momentSmotra(m: Marka): Zheton | undefined {
  const z = m.zhetony.find((x) => x.vid === "lyudi_k_smotru" && zhetonLezhit(x) && x.srok.god === m.vremya.god);
  return z && poraSeychas(m) === "ledokhod" && (z.srok.dekada ?? DEKAD) === m.vremya.dekada && m.vremya.otrezok === OTREZKOV ? z : undefined;
}
export function khodSmotra(m: Marka, rng: Rng, schyot: { n: number }): KhodyDekady {
  const out: KhodyDekady = { sobytiya: [], skryto: [], naVidu: [] }, z = momentSmotra(m);
  if (!z) return out;
  const zovi = (card: string, s: Ref, roli: Record<string, PersonId[]>) => pozvat(m, card, s, roli);
  const polozhit = (zapisi: Ref[]) => { for (const n of zapisi) (zapis(m, n).vidimost === "skryto" ? out.skryto : out.naVidu).push(n); };
  polozhit(proveritOtlozhennoe(m, rng.fork("дорога"), zovi, (o) => o.card === "kon_zakhromal" && !zhdyotSmotra(o)));
  const zhdut = m.otlozheno.filter(zhdyotSmotra);
  if (m.seneschal.delo === DELO_SMOTR) {
    m.otlozheno = m.otlozheno.filter((o) => !zhdut.includes(o));
    for (const o of zhdut) {
      out.skryto.push(zapisat(m, {
        chto: { rod: "bez_kartochki", vid: "otlozhennoe" }, text: `${cardById(o.card).name}: на смотре решит воевода — Сенешаль на смотре сам: воевода спросит его`, kto: o.roli, reshal: { kto: "nikto" },
        vidimost: "skryto", izZa: [o.s], metki: ["жребий воеводы не тянется"],
      }));
    }
  } else if (zhdut.length) polozhit(proveritOtlozhennoe(m, rng.fork("жребий воеводы"), zovi, zhdyotSmotra));
  // жребий вытянут — второго спроса нет; жетон цел — спрашивать не о чем. Иначе воевода спрашивает: ход ложится тому, кто его встретит
  const sprosit = z.sostoyanie === "ugroza" && zhetonLezhit(z) && (m.seneschal.delo === DELO_SMOTR || !zhdut.length);
  if (sprosit) polozhitKhod(m, "svetlost", silaDef("svetlost").moves.find((x) => x.id === KARTOCHKA_SMOTRA)!, rng.fork("смотр"), schyot, out);
  // спрашивать некого или не о чем — смотр прошёл: жетон подводится сейчас. Спросили — подведёт ответ (month.ts)
  if (!out.sobytiya.length) { const n = itogSmotra(m, rng.fork("итог")); if (n) out.naVidu.push(n); }
  return out;
}
// Ходы сил этой декады: опоры в свой срок и ход месяца каждой силы. Зовётся в первый отрезок декады, раньше окна. Смотр по календарю — khodSmotra.
export function khodySil(m: Marka, rng: Rng, schyot: { n: number }): KhodyDekady {
  const out: KhodyDekady = { sobytiya: [], skryto: [], naVidu: [] };
  for (const o of OPORY) {
    if (o.dekada !== m.vremya.dekada || !oporaMesyatsa(m, o.sila).includes(o)) continue;
    const n = OPORA[o.card](m, rng.fork(o.card));
    m.sily[o.sila].khody.push({ n: 0, kogda: { ...m.vremya }, s: n, opora: o.card });
    out.naVidu.push(n);
  }
  for (const f of FORCES) {
    const st = m.sily[f.id], kh = st.khod;
    if (!kh || kh.dekada !== m.vremya.dekada) continue;
    delete st.khod;
    polozhitKhod(m, f.id, f.moves.find((x) => x.n === kh.n)!, rng.fork(f.id), schyot, out, kh.s);
  }
  return out;
}

// Примет ли воевода недостающего конного, если сказать как есть (14.5, ход 9): честного он помнит; обиды на управителя нет, и палата не недовольна.
export function voevodaPrimet(m: Marka): boolean {
  const v = m.sily.svetlost.lyudi.voevoda, obida = m.pamyat.some((p) => p.u === v && p.kto === m.seneschal.kto && p.znak === "obida");
  return !obida && nomer(m, "svetlost", "raspolozhenie") <= stupeni("svetlost", "raspolozhenie").indexOf(SEREDINA);
}
// Что ответ на открытый ход сделает с жетоном силы — для того, кто решает за игрока: указ исполнен — жетон закрыт, отказ — сорван; на смотре правду примут или нет.
export function otvetNaKhod(m: Marka, card: DeckCard, variant: number): 1 | 0 | -1 {
  const uk = UKAZY[card.id]?.varianty[variant];
  if (uk) return uk === "ispolnen" ? 1 : -1;
  return card.id === "smotr_po_ledokhodu" && variant === 0 && voevodaPrimet(m) ? 1 : 0;
}

// ---------- после открытого хода: что ответ Сенешаля или того, кто его встретил, делает сверх полей карточки ----------
const chestnyy = (m: Marka, id: PersonId): boolean => isNotable(Math.max(0, polyus(razvernut(m, id).signs, "chestnost+")));
// Слово шкалы «по последним вестям» (3.4): Сенешаль сам говорил с человеком силы — её расположение он теперь знает; кого знает — читает и свою шкалу.
function vestOtCheloveka(m: Marka, sila: ForceId, kto: PersonId | undefined, otkuda: string): void {
  const sh = SHKALY[sila], chitaet = !!kto && (znakomstvo(m, kto) === "znaet" || znakomstvo(m, kto) === "znaet_khorosho");
  for (const scale of [sh.raspolozhenie ?? sh.svoya, ...(chitaet ? [sh.svoya, ...(sh.vtoraya ? [sh.vtoraya] : [])] : [])]) m.zapisi.sily[scale] = { stupen: m.sily[sila].shkaly[scale], kogda: { ...m.vremya }, otkuda };
}
// Что палате есть найти: тайны Сенешаля, что ей важны, и недостача в кладовых.
function spryatano(m: Marka): { chto: string; vina: Vina }[] {
  const vazhny = silaDef("svetlost").tayny.map((t) => t.id);
  return [
    ...m.tayny.filter((t) => vazhny.includes(t.id) && t.id !== "roman" && (t.id !== "izlishek" || (t.monet ?? 0) > 0)).map((t) => ({ chto: silaDef("svetlost").tayny.find((x) => x.id === t.id)!.text, vina: t.id as Vina })),
    ...(m.khozyaystvo.spryatano.some((s) => s.khudoe) ? [{ chto: "недостача в кладовых", vina: "lozh_v_otpiske" as Vina }] : []),
  ];
}
// Вскрылось (3.2): палата узнала то, что от неё прятали, — расположение резко вниз, подозрение резко вверх; взыщет она ходом «Пеня и выговор».
// Что бы ни нашли за один раз, шкалы двигаются однажды.
export function vskrylos(m: Marka, naydeno: { chto: string; vina: Vina }[], s: Ref): Peremena[] {
  if (!naydeno.length) return [];
  for (const x of naydeno) m.sily.svetlost.vskrylos.push({ ...x, s });
  return [
    { stroka: 15, text: `вскрылось: ${naydeno.map((x) => x.chto).join("; ")}` }, povod(m, "svetlost", "raspolozhenie", -1, "вскрылась ложь", { srazu: true }),
    povod(m, "svetlost", "podozrenie", 1, "вскрылась ложь", { srazu: true }),
  ];
}
export function posleKhoda(m: Marka, ev: Pick<Sobytie, "card" | "roli">, variant: number, reshal: Reshal, s: Ref): void {
  const card = ev.card, sila = card.sila?.sila;
  if (card.kind !== "khod" || !sila || sila === "lyubaya" || !card.variants.length) return;
  const z = zapis(m, s), uk = UKAZY[card.id], zheton = uk ? m.zhetony.find((x) => x.vid === "ukaz" && x.chto === uk.zheton && zhetonLezhit(x)) : undefined;
  // указ: исполнен — жетон закрыт, слово сдержано; отказано — сорван: цену у силы уже назвала карточка, жетон платит только авторитетом
  if (zheton && uk.varianty[variant] === "ispolnen") { z.izmenilos.push(...zakrytZheton(m, zheton, s)); const v = m.sily.svetlost.lyudi.voevoda; if (card.who.some((w) => w.slot === "воевода")) zapomnit(m, v, m.seneschal.kto, "dobro", CHESTNYY, s); }
  if (zheton && uk.varianty[variant] === "otkaz") {
    zheton.sostoyanie = "sorvan";
    z.izmenilos.push({ stroka: 18, text: `жетон «${zheton.chto}» сорван: указ не исполнен` }, avtoritetHod(m, -B.marka.avtSryvMaloe, `слово сорвано — «${zheton.chto}»`, s));
  }
  // смотр, «Сказать как есть»: воевода решает по памяти о честности управителя — «конь захромал — принять» (14.5, ход 9)
  if (card.id === "smotr_po_ledokhodu" && variant === 0) {
    const v = m.sily.svetlost.lyudi.voevoda;
    const zh = m.zhetony.find((x) => x.vid === "lyudi_k_smotru" && zhetonLezhit(x));
    if (voevodaPrimet(m) && zh) {
      // слово воеводы сильнее и примерки, и того, что о жетоне сказала прежняя карточка
      zh.poKartochke = "tsel"; zh.sostoyanie = zh.sdvigali ? "sdvinut" : "lezhit"; delete zh.prichina;
      z.izmenilos.push({ stroka: 18, text: `жетон «${zh.chto}» — цел: воевода принял недостающего конного на слово` }, { stroka: 10, text: zapomnit(m, v, m.seneschal.kto, "dobro", CHESTNYY, s) });
    } else z.izmenilos.push({ stroka: 18, text: "воевода на слово не принял: недоимка пойдёт в книгу смотра" });
  }
  // ревизор: что найдёт — по его натуре и по тому, что спрятано; ничего не нашёл — подозрение падает до «присматривается» (14.3)
  if (card.id === "revizor") {
    const kto = ev.roli["ревизор"]?.[0], est = spryatano(m), nashyol = est.length > 0 && (variant === 0 || (!!kto && chestnyy(m, kto)));
    if (nashyol) z.izmenilos.push(...vskrylos(m, est, s));
    else z.izmenilos.push(povod(m, "svetlost", "podozrenie", -1, "ревизор ничего не нашёл", { do_: stupeni("svetlost", "podozrenie")[1] }));
    z.metki.push(nashyol ? "ревизор нашёл" : "ревизор не нашёл");
  }
  // пеня взыскана: вскрывшееся закрыто; оправдывался, а не повинился — расположение вниз; донос был Ратшин — его вес в палате растёт
  if (card.id === "penya_i_vygovor") {
    const st = m.sily.svetlost, donos = st.vskrylos.some((v) => !!v.s && zapis(m, v.s).chto.rod === "khod");
    st.vskrylos = [];
    if (variant > 0) z.izmenilos.push(povod(m, "svetlost", "raspolozhenie", -1, "пеня и выговор"));
    if (donos) z.izmenilos.push(povod(m, "ratsha", "ves", 1, "донос подтвердился"));
  }
  if (reshal.kto === "igrok") {
    // человек силы сам стоит перед Сенешалем — или прислал указ: с указом вестей о ней нет
    const kto = Object.values(ev.roli).flat().find((id) => chelovek(m, id).sila === sila), rol = card.who.find((w) => !!w.slot && !!kto && ev.roli[w.slot]?.includes(kto));
    if (!/указ/.test(rol?.text ?? "")) vestOtCheloveka(m, sila, kto, kto ? ktoSlovo(m, kto) : silaDef(sila).name);
  }
}

// ---------- стык декад: сведения дошли, досрочный приговор, молва о решениях ----------
const SILA_YASNOSTI: Record<SvedClarity, number> = { smutno: 1, zametno: 1, yasno: 2 };
// Сведение дошло до силы: палата взвешивает его на своей шкале — тем сильнее, чем яснее; донос Ратши — ещё и по его весу в палате (15.3).
function svedeniyaDoshli(m: Marka): Ref[] {
  const out: Ref[] = [];
  for (const f of FORCES) for (const sv of m.sily[f.id].svedeniya) {
    if (sv.vPuti || sv.uchteno || !sv.kogda || !sv.otkuda) continue;
    sv.uchteno = true;
    if (f.id !== "svetlost" || !(protiv(sv) || sv.otKogo)) continue;
    const peremeny: Peremena[] = [], donos = sv.otKogo === "ratsha", ves = nomer(m, "ratsha", "ves");
    if (sv.tayna) peremeny.push(...vskrylos(m, [{ chto: sv.fakt, vina: sv.tayna }], sv.s ?? 1));
    else {
      const sila = SILA_YASNOSTI[sv.yasnost ?? "smutno"] * (donos ? (ves === 0 ? 0 : ves === 1 ? 1 : B.marka.donosVeryat) : 1);
      if (sila > 0) peremeny.push(povod(m, "svetlost", "podozrenie", sila, `до палаты дошло: «${sv.fakt}»${donos ? " — донос Ратши" : ""}`));
      else peremeny.push({ stroka: 15, text: "донос Ратши в палате не слушают" });
    }
    // донос не подтвердился — вес Ратши падает (15.3): письмо шло долго, и того, о чём он писал, в марке уже нет. Подтвердит донос пеня (106)
    if (donos && !sv.tayna && !!sv.rod && sv.rod in PRAVDA && !PRAVDA[sv.rod as FaktId](m)) peremeny.push(povod(m, "ratsha", "ves", -1, "донос не подтвердился"));
    const n = zapisat(m, {
      chto: { rod: "bez_kartochki", vid: VID_SVEDENIE }, text: `${f.name} узнаёт: «${sv.fakt}» — ${SVED_PATHS.find((p) => p.id === sv.otkuda)!.name}`, reshal: { kto: "nikto" }, vidimost: "skryto",
      izZa: sv.s && sv.s > 1 ? [sv.s] : [], metki: ["сведение дошло", f.id], izmenilos: peremeny,
    });
    // слух «Ратша был в палате» — молвой из ставки, с искажением (15.11)
    if (donos) polozhit(m, { zapis: n, kanal: "molva", yasnost: "smutno", text: "Ратша был в палате", istochnik: "sila", o: m.sily.ratsha.lyudi.ratsha, mesto: "stavka", naverno: true });
    out.push(n);
  }
  return out;
}
// Слово приговора: запись на виду — его читают у храма, слышит вся марка; обе шкалы палаты Сенешаль теперь знает.
function prigovor(m: Marka, slovo: PrigovorSlovo, text: string, peremeny: Peremena[], izZa: Ref[] = []): Ref {
  const n = zapisat(m, {
    chto: { rod: "bez_kartochki", vid: VID_OPORA }, text, reshal: { kto: "nikto" }, vidimost: "na_vidu", gde: "chasovnya", metki: [METKA_PRIGOVOR, slovo], izZa: izZa.filter((x) => x > 1),
    izmenilos: peremeny,
  });
  (m.prigovory ??= []).push({ god: m.vremya.god, slovo, s: n, dvorov: zhilyeDvory(m).length });
  for (const scale of ["raspolozhenie", "podozrenie"]) m.zapisi.sily[scale] = { stupen: m.sily.svetlost.shkaly[scale], kogda: { ...m.vremya }, otkuda: "приговор года" };
  m.ritm.mesyats.vidimykh++;
  return n;
}
// Марку отдают просителю: слово деревням «марку не продадут» сорвано.
function markuOtdayut(m: Marka, s: Ref): Peremena[] {
  const z = m.zhetony.find((x) => x.vid === "slovo_derevnyam" && zhetonLezhit(x));
  return z ? sorvatZheton(m, z, s) : [];
}
export function stykSilDekady(m: Marka): Ref[] {
  const out = svedeniyaDoshli(m), st = m.sily.svetlost;
  // досрочный приговор (14.8): расположение «на исходе», и сорван ещё один жетон палаты
  if (st.dosrochno && !ispytanieKoncheno(m)) {
    const n = prigovor(m, PRIGOVOR.dosrochno, `${PRIGOVOR.dosrochno}: терпение палаты вышло — марку отдают просителю, не дожидаясь санного пути`, [], [st.dosrochno]);
    zapis(m, n).izmenilos.push(...markuOtdayut(m, n));
    out.push(n);
  }
  delete st.dosrochno;
  const molva = molvaDoshla(m);
  if (molva) out.push(molva);
  return out;
}

// ---------- опоры (sily.md, раздел 9; колода 119–122) ----------
function prigovorGoda(m: Marka): Ref {
  const M = B.marka, K = PRIGOVOR_KHUDOE, v = vekhi(m), zheton = (vid: Zheton["vid"]) => m.zhetony.filter((z) => z.vid === vid && z.srok.god === m.vremya.god).at(-1);
  if (m.vremya.god >= M.ispytanieLet) {
    const net = v.filter((x) => !x.vypolneno), slovo = net.length ? PRIGOVOR.prositelyu : PRIGOVOR.vladetel;
    const n = prigovor(m, slovo, `приговор года читают у храма: палата — «${slovo}»${net.length ? `: ${net.map((x) => x.text).join("; ")}` : ": все пять условий испытания исполнены"}`, []);
    if (net.length) zapis(m, n).izmenilos.push(...markuOtdayut(m, n));
    return n;
  }
  const khudoe: { slovo: string; v: number }[] = [], podat = zheton("podat"), sm = zheton("lyudi_k_smotru"), bylo_ = m.prigovory?.filter((p) => p.god < m.vremya.god).at(-1)?.dvorov ?? M.dvoryNizhnyaya + M.dvoryVerkhnyaya;
  // сорванная подать весит вдвое: это главное слово испытания; шкала в счёт идёт, только когда терпение уже на исходе, — иначе одна беда считалась бы дважды
  if (podat?.sostoyanie === "sorvan") khudoe.push({ slovo: K.podatSorvana, v: 2 }); else if (podat?.nedoimka) khudoe.push({ slovo: K.nedoimka, v: 1 });
  if (sm?.sostoyanie === "sorvan") khudoe.push({ slovo: K.smotrSorvan, v: 1 });
  if (zhilyeDvory(m).length < bylo_) khudoe.push({ slovo: K.dvorovMenshe, v: 1 });
  if (nomer(m, "svetlost", "raspolozhenie") === stupeni("svetlost", "raspolozhenie").length - 1) khudoe.push({ slovo: K.naIskhode, v: 1 });
  if (nomer(m, "svetlost", "podozrenie") >= 2) khudoe.push({ slovo: K.podozrevaet, v: 1 });
  const schyot = khudoe.reduce((a, x) => a + x.v, 0), slovo = schyot >= M.prigovorPoslednee ? PRIGOVOR.poslednee : schyot >= M.prigovorNaZametke ? PRIGOVOR.naZametke : PRIGOVOR.dovolen;
  const peremeny: Peremena[] = [];
  if (slovo === PRIGOVOR.dovolen) {
    peremeny.push(povod(m, "svetlost", "raspolozhenie", 1, "приговор «доволен»"), povod(m, "ratsha", "ves", -1, "приговор «доволен»: Ратшу слушают меньше", { srazu: true }),
      povod(m, "ratsha", "napor", 1, "приговор «доволен»: Ратша торопится"));
    for (const d of DEREVNI) { const t = doverie(m, d, 1); if (t) peremeny.push({ stroka: 14, text: `${SIDE_NAMES[d]}: ${t} — деревни держатся` }); }
  } else if (slovo === PRIGOVOR.naZametke) peremeny.push(povod(m, "svetlost", "podozrenie", 1, "приговор «на заметке»: указы чаще, ревизор раньше"));
  else peremeny.push(povod(m, "svetlost", "raspolozhenie", -1, "приговор «последнее слово»", { do_: stupeni("svetlost", "raspolozhenie").at(-1)! }));
  const n = prigovor(m, slovo, `приговор года читают у храма: палата — «${slovo}»${khudoe.length ? `: ${khudoe.map((x) => x.slovo).join("; ")}` : ""}`, peremeny);
  // «последнее слово» — дворы ворчат: боятся, что марку отдадут Ратше
  if (slovo === PRIGOVOR.poslednee) for (const d of DEREVNI) (m.pamyatDereven ??= []).push({ derevnya: d, znak: -1, chto: "марку могут отдать Ратше", s: n, kogda: { ...m.vremya } });
  return n;
}
function glavnyyKhod(m: Marka, rng: Rng): Ref {
  const G = GLAVNYY_KHOD, st = m.sily.ratsha, tayna = svezhie(m, "ratsha").find((s) => !!s.tayna && s.yasnost === "yasno"), peremeny: Peremena[] = [];
  const sobirayutsya = (d: Derevnya) => m.dvory.filter((x) => x.derevnya === d && x.slovo === "sobiraetsya" && !x.pust);
  const derevnya = [...DEREVNI].sort((a, b) => sobirayutsya(b).length - sobirayutsya(a).length)[0];
  let iskhod: string = G.nichego;
  if (tayna) {
    iskhod = G.donos;
    peremeny.push(...vskrylos(m, [{ chto: tayna.fakt, vina: tayna.tayna! }], tayna.s ?? 1), povod(m, "svetlost", "podozrenie", 1, "донос с уликой", { do_: stupeni("svetlost", "podozrenie").at(-1)! }));
  } else if (m.likho.stupen >= LIKHIE) {
    iskhod = G.doroga;
    const kh = m.khozyaystvo, bylo_ = kh.serebro, ushlo = Math.min(bylo_, rng.int(B.marka.bolshayaTrataOt, B.marka.bolshayaTrataDo));
    kh.serebro = bylo_ - ushlo;
    peremeny.push({ stroka: 26, text: `купцы объезжают марку: торг сорван, казна недобрала ${ushlo} мон.` });
  } else if (st.agenty.length > 0 && sobirayutsya(derevnya).length > 0) {
    iskhod = G.derevnya;
    for (const d of sobirayutsya(derevnya).slice(0, B.marka.derevnyaUkhoditDvorov)) {
      const glava = d.glava ? chelovek(m, d.glava).polnoe : "двор";
      dvorUkhodit(m, d);
      peremeny.push({ stroka: 4, text: `двор ушёл на льготу к Ратшиной родне: ${glava}, ${DEREVNYA_NAMES[d.derevnya]}` });
    }
  } else if (nomer(m, "ratsha", "ves") >= 2) {
    iskhod = G.chelobitye;
    peremeny.push(povod(m, "svetlost", "raspolozhenie", -1, "челобитье Ратши на съезде", { srazu: true }));
  } else {
    peremeny.push({ stroka: 31, text: slavaHod(m, "slovo", -1, "марку всё равно отдадут") });
    if (nomer(m, "ratsha", "ves") > 0) peremeny.push(povod(m, "svetlost", "podozrenie", 1, "письмо Ратши без улики"));
  }
  const n = zapisat(m, {
    chto: { rod: "khod", sila: "ratsha", n: 0 }, text: `главный ход Ратши — ${iskhod}`, kto: { "Ратша": [st.lyudi.ratsha] }, reshal: { kto: "nikto" },
    vidimost: iskhod === G.nichego ? "skryto" : "na_vidu", metki: [METKA_KHOD, "ratsha", "glavnyy_khod_ratshi", iskhod], izmenilos: peremeny,
  });
  if (iskhod !== G.nichego) m.ritm.mesyats.vidimykh++;
  return n;
}
function schyotDvorov(m: Marka): Ref {
  const S = SCHYOT_DVOROV, peremeny: Peremena[] = [], lozh = m.tayny.find((t) => t.id === "lozh_v_otpiske"), ispravlena = m.sily.svetlost.svedeniya.some((s) => s.fakt === "дворы");
  const dvorov = zhilyeDvory(m).length;
  let iskhod: string = S.menshe;
  if (lozh) { iskhod = S.pripiska; peremeny.push(...vskrylos(m, [{ chto: "приписка дворов", vina: "lozh_v_otpiske" }], lozh.s ?? 1), povod(m, "svetlost", "podozrenie", 1, "приписка", { do_: stupeni("svetlost", "podozrenie").at(-1)! })); }
  else if (dvorov >= B.marka.dvoryTsel) { iskhod = S.bolshe; peremeny.push(povod(m, "svetlost", "raspolozhenie", 1, "дворов больше, чем в книге")); }
  else if (ispravlena) { iskhod = S.skhoditsya; peremeny.push(povod(m, "svetlost", "podozrenie", -1, "книга сходится")); }
  return zapisat(m, {
    chto: { rod: "bez_kartochki", vid: VID_OPORA }, text: `счёт дворов на месте: подьячий палаты ходит по деревням — ${iskhod}; дворов — ${dvorov}`, kto: { "подьячий": [m.sily.svetlost.lyudi.podyachiy] },
    reshal: { kto: "nikto" }, vidimost: "na_vidu", metki: ["счёт дворов", iskhod], izmenilos: peremeny,
  });
}
function tryokhletye(m: Marka, rng: Rng): Ref {
  const T = TRYOKHLETYE, st = m.sily.svetlost, prezhniy = st.lyudi.voevoda, peremeny: Peremena[] = [];
  let iskhod: string = T.ostalsya;
  if (!rng.chance(B.marka.voevodaOstalsya)) {
    const c = coreDef("voevoda"), r = rng.fork("новый"), ratshin = nomer(m, "ratsha", "ves") >= 2;
    iskhod = ratshin ? T.ratshin : T.novyy;
    ubyl(m, prezhniy, "ushyol");
    const p = zavesti(genSeychas(m), { vozrast: r.int(c.vozrast[0], c.vozrast[1]), gde: c.gde, origin: c.origin, krug: "vidnye", imya: c.name, sluzhba: c.name });
    p.sila = "svetlost"; p.rep = "voevoda"; st.lyudi.voevoda = p.id;
    razvernut(m, p.id);
    peremeny.push({ stroka: 15, text: "новый воевода: памяти о Сенешале у него нет — подход искать заново" });
    if (ratshin) peremeny.push(povod(m, "svetlost", "raspolozhenie", -1, "новый воевода — из своих Ратши: отзыв в палату строже"));
  }
  return zapisat(m, {
    chto: { rod: "bez_kartochki", vid: VID_OPORA }, text: `новое трёхлетье воеводы: грамоту читают в ставке — ${iskhod}`, kto: { "воевода": [st.lyudi.voevoda] }, reshal: { kto: "nikto" },
    vidimost: "na_vidu", gde: "stavka", metki: ["трёхлетье воеводы", iskhod], izmenilos: peremeny,
  });
}
const OPORA: Record<string, (m: Marka, rng: Rng) => Ref> = {
  prigovor_goda: (m) => prigovorGoda(m), glavnyy_khod_ratshi: glavnyyKhod, schyot_dvorov_na_meste: (m) => schyotDvorov(m), novoe_tryokhletye_voevody: tryokhletye,
};

// ---------- молва о решениях Сенешаля (ответ автора на вопрос И37б, 3; svyazi.md, 13.5 и 42) ----------
// Как решение видит деревня: к добру — кому-то помог, дал, двор сел; к худу — обидел, отказал, двор ушёл. Не о людях — без знака.
// В счёт идут люди деревень и сами деревни: обида писаря или десятника — дело замка, деревня её не помнит.
export function znakResheniya(m: Marka, roli: Record<string, PersonId[]>, o: CardOutcome): 1 | -1 | 0 {
  let v = (o.dostatok?.v ?? 0) + Math.sign(o.dvory ?? 0) + (o.slava?.v ?? 0) - (o.zdorovye ? 1 : 0);
  for (const r of o.otnosheniya ?? []) {
    const lyudi = ktoIz(m, r.kto, { roli }), gruppa = GROUP_SIDES[r.kto];
    const derevnya = lyudi.length ? lyudi.some((id) => { const dom = domOf(m, id); return dom === "nizhnyaya" || dom === "verkhnyaya"; })
      : gruppa === "svoya" || (Array.isArray(gruppa) && gruppa.some((s) => s === "nizhnyaya" || s === "verkhnyaya"));
    if (derevnya) v += r.v;
  }
  return v > 0 ? 1 : v < 0 ? -1 : 0;
}
// Что Сенешаль решил сам, идёт молвой — оттуда, где решено: на людях о решении говорят вернее, чем о решённом в замке. След — не для него: он это знает.
export function molvaOReshenii(m: Marka, ev: Pick<Sobytie, "card" | "roli" | "gde" | "glavnyy">, variant: number, s: Ref): Sled | undefined {
  const card = ev.card, v = card.variants[variant];
  if (BEZ_MOLVY(card) || !v) return undefined;
  const dom = ev.glavnyy ? domOf(m, ev.glavnyy) : undefined, mesto: DeckPlace = ev.gde && ev.gde in m.mesta ? (ev.gde as DeckPlace) : dom ?? "zamok", naLyudyakh = mesto !== "zamok";
  if (!naLyudyakh && !new Rng(`${m.semya}/молва о решении/${s}`).chance(B.marka.molvaResheniyaVZamke)) return undefined;
  const text = `${MOLVA_RESHENIE}: «${card.name}» — «${sTekstom(m, v.text, ev.roli)}»`;
  const sled = polozhit(m, {
    zapis: s, kanal: "molva", yasnost: naLyudyakh ? "yasno" : "zametno", text, istochnik: "reshenie", mesto, lyudi: [...new Set(Object.values(ev.roli).flat())],
    ...(ev.glavnyy ? { o: ev.glavnyy } : {}),
  });
  if (!sled.pogas) sled.reshenie = { znak: znakResheniya(m, ev.roli, v.outcome), ...(RESHENIE_SUDA(card) ? { sud: true as const } : {}), uchli: [] };
  return sled;
}
const VNE: (DeckPlace | Outside)[] = ["stavka", "sosed"];
const yasnostSleda = (s: Sled): SvedClarity => (s.yasnost === "smutno" ? "smutno" : s.yasnost === "zametno" ? "zametno" : "yasno");
// Молва о решениях шагнула: куда дошла впервые, там её и читают. Деревня помнит добро или обиду; корчма судит, по правде ли здесь судят; в ставке и у соседей
// её слышит Ратша — о худом: там он ищет обиженных. Одна скрытая запись на стык — или ничего.
function molvaDoshla(m: Marka): Ref | null {
  const peremeny: Peremena[] = [], izZa: Ref[] = [];
  for (const s of m.sledy) {
    const r = s.reshenie;
    if (!r || s.pogas) continue;
    for (const gde of s.gde ?? (s.nositel.mesto ? [s.nositel.mesto] : [])) {
      const uzel = VNE.includes(gde) ? "vne" : gde;
      if (r.uchli.includes(uzel)) continue;
      r.uchli.push(uzel);
      if ((gde === "nizhnyaya" || gde === "verkhnyaya") && r.znak !== 0) {
        (m.pamyatDereven ??= []).push({ derevnya: gde, znak: r.znak, chto: s.text, s: s.zapis, kogda: { ...m.vremya } });
        peremeny.push({ stroka: 10, text: `${SIDE_NAMES[gde]} помнит ${r.znak > 0 ? "добро" : "обиду"}: ${s.text}` });
      }
      if (gde === "korchma" && r.sud && r.znak !== 0) peremeny.push({ stroka: 31, text: `${slavaHod(m, "pravda", r.znak)} — молва о суде Сенешаля: ${s.text}` });
      if (uzel === "vne") {
        if (r.znak < 0 && uznala(m, "ratsha", { fakt: s.text, rod: "reshenie", znak: -1, yasnost: yasnostSleda(s), otkuda: "drugie_sily", s: s.zapis, ...(s.o ? { o: s.o } : {}) })) {
          peremeny.push({ stroka: 15, text: `Ратша слышит от соседей: ${s.text}` });
        }
      }
      if (peremeny.length && s.zapis > 1 && !izZa.includes(s.zapis)) izZa.push(s.zapis);
    }
  }
  if (!peremeny.length) return null;
  return zapisat(m, {
    chto: { rod: "bez_kartochki", vid: VID_MOLVA }, text: "молва о решениях Сенешаля дошла", reshal: { kto: "nikto" }, vidimost: "skryto", izZa: izZa.slice(0, 3), metki: ["молва о решениях"],
    izmenilos: peremeny,
  });
}

// ---------- текст: строка записей Сенешаля и сводка дизайнеру ----------
// Силы «по последним вестям» (3.4): слово шкалы, откуда оно и когда. Шкала двигается и без вестей — слово может отставать.
// Строки печатаются в месяц, когда пришла свежая весть, и раз в год, по ледоходу, — чтобы записи не повторяли одно и то же из месяца в месяц.
export function silyVZapisyakh(m: Marka, god: number, mesyats: number): string[] {
  const nazad = (k: Kogda): number => (god - k.god) * GOD.length + (mesyats - k.mesyats), vesti = FORCES.flatMap((f) => f.scales.map((sc) => m.zapisi.sily[sc.id])).filter((z) => !!z);
  if (mesyats !== 1 && !vesti.some((z) => nazad(z.kogda) <= 0 && !!z.otkuda)) return [];
  const davnost = (k: Kogda): string => { const n = nazad(k); return n <= 0 ? "в этом месяце" : n === 1 ? "месяц назад" : `${n} мес. назад`; };
  return FORCES.map((f) => {
    const shkaly = f.scales.map((sc) => {
      const z = m.zapisi.sily[sc.id];
      return z ? `${sc.name} — «${z.stupen}» (${z.otkuda ? `${z.otkuda}, ${davnost(z.kogda)}` : "как было к началу испытания"})` : `${sc.name} — вестей нет`;
    });
    return `${SILA_V_ZAPISYAKH[f.id]}: ${shkaly.join("; ")}`;
  });
}
export function silyDizayneru(m: Marka, k: KhronikaMesyatsa): string[] {
  const out = ["", "СИЛЫ"], zaMes = zaMesyats(m, k.god, k.mesyats);
  for (const n of k.sily) { const z = zapis(m, n); out.push(`  ${z.text}`, ...z.izmenilos.map((x) => `    · ${x.text}`)); }
  for (const f of FORCES) {
    const st = m.sily[f.id];
    out.push(`  ${f.name}: ${f.scales.map((sc) => `${shkalaName(f.id, sc.id)} «${st.shkaly[sc.id]}»${st.schyot?.[sc.id] ? ` (счёт поводов ${st.schyot[sc.id]} из ${B.marka.silaPovodov})` : ""}`).join("; ")}`);
    const khody = zaMes.filter((z) => z.chto.rod === "khod" && z.chto.sila === f.id).map((z) => `зап. ${z.n}`);
    out.push(`    ходов за месяц: ${khody.join(", ") || "нет"}; агенты: ${st.agenty.filter((id) => zhiv(chelovek(m, id))).map((id) => ktoSlovo(m, id)).join(", ") || "нет"}`
      + `${st.vskrylos.length ? `; вскрылось и ждёт ответа: ${st.vskrylos.map((v) => v.chto).join(", ")}` : ""}`);
    const sved = st.svedeniya.filter((s) => !!s.otkuda);
    if (sved.length) out.push(`    сведения: ${sved.map((s) => `«${s.fakt}» (${yasnostSlovo(s.yasnost)}; ${SVED_PATHS.find((p) => p.id === s.otkuda)!.name}; ${s.vPuti ? "в пути" : "дошло"}${s.doneseno ? "; донесено в палату" : ""})`).join("; ")}`);
  }
  const molva = m.sledy.filter((s) => !!s.reshenie && !s.pogas);
  out.push(`  молва о решениях Сенешаля: идёт — ${molva.length}${molva.length ? `: ${molva.slice(-4).map((s) => `«${s.text}» (${s.reshenie!.znak > 0 ? "к добру" : s.reshenie!.znak < 0 ? "к худу" : "без знака"}; дошла: ${s.reshenie!.uchli.join(", ") || "никуда"})`).join("; ")}` : ""}`);
  const pam = m.pamyatDereven ?? [];
  out.push(`  память деревень: ${DEREVNI.map((d) => `${SIDE_NAMES[d]} — добра ${pam.filter((x) => x.derevnya === d && x.znak > 0).length}, обид ${pam.filter((x) => x.derevnya === d && x.znak < 0).length}`).join("; ")}`);
  if (m.prigovory?.length) out.push(`  приговоры: ${m.prigovory.map((p) => `год ${p.god} — «${p.slovo}»`).join("; ")}`);
  return out;
}
// Проверка данных хода: у каждого скрытого хода силы есть строка «что делает».
export const nemyeKhody = (): string[] => FORCES.flatMap((f) => f.moves).filter((mv) => !cardById(mv.id).variants.length).map((mv) => mv.id);
export const estDelo = (id: string): boolean => !!DELAET[id] && !!NEMYE[id];
