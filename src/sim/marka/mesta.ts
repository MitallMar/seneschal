// Места и работы (задача И37г1; замысел — docs/design/svyazi.md, разделы 39.4 и 40; srez.md, раздел 29): что место просит и получило ли, недосмотр и беда,
// руки, занятые до срока, очередь работ и её ход. Вверх ступень идёт только работой; вниз — недосмотром к концу поры и бедой сразу.
// Работа встаёт в очередь тремя путями: Сенешаль велел (исход карточки), ведущий сам в своём праве, жетон со сроком. Руки считает движок, игрок их не раскладывает.
import type { DeckPlace } from "../../data/deck";
import { DECK_PLACES } from "../../data/deck";
import { GOD, STRADA, type Pora } from "../../data/marka/calendar";
import { DEREVNI, type Derevnya } from "../../data/marka/people";
import {
  BLIZHNYAYA_DEREVNYA, MESTA_ISPYTANIYA, PLACE_DEFS, PLACE_STEPS, WORKS, placeDef, workDef, type PlaceNeed, type WorkDef, type WorkHands, type WorkSource,
} from "../../data/marka/places";
import { BEDY_POGODY } from "../../data/marka/potoki";
import { RABOTA_SLOVA, RUKI_DO, RUKI_KTO, type RukiSkolko } from "../../data/marka/iskhody";
import type { PravoId } from "../../data/marka/ramka";
import { STATE_WORDS } from "../../data/conditions";
import { BALANCE as B } from "../balance";
import { Rng } from "../rng";
import { clamp, round1 } from "../util";
import {
  DEKAD, OTREZKOV, chelovek, cherezDekad, cherezMesyatsev, schyotKogda, seat, seatOf, zdes, type Kogda, type Marka, type PersonId, type Rabota, type Ref, type Ukrytie,
} from "./state";
import { byloRanshe, zapisat } from "./journal";
import { VID_STYK } from "./cast";
import { estZhrets, poDokladu, poraSeychas, rukiDerevni, rukiZamka, zhetonLezhit } from "./derive";
import { osveshcheno, pocherk, vedushchiy } from "./dokhod";
import { prismotr } from "./ask";
import { sledMesta } from "./sledy";
import { UDAR_PO_ISPYTANIYU } from "./znanie";
import { pogodaSeychas } from "./mir";
import { ktoSlovo } from "./events";
import { slavaHod } from "./storony";
import { SLAVA_POVODY } from "../../data/marka/davleniya";

type Peremena = { stroka: number; text: string };
export const RABOTA_TYN = "tyn_derevni";
// Тын деревне нужен: укрытия нет или тын подгнил (43.2). Стоит и цел — работу не велят.
export const tynNuzhen = (m: Marka, d: Derevnya): boolean => m.kromka.ukrytie[d] === "net" || !!m.kromka.tynGniyot?.includes(d);
export const METKA_V_OBKHOD = "в обход", VID_RABOTA = "rabota", VID_NEDOSMOTR = "nedosmotr", VID_BEDA = "beda", NEDOSTAYOT_ZHALOVANYE = "жалованье";
const mestoName = (id: DeckPlace): string => DECK_PLACES.find((p) => p.id === id)!.name;
const derevnyaName = (d: Derevnya): string => (d === "nizhnyaya" ? "нижняя деревня" : "верхняя деревня");
const etoDerevnya = (id: string): id is Derevnya => (DEREVNI as string[]).includes(id);
const posledniyMesyatsPory = (m: Marka): boolean => m.vremya.mesyats === GOD.lastIndexOf(poraSeychas(m)) + 1;

// ---------- ступень места ----------
// На шаг вверх или вниз, со следом «место»: ступень видна сразу (13.6, источник 5). null — двигаться некуда.
export function sdvinutStupen(m: Marka, id: DeckPlace, v: 1 | -1, s: Ref): string | null {
  const i = PLACE_STEPS.findIndex((x) => x.id === m.mesta[id].stupen), j = clamp(i + v, 0, PLACE_STEPS.length - 1);
  if (j === i) return null;
  m.mesta[id].stupen = PLACE_STEPS[j].id;
  sledMesta(m, id, `${mestoName(id)}: ${PLACE_STEPS[j].name}`, s);
  return `место «${mestoName(id)}» — ${PLACE_STEPS[j].name}`;
}

