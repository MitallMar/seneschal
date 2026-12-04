// Силы в движке — данные среза «Один месяц» (задача И37г4; замысел — docs/design/sily.md, разделы 3, 6, 7, 9, 14 и 15; svyazi.md, 18; srez.md, раздел 41).
// Сами силы — src/data/forces.ts, карточки ходов и опор — колода (95–122). Здесь — то, чего они не называют полями, а движку хода нужно: где ход случается;
// чьи весы решают, как лёг скрытый ход, и что на них лежит; какой указ кладёт жетон; что сила может узнать о марке через своё окно; срок опор; слова приговора
// и вины; о каких решениях Сенешаля идёт молва. Чисел здесь нет: шансы, сроки и пороги — ручки раздела marka в src/sim/balance.ts. Правила — src/sim/marka/sily.ts.
import type { DeckCard, DeckPlace, ForceId, ForceScaleId, Outside } from "../deck";
import type { SecretId } from "../forces";
import type { Chasha } from "../threads";
import type { Pora } from "./calendar";

// ---------- где ход случается ----------
// Открытый ход приходит туда, где его встретят: гонец — к воротам замка, воевода и сборщица — в ставке, сосед — в деревне. Там, где Сенешаль, ход — эпизод окна;
// нет его там — ход встречает тот, на кого он оставил марку (sily.md, 10.7). Скрытый ход идёт в тени: место — для следов.
export const GDE_KHOD: Record<string, DeckPlace | Outside> = {
  kniga_protiv_dela: "zamok", podvody_sena_ostrozhku: "zamok", pishi_ukhodyashchikh: "zamok", podyachiy_v_pomoshch: "zamok", otsrochka_u_sborshchitsy: "stavka",
  milost_po_nuzhde: "zamok", smotr_po_ledokhodu: "stavka", sluzhilykh_na_dorogu: "zamok", revizor: "zamok", penya_i_vygovor: "zamok", smanit_dvor: "verkhnyaya",
  sosed_v_gostyakh: "zamok", rassprosy_na_torgu: "stavka", ishchut_kto_napishet: "zamok", poit_sluzhilykh: "stavka", pismo_v_palatu: "stavka", dary_pistsam: "stavka",
  skupit_dolgi: "korchma", kormit_likho: "perevoz", priezzhiy_igrok: "korchma", pustit_slukh: "korchma", nayti_obizhennogo: "verkhnyaya", podderzhat_togo_kto_metit: "zamok",
  lovushka_s_doley: "korchma",
};
// Ход по календарю (sily.md, раздел 9): встреча стоит на дорожке каждый год и месячного хода силы не занимает — смотр по ледоходу.
export const KALENDARNYE: string[] = ["smotr_po_ledokhodu"];

