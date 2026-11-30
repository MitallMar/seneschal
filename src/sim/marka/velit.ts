// Работы по слову Сенешаля (задача И37г1д; замысел — docs/design/svyazi.md, 40.3, путь 1; srez.md, раздел 33, ответ автора 3).
// Сенешаль велит любую работу из списка работ: на собрании — после слова советников — и в деле «Осмотр работ», на месте. Работа встаёт в очередь места
// с пометой «Сенешаль велел». Вопрос о руках: ведущий хочет работу, а наряд людей стоит «всё ко мне» — он не молчит, а спрашивает на собрании.
import type { DeckPlace } from "../../data/deck";
import { DECK_PLACES } from "../../data/deck";
import type { Derevnya } from "../../data/marka/people";
import { MESTA_ISPYTANIYA, PLACE_STEPS, WORKS, workDef, type WorkDef } from "../../data/marka/places";
import { round1 } from "../util";
import { pravoDef, type PravoDef } from "../../data/marka/ramka";
import { BALANCE as B } from "../balance";
import { chelovek, cherezMesyatsev, schyotKogda, zhiv, type Marka, type PersonId, type Ref } from "./state";
import { zapisat } from "./journal";
import { mestoRaboty, postavitRabotu, vOcheredi } from "./mesta";

const mestoName = (id: DeckPlace): string => DECK_PLACES.find((p) => p.id === id)!.name;
export const VID_VELEL = "velel_rabotu", VID_VOPROS_RUK = "vopros_ruk", METKA_VELEL = "Сенешаль велел", METKA_IZ_SVOEGO = "из своего";
// Что велено: работа из списка; у работы деревни — в какой.
// izSvoego — сколько Сенешаль доплачивает из кошеля: на веху испытания, когда казне не хватает (И37г1ж).
export interface Veleno { id: string; derevnya?: Derevnya; izSvoego?: number }

// Почему работу не поставить: она уже в очереди, место ждёт её плода или подниматься некуда. null — можно.
export function nelzyaVelet(m: Marka, x: Veleno): string | null {
  const def = WORKS.find((w) => w.id === x.id);
  if (!def) return `работы «${x.id}» в списке работ нет`;
  const mesto = mestoRaboty(def, x.derevnya), st = m.mesta[mesto];
  if (vOcheredi(m, def.id, mesto)) return `работа «${def.name}» уже в очереди места «${mestoName(mesto)}»`;
  if (st.zhdyot?.rabota === def.id) return `работа «${def.name}» сделана: место «${mestoName(mesto)}» ждёт своего срока`;
  if (def.dayot.stupen && !def.dayot.ukrytie && !def.dayot.novoe && st.stupen === PLACE_STEPS.at(-1)!.id) return `место «${mestoName(mesto)}» выше не поднять`;
  // только починка: исправному месту такую работу не велят (новые борти — srez.md, 35, ответ 3)
  const ispravno = PLACE_STEPS.findIndex((p) => p.id === st.stupen) >= PLACE_STEPS.findIndex((p) => p.id === "ispravno");
  if (def.dayot.tolkoPochinka && ispravno) return `работа «${def.name}» — только починка: место «${mestoName(mesto)}» исправно`;
  return null;
}
// Сенешаль велит работы — одной записью на виду. gde — где сказано: на собрании или на месте, в «Осмотре работ». Что не вышло — в заметки. null — ничего не велено.
export function veletRaboty(m: Marka, spisok: Veleno[], gde: "sobranie" | "osmotr", zametki: string[]): Ref | null {
  const godnye = spisok.filter((x, i) => {
    const pochemu = spisok.findIndex((y) => y.id === x.id && y.derevnya === x.derevnya) < i ? "названа дважды" : nelzyaVelet(m, x);
    if (pochemu) zametki.push(`работы по слову Сенешаля: ${pochemu}`);
    return !pochemu;
  });
  if (!godnye.length) return null;
  const n = zapisat(m, {
    chto: { rod: "bez_kartochki", vid: VID_VELEL }, reshal: { kto: "igrok" }, vidimost: "na_vidu", ...(gde === "sobranie" ? { gde: "zamok" as const } : {}),
    metki: ["работа", METKA_VELEL, ...godnye.map((x) => x.id)],
  }), z = m.zhurnal.at(-1)!, imena: string[] = [];
  for (const x of godnye) {
    const r = postavitRabotu(m, x.id, { velel: n, ...(x.derevnya ? { derevnya: x.derevnya } : {}) }), def = workDef(x.id);
    r.r.seneschal = true;
    if (gde === "osmotr") z.gde ??= r.mesto;
    imena.push(`${def.name} (${mestoName(r.mesto)})`);
    const tsena = r.r.smeta ? `; смета — ${r.r.smeta} мон.` : "";
    z.izmenilos.push({ stroka: 3, text: `работа «${def.name}» — в очереди места «${mestoName(r.mesto)}»: Сенешаль велел${tsena}` });
    // на веху испытания Сенешаль доплачивает из своего: кошель платит сразу, казне останется остаток сметы
    const svoyo = MESTA_ISPYTANIYA.includes(r.mesto) ? Math.min(Math.max(0, x.izSvoego ?? 0), r.r.smeta ?? 0, m.koshel) : 0;
    if ((x.izSvoego ?? 0) > svoyo) zametki.push(`работы по слову Сенешаля: из своего на «${def.name}» — ${svoyo} мон.: доплата — только на вехи испытания, не больше сметы и кошеля`);
    if (svoyo > 0) {
      m.koshel = round1(m.koshel - svoyo); r.r.izSvoego = svoyo;
      z.metki.push(METKA_IZ_SVOEGO);
      z.izmenilos.push({ stroka: 32, text: `кошель Сенешаля: из своего ${svoyo} мон. на «${def.name}»; осталось ${String(m.koshel).replace(".", ",")}` });
    }
  }
  z.text = `Сенешаль велел ${gde === "sobranie" ? "на собрании" : "на месте"}: ${imena.join("; ")}`;
  return n;
}

