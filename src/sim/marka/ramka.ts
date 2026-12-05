// Рамка Сенешаля в движке — строка описи 12 (задача И37в; замысел — docs/design/svyazi.md, раздел 25, решено 28.11.2026): как он устроил работу совета.
// Рамку правят на собрании: наказ советнику — за авторитет; надзор — один смотрит за делами другого; милость — кто у стола; права — кто что решает сам.
// В течение месяца рамка работает сама: «правило» держит вариант против права, запрета и наказа; желание перевесило — советник ослушался и прячет;
// вскрылось — что с ним делать, решает Сенешаль, а при людях это удар по его слову. Словари рамки — src/data/marka/ramka.ts.
import type { DeckCard } from "../../data/deck";
import { cardById } from "../../data/deck";
import { CHELYAD } from "../../data/marka/people";
import { NAKAZY, PRAVA, PRAVO_STEPS, pravoDef, type NakazId, type PravoId, type PravoStep } from "../../data/marka/ramka";
import { pravoKartochki } from "../../data/marka/razmetka";
import { BALANCE as B } from "../balance";
import { round1 } from "../util";
import { chelovek, cherezMesyatsev, seatOf, zhiv, type Marka, type PersonId, type Ref, type Ruka, type Zapis, type Zheton } from "./state";
import { zapis, zapisat } from "./journal";
import { polyus, portretOf } from "./people";
import { isNotable } from "../portrait";
import { neTusklee } from "./sledy";
import { avtoritetHod, potratit } from "./avtoritet";
import { mozhnoSdvinut, sdvinutZheton } from "./zhetony";
import { protivNakaza, uderzhka, type Otsenka, type VesyCtx } from "./weigh";
import { imyaV, ktoSlovo, poRodu } from "./events";

type Peremena = { stroka: number; text: string };
type Pomnit = (u: PersonId, kto: PersonId, znak: "dobro" | "obida", chto: string, s: Ref) => string;
export const pravoStepName = (s: PravoStep): string => PRAVO_STEPS.find((x) => x.id === s)!.name;
const STUPENI: PravoStep[] = ["sam", "krupnoe", "vsyo"];
export const METKA_OSLUSHALSYA = "ослушался", METKA_PROTIV_NAKAZA = "против наказа", METKA_VSKRYTO = "вскрыто";

