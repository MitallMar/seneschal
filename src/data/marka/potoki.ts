// Хозяйство месяца и мир — данные среза «Один месяц» (задача И37г1; замысел — docs/design/svyazi.md, разделы 4.1, 39.3, 44; srez.md, раздел 29).
// Поток — что место даёт замку и в какую пору; расход — на что уходит запас; погода месяца и вести мира — что приходит на стыке месяцев.
// Чисел здесь нет: сколько пудов, возов и монет — ручки раздела marka в src/sim/balance.ts, поток называет свою ручку по имени.
import type { DeckPlace } from "../deck";
import type { Pora } from "./calendar";
import type { PlaceThreat } from "./places";

// ---------- приход: потоки мест (44.2) ----------
export type PotokChto = "khleb" | "seno" | "serebro" | "myod" | "vosk" | "shkury" | "lesnoe";
export const POTOK_MERY: Record<PotokChto, { name: string; mera: string }> = {
  khleb: { name: "хлеб", mera: "пуд." }, seno: { name: "сено", mera: "воз." }, serebro: { name: "серебро", mera: "мон." }, myod: { name: "мёд", mera: "пуд." },
  vosk: { name: "воск", mera: "пуд." }, shkury: { name: "шкуры", mera: "шт." }, lesnoe: { name: "лесное добро", mera: "воз." },
};
// Ручка потока — имя числа в разделе marka.
export type PotokRuchka =
  | "obrokKhleb" | "obrokSeno" | "obrokSerebro" | "pomolMesyats" | "mytoMesyats" | "korchmaMesyats" | "myodMesyats" | "voskGod" | "shkuryMesyats" | "lesnoeGod";
// mesto — чья ступень и чей ведущий правят отдачу; «derevnya» — сама деревня: её староста. pory — в какие поры поток идёт («vsegda» — круглый год);
// mesyats — в какой месяц поры: первый, последний или каждый. sDvora — поток с двора: считается по дворам не на льготе, по достатку, у каждой деревни — свой староста.
// pogoda — что из погоды года правит поток: урожай — пашню, покос — сено.
export interface Potok {
  id: string; name: string; mesto: DeckPlace | "derevnya"; chto: PotokChto; pory: Pora[] | "vsegda"; mesyats: "pervyy" | "posledniy" | "kazhdyy"; sDvora?: true;
  ruchka: PotokRuchka; pogoda?: "urozhay" | "pokos";
}
// Оброк — по лору десятая часть: хлебом с жатвы, сеном с покоса, серебром после жатвы, к торгу (lore2, kanon/10-dengi.md, 9). Помол исполу — пока мелют новь;
// мыто — по открытой воде; сбор с корчмы — круглый год; мёд — в межень, воск — с жатвы; шкуры и лесное добро — зимний бой и санный путь.
export const POTOKI: Potok[] = [
  { id: "obrok_khleb", name: "оброк хлебом", mesto: "pashnya", chto: "khleb", pory: ["zhatva"], mesyats: "pervyy", sDvora: true, ruchka: "obrokKhleb", pogoda: "urozhay" },
  { id: "obrok_seno", name: "оброк сеном", mesto: "pokosy", chto: "seno", pory: ["mezhen"], mesyats: "pervyy", sDvora: true, ruchka: "obrokSeno", pogoda: "pokos" },
  { id: "obrok_serebro", name: "оброк серебром", mesto: "derevnya", chto: "serebro", pory: ["zhatva"], mesyats: "posledniy", sDvora: true, ruchka: "obrokSerebro" },
  { id: "pomol", name: "помол исполу", mesto: "melnitsa", chto: "khleb", pory: ["zhatva", "torg"], mesyats: "kazhdyy", ruchka: "pomolMesyats" },
  { id: "myto", name: "мыто перевоза", mesto: "perevoz", chto: "serebro", pory: ["sev", "mezhen", "zhatva", "torg"], mesyats: "kazhdyy", ruchka: "mytoMesyats" },
  { id: "sbor_korchmy", name: "сбор с корчмы", mesto: "korchma", chto: "serebro", pory: "vsegda", mesyats: "kazhdyy", ruchka: "korchmaMesyats" },
  { id: "myod", name: "мёд с бортей", mesto: "borti", chto: "myod", pory: ["mezhen"], mesyats: "kazhdyy", ruchka: "myodMesyats" },
  { id: "vosk", name: "воск с бортей", mesto: "borti", chto: "vosk", pory: ["zhatva"], mesyats: "pervyy", ruchka: "voskGod" },
  { id: "shkury", name: "шкуры зимнего боя", mesto: "kromka", chto: "shkury", pory: ["sanny_put", "zima"], mesyats: "kazhdyy", ruchka: "shkuryMesyats" },
  { id: "lesnoe", name: "лесное добро", mesto: "kromka", chto: "lesnoe", pory: ["sanny_put"], mesyats: "pervyy", ruchka: "lesnoeGod" },
];
// Расход замка (44.2): прокорм — хлебом; сено — коням и скоту, пока скот в стойле; жалованье — серебром.
export type RaskhodId = "prokorm" | "stoylo" | "zhalovanye";
export const RASKHODY: { id: RaskhodId; name: string; chto: PotokChto }[] = [
  { id: "prokorm", name: "прокорм замка", chto: "khleb" }, { id: "stoylo", name: "сено коням и скоту", chto: "seno" }, { id: "zhalovanye", name: "жалованье", chto: "serebro" },
];
// Добро к торгу и чем его меряют: цена — ручка marka (у воска — середина «от» и «до»).
export const DOBRO: PotokChto[] = ["myod", "vosk", "shkury", "lesnoe"];