// ---------- вопрос о руках ----------
// Ведущий хотел работу, а люди — по праву, что стоит «всё ко мне» (mesta.ts кладёт просьбу в рамку). На собрании он спрашивает: «дай людей на новые борти».
// «Дай» — работа встаёт в очередь по слову Сенешаля; «не дам» — отказ держится marka.otkazRukMesyatsev месяцев: раньше он не спросит снова.
export type OtvetRuk = "day" | "ne_dam";
export const OTVETY_RUK: Record<OtvetRuk, string> = { day: "дай людей", ne_dam: "не дам" };
export interface VoprosRuk { kto: PersonId; rabota: WorkDef; mesto: DeckPlace; pravo: PravoDef }
export interface OtvetORukakh { v: VoprosRuk; otvet: OtvetRuk; zapis: Ref }
// Кто спрашивает на этом собрании: просьба жива, пока проситель жив, а работу ещё можно поставить; просьбы уходят из рамки — ответ даётся раз.
export function voprosyRuk(m: Marka): VoprosRuk[] {
  const prosyat = m.ramka.prosyatRuk ?? [];
  delete m.ramka.prosyatRuk;
  return prosyat.filter((x) => zhiv(chelovek(m, x.kto)) && !nelzyaVelet(m, { id: x.rabota }))
    .map((x) => ({ kto: x.kto, rabota: workDef(x.rabota), mesto: workDef(x.rabota).mesto, pravo: pravoDef(x.pravo) }));
}
export function otvetitORukakh(m: Marka, v: VoprosRuk, otvet: OtvetRuk): OtvetORukakh {
  const zapis = zapisat(m, {
    chto: { rod: "bez_kartochki", vid: VID_VOPROS_RUK }, kto: { "советник": [v.kto] }, reshal: { kto: "igrok" }, vidimost: "na_vidu", gde: "zamok",
    metki: ["вопрос права", "руки", v.rabota.id, ...(otvet === "day" ? [METKA_VELEL] : [])],
    text: `вопрос права: ${chelovek(m, v.kto).imya} просит людей на работу «${v.rabota.name}» (${mestoName(v.mesto)}) — право «${v.pravo.name}» стоит «всё ко мне». Сенешаль: ${OTVETY_RUK[otvet]}`,
  }), z = m.zhurnal.at(-1)!;
  if (otvet === "day") {
    postavitRabotu(m, v.rabota.id, { velel: zapis, kto: v.kto }).r.seneschal = true;
    z.izmenilos.push({ stroka: 3, text: `работа «${v.rabota.name}» — в очереди места «${mestoName(v.mesto)}»: Сенешаль дал людей` });
  } else {
    const do_ = cherezMesyatsev(m.vremya, B.marka.otkazRukMesyatsev);
    m.ramka.otkazanoRuk = [...(m.ramka.otkazanoRuk ?? []).filter((x) => x.rabota !== v.rabota.id && schyotKogda(x.do) > schyotKogda(m.vremya)), { rabota: v.rabota.id, do: do_ }];
    z.izmenilos.push({ stroka: 12, text: `отказ: людей на «${v.rabota.name}» Сенешаль не дал` });
  }
  return { v, otvet, zapis };
}