// ---------- правка рамки на собрании (22.1, пункт 3) ----------
// raboty — работы, что Сенешаль велит на собрании. nakazy: nakaz null — снять. nadzor: za без kto — снять надзор. kStolu и otStola — милость. prava — новая ступень права. sdvinut — жетоны: просьба о сроке (32.3).
export interface RamkaOtvet {
  nakazy?: { komu: PersonId; nakaz: NakazId | null }[];
  nadzor?: { kto?: PersonId; za: PersonId }[];
  kStolu?: PersonId[]; otStola?: PersonId[];
  prava?: Partial<Record<PravoId, PravoStep>>;
  sdvinut?: number[];
  // работы по слову Сенешаля (И37г1д): их ставит velit.ts после правки рамки — своей записью
  raboty?: { id: string; derevnya?: "nizhnyaya" | "verkhnyaya" }[];
  // рука против лиха (И37г2; likho.md, 7): её меняет likho.ts после правки рамки — своей записью
  ruka?: Ruka;
}
const pustoy = (o: RamkaOtvet): boolean => !o.nakazy?.length && !o.nadzor?.length && !o.kStolu?.length && !o.otStola?.length && !Object.keys(o.prava ?? {}).length && !o.sdvinut?.length;
// Хозяева права — кому его правка по душе или в обиду: должности права; у старосты — оба; «каждый в своей сфере» — весь совет.
const khozyaeva = (m: Marka, id: PravoId): PersonId[] => {
  const def = pravoDef(id), posty = def.kazhdyy ? m.sovet.map((s) => s.post) : def.chyo.length ? def.chyo : ["starosta" as const];
  return m.sovet.filter((s) => !!s.kto && posty.includes(s.post) && zhiv(chelovek(m, s.kto))).map((s) => s.kto!);
};
const chelyad = (m: Marka, id: PersonId): boolean => { const p = chelovek(m, id); return p.gde === "zamok" && CHELYAD.some((c) => c.name === p.sluzhba); };
// Править рамку. Что не вышло — нет авторитета на наказ, челядь к столу, жетон не сдвигается — в заметки. null — править было нечего.
export function pravitRamku(m: Marka, o: RamkaOtvet, pomnit: Pomnit, zametki: string[]): Ref | null {
  if (pustoy(o)) return null;
  const n = zapisat(m, { chto: { rod: "bez_kartochki", vid: "ramka" }, text: "рамка: Сенешаль правит, кто что решает", reshal: { kto: "igrok" }, vidimost: "na_vidu" });
  const z = zapis(m, n), out: Peremena[] = z.izmenilos, sen = m.seneschal.kto, sovetnik = (id: PersonId): boolean => !!seatOf(m, id) && zhiv(chelovek(m, id));
  for (const x of o.nakazy ?? []) {
    if (!sovetnik(x.komu)) { zametki.push(`рамка: наказ — ${chelovek(m, x.komu).imya} не в совете`); continue; }
    const byl = m.ramka.nakazy.find((y) => y.komu === x.komu);
    if (x.nakaz === null) { if (byl) { m.ramka.nakazy = m.ramka.nakazy.filter((y) => y !== byl); out.push({ stroka: 12, text: `наказ снят: ${ktoSlovo(m, x.komu)}` }); } continue; }
    if (byl?.nakaz === x.nakaz) continue;
    const def = NAKAZY.find((y) => y.id === x.nakaz)!, tsena = potratit(m, B.marka.avtNakaz, `наказ: ${ktoSlovo(m, x.komu)} — «${def.name}»`, n);
    if (!tsena.khvatilo) { zametki.push(`рамка: на наказ «${def.name}» авторитета нет`); out.push(tsena); continue; }
    m.ramka.nakazy = [...m.ramka.nakazy.filter((y) => y.komu !== x.komu), { komu: x.komu, nakaz: x.nakaz, s: n }];
    out.push({ stroka: 12, text: `наказ: ${ktoSlovo(m, x.komu)} — «${def.name}»` }, tsena);
    (z.kto["наказ"] ??= []).push(x.komu);
  }
  for (const x of o.nadzor ?? []) {
    const byl = m.ramka.nadzor.find((y) => y.za === x.za);
    if (!x.kto) { if (byl) { m.ramka.nadzor = m.ramka.nadzor.filter((y) => y !== byl); out.push({ stroka: 12, text: `надзор снят: за ${imyaV(m, x.za, "t")}` }); } continue; }
    if (!sovetnik(x.kto) || !sovetnik(x.za) || x.kto === x.za) { zametki.push("рамка: надзор — смотрит и тот, за кем смотрят, оба из совета и не один человек"); continue; }
    if (byl?.kto === x.kto) continue;
    if (!byl && m.ramka.nadzor.length >= B.marka.nadzorDo) { zametki.push(`рамка: надзоров разом — не больше ${B.marka.nadzorDo}`); continue; }
    m.ramka.nadzor = [...m.ramka.nadzor.filter((y) => y.za !== x.za), { kto: x.kto, za: x.za, s: n }];
    // тот, за кем смотрят, видит недоверие — обида; у гордого сильнее: это считает его память
    out.push({ stroka: 12, text: `надзор: ${ktoSlovo(m, x.kto)} смотрит за делами ${ktoSlovo(m, x.za)}` }, { stroka: 10, text: pomnit(x.za, sen, "obida", "надзор: недоверие", n) });
    (z.kto["надзор"] ??= []).push(x.kto, x.za);
  }
  for (const id of o.otStola ?? []) {
    if (!m.ramka.uStola.includes(id)) continue;
    m.ramka.uStola = m.ramka.uStola.filter((x) => x !== id);
    m.popravki = m.popravki.filter((x) => !(x.u === id && x.prichina === MILOST));
    out.push({ stroka: 12, text: `милость снята: ${ktoSlovo(m, id)} больше не у стола` }, { stroka: 10, text: pomnit(id, sen, "obida", "отставлен от стола", n) });
  }
  for (const id of o.kStolu ?? []) {
    const p = chelovek(m, id);
    if (!zhiv(p) || id === sen || m.ramka.uStola.includes(id)) continue;
    if (chelyad(m, id)) { zametki.push(`рамка: ${p.imya} — челядь, к столу не зовут`); continue; }
    if (m.ramka.uStola.length >= B.marka.uStolaDo) { zametki.push(`рамка: у стола — не больше ${B.marka.uStolaDo}`); continue; }
    m.ramka.uStola.push(id);
    // у позванного верность крепче, пока он у стола (9.3)
    m.popravki.push({ u: id, chto: "vernost", v: B.marka.uStolaVernost, prichina: MILOST, s: n });
    z.metki.push("милость");
    (z.kto["советник"] ??= []).push(id);
    out.push({ stroka: 12, text: `милость: ${ktoSlovo(m, id)} ${poRodu(m, id, "позван", "позвана")} к столу Сенешаля` }, { stroka: 10, text: pomnit(id, sen, "dobro", "позван к столу", n) });
  }
  for (const [id, stupen] of Object.entries(o.prava ?? {}) as [PravoId, PravoStep][]) {
    const bylo = m.ramka.prava[id];
    if (!PRAVA.some((p) => p.id === id) || bylo === stupen) continue;
    m.ramka.prava[id] = stupen;
    (m.ramka.otvetila ??= []).push({ pravo: id, s: n });
    out.push({ stroka: 12, text: `право «${pravoDef(id).name}» — «${pravoStepName(stupen)}» (было «${pravoStepName(bylo)}»)` });
    // дать право — добро тому, кому по душе воля; забрать — обида гордому и честолюбивому; людям порядка — всё равно (25.1)
    const dal = STUPENI.indexOf(stupen) < STUPENI.indexOf(bylo);
    for (const kto of khozyaeva(m, id)) {
      const signs = chelovek(m, kto).natura?.signs, por = portretOf(m, kto);
      if (dal && por.approach.da.includes("volya")) out.push({ stroka: 10, text: pomnit(kto, sen, "dobro", `дано право «${pravoDef(id).name}»`, n) });
      else if (!dal && signs && (isNotable(Math.max(0, polyus(signs, "gordost+"))) || isNotable(Math.max(0, polyus(signs, "chestolyubie+"))))) {
        out.push({ stroka: 10, text: pomnit(kto, sen, "obida", `забрано право «${pravoDef(id).name}»`, n) });
      }
    }
  }
  for (const id of o.sdvinut ?? []) {
    const zh = m.zhetony.find((x) => x.id === id);
    if (!zh || !mozhnoSdvinut(m, zh)) { zametki.push(`рамка: жетон ${zh ? `«${zh.chto}»` : id} не сдвигается — один раз, до срока, и не подать палате`); continue; }
    out.push(...sdvinutZheton(m, zh));
  }
  if (!out.length) { m.zhurnal.pop(); return null; }
  z.text = `рамка — ${out.filter((x) => x.stroka === 12 || x.stroka === 18).map((x) => x.text).join("; ")}`;
  return n;
}
const MILOST = "милость: у стола Сенешаля";

