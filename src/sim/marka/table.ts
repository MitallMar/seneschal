// Модель стола (задача И36; замысел — docs/design/stol.md и docs/design/srez.md, 5.3): функция «состояние → модель стола» без отрисовки.
// Стол — то, что видит игрок: места и их ступени, гнёзда фишек, жетоны на дорожке, следы на местах. Экран (И25) только рисует модель и ничего не решает.
// Нет картинки без источника в симе: у каждого блока — номер строки описи, из которой он взят (stroka). Скрытого на столе нет:
// лихо и шкалы сил — по записям Сенешаля, запасы — по докладу. Модель состояние не меняет и натуру людей не разворачивает.
import type { DeckPlace, PlaceShare } from "../../data/deck";
import { CARD_WHEN, DECK_PLACES } from "../../data/deck";
import type { Channel } from "../../data/types";
import type { Clarity } from "../../data/threads";
import { STATE_WORDS } from "../../data/conditions";
import { FORCES } from "../../data/forces";
import type { Pora } from "../../data/marka/calendar";
import { DEREVNI, type Derevnya } from "../../data/marka/people";
import { PLACE_STEPS, PLACE_THREATS, placeDef, workDef, type PlaceStep } from "../../data/marka/places";
import { EAR_POSTS } from "../../data/marka/ramka";
import { SIDES, TRUST_STEPS, type SideId } from "../../data/marka/sides";
import { TOKEN_WORDS, tokenDef } from "../../data/marka/tokens";
import { sostoyanieSlovo } from "./derive";
import { BALANCE as B } from "../balance";
import { chelovek, poraOf, schyotKogda, seatOf, type Marka, type PersonId, type Zheton } from "./state";
import { dorozhka, naLgote, poDokladu, postSlovo, pustyeIzby, rukiText, slavaVidno, slovoDerevniText, vekhi, zapasText, zhiloy, type Vekha } from "./derive";

// Фишка в гнезде места: человек и чем он здесь — ведёт место, мастер, свой человек Сенешаля, сам Сенешаль, гость.
export interface Fishka { stroka: number; kto: PersonId; imya: string; rol: string }
// uOkolitsy — сколько семей волны пришлых ждёт у околицы этой деревни (И37г2).
export interface DerevnyaStola { stroka: number; dvorov: number; naLgote: number; pustykh: number; slovo: string; ukrytie: string; ruki: string; doverie: string | null; uOkolitsy: number }
export interface MestoStola {
  stroka: 3; id: DeckPlace; name: string; stupen: PlaceStep; stupenSlovo: string; dolya: PlaceShare; ugroza: string[];
  raboty: { id: string; name: string; sdelano: number }[]; novoe: string[]; osveshcheno: boolean; gnezdoLikha: boolean;
  gnyozda: Fishka[]; sledy: { stroka: 22; kanal: Channel; yasnost: Clarity; text: string }[]; derevnya?: DerevnyaStola;
}
export interface ZhetonStola { stroka: 18; id: number; chto: string; komu: string; slovo: string; sostoyanie: string; prichina?: string; dekada?: number }
export interface StolModel {
  vremya: { stroka: 1; god: number; mesyats: number; dekada: number; otrezok: number; pora: Pora; poraSlovo: string };
  mesta: MestoStola[];
  dorozhka: { stroka: 18; god: number; mesyats: number; pora: Pora; poraSlovo: string; kalendar: string[]; zhetony: ZhetonStola[] }[];
  vekhi: { stroka: number; id: Vekha; text: string; vypolneno: boolean }[];
  avtoritet: { stroka: 19; v: number; potolok: number };
  storony: { stroka: 14; id: SideId; name: string; doverie: string | null }[];
  sily: { stroka: 23; sila: string; shkaly: { name: string; stupen: string }[] }[];
  khozyaystvo: { stroka: 26; khleb: string; seno: string; serebro: number; myod: number; vosk: number; shkury: number; lesnoe: number };
  kromka: { stroka: 17; natisk: string; dolgKazny: number };
  likho: { stroka: 23; stupen: string; gnyozda: DeckPlace[] };
  slava: { stroka: 31; frazy: string[] };
  ochered: { stroka: 28; id: number; card?: string; zhdyot: boolean }[];
  seneschal: { stroka: 25; gde: string; delo?: string };
}