// ---------- руки заняты до срока (поле исхода «руки»; 40.4) ----------
const RUK: Record<RukiSkolko, "rukiNemnogo" | "rukiDesyatok" | "rukiDerevnya"> = { nemnogo: "rukiNemnogo", desyatok: "rukiDesyatok", derevnya: "rukiDerevnya" };
// Начало ближайшей такой поры — строго после нынешнего месяца.
function nachaloPory(m: Marka, pora: Pora): Kogda {
  let k = cherezMesyatsev({ ...m.vremya, dekada: 1, otrezok: 1 }, 1);
  while (GOD[k.mesyats - 1] !== pora) k = cherezMesyatsev(k, 1);
  return k;
}
// Чьи руки и на сколько — по таблицам слов исхода; слово не о руках (писарь, мерин) остаётся строкой журнала. Руки деревни — той, где событие.
export function zanyatRuki(m: Marka, o: { kto: string; do?: string }, derevnya: Derevnya | undefined, s: Ref): Peremena {
  const kto = RUKI_KTO[o.kto], slovami = `руки заняты: ${o.kto}${o.do ? ` — ${o.do}` : ""}`, srok = o.do ? RUKI_DO[o.do] : undefined;
  if (!kto) return { stroka: 4, text: slovami };
  if (srok?.otrezok) return { stroka: 4, text: `${slovami}: вернутся раньше, чем их хватятся` };
  const do_ = srok?.pora ? nachaloPory(m, srok.pora) : cherezDekad(m.vremya, srok?.dekad ?? B.marka.rukiBezSrokaDekad);
  const chyi = kto.chyi === "derevnya" ? derevnya ?? [...DEREVNI].sort((a, b) => rukiDerevni(m, b).svobodnykh - rukiDerevni(m, a).svobodnykh)[0] : kto.chyi;
  const skolko = B.marka[RUK[kto.skolko]];
  (m.rukiZanyaty ??= []).push({ chyi, skolko, chto: o.kto, do: do_, s });
  const uKogo = etoDerevnya(chyi) ? `; ${derevnyaName(chyi)} — «${STATE_WORDS.ruki[rukiDerevni(m, chyi).slovo]}»` : "";
  return { stroka: 4, text: `${slovami}: рук — ${skolko}${uKogo}` };
}