// ---------- немой ход (sily.md, 6.3, поле «Исполнение») ----------
// Скрытый ход — половина карточки: вариантов у игрока нет. Как он лёг, решают весы человека, названного в «Исполнении»: исполнителя силы или того,
// к кому она пришла. reshaet — слот карточки, чьи это весы; vverkh и stop — метки словаря портрета и память обиды или добра, как у «решает другой» нитей;
// da и net — как это зовётся в записи. Слота нет — ход ложится без весов: письмо написано, слух пущен. uznat — ход «узнать»: сила берёт его, когда знает мало;
// okno — что через него видно (FAKTY). agent — ход вербует: у силы прибавляется агент.
export type Okno = "sluzhba" | "bumaga" | "lyudi";
export interface NemoyKhod { reshaet?: string; vverkh?: Chasha[]; stop?: Chasha[]; da: string; net: string; uznat?: true; okno?: Okno[]; agent?: true }
export const NEMYE: Record<string, NemoyKhod> = {
  rassprosy_na_torgu: { reshaet: "староста", vverkh: ["obshchitelnost+", "obida"], stop: ["vernost"], da: "выкладывает, что знает", net: "отмалчивается", uznat: true, okno: ["bumaga", "sluzhba"] },
  ishchut_kto_napishet: { reshaet: "советник", vverkh: ["chestolyubie+", "chestnost-", "obida"], stop: ["vernost", "sovest"], da: "соглашается писать", net: "отказывает", uznat: true, agent: true },
  poit_sluzhilykh: { reshaet: "служилый", vverkh: ["obshchitelnost+", "poryadok-"], stop: ["vernost"], da: "болтает за чаркой", net: "молчит", uznat: true, okno: ["sluzhba", "lyudi"] },
  pismo_v_palatu: { da: "письмо ушло", net: "писать не о чем" },
  dary_pistsam: { reshaet: "подьячий", vverkh: ["dengi", "chestnost-"], stop: ["sovest", "chestnost+"], da: "берёт", net: "возвращает дар" },
  skupit_dolgi: { da: "долги скуплены", net: "скупать нечего" },
  kormit_likho: { reshaet: "вожак", vverkh: ["dengi", "smelost+"], stop: ["strakh"], da: "шалит сверх уговора", net: "шалит с оглядкой" },
  priezzhiy_igrok: { reshaet: "служилый", vverkh: ["poryadok-", "terpenie-"], stop: ["smelost-", "vernost"], da: "садится играть", net: "не садится" },
  pustit_slukh: { da: "слух пошёл", net: "слух не пошёл" },
  nayti_obizhennogo: { reshaet: "обиженный", vverkh: ["obida", "gordost+"], stop: ["vernost", "sovest"], da: "соглашается", net: "отказывает", agent: true },
  podderzhat_togo_kto_metit: { reshaet: "хозяин нити", vverkh: ["chestolyubie+", "chestnost-"], stop: ["vernost", "chestnost+"], da: "берёт подсказку", net: "отказывается", agent: true },
  lovushka_s_doley: { da: "ловушка поставлена", net: "ставить не на кого" },
};

// Какому ходу какое знание даёт вес (sily.md, 6.1, шаг 3): сила бьёт туда, где знает слабое место. Род сведения — FAKTY, «reshenie» — молва о худом решении
// Сенешаля, «tayna» — его тайна.
export const ZNANIE_KHODA: Record<string, SvedRod[]> = {
  kniga_protiv_dela: ["dvory_ukhodyat"], pishi_ukhodyashchikh: ["dvory_ukhodyat"], podyachiy_v_pomoshch: ["nedoimka", "legko"], rassprosy_na_torgu: ["nedoimka", "dvory_ukhodyat"],
  sluzhilykh_na_dorogu: ["likho"], pismo_v_palatu: ["tayna"], skupit_dolgi: ["dolgi"], nayti_obizhennogo: ["obizhennyy", "reshenie"], smanit_dvor: ["dvory_ukhodyat", "tyn"],
  priezzhiy_igrok: ["konnykh_malo"], kormit_likho: ["likho"], pustit_slukh: ["dvory_ukhodyat", "golod"],
};
// Ходы, которыми палата отвечает на недоимку в своей книге (svyazi.md, 32.3): присматривается — проверка, расспросы, подьячий в помощь.
export const OTVET_NA_NEDOIMKU: string[] = ["podyachiy_v_pomoshch", "rassprosy_na_torgu", "kniga_protiv_dela"];
// Ходы, что возвращаются без оглядки на срок повтора: ответ на вскрывшееся и донос.
export const BEZ_POVTORA: string[] = ["penya_i_vygovor", "pismo_v_palatu", "revizor"];
// С какой ступени напора Ратша приезжает сам (118: «чаще „давит“ и „ва-банк“»).
export const SOSED_V_GOSTYAKH_S = "давит";

