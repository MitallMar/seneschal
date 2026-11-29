// Люди на роли (задача И36; замысел — docs/design/svyazi.md, 11.2 и 8.3): по слоту словаря ролей (ROLE_WORDS в src/data/deck.ts) — кто в марке годится.
// Здесь только поиск по состоянию: должность, служба, сила, двор, происхождение, черта или нить. Кого из годных взять и как привести приезжего — сборщик событий (И37а).
import type { C3Post, DeckPlace, HouseRole } from "../../data/deck";
import { godenPoPolu, roleWord } from "../../data/deck";
import type { ThreadId } from "../../data/types";
import { DVOR_LET, type Derevnya } from "../../data/marka/people";
import { BALANCE as B } from "../balance";
import { isNotable } from "../portrait";
import { chelovek, vozrast, zdes, type Marka, type Person, type PersonId } from "./state";
import { polyus } from "./people";

// О чём карточка: место, деревня, должность и нить, названные поводом; roli — люди, уже поставленные на слоты.
export interface RoleCtx { mesto?: DeckPlace; derevnya?: Derevnya; post?: C3Post; nit?: ThreadId; roli?: Record<string, PersonId[]> }
export const derevnyaOf = (c: RoleCtx): Derevnya | undefined => c.derevnya ?? (c.mesto === "nizhnyaya" || c.mesto === "verkhnyaya" ? c.mesto : undefined);

// Место человека в доме — как его ищет словарь ролей: по возрасту, полу и родству.
export function mestaVDome(m: Marka, p: Person): HouseRole[] {
  if (!p.dvor) return [];
  const let_ = vozrast(m, p), glava = m.dvory.some((d) => d.glava === p.id), vzroslyy = let_ >= B.marka.rabotnikOt, out: HouseRole[] = [];
  if (glava) out.push("glava", "dvor");
  if (glava && p.zh && !p.suprug) out.push("vdova");
  if (!p.zh && !p.suprug && (glava || p.dom === "starik") && let_ > DVOR_LET.vzroslyeDetiDo) out.push("vdovets");
  if (p.zh && p.suprug) out.push("zhena");
  if (p.dom === "ditya" && vzroslyy && !p.suprug) out.push(p.zh ? "doch" : "syn");
  if (!vzroslyy) out.push("rebyonok");
  if (p.dom === "starik") out.push("starik");
  if (p.dom === "rabotnik") out.push("rabotnik");
  if (vzroslyy) out.push("lyuboy");
  return out.filter((r) => r !== "doch" || let_ <= DVOR_LET.vzroslyeDetiDo);
}
const SLUZHBA: Record<string, string> = { "стражник": "служилый" };
const ids = (list: (Person | PersonId | null | undefined)[]): PersonId[] => [...new Set(list.filter((x): x is Person | PersonId => !!x).map((x) => (typeof x === "string" ? x : x.id)))];

// Кто годится на слот. Пусто — роли в марке сейчас нет: нет жреца, нет приезжего, нет записи в журнале.
// У слота с родом в имени — только люди этого пола (И39б): «мужик» — мужчина, «повитуха» — женщина.
export function naRoli(m: Marka, slot: string, c: RoleCtx = {}): PersonId[] {
  if (c.roli?.[slot]) return c.roli[slot];
  return poSlotu(m, slot, c).filter((id) => godenPoPolu(slot, chelovek(m, id).zh));
}
function poSlotu(m: Marka, slot: string, c: RoleCtx): PersonId[] {
  const w = roleWord(slot), derevnya = derevnyaOf(c), lyudi = zdes(m);
  const vDerevne = (p: Person) => !derevnya || p.gde === derevnya;
  if (w.rod === "dolzhnost") {
    const svoyaDerevnya = w.mesto?.find((x): x is Derevnya => x === "nizhnyaya" || x === "verkhnyaya") ?? derevnya;
    const post = w.post ?? (w.pomoshchnik ? c.post : undefined);
    const mesta = m.sovet.filter((s) => (!post || s.post === post) && (!svoyaDerevnya || !s.derevnya || s.derevnya === svoyaDerevnya));
    if (w.pomoshchnik) return ids(mesta.flatMap((s) => s.pomoshchniki));
    if (slot === "соперник") return [];
    return ids(mesta.map((s) => s.kto));
  }
  if (w.rod === "sluzhba") {
    if (slot === "свой человек") return ids(m.ushi.map((u) => u.kto));
    const sluzhba = SLUZHBA[slot] ?? slot;
    return ids(lyudi.filter((p) => p.sluzhba === sluzhba && (!w.mesto?.includes("derevnya") || vDerevne(p))));
  }
  if (w.rod === "sila") {
    if (w.rep && w.sila) return ids([m.sily[w.sila].lyudi[w.rep]]);
    if (w.storona) return slot === "сосед" ? ids([m.sosedi.lyudi.ratibor]) : [];
    if (w.priezzhiy) return ids(m.gosti.filter((x) => x.slot === slot).map((x) => x.kto));
    return w.holder ? ids(m.likho.litsa.filter((x) => x.rol === w.holder).map((x) => x.kto)) : [];
  }
  if (w.rod === "dvor") {
    if (!w.dom) return [];
    return ids(lyudi.filter((p) => vDerevne(p) && mestaVDome(m, p).includes(w.dom!) && (!w.origin || w.origin.includes(p.origin))));
  }
  if (w.rod === "prishlye") return ids(lyudi.filter((p) => !!p.dvor && vDerevne(p) && !!w.origin?.includes(p.origin) && (!!w.mnogo || m.dvory.some((d) => d.glava === p.id))));
  // по черте или нити
  if (w.metka) return ids(lyudi.filter((p) => p.metka));
  if (w.khozyain) return ids(m.niti.filter((n) => (c.nit ? n.nit === c.nit : n.idyot)).map((n) => n.u));
  if (slot === "держатель") return ids(m.niti.filter((n) => !c.nit || n.nit === c.nit).map((n) => n.derzhit));
  if (slot === "обиженный") return ids(m.pamyat.filter((x) => x.znak === "obida" && x.kto === m.seneschal.kto).map((x) => x.u));
  // свидетель — тот, кто принёс след о человеке, о котором дело; человек ещё не назван — любой, кто приносил следы (И37б)
  if (slot === "свидетель") {
    const oKom = c.roli?.["тот, о ком след"]?.[0];
    return ids(m.zapisi.sledy.filter((x) => !!x.otKogo && (!oKom || m.sledy.find((s) => s.id === x.sled)?.o === oKom)).map((x) => x.otKogo)).filter((id) => id !== oKom);
  }
  if (slot === "тот, о ком след") return ids(m.zapisi.sledy.map((x) => m.sledy.find((s) => s.id === x.sled)?.o));
  if (slot === "говорун") return ids(lyudi.filter((p) => p.natura && vDerevne(p) && isNotable(Math.max(0, polyus(p.natura.signs, "obshchitelnost+")))));
  if (w.holder) return ids(m.niti.map((n) => n.derzhit).filter((x) => x && m.likho.litsa.some((l) => l.kto === x && l.rol === w.holder)));
  return [];
}
// Первый годный — для вопроса «у роли …», когда карточка людей ещё не поставила.
export const pervyyNaRoli = (m: Marka, slot: string, c: RoleCtx = {}): Person | undefined => {
  const id = naRoli(m, slot, c)[0];
  return id ? chelovek(m, id) : undefined;
};