const PORA_K: Record<Pora, string> = { ledokhod: "к ледоходу", sev: "к севу", mezhen: "к меженю", zhatva: "к жатве", torg: "к торгу", sanny_put: "к санному пути", zima: "к зиме" };
// ---------- очередь работ (40.3) ----------
const RUKI_RABOT: Record<WorkHands, ["rukiMaloOt" | "rukiSredneOt" | "rukiMnogoOt", "rukiMaloDo" | "rukiSredneDo" | "rukiMnogoDo"]> = {
  malo: ["rukiMaloOt", "rukiMaloDo"], sredne: ["rukiSredneOt", "rukiSredneDo"], mnogo: ["rukiMnogoOt", "rukiMnogoDo"],
};
// Где работа стоит: у работы деревни — в той деревне, для которой её поставили.
export const mestoRaboty = (def: WorkDef, derevnya?: Derevnya): DeckPlace => (etoDerevnya(def.mesto) && derevnya ? derevnya : def.mesto);
// Чьими руками: замок — челядью (без деревни); деревня — своими; остальные места — руками деревни ведущего или ближней деревни.
function chyiRuki(m: Marka, mesto: DeckPlace, derevnya?: Derevnya): Derevnya | undefined {
  if (derevnya) return derevnya;
  if (mesto === "zamok") return undefined;
  if (etoDerevnya(mesto)) return mesto;
  const kto = vedushchiy(m, mesto), poVedushchemu = kto ? seatOf(m, kto)?.derevnya ?? (etoDerevnya(chelovek(m, kto).gde) ? (chelovek(m, kto).gde as Derevnya) : undefined) : undefined;
  return BLIZHNYAYA_DEREVNYA[mesto] ?? poVedushchemu ?? [...DEREVNI].sort((a, b) => rukiDerevni(m, b).vsego - rukiDerevni(m, a).vsego)[0];
}
export const vOcheredi = (m: Marka, id: string, mesto?: DeckPlace): { mesto: DeckPlace; r: Rabota } | undefined => {
  for (const x of Object.keys(m.mesta) as DeckPlace[]) {
    const r = (!mesto || x === mesto) && m.mesta[x].raboty.find((y) => y.id === id);
    if (r) return { mesto: x, r };
  }
  return undefined;
};
// Смета (И37г1ж): цена работы в серебре известна до веления — тянется по семени партии, работе и тому, в который раз её делают; потом не меняется.
// «Трата» или «большая трата» — в их границах. Работа серебра не просит — ноль.
export function smeta(m: Marka, id: string): number {
  const def = workDef(id), M = B.marka;
  if (!def.tsena.serebro) return 0;
  const raz = byloRanshe(m, { metka: "сделана" }).filter((z) => z.metki.includes(id)).length, rng = new Rng(`${m.semya}/работа/${id}/смета/${raz}`);
  return def.tsena.serebro <= -2 ? rng.int(M.bolshayaTrataOt, M.bolshayaTrataDo) : rng.int(M.trataOt, M.trataDo);
}
// Поставить работу в очередь места. Сколько она стоит рук, тянется раз — по семени партии, работе и записи, где её велели. dolya — какая часть уже сделана.
// Та же работа на том же месте второй раз не встаёт: возвращается прежняя.
export function postavitRabotu(m: Marka, id: string, kak: { velel: Ref; derevnya?: Derevnya; zheton?: number; kto?: PersonId; dolya?: number }): { mesto: DeckPlace; r: Rabota; novaya: boolean } {
  const def = workDef(id), mesto = mestoRaboty(def, kak.derevnya), est = vOcheredi(m, id, mesto);
  if (est) { if (kak.dolya) est.r.sdelano = Math.max(est.r.sdelano, round1(est.r.nado * kak.dolya)); return { ...est, novaya: false }; }
  const [ot, do_] = RUKI_RABOT[def.tsena.ruki], nado = new Rng(`${m.semya}/работа/${id}/${kak.velel}`).int(B.marka[ot], Math.max(B.marka[ot], B.marka[do_]));
  // работа в несколько рук (острог) своей деревни не называет: руки берутся у всех названных
  const derevnya = def.ruki ? undefined : chyiRuki(m, mesto, kak.derevnya);
  const r: Rabota = {
    id, velel: kak.velel, sdelano: kak.dolya ? round1(nado * kak.dolya) : 0, nado, ...(def.tsena.serebro ? { smeta: smeta(m, id) } : {}), ...(derevnya ? { derevnya } : {}),
    ...(kak.zheton ? { zheton: kak.zheton } : {}), ...(kak.kto ? { kto: kak.kto } : {}),
  };
  m.mesta[mesto].raboty.push(r);
  return { mesto, r, novaya: true };
}
// Укрытие деревни растёт работами (43.2): тын — от «нет» до «тын»; ямы — от «тын» до «тын и ямы». Ямы без тына стоят на месте и ждут его.
function ukrytieRabotoy(m: Marka, def: WorkDef, derevnya: Derevnya): Ukrytie | null {
  const seychas = m.kromka.ukrytie[derevnya], yamy = m.mesta.kromka.novoe.includes("ямы");
  if (def.id === "tyn_derevni" && seychas === "net") return yamy ? "tyn_i_yamy" : "tyn";
  if (def.id === "yamy_na_tropakh" && seychas === "tyn") return "tyn_i_yamy";
  return null;
}
const UKRYTIE_SLOVA: Record<Ukrytie, string> = { net: "нет", tyn: "тын", tyn_i_yamy: "тын и ямы", ostrog: "острог или храм-убежище" };
// Работа сделана: место получает то, что она даёт, — ступень, укрытие деревни, новое на месте. bez — что уже дал сам исход карточки: второй раз не даётся.
// Работа уходит из очереди; след «место» — «ямы на тропах вырыты», «дым над новым срубом».
export function rabotaSdelana(m: Marka, mesto: DeckPlace, r: Rabota, s: Ref, bez: { stupen?: boolean; ukrytie?: boolean } = {}): Peremena[] {
  const def = workDef(r.id), x = m.mesta[mesto], out: Peremena[] = [];
  x.raboty = x.raboty.filter((y) => y !== r);
  if (def.dayot.novoe && !x.novoe.includes(def.dayot.novoe)) x.novoe.push(def.dayot.novoe);
  if (def.dayot.novoeMesto && !x.novoe.includes(def.dayot.novoeMesto)) x.novoe.push(def.dayot.novoeMesto);
  // что работа просила на месте прежде, ушло в дело: лес — в стену
  if (def.nuzhno) x.novoe = x.novoe.filter((y) => y !== def.nuzhno);
  // работа, что держит место (починка тына, лодка и канат), возвращает его к «исправно»: выше она не поднимает
  const nizheIspravno = PLACE_STEPS.findIndex((p) => p.id === x.stupen) < PLACE_STEPS.findIndex((p) => p.id === "ispravno");
  if (def.dayot.stupenK && !bez.stupen) {
    // ступень придёт позже — к началу поры через marka.rabotaPrizhivyotsyaLet лет: пчёлы сядут не сразу
    const mesyats = GOD.indexOf(def.dayot.stupenK) + 1, god = Math.max(m.vremya.god + B.marka.rabotaPrizhivyotsyaLet, m.vremya.god + (mesyats > m.vremya.mesyats ? 0 : 1));
    const k: Kogda = { god, mesyats, dekada: 1, otrezok: 1 };
    x.zhdyot = { rabota: def.id, kogda: k, s };
    out.push({ stroka: 3, text: `место «${mestoName(mesto)}» поднимется позже — ${PORA_K[def.dayot.stupenK]}, год ${k.god}` });
  } else if ((def.dayot.stupen || (def.dayot.derzhit && nizheIspravno)) && !bez.stupen) { const t = sdvinutStupen(m, mesto, 1, s); if (t) out.push({ stroka: 3, text: t }); }
  const derevnya = r.derevnya ?? (etoDerevnya(mesto) ? mesto : undefined), ukrytie = derevnya && def.dayot.ukrytie && def.dayot.ukrytie !== "zamok" && !bez.ukrytie ? ukrytieRabotoy(m, def, derevnya) : null;
  if (derevnya && ukrytie) { m.kromka.ukrytie[derevnya] = ukrytie; out.push({ stroka: 17, text: `укрытие, ${derevnyaName(derevnya)}: ${UKRYTIE_SLOVA[ukrytie]}` }); }
  // тын поставлен или починен (43.2; И37г2): подгнившим он больше не числится; новый тын — слава «здесь от зверя прячут» (42)
  if (derevnya && def.id === RABOTA_TYN) {
    const gnil = !!m.kromka.tynGniyot?.includes(derevnya);
    if (gnil) { m.kromka.tynGniyot = m.kromka.tynGniyot!.filter((x) => x !== derevnya); if (!m.kromka.tynGniyot.length) delete m.kromka.tynGniyot; out.push({ stroka: 17, text: `тын у деревни починен: ${derevnyaName(derevnya)}` }); }
    if (ukrytie) out.push({ stroka: 31, text: slavaHod(m, SLAVA_POVODY.tyn.storona, SLAVA_POVODY.tyn.v, SLAVA_POVODY.tyn.slovo) });
  }
  sledMesta(m, mesto, def.sled?.sdelana ?? `${def.name}: работа сделана`, s);
  return [{ stroka: 3, text: `работа «${def.name}» сделана — ${mestoName(mesto)}` }, ...out];
}
// Поле исхода «работа»: слово исхода — работа из списка. Сделана — место получает своё; наполовину и не сделана — работа встаёт в очередь места и ждёт рук.
// Слово не о работе места («дело сферы», «книги набело») остаётся строкой журнала. est — что исход карточки уже называет сам: ступень места, укрытие.
// posle: "smotr" — работа ждёт смотра (И37ж): в очередь встаёт, а руки возьмёт, когда жетон «люди к смотру» уйдёт с дорожки; новое слово о той же работе ожидание снимает.
type RabotaIskhoda = { chto: string; sdelana: "da" | "net" | "napolovinu"; posle?: "smotr" };
export function rabotaIskhoda(m: Marka, o: RabotaIskhoda, derevnya: Derevnya | undefined, est: { stupen?: boolean; ukrytie?: boolean }, s: Ref): Peremena[] {
  const id = RABOTA_SLOVA[o.chto], slovo = o.sdelana === "da" ? "сделана" : o.sdelana === "net" ? "не сделана" : "наполовину";
  if (!id) return [{ stroka: 3, text: `работа «${o.chto}»: ${slovo}` }];
  const def = workDef(id), polovina = 1 / 2;
  if (o.sdelana === "da") {
    const mesto = mestoRaboty(def, derevnya), r = vOcheredi(m, id, mesto)?.r ?? { id, velel: s, sdelano: 0, nado: 0, ...(derevnya ? { derevnya } : {}) };
    return rabotaSdelana(m, mesto, r, s, est);
  }
  const x = postavitRabotu(m, id, { velel: s, ...(derevnya ? { derevnya } : {}), ...(o.sdelana === "napolovinu" ? { dolya: polovina } : {}) });
  if (o.posle === "smotr" && smotrVperedi(m)) x.r.posleSmotra = true; else delete x.r.posleSmotra;
  const zhdyot = x.r.posleSmotra ? "; начнут после смотра" : "";
  return [{ stroka: 3, text: `работа «${def.name}»: ${slovo} — в очереди места «${mestoName(x.mesto)}», сделано ${String(x.r.sdelano).replace(".", ",")} из ${x.r.nado} человеко-декад${zhdyot}` }];
}
// Смотр ещё впереди: жетон «люди к смотру» лежит на дорожке.
const smotrVperedi = (m: Marka): boolean => m.zhetony.some((z) => z.vid === "lyudi_k_smotru" && zhetonLezhit(z));
// Жетон со сроком ставит работу (40.3, путь 3): «тын к лету», «ямы до снега» — по имени жетона; вид жетона называет работа в списке работ.
export function rabotaZhetona(m: Marka, vid: string, name: string, zheton: number, derevnya: Derevnya | undefined, s: Ref): Peremena | null {
  const raboty = WORKS.filter((w) => w.zheton === vid), def = raboty.find((w) => name.toLowerCase().includes(w.name.split(" ")[0])) ?? (raboty.length === 1 ? raboty[0] : undefined);
  if (!def) return null;
  const x = postavitRabotu(m, def.id, { velel: s, zheton, ...(derevnya ? { derevnya } : {}) });
  return x.novaya ? { stroka: 3, text: `жетон ставит работу «${def.name}» — в очередь места «${mestoName(x.mesto)}»` } : null;
}

