// Дела Сенешаля — где он проводит декаду (задача И37а; замысел — docs/design/svyazi.md, 6.1; docs/design/koncept-3.md, 12; состав среза — docs/design/srez.md, 3).
// Дело — окно в скрытый слой: эпизодом становится то, что созрело там, куда приехал Сенешаль. Здесь только места дел и их род; чисел нет.
import type { DealId, DeckPlace, Outside } from "../deck";
import type { Pora } from "./calendar";

// Род дела — по каталогу Концепта 3: дома, по владению, за пределами, календарное.
export type DealRod = "doma" | "po_vladeniyu" | "za_predelami" | "kalendarnoe";
export const DEAL_RODS: Record<DealRod, string> = { doma: "дома", po_vladeniyu: "по владению", za_predelami: "за пределами", kalendarnoe: "календарное" };
// mesta — места владения, где Сенешаль в этом деле. derevnya — одна деревня и её угодья: какая — называет план; iliDerevnya — замок или деревня (сход, тяжба);
// raboty — место, где строят: называет план. vne — за пределами марки: там Сенешаль видит только тамошнее (6.5).
// pora — календарное дело бывает только в эту пору. dekad — сколько декад занимает (в Ваделу — шесть). polno — дело среза с эпизодами из колоды (srez.md, 3).
// yadro — что дело даёт всегда (6.2, пункт 7): в документах названо только у суда и книг.
export interface DealDef {
  id: DealId; rod: DealRod; mesta: DeckPlace[]; derevnya?: true; iliDerevnya?: true; raboty?: true; vne?: Outside[];
  pora?: Pora[]; dekad?: number; polno?: true; yadro?: string;
}
export const DEAL_DEFS: DealDef[] = [
  { id: "doma_v_zamke", rod: "doma", mesta: ["zamok"], polno: true },
  { id: "knigi_i_schyot", rod: "doma", mesta: ["zamok"], polno: true, yadro: "точная ведомость" },
  { id: "sud_i_skhod", rod: "doma", mesta: ["zamok"], iliDerevnya: true, polno: true, yadro: "разбор жалоб" },
  { id: "arkhiv_i_predaniya", rod: "doma", mesta: ["zamok"] },
  { id: "obezd_derevni", rod: "po_vladeniyu", mesta: [], derevnya: true, polno: true },
  { id: "kromka", rod: "po_vladeniyu", mesta: ["kromka", "verkhnyaya"], polno: true },
  { id: "osmotr_rabot", rod: "po_vladeniyu", mesta: [], raboty: true, polno: true },
  { id: "mezha_i_pokosy", rod: "po_vladeniyu", mesta: ["pokosy"] },
  { id: "v_stavku", rod: "za_predelami", mesta: [], vne: ["doroga", "stavka"] },
  { id: "k_sosedyam", rod: "za_predelami", mesta: [], vne: ["sosed"], polno: true },
  { id: "k_lesnym", rod: "za_predelami", mesta: ["kromka"] },
  { id: "v_vadelu", rod: "za_predelami", mesta: [], vne: ["doroga"], dekad: 6 },
  { id: "smotr_po_ledokhodu", rod: "kalendarnoe", mesta: [], vne: ["doroga", "stavka"], pora: ["ledokhod"], polno: true },
  { id: "osenniy_torg", rod: "kalendarnoe", mesta: [], vne: ["doroga", "stavka"], pora: ["torg"] },
  { id: "vyezdnoy_sud", rod: "kalendarnoe", mesta: ["zamok"], iliDerevnya: true, pora: ["sanny_put"] },
];
export const dealDef = (id: DealId): DealDef => {
  const d = DEAL_DEFS.find((x) => x.id === id);
  if (!d) throw new Error(`В списке дел нет дела ${id}`);
  return d;
};
// Дело по умолчанию: Сенешаль дома. Им закрывается декада, на которую план ничего не назвал.
export const DELO_DOMA: DealId = "doma_v_zamke";
