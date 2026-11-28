// Журнал причин (задача И36; замысел — docs/design/svyazi.md, раздел 5): каждое событие оставляет одну запись — что, кто, кто решал, что изменилось и из-за чего.
// Здесь хранилище и поиск: «было раньше» для поводов карточек, цепочка причин назад для раскрытия, «об одном ли» для догадки.
// Записи пишут события движка (И37); генератор старта кладёт первую — «старт партии».
import type { Marka, Zapis, ZapisChto, Kogda, PersonId, Ref } from "./state";
import { schyotKogda } from "./state";

// Новая запись: номер и время ставит журнал. Пустые списки можно не называть.
export type NovayaZapis = Pick<Zapis, "chto" | "reshal" | "vidimost"> & Partial<Omit<Zapis, "n" | "chto" | "reshal" | "vidimost">>;
export function zapisat(m: Marka, z: NovayaZapis): Ref {
  const n = m.zhurnal.length + 1;
  const izZa = z.izZa ?? [];
  for (const r of izZa) if (r < 1 || r >= n) throw new Error(`Запись журнала ${n} ссылается на запись ${r}, которой ещё нет`);
  m.zhurnal.push({ kto: {}, izmenilos: [], sledy: [], metki: [], ...z, n, kogda: z.kogda ?? { ...m.vremya }, izZa });
  return n;
}
export const zapis = (m: Marka, n: Ref): Zapis => {
  const z = m.zhurnal[n - 1];
  if (!z) throw new Error(`В журнале нет записи ${n}`);
  return z;
};

// Что искать в журнале. Нужны все названные признаки: card — карточка; vid — событие без карточки; kto — человек на любой роли; rol — он же на этой роли;
// reshal — он решал; igrok — решал игрок; metka — у записи есть такое слово повода; variant — выбран такой вариант; neSoshlis — участники не сошлись;
// posle и do — не раньше и не позже момента; god — в этом году акта.
export interface Bylo {
  card?: string; vid?: string; rod?: ZapisChto["rod"]; kto?: PersonId; rol?: string; reshal?: PersonId; igrok?: true; metka?: string; variant?: string; neSoshlis?: true;
  posle?: Kogda; do?: Kogda; god?: number;
}
const vse = (z: Zapis): PersonId[] => Object.values(z.kto).flat();
function podkhodit(z: Zapis, q: Bylo): boolean {
  if (q.rod && z.chto.rod !== q.rod) return false;
  if (q.card && !(z.chto.rod === "kartochka" && z.chto.card === q.card)) return false;
  if (q.vid && !(z.chto.rod === "bez_kartochki" && z.chto.vid === q.vid)) return false;
  if (q.kto && !(q.rol ? (z.kto[q.rol] ?? []).includes(q.kto) : vse(z).includes(q.kto))) return false;
  if (q.reshal && !(z.reshal.kto === "chelovek" && z.reshal.id === q.reshal)) return false;
  if (q.igrok && z.reshal.kto !== "igrok") return false;
  if (q.metka && !z.metki.includes(q.metka)) return false;
  if (q.variant && z.vybor?.variant !== q.variant) return false;
  if (q.neSoshlis && !z.vybor?.neSoshlis) return false;
  if (q.posle && schyotKogda(z.kogda) < schyotKogda(q.posle)) return false;
  if (q.do && schyotKogda(z.kogda) > schyotKogda(q.do)) return false;
  if (q.god !== undefined && z.kogda.god !== q.god) return false;
  return true;
}
// «Было раньше»: записи, что подходят, от старых к новым.
export const byloRanshe = (m: Marka, q: Bylo): Zapis[] => m.zhurnal.filter((z) => podkhodit(z, q));
export const bylo = (m: Marka, q: Bylo): boolean => m.zhurnal.some((z) => podkhodit(z, q));
export const poslednyaya = (m: Marka, q: Bylo): Zapis | undefined => byloRanshe(m, q).at(-1);

// Цепочка причин: запись и всё, без чего её бы не было, назад по «из-за чего». От новой записи к старым, без повторов.
export function tsepochka(m: Marka, n: Ref): Zapis[] {
  const seen = new Set<Ref>(), out: Zapis[] = [], queue: Ref[] = [n];
  while (queue.length) {
    const cur = queue.shift()!;
    if (seen.has(cur)) continue;
    seen.add(cur);
    const z = zapis(m, cur);
    out.push(z);
    queue.push(...z.izZa);
  }
  return out.sort((a, b) => b.n - a.n);
}
// Две записи — об одном: одна лежит в цепочке причин другой или у них общая причина (svyazi.md, 5: два следа знают, что они об одном).
// Запись «старт партии» общей причиной не считается: от неё идёт всё.
export function obOdnom(m: Marka, a: Ref, b: Ref): boolean {
  if (a === b) return true;
  const start = (z: Zapis) => z.chto.rod === "bez_kartochki" && z.chto.vid === "start";
  const ca = new Set(tsepochka(m, a).map((z) => z.n)), cb = tsepochka(m, b);
  return ca.has(b) || cb.some((z) => z.n === a) || cb.some((z) => !start(z) && ca.has(z.n));
}
// Что выросло из записи: записи, которые на неё ссылаются.
export const sledstviya = (m: Marka, n: Ref): Zapis[] => m.zhurnal.filter((z) => z.izZa.includes(n));
// Записи месяца — для доклада, летописи и «месяца текстом».
export const zaMesyats = (m: Marka, god: number, mesyats: number): Zapis[] => m.zhurnal.filter((z) => z.kogda.god === god && z.kogda.mesyats === mesyats);
// Летопись и заставка — записи «на виду».
export const naVidu = (m: Marka): Zapis[] => m.zhurnal.filter((z) => z.vidimost === "na_vidu");