// ---------- стык декад: ход работ ----------
// Работа в несколько рук (острог; И37г1з): руки берут у названных поровну, по одной по кругу, — пока у кого-то есть свободные и не набрано marka.rabotaRukDo.
function rukiPorovnu(m: Marka, kto: WorkSource[]): Partial<Record<WorkSource, number>> {
  const svobodno = kto.map((x) => (x === "chelyad" ? rukiZamka(m) : rukiDerevni(m, x).svobodnykh)), po: Partial<Record<WorkSource, number>> = {};
  for (let vsego = 0, vzyali = true; vzyali && vsego < B.marka.rabotaRukDo;) {
    vzyali = false;
    for (let i = 0; i < kto.length && vsego < B.marka.rabotaRukDo; i++) if (svobodno[i] > 0) { svobodno[i]--; po[kto[i]] = (po[kto[i]] ?? 0) + 1; vsego++; vzyali = true; }
  }
  return po;
}
// Работа в сезоне: названные поры; без них — любой месяц вне страды.
const vSezone = (def: WorkDef, pora: Pora): boolean => (def.sezon.length ? (def.sezon as string[]).includes(pora) : !STRADA.includes(pora));
export const estMaster = (m: Marka, master: string): boolean => (master === "жрец" ? estZhrets(m) : zdes(m).some((p) => p.sluzhba === master));
// Работа очереди каждого места берёт руки: деревни — её свободные, замка — челядь. Освещённое место работает быстрее; ведущий без огонька — медленнее.
// Серебро за работу уходит разом, когда она начата; нет серебра, рук, мастера или не сезон — работа стоит, и причина пишется раз.
export function stykRabot(m: Marka): Ref[] {
  const out: Ref[] = [], M = B.marka, pora = poraSeychas(m), seychas = schyotKogda(m.vremya);
  if (m.rukiZanyaty) { m.rukiZanyaty = m.rukiZanyaty.filter((r) => schyotKogda(r.do) > seychas); if (!m.rukiZanyaty.length) delete m.rukiZanyaty; }
  const zapisRaboty = (mesto: DeckPlace, r: Rabota, text: string, metki: string[] = []): Ref => zapisat(m, {
    chto: { rod: "bez_kartochki", vid: VID_RABOTA }, text, reshal: { kto: "nikto" }, vidimost: "na_vidu", gde: mesto, izZa: r.velel > 1 ? [r.velel] : [], metki: ["работа", r.id, ...metki],
  });
  for (const x of Object.values(m.mesta)) for (const r of x.raboty) { delete r.ruk; delete r.rukPo; }
  // ступень, что ждала своего срока: пчёлы сели — борти поднимаются
  for (const mesto of PLACE_DEFS.map((p) => p.id)) {
    const zh = m.mesta[mesto].zhdyot;
    if (!zh || schyotKogda(zh.kogda) > seychas) continue;
    delete m.mesta[mesto].zhdyot;
    const def = workDef(zh.rabota), n = zapisat(m, {
      chto: { rod: "bez_kartochki", vid: VID_RABOTA }, text: `${def.name} (${mestoName(mesto)}): прижилось`, reshal: { kto: "nikto" }, vidimost: "na_vidu", gde: mesto,
      izZa: zh.s > 1 ? [zh.s] : [], metki: ["работа", zh.rabota, "прижилось"],
    }), vyshe = !!def.dayot.tolkoPochinka && PLACE_STEPS.findIndex((p) => p.id === m.mesta[mesto].stupen) >= PLACE_STEPS.findIndex((p) => p.id === "ispravno");
    const t = vyshe ? null : sdvinutStupen(m, mesto, 1, n);
    if (t) m.zhurnal.at(-1)!.izmenilos.push({ stroka: 3, text: t });
    out.push(n);
  }
  // На месте идёт одна работа разом. Первая работа очереди её не держит (И37г1е): стоит — не сезон, нет мастера, серебра или рук, — руки берёт следующая,
  // что может идти. Причина «стоит» пишется у каждой, что ждёт впереди идущей, — раз, пока причина та же.
  for (const mesto of PLACE_DEFS.map((p) => p.id)) {
    for (const r of [...m.mesta[mesto].raboty]) {
      const def = workDef(r.id), stoit = (prichina: string) => { if (r.stoit !== prichina) { r.stoit = prichina; out.push(zapisRaboty(mesto, r, `работа стоит: ${def.name} (${mestoName(mesto)}) — ${prichina}`)); } };
      if (r.posleSmotra && smotrVperedi(m)) { stoit("ждёт смотра"); continue; }
      delete r.posleSmotra;
      if (!vSezone(def, pora)) { stoit("не сезон"); continue; }
      if (def.tsena.master && !estMaster(m, def.tsena.master)) { stoit(`нет мастера: ${def.tsena.master}`); continue; }
      if (def.nuzhno && !m.mesta[mesto].novoe.includes(def.nuzhno)) { stoit(`нет: ${def.nuzhno}`); continue; }
      const po = def.ruki ? rukiPorovnu(m, def.ruki) : undefined;
      const ruk = po ? Object.values(po).reduce((a, n) => a + n, 0) : Math.min(M.rabotaRukDo, r.derevnya ? rukiDerevni(m, r.derevnya).svobodnykh : rukiZamka(m));
      if (ruk <= 0) { stoit("нет рук"); continue; }
      let trata = 0;
      if (def.tsena.serebro && !r.oplacheno) {
        // по смете; что Сенешаль доплатил из своего на веху, казна не платит
        trata = Math.max(0, (r.smeta ?? smeta(m, r.id)) - (r.izSvoego ?? 0));
        if (poDokladu(m, "serebro") < trata) { stoit("нет серебра"); continue; }
        m.khozyaystvo.serebro -= trata; r.oplacheno = true;
      }
      delete r.stoit;
      const kto = vedushchiy(m, mesto, r.derevnya), khod = ruk * (osveshcheno(m, mesto) ? M.rabotaOsveshcheno : 1) * (pocherk(m, kto, mesto).kak === "bez_ogonka" ? M.rabotaBez : 1);
      r.ruk = ruk; r.sdelano = round1(r.sdelano + khod);
      if (po) r.rukPo = po;
      if (!r.nachata) {
        r.nachata = true;
        // «в обход» — работа пошла, пока стоявшая в очереди раньше ждёт своего
        const n = zapisRaboty(mesto, r, `работа начата: ${def.name} (${mestoName(mesto)}) — рук ${ruk}`, m.mesta[mesto].raboty[0] !== r ? [METKA_V_OBKHOD] : []);
        if (trata) m.zhurnal.at(-1)!.izmenilos.push({ stroka: 26, text: `серебро: на работу ${trata} мон.` });
        sledMesta(m, mesto, def.sled?.nachata ?? `${def.name}: работа начата`, n);
        out.push(n);
      }
      if (r.sdelano >= r.nado) {
        const n = zapisRaboty(mesto, r, `работа сделана: ${def.name} (${mestoName(mesto)})`, ["сделана"]);
        m.zhurnal.at(-1)!.izmenilos.push(...rabotaSdelana(m, mesto, r, n));
        out.push(n);
      }
      break;
    }
  }
  return out;
}