// ---------- погода месяца (4.1, пункт 2) ----------
// text — слова повода: условие карточки с теми же словами находит именно эту погоду («первый лёд», «мороз»); у погоды без повода в колоде — свои слова.
// chasto — как часто выпадает: веса — ручки marka.pogodaObychno, pogodaByvaet, pogodaRedko. mesyats — погода только первого или последнего месяца поры.
// khleb и seno — что погода делает с урожаем года и с покосом: +1 — к добру, −1 — к худу; ugrozy — какие угрозы мест она будит (39.4).
export type Chasto = "obychno" | "byvaet" | "redko";
export interface Pogoda {
  id: string; text: string; pora: Pora; chasto: Chasto; mesyats?: "pervyy" | "posledniy"; khleb?: 1 | -1; seno?: 1 | -1; ugrozy?: PlaceThreat[];
}
export const POGODA: Pogoda[] = [
  { id: "ledokhod_rovnyy", text: "лёд сошёл ровно", pora: "ledokhod", chasto: "obychno" },
  { id: "polovodye", text: "половодье: брода нет, перевоз один", pora: "ledokhod", chasto: "byvaet", ugrozy: ["razliv", "voda"] },
  { id: "lyod_ne_derzhit", text: "лёд не держит: повитуха из ставки не доедет", pora: "ledokhod", chasto: "byvaet" },
  { id: "sev_v_srok", text: "сев в срок", pora: "sev", chasto: "obychno" },
  { id: "pozdnyaya_vesna", text: "поздняя весна: сеяли в холодную землю", pora: "sev", chasto: "byvaet", khleb: -1 },
  { id: "tyoplaya_vesna", text: "тёплая весна: всходы дружные", pora: "sev", chasto: "byvaet", khleb: 1 },
  { id: "leto_kak_leto", text: "лето как лето", pora: "mezhen", chasto: "obychno" },
  { id: "vyodro", text: "вёдро: сено сохнет в день", pora: "mezhen", chasto: "byvaet", seno: 1 },
  { id: "dozhdi_v_pokos", text: "дожди в покос", pora: "mezhen", chasto: "byvaet", seno: -1 },
  { id: "sush", text: "сушь: хлеба горят", pora: "mezhen", chasto: "redko", khleb: -1, ugrozy: ["ogon"] },
  { id: "zhatva_v_srok", text: "жатва в срок", pora: "zhatva", chasto: "obychno" },
  { id: "dozhdi_v_zhatvu", text: "дожди в жатву: хлеб мокнет в снопах", pora: "zhatva", chasto: "byvaet", khleb: -1 },
  { id: "yasnaya_osen", text: "ясная осень: убрали до зерна", pora: "zhatva", chasto: "byvaet", khleb: 1 },
  { id: "dorogi_sukhie", text: "дороги сухие: обозы идут", pora: "torg", chasto: "obychno" },
  { id: "rannie_kholoda", text: "ранние холода", pora: "torg", chasto: "byvaet" },
  { id: "pervyy_lyod", text: "первый лёд", pora: "sanny_put", chasto: "obychno", mesyats: "pervyy" },
  { id: "lyod_vstal", text: "лёд встал", pora: "sanny_put", chasto: "obychno", mesyats: "posledniy" },
  { id: "zima_kak_zima", text: "зима как зима", pora: "zima", chasto: "obychno" },
  { id: "moroz", text: "мороз", pora: "zima", chasto: "byvaet" },
  { id: "ottepel", text: "оттепель", pora: "zima", chasto: "byvaet" },
  { id: "meteli", text: "метели: дороги замело", pora: "zima", chasto: "byvaet" },
];
// Какая угроза места чем бьёт — словами беды: место на ступень вниз. Недород и дожди ступень не роняют: они уже в урожае года и в покосе.
// Остальные угрозы (зверь, лихо, сосед, драки) будят кромка, лихо и карточки.
export const BEDY_POGODY: Partial<Record<PlaceThreat, string>> = { razliv: "разлив", voda: "вода прибыла", ogon: "пожар" };