// ---------- указ — жетон на дорожке (sily.md, 6.2, «требование»; svyazi.md, 36) ----------
// Ход «требование» кладёт жетон «указ» со сроком; ответ Сенешаля его закрывает или срывает. zheton — как жетон зовётся; pora — срок по словам карточки
// («до торга»), без неё — до конца нынешней поры; varianty — что вариант делает с жетоном: исполнен, отказано, пусто — жетон лежит до срока
// (у отказа, что карточка уже записала своим полем, — тоже пусто).
export type UkazItog = "ispolnen" | "otkaz" | null;
export const UKAZY: Record<string, { zheton: string; pora?: Pora; varianty: UkazItog[] }> = {
  podvody_sena_ostrozhku: { zheton: "подводы сена острожку", varianty: ["ispolnen", "ispolnen", "ispolnen", null] },
  pishi_ukhodyashchikh: { zheton: "пиши уходящих", varianty: ["ispolnen", "ispolnen", "ispolnen", "otkaz"] },
  sluzhilykh_na_dorogu: { zheton: "служилых на дорогу", pora: "torg", varianty: ["ispolnen", "ispolnen", "otkaz", "ispolnen"] },
};
export const UKAZ_NE_ISPOLNEN = "указ не исполнен";

// ---------- что сила может узнать о марке (sily.md, 7.1–7.2) ----------
// Факт — то, что видно через окно: служба и дорога — воеводе и служилым; бумага и серебро — палате; люди и их слабости — Ратше. protiv — факт против Сенешаля:
// им можно ударить — доносом, проверкой, расспросом. Правда ли факт сейчас, спрашивает движок (sily.ts): здесь — слова и окно.
export type FaktId = "yamy" | "konnykh_malo" | "tyn" | "zhalovanye" | "golod" | "dvory_ukhodyat" | "nedoimka" | "likho" | "dolgi" | "obizhennyy" | "legko";
export const FAKTY: { id: FaktId; text: string; okno: Okno[]; protiv?: true }[] = [
  { id: "yamy", text: "ямы на тропах недорыты", okno: ["sluzhba"], protiv: true },
  { id: "konnykh_malo", text: "конных к смотру мало", okno: ["sluzhba"], protiv: true },
  { id: "tyn", text: "у деревни тына нет", okno: ["sluzhba", "lyudi"], protiv: true },
  { id: "zhalovanye", text: "служилым не плачено", okno: ["sluzhba", "lyudi"], protiv: true },
  { id: "golod", text: "в замке урезали паёк", okno: ["lyudi"], protiv: true },
  { id: "dvory_ukhodyat", text: "дворы уходят из марки", okno: ["bumaga", "lyudi"], protiv: true },
  { id: "nedoimka", text: "за маркой недоимка в книге палаты", okno: ["bumaga"], protiv: true },
  { id: "likho", text: "на дороге у марки шалят", okno: ["sluzhba"], protiv: true },
  { id: "dolgi", text: "люди марки в долгах", okno: ["lyudi"] },
  { id: "obizhennyy", text: "в марке есть обиженные на Сенешаля", okno: ["lyudi"] },
  { id: "legko", text: "подать в худой год заплачена без натуги", okno: ["bumaga"], protiv: true },
];
export const faktDef = (id: FaktId) => FAKTY.find((f) => f.id === id)!;
// Род сведения, что пришло не через окно: молва о решении Сенешаля, тайна, письмо другой силы.
export type SvedRod = FaktId | "reshenie" | "tayna";