// ---------- конец месяца: что место просит, недосмотр, беда, ведущий сам (39.4, 40.3) ----------
// Получило ли место то, что просит: проверяется только просьба с мерой (PlaceNeed); остальное закрывают работы и карточки.
function nePoluchilo(m: Marka, id: DeckPlace, mera: PlaceNeed): boolean {
  switch (mera) {
    case "ruki": return DEREVNI.some((d) => rukiDerevni(m, d).nekhvatka > 0);
    case "drova": return m.mesta.delyanka.stupen === "brosheno" || DEREVNI.some((d) => rukiDerevni(m, d).nekhvatka > 0);
    case "zhrets": return !estZhrets(m);
    case "prismotr": return !prismotr(m, id);
    case "ukrytie": return etoDerevnya(id) && m.kromka.ukrytie[id] === "net";
    default: return m.mesta[id].nedostayot.includes(NEDOSTAYOT_ZHALOVANYE);   // жалованье: выплачено ли, знает запись хозяйства месяца
  }
}
// Нужды мест на конец месяца. Просьба своего сезона (руки в страду, дрова зимой), раз не получена, держится до конца поры: к её концу место может опуститься —
// вернее у ведущего без огонька. Пашня без рук в сев — счёт урожая вниз: полоса не сеяна. Постоянная просьба (жрец, присмотр, укрытие) ступень не роняет:
// она снижает отдачу и видна советнику; уронить место может беда.
function nuzhdyMest(m: Marka, rng: Rng): Ref[] {
  const out: Ref[] = [], M = B.marka, pora = poraSeychas(m), konets = posledniyMesyatsPory(m);
  for (const def of PLACE_DEFS) {
    const x = m.mesta[def.id], sezonnye = def.prosit.filter((p) => p.mera && p.kogda), vSezone = sezonnye.filter((p) => (p.kogda as string[]).includes(pora));
    const postoyannye = def.prosit.filter((p) => p.mera && !p.kogda && nePoluchilo(m, def.id, p.mera)).map((p) => p.chto);
    const prezhnie = x.nedostayot.filter((chto) => vSezone.some((p) => p.chto === chto)), novye = vSezone.filter((p) => !prezhnie.includes(p.chto) && nePoluchilo(m, def.id, p.mera!)).map((p) => p.chto);
    x.nedostayot = [...postoyannye, ...prezhnie, ...novye];
    const kto = vedushchiy(m, def.id);
    for (const chto of novye) {
      const n = zapisat(m, {
        chto: { rod: "bez_kartochki", vid: VID_NEDOSMOTR }, text: `${mestoName(def.id)}: не получило, что просит, — ${chto}`, reshal: { kto: "nikto" }, vidimost: "na_vidu", gde: def.id,
        metki: ["недосмотр"], izmenilos: [{ stroka: 3, text: `место «${mestoName(def.id)}» не получило: ${chto}` }],
      });
      sledMesta(m, def.id, `${mestoName(def.id)}: ${chto} — не дали`, n);
      out.push(n);
    }
    const sezonNeDan = [...prezhnie, ...novye];
    if (!konets || !sezonNeDan.length) continue;
    // конец поры: счёт урожая, шанс ступени вниз; сезонная просьба снята — новая пора спросит своё
    if (def.id === "pashnya" && pora === "sev") m.mir.schyotUrozhaya = (m.mir.schyotUrozhaya ?? 0) - 1;
    const kak = pocherk(m, kto, def.id).kak, shans = M.nedosmotrVniz * (kak === "bez_ogonka" ? M.nedosmotrBez : kak === "s_ogonkom" ? M.nedosmotrSOgonkom : 1);
    x.nedostayot = postoyannye;
    if (x.stupen === "brosheno" || !rng.fork(`недосмотр/${def.id}`).chance(shans)) continue;
    const n = zapisat(m, {
      chto: { rod: "bez_kartochki", vid: VID_NEDOSMOTR }, text: `недосмотр: ${mestoName(def.id)} — в свой сезон не получило (${sezonNeDan.join(", ")}), место опускается`, reshal: { kto: "nikto" },
      vidimost: "na_vidu", gde: def.id, ...(kto ? { kto: { "ведущий": [kto] } } : {}), metki: ["недосмотр", ...(MESTA_ISPYTANIYA.includes(def.id) ? [UDAR_PO_ISPYTANIYU] : [])],
    }), t = sdvinutStupen(m, def.id, -1, n);
    if (t) m.zhurnal.at(-1)!.izmenilos.push({ stroka: 3, text: t });
    out.push(n);
  }
  return out;
}
// Беда погоды: погода месяца будит угрозу мест — разлив, вода, пожар. Сработала — место на ступень вниз сразу; крепкое бьёт реже. Не больше одной беды в месяц.
// Бьёт только по месту, которое есть чем поднять: у него в списке работ есть работа на ступень или та, что держит место (вверх — только работой).
const estChemPodnyat = (id: DeckPlace): boolean => WORKS.some((w) => w.mesto === id && (!!w.dayot.stupen || !!w.dayot.derzhit));
function bedaPogody(m: Marka, rng: Rng): Ref[] {
  const M = B.marka, pogoda = pogodaSeychas(m);
  for (const ugroza of pogoda?.ugrozy ?? []) {
    for (const def of PLACE_DEFS.filter((p) => p.ugroza.includes(ugroza) && estChemPodnyat(p.id))) {
      const x = m.mesta[def.id], slovo = BEDY_POGODY[ugroza];
      if (!slovo || x.stupen === "brosheno") continue;
      const shans = M.bedaShans * (x.stupen === "krepko" ? M.bedaKrepko : x.stupen === "zapushcheno" ? M.bedaZapushcheno : 1);
      if (!rng.fork(`беда/${ugroza}/${def.id}`).chance(shans)) continue;
      const n = zapisat(m, {
        chto: { rod: "bez_kartochki", vid: VID_BEDA }, text: `беда: ${slovo} — ${mestoName(def.id)} (${pogoda!.text})`, reshal: { kto: "nikto" }, vidimost: "na_vidu", gde: def.id,
        metki: ["беда", slovo, ...(MESTA_ISPYTANIYA.includes(def.id) ? [UDAR_PO_ISPYTANIYU] : [])],
        // причина — погода месяца: она стоит в заставке (И38а)
        izZa: byloRanshe(m, { vid: VID_STYK }).slice(-1).map((z) => z.n),
      }), t = sdvinutStupen(m, def.id, -1, n);
      if (t) m.zhurnal.at(-1)!.izmenilos.push({ stroka: 3, text: t });
      m.mir.bedy.push({ text: slovo, kogda: { ...m.vremya }, do: { ...cherezMesyatsev(m.vremya, M.vestMesyatsev), dekada: DEKAD, otrezok: OTREZKOV }, s: n });
      return [n];
    }
  }
  return [];
}
// Ведущий сам ставит работу в своём праве (40.3, путь 2; шаг 34 бумажного месяца — ловчий сам взял двоих на ямы): когда место не в порядке, работа не стоит
// серебра, сезон её и руки есть. Мастер при своём месте ставит вернее — своя ручка шанса. Без огонька не ставит; право «всё ко мне» — спросит людей на собрании. Ямы на кромке — когда зверь у кромки, а ям нет.
function vedushchiySam(m: Marka, rng: Rng): Ref[] {
  const out: Ref[] = [], pora = poraSeychas(m), nizhe = (id: DeckPlace): boolean => PLACE_STEPS.findIndex((s) => s.id === m.mesta[id].stupen) < PLACE_STEPS.findIndex((s) => s.id === "ispravno");
  const kandidaty: { def: WorkDef; kto?: PersonId; pravo: PravoId }[] = [];
  if (m.kromka.natisk >= 1 && !m.mesta.kromka.novoe.includes("ямы")) kandidaty.push({ def: workDef("yamy_na_tropakh"), kto: seat(m, "lovchiy")?.kto ?? vedushchiy(m, "kromka"), pravo: "kromka" });
  for (const id of Object.keys(m.mesta) as DeckPlace[]) {
    const def = nizhe(id) && !m.mesta[id].zhdyot ? WORKS.find((w) => w.mesto === id && (w.dayot.stupen || w.dayot.derzhit) && !w.tsena.serebro && !w.tsena.master) : undefined;
    if (def) kandidaty.push({ def, kto: vedushchiy(m, id), pravo: id === "kromka" ? "kromka" : "naryad" });
  }
  for (const k of kandidaty) {
    const mesto = k.def.mesto, derevnya = chyiRuki(m, mesto), ruk = derevnya ? rukiDerevni(m, derevnya).svobodnykh : rukiZamka(m);
    if (!k.kto || vOcheredi(m, k.def.id, mesto) || !vSezone(k.def, pora) || ruk <= 0) continue;
    // мастер при месте, что кормит его самого, не ждёт: бортник берётся за новые борти, как только пришла пора (И37г1г)
    const shans = placeDef(mesto).vedyot.some((v) => !!v.master) ? B.marka.masterSam : B.marka.vedushchiySam;
    if (pocherk(m, k.kto, mesto).kak === "bez_ogonka" || !rng.fork(`сам/${k.def.id}`).chance(shans)) continue;
    // люди — не в его праве: наряд стоит «всё ко мне». Он не молчит — спросит на собрании (И37г1д); после отказа ждёт, пока отказ держится
    if (m.ramka.prava[k.pravo] === "vsyo") {
      const otkazano = m.ramka.otkazanoRuk?.some((x) => x.rabota === k.def.id && schyotKogda(x.do) > schyotKogda(m.vremya));
      if (!otkazano && !m.ramka.prosyatRuk?.some((x) => x.rabota === k.def.id)) (m.ramka.prosyatRuk ??= []).push({ kto: k.kto, rabota: k.def.id, pravo: k.pravo });
      continue;
    }
    const n = zapisat(m, {
      chto: { rod: "bez_kartochki", vid: VID_RABOTA }, text: `${ktoSlovo(m, k.kto)} сам ставит работу: ${k.def.name} (${mestoName(mesto)})`, kto: { "ведущий": [k.kto] },
      reshal: { kto: "chelovek", id: k.kto }, vidimost: "skryto", gde: mesto, metki: ["работа", k.def.id, "сам"],
    });
    postavitRabotu(m, k.def.id, { velel: n, kto: k.kto });
    m.zhurnal.at(-1)!.izmenilos.push({ stroka: 3, text: `работа «${k.def.name}» — в очереди места «${mestoName(mesto)}»` });
    out.push(n);
  }
  return out;
}
// Конец месяца у мест: нужды и недосмотр, беда погоды, ведущий сам. Зовётся до записи хозяйства: отдача месяца уже знает, чего место не получило.
export const mestaVKontse = (m: Marka, rng: Rng): Ref[] => [...nuzhdyMest(m, rng), ...bedaPogody(m, rng), ...vedushchiySam(m, rng)];