// ---------- право в течение месяца (25.1) ----------
// «Правило» держит вариант против права: советник хочет сделать сам то, что по рамке несут на стол. Желание перевесило удержку — ослушался.
export function oslushaetsya(m: Marka, kto: PersonId, o: Otsenka, ctx: VesyCtx): boolean {
  return o.tyaga - Math.max(0, B.marka.derzhitBaza + uderzhka(m, kto, "pravilo", ctx)) >= B.marka.oslushaniePorog;
}
// Ответ на вопрос права «делай» (24.3): это дело советник решает сам; разрешение — на одно дело.
export function razresheno(m: Marka, kto: PersonId, card: DeckCard): boolean {
  const r = m.ramka.razresheno?.find((x) => x.kto === kto && x.card === card.id);
  if (r) m.ramka.razresheno = m.ramka.razresheno!.filter((x) => x !== r);
  return !!r;
}
// «Сам займусь»: дело идёт к Сенешалю, когда созреет, — какая бы ступень права ни стояла.
export function koMne(m: Marka, card: DeckCard): boolean {
  const r = m.ramka.koMne?.find((x) => x.card === card.id);
  if (r) m.ramka.koMne = m.ramka.koMne!.filter((x) => x !== r);
  return !!r;
}
// Что нарушил тот, кто решил сам: вариант против его наказа — мета записи; по ней нарушение потом вскрывается (25.2).
export function pometitNarushenie(m: Marka, n: Ref, kto: PersonId, o: Otsenka["variant"], ctx: VesyCtx): void {
  const nakaz = m.ramka.nakazy.find((x) => x.komu === kto), def = nakaz ? NAKAZY.find((x) => x.id === nakaz.nakaz) : undefined;
  if (def && protivNakaza(def, o, ctx)) zapis(m, n).metki.push(METKA_PROTIV_NAKAZA);
}