// ---------- опоры: когда выпадают (sily.md, раздел 9) ----------
// god: «posledniy» — последний год испытания, число — этот год акта, без него — каждый год. В месяц опоры сила другого хода не делает.
export const OPORY: { card: string; sila: ForceId; pora: Pora; dekada: number; god?: number | "posledniy" }[] = [
  { card: "novoe_tryokhletye_voevody", sila: "svetlost", pora: "ledokhod", dekada: 1, god: "posledniy" },
  { card: "glavnyy_khod_ratshi", sila: "ratsha", pora: "torg", dekada: 1, god: 2 },
  { card: "schyot_dvorov_na_meste", sila: "svetlost", pora: "sanny_put", dekada: 1, god: "posledniy" },
  { card: "prigovor_goda", sila: "svetlost", pora: "sanny_put", dekada: 3 },
];
// Слова приговора года — как у исходов опоры (forces.ts, anchors): тест сверяет их с опорой.
export const PRIGOVOR = {
  dovolen: "доволен", naZametke: "на заметке", poslednee: "последнее слово", vladetel: "утвердить владетелем", prositelyu: "отдать марку просителю", dosrochno: "досрочный приговор",
} as const;
export type PrigovorSlovo = (typeof PRIGOVOR)[keyof typeof PRIGOVOR];
// Что палата ставит в вину на приговоре первых лет: слова для записи; сколько весит — движок.
export const PRIGOVOR_KHUDOE = {
  podatSorvana: "подать сорвана", nedoimka: "недоимка в книге", smotrSorvan: "смотр с недоимкой", dvorovMenshe: "дворов меньше, чем год назад", nedovolna: "палата недовольна",
  naIskhode: "терпение палаты на исходе", podozrevaet: "палата подозревает",
} as const;
// Исходы главного хода Ратши и счёта дворов — именами исходов опор колоды (120, 121).
export const GLAVNYY_KHOD = { donos: "донос с уликой", doroga: "пустая дорога", derevnya: "деревня уходит", chelobitye: "челобитье на съезде", nichego: "ничего не готово" } as const;
export const SCHYOT_DVOROV = { skhoditsya: "книга сходится", menshe: "дворов меньше, чем в книге, и это было в отписках", pripiska: "приписка вскрылась", bolshe: "дворов больше, чем в книге" } as const;
export const TRYOKHLETYE = { ostalsya: "воевода остался", novyy: "пришёл новый", ratshin: "новый — из своих Ратши" } as const;

// ---------- вина (106 «Пеня и выговор»: слот текста {вина}) ----------
// За что указ: недоимка, умолчанный излишек, ложь в отписке, доля у лиха — словом в винительном падеже. Тайна, которой нет в списке, — «ложь в книге».
export type Vina = "nedoimka" | SecretId;
export const VINY: Partial<Record<Vina, string>> = {
  nedoimka: "недоимку", izlishek: "утаённый излишек", lozh_v_otpiske: "ложь в книге", dolya_u_likha: "долю у лихих людей", posul_predstavitelyu: "посул человеку палаты",
  kormil_lozhyu: "ложные вести",
};
export const VINA_PO_UMOLCHANIYU = "ложь в книге";
export const SLOT_VINA = "вина";

// ---------- молва о решениях Сенешаля (ответ автора на вопрос И37б, 3; svyazi.md, 13.5 и 42) ----------
// О чём молвы нет: свой человек говорит с Сенешалем с глазу на глаз; ответ на ход силы она знает и так.
export const BEZ_MOLVY = (c: DeckCard): boolean => c.id === "svoi_ushi" || c.kind === "khod" || c.kind === "opora" || !!c.skryto;
// Суд и наказание — решение, по которому округа судит, «по правде» ли здесь судят (42): карточки совета и суда, дело «Суд и сход».
export const RESHENIE_SUDA = (c: DeckCard): boolean => c.theme === "sovet" || c.delo === "sud_i_skhod" || c.delo === "vyezdnoy_sud";
export const MOLVA_RESHENIE = "Сенешаль решил";

// ---------- шкалы: что есть что ----------
// Какая шкала силы — её расположение, какая — своя; у Ратши расположения нет: вес в палате — вторая своя (sily.md, 15.3).
export const SHKALY: Record<ForceId, { raspolozhenie?: ForceScaleId; svoya: ForceScaleId; vtoraya?: ForceScaleId }> = {
  svetlost: { raspolozhenie: "raspolozhenie", svoya: "podozrenie" }, ratsha: { svoya: "napor", vtoraya: "ves" },
};
// Середина шкалы расположения, к которой сила остывает без поводов (sily.md, 3.2).
export const SEREDINA = "ждёт";
// Имя силы в строке записей Сенешаля: с палатой он имеет дело чаще, чем с воеводой.
export const SILA_V_ZAPISYAKH: Record<ForceId, string> = { svetlost: "палата", ratsha: "Ратша" };
