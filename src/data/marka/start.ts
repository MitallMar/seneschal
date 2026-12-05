// Сценарий старта — опись в первый день партии: то, что задано руками (задача И35; замысел — docs/design/svyazi.md, 48.1 и 48.3, решено 28.11.2026).
// Каркас «Одного месяца на бумаге» одинаков у каждого семени; людей, дворы, родство и первые нити соберёт генератор нового ядра (И36).
// Чисел здесь нет: дворы, воспитанники, авторитет и деньги в монетах — ручками в src/sim/balance.ts, раздел marka.
import type { CardWhen, C3Post, DeckPlace, ForceScaleId } from "../deck";
import type { PoleKey, ThreadId } from "../types";
import type { SecretId } from "../forces";
import { PLACE_DEFS, type PlaceStep } from "./places";
import { PRAVA, ZA_GLAVNOGO_PO_UMOLCHANIYU, type EarPost, type PravoId, type PravoStep } from "./ramka";
import { SIDES, type SideId, type Trust } from "./sides";
import type { TokenId } from "./tokens";

// Ядро советника — одна-две черты, как в бумажном месяце: слово и полюса признаков. Остальное — генератор.
export interface CoreSeat { post: C3Post; derevnya?: "nizhnyaya" | "verkhnyaya"; slovo: string; polyusa: PoleKey[]; pol?: "zh" }
// Свой человек на старте: кто он и где служит (svyazi.md, 27.2). yasnost — как видит: взрослый — ясно, мальчишка — смутно.
export interface StartEar { kto: string; iz: "vospitanniki" | "chelyad"; gde: EarPost; yasnost: "yasno" | "smutno" }
// Двор, что на старте говорит об уходе (вести зимы бумажного месяца; решено 28.11.2026, ответ на вопрос И36): у главы нить на ступени, причина — одна из названных
// (VOICE_REASONS). dvor — какой двор берёт сценарий: вдовий на льготе или любой.
export interface StartLeaver { derevnya: "nizhnyaya" | "verkhnyaya"; dvor: "vdoviy_na_lgote" | "lyuboy"; nit: ThreadId; step: string; prichiny: string[] }
// Свадьба старта (ответ автора по сверке И37д, 2): у сына советника нить «свадьба» на ступени сценария; невеста — из другой деревни; свадьбу играют
// в деревне невесты в названную декаду первого месяца; Сенешаля зовут посажённым отцом — на собрании.
export interface StartWedding { otets: { post: C3Post; derevnya: "nizhnyaya" | "verkhnyaya" }; nevestaIz: "nizhnyaya" | "verkhnyaya"; nit: ThreadId; step: string; dekada: number; text: string }
// Поступок до начала партии: что случилось зимой и о чём марка помнит в первый день. metki — по ним его находят условия словаря поводов.
export interface StartDeed { id: string; gde: DeckPlace; text: string; metki: string[] }
export interface StartScenario {
  vremya: { mesyats: CardWhen; god: 1; text: string };
  mesta: Record<DeckPlace, PlaceStep>;
  ukrytie: { nizhnyaya: "tyn" | "net"; verkhnyaya: "tyn" | "net" };
  sovet: CoreSeat[];
  pomoshchniki: string;
  ramka: { prava: Record<PravoId, PravoStep>; zaGlavnogo: C3Post; nakazy: []; nadzor: []; uStola: [] };
  ushi: StartEar[];
  storony: Record<SideId, Trust | null>;
  sily: { scale: ForceScaleId; stupen: string }[];
  likho: { ot: string; do: string };
  natisk: string;
  zhetony: { vid: TokenId; srok: CardWhen; uslovie?: string }[];
  tayna: { id: SecretId; znaet: string };
  // neNaStarte — черты, которых у Сенешаля нет в первый день, хотя правило «против ядра» их не ловит: в партии они могут прийти по делу (srez.md, 12, дополнение к ответу 6)
  seneschal: { vozrast: 48; yadro: string[]; neNaStarte: string[] };
  khozyaystvo: { khleb: string; khlebDo: string; seno: string; senoDo: string; dobro: string[] };
  niti: { post: C3Post; nit: ThreadId; spit: true; text: string }[];
  ukhodyat: StartLeaver[];
  svadba: StartWedding;
  zimoy: StartDeed[];
}
const steps = Object.fromEntries(PLACE_DEFS.map((p) => [p.id, p.start])) as Record<DeckPlace, PlaceStep>;
export const START: StartScenario = {
  vremya: { mesyats: "ledokhod", god: 1, text: "ледоход, первый месяц первого года испытания" },
  // 14 мест: замок исправно, часовня запущена — колокол треснул, шахта брошена, остальное исправно
  mesta: steps,
  // у верхней деревни тын гнилой — укрытия нет
  ukrytie: { nizhnyaya: "tyn", verkhnyaya: "net" },
  // шесть набольших
  sovet: [
    { post: "klyuchnik", slovo: "ключница скупая", polyusa: ["shchedrost-"], pol: "zh" },
    { post: "desyatnik", slovo: "десятник упрямый", polyusa: ["gordost+", "lyubopytstvo-"] },
    { post: "starosta", derevnya: "nizhnyaya", slovo: "староста нижней скупой", polyusa: ["shchedrost-"] },
    { post: "pisar", slovo: "писарь хитрый", polyusa: ["chestnost-"] },
    { post: "starosta", derevnya: "verkhnyaya", slovo: "староста верхней набожная", polyusa: ["vera+"], pol: "zh" },
    { post: "lovchiy", slovo: "ловчий не лжёт", polyusa: ["chestnost+"] },
  ],
  pomoshchniki: "у каждого советника первый помощник — его свой человек; второе место пусто — его ставит Сенешаль (69)",
  // права «как повелось»; наказов, надзора и милости нет; за главного — ключник
  ramka: { prava: Object.fromEntries(PRAVA.map((p) => [p.id, p.start])) as Record<PravoId, PravoStep>, zaGlavnogo: ZA_GLAVNOGO_PO_UMOLCHANIYU, nakazy: [], nadzor: [], uStola: [] },
  ushi: [
    { kto: "старший воспитанник", iz: "vospitanniki", gde: "pisarskaya", yasnost: "yasno" },
    { kto: "истопник", iz: "chelyad", gde: "kukhnya", yasnost: "smutno" },
    { kto: "служанка", iz: "chelyad", gde: "pokoi", yasnost: "yasno" },
  ],
  storony: Object.fromEntries(SIDES.map((s) => [s.id, s.start])) as Record<SideId, Trust | null>,
  // палата: «ждёт» и «присматривается»; Ратша — по sily.md, 15.3
  sily: [
    { scale: "raspolozhenie", stupen: "ждёт" }, { scale: "podozrenie", stupen: "присматривается" },
    { scale: "napor", stupen: "копает" }, { scale: "ves", stupen: "слушают" },
  ],
  // «тихо» или «шалят» — ручка marka.likhoStart
  likho: { ot: "тихо", do: "шалят" },
  natisk: "зверь у кромки",
  zhetony: [
    { vid: "lyudi_k_smotru", srok: "ledokhod" }, { vid: "podat", srok: "torg" }, { vid: "rost_zaimodavtsu", srok: "torg", uslovie: "на марке долг" },
  ],
  tayna: { id: "izlishek", znaet: "Сенешаль; кто ещё — генератор: писарь, если он «чует выгоду», или никто" },
  seneschal: { vozrast: 48, yadro: ["честный хозяин", "правило совести", "мечта о дороге"], neNaStarte: ["popalsya"] },
  khozyaystvo: {
    khleb: "впритык", khlebDo: "до нови", seno: "впритык", senoDo: "до травы",
    dobro: ["мёда немного", "шкуры зимнего боя", "воска мало"],
  },
  // бумажному месяцу нужна одна нить: у писаря «деньги» — спит; её ставит сценарий, если ядро писаря её не дало (48.2)
  niti: [{ post: "pisar", nit: "dengi", spit: true, text: "у писаря «деньги» — спит" }],
  // «два двора говорят об уходе»: у двух глав верхней деревни нить «уйти» на «Собирается»; один из них — вдовий двор на льготе
  ukhodyat: [
    { derevnya: "verkhnyaya", dvor: "vdoviy_na_lgote", nit: "uyti", step: "Собирается", prichiny: ["zver", "negde_spryatatsya"] },
    { derevnya: "verkhnyaya", dvor: "lyuboy", nit: "uyti", step: "Собирается", prichiny: ["zver", "negde_spryatatsya"] },
  ],
  // свадьба (ответ автора по сверке И37д, 2): сын старосты нижней берёт невесту из верхней — третья декада, Сенешаль зван посажённым отцом
  svadba: {
    otets: { post: "starosta", derevnya: "nizhnyaya" }, nevestaIz: "verkhnyaya", nit: "svadba", step: "Сговор", dekada: 3,
    text: "сын старосты нижней берёт невесту из верхней; свадьба — в третью декаду; Сенешаль зван посажённым отцом",
  },
  // зима до начала партии: колокол часовни треснул в мороз — повод «Знамению» наравне с морозом, бедой и недородом
  zimoy: [{ id: "kolokol_tresnul", gde: "chasovnya", text: "колокол на часовне треснул в мороз", metki: ["колокол треснул в мороз", "знамение"] }],
};