// ---------- вести мира (4.1, пункт 2) ----------
// Весть, указ или беда мира: приходит на стыке месяцев, держится несколько месяцев и уходит. text — слова повода: по ним карточка находит весть.
// pory — когда весть может прийти; khudaya — после неё мир даёт передышку (как бюджет давления у генератора мира прототипа).
export type VestRod = "vest" | "ukaz";
export interface Vest { id: string; rod: VestRod; text: string; pory: Pora[] | "vsegda"; khudaya?: true }
export const VESTI: Vest[] = [
  { id: "marki_prodayut", rod: "vest", text: "по корчмам говорят, что воевода продаёт пустые марки графам", pory: "vsegda", khudaya: true },
  { id: "obeshchanie_lesa", rod: "vest", text: "старики помнят «обещание»: лес сто лет не тронется; срок вышел", pory: "vsegda", khudaya: true },
  { id: "sezd_dal_deneg", rod: "vest", text: "съезд у его светлости дал денег на остроги", pory: ["sanny_put"] },
  { id: "golod_za_rekoy", rod: "vest", text: "голод за рекой: беглые идут к кромке", pory: ["ledokhod", "sev", "torg"] },
  { id: "ukaz_szhigat", rod: "ukaz", text: "указ велит сжигать; палата берёт пеню", pory: "vsegda", khudaya: true },
];
// Дни, когда люди в сборе, по календарю: сход — на осеннем торгу (svyazi.md, 31). Свадьбы и поминки придут с нитями и дворами.
export const SKHOD_PORA: Pora = "torg";

// Сена до травы не хватает — это приходит делом (И37е): карточку кладёт слой хозяйства, сборщик её не тянет.
export const SENO_KARTOCHKA = "seno_do_travy";
// Следом за ним — 63 «Сена служилым не дам» (ответ автора по И37е, 2): служилым сена не досталось — варианты 178 с единицы, — а у старосты обида на десятника.
export const SENO_SLUZHILYM = "sena_sluzhilym_ne_dam", SENO_NE_SLUZHILYM = [2, 3, 4];