// ---------- вскрылось (25.1, 25.2) ----------
// О записи, где советник ослушался или пошёл против наказа, до Сенешаля дошёл ясный след — или причину раскрыли. priLyudyakh — дошло молвой, жалобой
// или громко: об этом знают все, и это удар по слову Сенешаля (33.1).
export interface Vskrylos { kto: PersonId; zapis: Ref; chto: "oslushalsya" | "nakaz"; card?: string; priLyudyakh: boolean; s: Ref }
export function vskrytNarusheniya(m: Marka, pomnit: Pomnit): Vskrylos[] {
  const out: Vskrylos[] = [], sen = m.seneschal.kto;
  const narushil = (z: Zapis): boolean => (z.metki.includes(METKA_OSLUSHALSYA) || z.metki.includes(METKA_PROTIV_NAKAZA)) && !z.metki.includes(METKA_VSKRYTO) && z.reshal.kto === "chelovek";
  for (const z of m.zhurnal.filter(narushil)) {
    const kto = (z.reshal as { id: PersonId }).id, sledy = m.sledy.filter((s) => s.zapis === z.n && !!s.doshyol && s.istochnik !== "doklad" && neTusklee(s.yasnost, "yasno"));
    if (!sledy.length && !m.zapisi.raskryto.includes(z.n)) continue;
    const priLyudyakh = sledy.some((s) => s.kanal === "molva" || s.kanal === "zhaloba" || s.yasnost === "gromko"), oslushalsya = z.metki.includes(METKA_OSLUSHALSYA);
    const card = z.chto.rod === "kartochka" ? z.chto.card : undefined, delo = card ? `«${cardById(card).name}»` : "дело";
    z.metki.push(METKA_VSKRYTO);
    const n = zapisat(m, {
      chto: { rod: "bez_kartochki", vid: oslushalsya ? "oslushalsya" : "narushil_nakaz" }, kto: { "советник": [kto] }, reshal: { kto: "nikto" }, vidimost: "na_vidu", izZa: [z.n],
      text: oslushalsya ? `вскрылось: ${ktoSlovo(m, kto)} ${poRodu(m, kto, "решил сам", "решила сама")} ${delo} — мимо стола Сенешаля${priLyudyakh ? ", и об этом говорят" : ""}`
        : `вскрылось: ${ktoSlovo(m, kto)} ${poRodu(m, kto, "пошёл", "пошла")} против наказа — ${delo}`,
      metki: ["узнали", oslushalsya ? "советник ослушался" : "наказ нарушен"],
    }), per = m.zhurnal.at(-1)!.izmenilos;
    if (oslushalsya && priLyudyakh) per.push(avtoritetHod(m, -B.marka.avtOslushalsya, `${ktoSlovo(m, kto)} ${poRodu(m, kto, "ослушался", "ослушалась")} при людях`, n));
    // нарушенный наказ портит отношения в обе стороны: Сенешаль в обиде на советника, а тот — на то, что за ним следили
    if (!oslushalsya) {
      const p = chelovek(m, kto);
      if (p.blizost !== undefined) p.blizost = round1(Math.max(0, p.blizost - 1));
      per.push({ stroka: 9, text: `${p.imya}: близость к Сенешалю меньше` }, { stroka: 10, text: pomnit(kto, sen, "obida", "за ним следили", n) });
    }
    out.push({ kto, zapis: z.n, chto: oslushalsya ? "oslushalsya" : "nakaz", ...(card ? { card } : {}), priLyudyakh, s: n });
  }
  return out;
}
// Что делать с ослушником — выбор Сенешаля: простить — помнит добро; выговор — обида, а правило держит крепче; забрать право — «всё ко мне».
export type Oslushniku = "prostit" | "vygovor" | "pravo";
export const OSLUSHNIKU: Record<Oslushniku, string> = { prostit: "простить", vygovor: "выговор с глазу на глаз", pravo: "забрать право" };
export function reshitOslushnika(m: Marka, v: Vskrylos, kak: Oslushniku, pomnit: Pomnit): Ref {
  const sen = m.seneschal.kto, pravo = v.card ? pravoKartochki(cardById(v.card)) : undefined;
  const n = zapisat(m, {
    chto: { rod: "bez_kartochki", vid: "oslushnik" }, text: `${ktoSlovo(m, v.kto)} ${poRodu(m, v.kto, "ослушался", "ослушалась")}: Сенешаль — ${OSLUSHNIKU[kak]}`, kto: { "советник": [v.kto] },
    reshal: { kto: "igrok" }, vidimost: "na_vidu", izZa: [v.s], metki: kak === "prostit" ? [] : ["наказан"],
  }), per = m.zhurnal.at(-1)!.izmenilos;
  if (kak === "prostit") per.push({ stroka: 10, text: pomnit(v.kto, sen, "dobro", "простил ослушание", n) });
  else {
    per.push({ stroka: 10, text: pomnit(v.kto, sen, "obida", kak === "vygovor" ? "выговор" : "забрал право", n) });
    if (kak === "vygovor") {
      m.popravki.push({ u: v.kto, chto: "pravilo", v: 1, prichina: "выговор Сенешаля", s: n, do: cherezMesyatsev(m.vremya, B.marka.podkhodMesyatsev) });
      per.push({ stroka: 8, text: `${chelovek(m, v.kto).imya}: правило держит крепче` });
    } else if (pravo) { m.ramka.prava[pravo] = "vsyo"; per.push({ stroka: 12, text: `право «${pravoDef(pravo).name}» — «${pravoStepName("vsyo")}»` }); }
  }
  return n;
}
// Жетоны, о сроке которых можно просить: для игрока на собрании.
export const mozhnoProsit = (m: Marka): Zheton[] => m.zhetony.filter((z) => mozhnoSdvinut(m, z));