const UKRYTIE: Record<string, string> = { net: "нет", tyn: "тын", tyn_i_yamy: "тын и ямы", ostrog: "острог или храм-убежище" };
const trust = (id: string | null): string | null => (id ? TRUST_STEPS.find((t) => t.id === id)!.name : null);
// Кому жетон — словами списка жетонов («воеводе», «заимодавцу»); жетон человеку — его именем.
const komuSlovo = (m: Marka, z: Zheton): string => ("chelovek" in z.komu ? chelovek(m, z.komu.chelovek).polnoe : tokenDef(z.vid).komuText);
const zhetonStola = (m: Marka, z: Zheton): ZhetonStola => ({
  stroka: 18, id: z.id, chto: z.chto, komu: komuSlovo(m, z), slovo: TOKEN_WORDS[z.slovo], sostoyanie: sostoyanieSlovo(z),
  ...(z.prichina ? { prichina: z.prichina } : {}), ...(z.srok.dekada ? { dekada: z.srok.dekada } : {}),
});
function derevnyaStola(m: Marka, d: Derevnya): DerevnyaStola {
  const dvory = m.dvory.filter((x) => x.derevnya === d);
  return {
    stroka: 4, dvorov: dvory.filter(zhiloy).length, naLgote: dvory.filter((x) => zhiloy(x) && naLgote(m, x)).length, pustykh: pustyeIzby(m, d).length,
    slovo: slovoDerevniText(m, d), ukrytie: `${UKRYTIE[m.kromka.ukrytie[d]]}${m.kromka.tynGniyot?.includes(d) ? " (подгнил)" : ""}`, ruki: rukiText(m, d), doverie: trust(m.storony[d]),
    uOkolitsy: m.gosti.filter((g) => g.rod === "volna" && g.gde === d).length,
  };
}
// Кто стоит фишкой в гнезде места: ведущие, свои люди Сенешаля по месту службы, гости и сам Сенешаль.
function gnyozda(m: Marka, id: DeckPlace): Fishka[] {
  const out: Fishka[] = [], dob = (stroka: number, kto: PersonId, rol: string) => {
    const p = chelovek(m, kto);
    if (!p.net) out.push({ stroka, kto, imya: p.polnoe, rol });
  };
  for (const kto of m.mesta[id].vedut) { const s = seatOf(m, kto); dob(s ? 11 : 3, kto, s ? postSlovo(m, s) : chelovek(m, kto).sluzhba ?? "ведёт место"); }
  for (const u of m.ushi) if (EAR_POSTS.find((e) => e.id === u.gde)?.mesto === id) dob(13, u.kto, `свой человек: ${EAR_POSTS.find((e) => e.id === u.gde)!.name}`);
  for (const gost of m.gosti) if (gost.gde === id) dob(30, gost.kto, "гость");
  if (m.seneschal.gde === id) dob(25, m.seneschal.kto, "Сенешаль");
  return out;
}
function mestoStola(m: Marka, id: DeckPlace): MestoStola {
  const x = m.mesta[id], osv = x.osveshchenoDo;
  return {
    stroka: 3, id, name: DECK_PLACES.find((p) => p.id === id)!.name, stupen: x.stupen, stupenSlovo: PLACE_STEPS.find((s) => s.id === x.stupen)!.name, dolya: x.dolya,
    ugroza: placeDef(id).ugroza.map((u) => PLACE_THREATS[u]), raboty: x.raboty.map((r) => ({ id: r.id, name: workDef(r.id).name, sdelano: r.sdelano })), novoe: [...x.novoe],
    osveshcheno: !!osv && schyotKogda(osv) >= schyotKogda(m.vremya), gnezdoLikha: m.zapisi.likho.gnyozda.includes(id), gnyozda: gnyozda(m, id),
    // на столе лежит только то, что видно с места: след канала «место» и громкое
    sledy: m.sledy.filter((s) => !s.pogas && s.nositel.mesto === id && (s.kanal === "mesto" || s.yasnost === "gromko")).map((s) => ({ stroka: 22, kanal: s.kanal, yasnost: s.yasnost, text: s.text })),
    ...(DEREVNI.includes(id as Derevnya) ? { derevnya: derevnyaStola(m, id as Derevnya) } : {}),
  };
}

export function stolModel(m: Marka): StolModel {
  const pora = poraOf(m.vremya), gde = m.seneschal.gde;
  return {
    vremya: { stroka: 1, ...m.vremya, pora, poraSlovo: CARD_WHEN[pora] },
    mesta: DECK_PLACES.map((p) => mestoStola(m, p.id)),
    dorozhka: dorozhka(m).map((x) => ({ stroka: 18, god: x.god, mesyats: x.mesyats, pora: x.pora, poraSlovo: CARD_WHEN[x.pora], kalendar: x.kalendar, zhetony: x.zhetony.map((z) => zhetonStola(m, z)) })),
    vekhi: vekhi(m).map((v) => ({ stroka: v.id === "дворы" ? 4 : v.id === "смотр" || v.id === "подать" ? 18 : 3, ...v })),
    avtoritet: { stroka: 19, v: m.avtoritet, potolok: B.marka.avtoritetPotolok },
    storony: SIDES.map((s) => ({ stroka: 14, id: s.id, name: s.name, doverie: trust(m.storony[s.id]) })),
    // шкалы сил — «по последним вестям» из записей Сенешаля, не правда описи
    sily: FORCES.map((f) => ({ stroka: 23, sila: f.name, shkaly: f.scales.filter((s) => m.zapisi.sily[s.id]).map((s) => ({ name: s.name, stupen: m.zapisi.sily[s.id].stupen })) })),
    khozyaystvo: {
      stroka: 26, khleb: zapasText(m, "khleb", true), seno: zapasText(m, "seno", true), serebro: poDokladu(m, "serebro"),
      myod: poDokladu(m, "myod"), vosk: poDokladu(m, "vosk"), shkury: poDokladu(m, "shkury"), lesnoe: poDokladu(m, "lesnoe"),
    },
    kromka: { stroka: 17, natisk: STATE_WORDS.natisk[m.kromka.natisk], dolgKazny: m.kromka.dolgKazny },
    likho: { stroka: 23, stupen: STATE_WORDS.likho[m.zapisi.likho.stupen], gnyozda: [...m.zapisi.likho.gnyozda] },
    slava: { stroka: 31, frazy: slavaVidno(m) },
    ochered: m.stol.map((d) => ({ stroka: 28, id: d.id, ...(d.card ? { card: d.card } : {}), zhdyot: d.zhdyot })),
    seneschal: { stroka: 25, gde: gde in m.mesta ? DECK_PLACES.find((p) => p.id === gde)!.name : gde, ...(m.seneschal.delo ? { delo: m.seneschal.delo } : {}) },
  };
}
