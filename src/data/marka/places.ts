// Места владения и работы на них — данные среза «Один месяц» (задача И35; замысел — docs/design/svyazi.md, разделы 39–40, решено 28.11.2026).
// Место — строка описи состояния 3: ступень, кто ведёт, что даёт и просит по сезонам, угроза. Работа — то, что поднимает место.
// Нового ядра ещё нет: здесь только данные. Числа (сколько рук, сколько монет) — ручками в src/sim/balance.ts, раздел marka.
import type { CardWhen, C3Post, DeckPlace, PlaceShare } from "../deck";
import type { Pora } from "./calendar";

// ---------- ступень места (39.1, 39.3) ----------
export type PlaceStep = "brosheno" | "zapushcheno" | "ispravno" | "krepko";
export const PLACE_STEPS: { id: PlaceStep; name: string; dayot: string }[] = [
  { id: "brosheno", name: "брошено", dayot: "ничего" },
  { id: "zapushcheno", name: "запущено", dayot: "вполовину" },
  { id: "ispravno", name: "исправно", dayot: "как должно" },
  { id: "krepko", name: "крепко", dayot: "с прибавкой" },
];

// ---------- угроза: чем место бьёт беда (39.1) ----------
export type PlaceThreat =
  | "ogon" | "gniloy_tyn" | "razliv" | "likho" | "zver" | "nedorod" | "potrava" | "sosed" | "dozhdi" | "spor" | "voda" | "draki" | "rubka" | "natisk" | "ropot";
export const PLACE_THREATS: Record<PlaceThreat, string> = {
  ogon: "огонь", gniloy_tyn: "гнилой тын", razliv: "разлив", likho: "лихо", zver: "зверь", nedorod: "недород", potrava: "потрава",
  sosed: "сосед косит «под руку»", dozhdi: "дожди", spor: "спор о помоле", voda: "вода прибыла", draki: "драки", rubka: "рубка рядом",
  natisk: "натиск кромки (svyazi.md, 43)", ropot: "без жреца — знамения и ропот",
};

// ---------- кто ведёт ----------
// Ведущий — должность совета (у старосты — какой деревни) или мастер при месте: слот словаря ролей (ROLE_WORDS в deck.ts).
// chto — какой частью места он ведёт, если ведущих двое; pri — условие словами («при жреце»).
export interface PlaceKeeper { post?: C3Post; derevnya?: "nizhnyaya" | "verkhnyaya"; master?: string; chto?: string; pri?: string }
// Что место даёт или просит; kogda — в какие месяцы дорожки года, если карточка замысла их называет.
// mera — чем движок проверяет, получило ли место то, что просит (И37г1): руки деревни в страду, жалованье, дрова, жрец, присмотр, укрытие.
// Без mera просьба остаётся словами: её закрывает работа или карточка (плотина, жернов, лодка, суд).
export type PlaceNeed = "ruki" | "zhalovanye" | "drova" | "zhrets" | "prismotr" | "ukrytie";
export const PLACE_NEEDS: Record<PlaceNeed, string> = {
  ruki: "руки деревень в свой сезон не сняты на другое", zhalovanye: "жалованье выплачено", drova: "делянка даёт дрова", zhrets: "в марке есть жрец",
  prismotr: "место освещено делом Сенешаля или рядом служит свой человек", ukrytie: "у деревни есть укрытие",
};
export interface PlaceFlow { chto: string; kogda?: CardWhen[]; mera?: PlaceNeed }
// start — ступень в первый день партии (svyazi.md, 48.1); startNote — оговорка сценария старта.
export interface PlaceDef {
  id: DeckPlace;
  vedyot: PlaceKeeper[];
  vedyotNote?: string;
  dayot: PlaceFlow[];
  prosit: PlaceFlow[];
  ugroza: PlaceThreat[];
  start: PlaceStep;
  startNote?: string;
  dolya?: PlaceShare;        // доля на старте, если не «целиком своё»: пополам с соседом — отдача вполовину (39.1; И33б)
}

// Четырнадцать мест первого акта (39.2). id — из DECK_PLACES, не меняются.
export const PLACE_DEFS: PlaceDef[] = [
  {
    id: "zamok", vedyot: [{ post: "klyuchnik", chto: "двор и кладовые" }, { post: "desyatnik", chto: "острог и тын" }],
    dayot: [{ chto: "кров" }, { chto: "кладовые" }, { chto: "укрытие своим" }], prosit: [{ chto: "дрова", kogda: ["sanny_put", "zima"], mera: "drova" }, { chto: "починка" }, { chto: "жалованье", mera: "zhalovanye" }],
    ugroza: ["ogon", "gniloy_tyn"], start: "ispravno",
  },
  {
    id: "nizhnyaya", vedyot: [{ post: "starosta", derevnya: "nizhnyaya" }],
    dayot: [{ chto: "дворы: руки, оброк, людей на смотр" }], prosit: [{ chto: "суд" }, { chto: "семена весной", kogda: ["ledokhod", "sev"] }],
    ugroza: ["razliv", "likho"], start: "ispravno", startNote: "укрытие — тын",
  },
  {
    id: "verkhnyaya", vedyot: [{ post: "starosta", derevnya: "verkhnyaya" }],
    dayot: [{ chto: "дворы: руки, оброк, людей на смотр" }], prosit: [{ chto: "укрытие от зверя", mera: "ukrytie" }],
    ugroza: ["zver"], start: "ispravno", startNote: "тын гнилой: укрытия нет",
  },
  {
    id: "pashnya", vedyot: [{ post: "starosta", derevnya: "nizhnyaya" }, { post: "starosta", derevnya: "verkhnyaya" }],
    dayot: [{ chto: "хлеб", kogda: ["zhatva"] }], prosit: [{ chto: "руки в сев и жатву", kogda: ["sev", "zhatva"], mera: "ruki" }],
    ugroza: ["nedorod", "potrava"], start: "ispravno",
  },
  {
    id: "pokosy", vedyot: [{ post: "starosta", derevnya: "nizhnyaya" }, { post: "starosta", derevnya: "verkhnyaya" }],
    dayot: [{ chto: "сено", kogda: ["mezhen"] }], prosit: [{ chto: "руки в межень", kogda: ["mezhen"], mera: "ruki" }],
    ugroza: ["sosed", "dozhdi"], start: "ispravno",
  },
  {
    id: "vypas", vedyot: [{ post: "starosta", derevnya: "nizhnyaya" }, { post: "starosta", derevnya: "verkhnyaya" }],
    dayot: [{ chto: "скот" }], prosit: [{ chto: "пастух" }, { chto: "присмотр" }],
    ugroza: ["zver", "potrava"], start: "ispravno",
  },
  {
    id: "melnitsa", vedyot: [{ master: "мельник" }],
    dayot: [{ chto: "помол исполу — хлебом" }], prosit: [{ chto: "плотина" }, { chto: "жернов" }],
    ugroza: ["razliv", "spor"], start: "ispravno",
  },
  {
    id: "perevoz", vedyot: [{ master: "перевозчик" }],
    dayot: [{ chto: "мыто — серебром" }, { chto: "вести с дороги" }], prosit: [{ chto: "лодка" }, { chto: "канат" }],
    ugroza: ["voda", "likho"], start: "ispravno",
  },
  {
    id: "korchma", vedyot: [{ master: "корчмарь" }],
    dayot: [{ chto: "сбор" }, { chto: "вести" }, { chto: "молва" }], prosit: [{ chto: "присмотр", mera: "prismotr" }],
    ugroza: ["likho", "draki"], start: "ispravno",
  },
  {
    id: "borti", vedyot: [{ master: "бортник" }],
    dayot: [{ chto: "мёд и воск" }], prosit: [],
    ugroza: ["zver", "rubka"], start: "ispravno",
  },
  {
    id: "delyanka", vedyot: [{ post: "klyuchnik", chto: "дрова" }, { post: "lovchiy", chto: "лес" }],
    dayot: [{ chto: "дрова" }, { chto: "лес на срубы" }], prosit: [{ chto: "руки зимой", kogda: ["sanny_put", "zima"], mera: "ruki" }],
    ugroza: [], start: "ispravno",
  },
  {
    id: "kromka", vedyot: [{ post: "desyatnik" }, { post: "lovchiy" }], vedyotNote: "кто чем, решает 64 «Кому кромка»",
    dayot: [{ chto: "головы" }, { chto: "шкуры" }, { chto: "лесное добро" }, { chto: "вести от лесных" }], prosit: [{ chto: "дозор" }, { chto: "ямы" }, { chto: "огни" }],
    ugroza: ["natisk"], start: "ispravno",
  },
  {
    id: "chasovnya", vedyot: [{ post: "starosta", derevnya: "verkhnyaya" }, { post: "zhrets", pri: "при жреце" }],
    dayot: [{ chto: "обряд" }, { chto: "на крепкой ступени — храм-убежище" }], prosit: [{ chto: "жреца", mera: "zhrets" }, { chto: "дрова" }],
    ugroza: ["ropot"], start: "zapushcheno", startNote: "колокол треснул",
  },
  {
    id: "shakhta", vedyot: [],
    dayot: [{ chto: "будущее устье, второй акт" }], prosit: [],
    ugroza: [], start: "brosheno",
  },
];
// Доля места на старте: все четырнадцать — целиком свои; пополам место делает исход карточки (4.2 — мельница после перемера межи).
export const placeShare = (p: PlaceDef): PlaceShare => p.dolya ?? "svoyo";
export const placeDef = (id: DeckPlace): PlaceDef => {
  const p = PLACE_DEFS.find((x) => x.id === id);
  if (!p) throw new Error(`Нет места ${id}`);
  return p;
};

// ---------- работы (40.1–40.2) ----------
// Что даёт работа: ступень места вверх, укрытие деревни вверх, новое на месте (вышка, сруб, выселок) или новое место.
// derzhit — работа не поднимает место, а держит его на ступени: снимает угрозу или даёт то, что место просит (починка тына, лодка и канат).
// stupenK — ступень приходит не сразу, а к началу этой поры через marka.rabotaPrizhivyotsyaLet лет: новые борти ждут, пока сядут пчёлы (И37г1г).
// tolkoPochinka — работа поднимает место только до «исправно», не выше: новые борти (И37г1ж).
export interface WorkGain { stupen?: 1; stupenK?: Pora; tolkoPochinka?: true; ukrytie?: "derevnya" | "nizhnyaya" | "verkhnyaya" | "zamok"; novoe?: string; novoeMesto?: string; derzhit?: string }
// Цена. ruki — сколько рук, словом: числа человеко-декад — ручки marka.rukiMalo* и далее (40.2); les — нужен лес;
// serebro — «трата» (−1) или «большая трата» (−2), как в исходах карточек; master — без какого мастера не сделать (слот словаря ролей или словами).
export type WorkHands = "malo" | "sredne" | "mnogo";
export const WORK_HANDS: Record<WorkHands, string> = { malo: "мало: шаг «брошено → запущено»", sredne: "средне: шаг «запущено → исправно»", mnogo: "много: шаг «исправно → крепко»" };
export interface WorkCost { ruki: WorkHands; les?: true; serebro?: -1 | -2; master?: string; chyi?: string }
// sezon — когда работу можно делать; пусто — в любой месяц вне страды. kartochki — карточки колоды, которые ставят или спорят об этой работе;
// zheton — вид жетона, который ставит работу со сроком (tokens.ts).
export interface WorkDef {
  id: string;
  name: string;
  mesto: DeckPlace;
  dayot: WorkGain;
  tsena: WorkCost;
  sezon: CardWhen[];
  sezonNote?: string;
  kartochki?: string[];
  zheton?: string;
  note?: string;
  sled?: { nachata: string; sdelana: string };   // след «место», когда работа начата и сделана (40.3); без него — название работы
  // nuzhno — что должно стоять на месте прежде: работа встаёт в очередь, только когда оно есть, и забирает его, когда сделана (стена острога — вывезенный лес; И37г1з)
  nuzhno?: string;
  // ruki — чьими руками, если не по месту: деревень, челяди замка; руки берутся у всех названных поровну
  ruki?: WorkSource[];
}
export type WorkSource = "nizhnyaya" | "verkhnyaya" | "chelyad";
// Работы первого акта — восемнадцать (40.1; две — по ответам автора на вопросы И35, «новые борти» — ответ автора на вопрос И37г1в, 1; острог — две работы:
// «лес на острог» и стена, ответ автора на вопрос И37г1ж, 1). Цена — по таблице шагов 40.2; где работа не шаг ступени, размер рук — прикидка разметки.
export const WORKS: WorkDef[] = [
  {
    id: "tyn_derevni", name: "тын у деревни", mesto: "verkhnyaya", dayot: { ukrytie: "derevnya" },
    tsena: { ruki: "sredne", les: true, serebro: -1 }, sezon: ["mezhen", "torg", "sanny_put"], sezonNote: "вне сева и жатвы",
    kartochki: ["tyn_v_pokos"], zheton: "ukrytie_k_sroku", note: "у любой из двух деревень; у верхней на старте тын гнилой",
  },
  {
    id: "yamy_na_tropakh", name: "ямы на тропах", mesto: "kromka", dayot: { ukrytie: "derevnya", novoe: "ямы" },
    tsena: { ruki: "malo" }, sezon: ["ledokhod", "sev", "torg"], sezonNote: "пока земля мягкая",
    kartochki: ["yamy_do_smotra", "snyali_muzhikov_s_yam", "noch_ottepeli"], zheton: "ukrytie_k_sroku",
    sled: { nachata: "ямы начаты", sdelana: "ямы на тропах вырыты" },
  },
  {
    id: "vyshka_s_ognyami", name: "вышка с огнями", mesto: "kromka", dayot: { ukrytie: "derevnya", novoe: "вышка" },
    tsena: { ruki: "malo", les: true }, sezon: [], kartochki: ["podmoga_po_ognyam"],
  },
  {
    id: "les_na_ostrog", name: "лес на острог", mesto: "zamok", dayot: { novoe: "лес на острог" },
    tsena: { ruki: "sredne", chyi: "руки деревень" }, sezon: ["sanny_put"], sezonNote: "рубят и вывозят по санному пути", ruki: ["nizhnyaya", "verkhnyaya"],
    note: "первая из двух работ острога: без вывезенного леса стену не ставят", sled: { nachata: "мужики валят лес на острог", sdelana: "лес на острог вывезен: брёвна у замка" },
  },
  {
    id: "ostrog", name: "острог — ступень замка", mesto: "zamok", dayot: { stupen: 1, ukrytie: "zamok" },
    tsena: { ruki: "mnogo", les: true, serebro: -2, chyi: "руки деревень и челяди" }, sezon: ["mezhen", "torg"], sezonNote: "стена — в межень и торг",
    nuzhno: "лес на острог", ruki: ["nizhnyaya", "verkhnyaya", "chelyad"], note: "острог — условие испытания; вторая из двух работ: стена",
    sled: { nachata: "у замка ставят стену острога", sdelana: "острог стоит" },
  },
  {
    id: "dom_zhretsu", name: "дом жрецу при часовне", mesto: "chasovnya", dayot: { novoe: "дом жреца" },
    tsena: { ruki: "sredne", les: true, serebro: -1 }, sezon: [], zheton: "zhrets_k_pokosu",
  },
  {
    id: "chasovnya_v_khram", name: "часовня — в храм", mesto: "chasovnya", dayot: { stupen: 1, novoe: "храм-убежище" },
    tsena: { ruki: "mnogo", les: true, serebro: -2, master: "жрец" }, sezon: [], note: "храм и жрец — условие испытания",
  },
  {
    id: "srub_izby", name: "сруб избы для пришлых", mesto: "nizhnyaya", dayot: { novoe: "изба" },
    tsena: { ruki: "sredne", les: true, serebro: -2 }, sezon: ["sanny_put", "zima", "ledokhod"], sezonNote: "лес — по санному пути",
    kartochki: ["u_okolitsy"], note: "в любой из двух деревень", sled: { nachata: "венцы нового сруба", sdelana: "дым над новым срубом" },
  },
  {
    id: "vyselok", name: "выселок", mesto: "pashnya", dayot: { novoe: "выселок" },
    tsena: { ruki: "mnogo", les: true, serebro: -2 }, sezon: ["mezhen", "torg", "sanny_put"], note: "новые места — svyazi.md, 41",
  },
  {
    id: "plotina", name: "плотина", mesto: "melnitsa", dayot: { stupen: 1 },
    tsena: { ruki: "sredne", les: true, serebro: -1 }, sezon: ["mezhen", "torg"], sezonNote: "по малой воде, летней и осенней",
  },
  {
    id: "zhernov", name: "жернов", mesto: "melnitsa", dayot: { stupen: 1 },
    tsena: { ruki: "malo", serebro: -2, master: "мельник" }, sezon: [], kartochki: ["ochered_k_zhernovam"],
  },
  {
    id: "gat_s_soyuzom", name: "гать с союзом", mesto: "kromka", dayot: { novoe: "гать к Становому" },
    tsena: { ruki: "sredne", chyi: "мужики на две недели" }, sezon: ["ledokhod", "sev", "zhatva"], sezonNote: "после жатвы или весной",
    kartochki: ["gat_soyuza"], zheton: "lyudi_na_gat", note: "гать — за пределами владения, руки уходят из марки",
  },
  {
    id: "raschistka_pashni", name: "расчистка пашни", mesto: "pashnya", dayot: { stupen: 1 },
    tsena: { ruki: "mnogo" }, sezon: ["torg", "sanny_put"], sezonNote: "после жатвы",
  },
  {
    id: "kuznya", name: "кузня", mesto: "nizhnyaya", dayot: { novoeMesto: "кузня" },
    tsena: { ruki: "sredne", les: true, serebro: -2, master: "кузнец" }, sezon: [], note: "новое место и кузнец (koncept-3.md, 3.1)",
  },
  {
    id: "gostinyy_dvor", name: "гостиный двор у перевоза", mesto: "perevoz", dayot: { novoe: "гостиный двор" },
    tsena: { ruki: "sredne", les: true, serebro: -1 }, sezon: [], kartochki: ["gostinyy_dvor_u_perevoza"],
  },
  {
    id: "pochinka_tyna_zamka", name: "починка тына замка", mesto: "zamok", dayot: { derzhit: "снимает угрозу «гнилой тын»: держит замок на ступени" },
    tsena: { ruki: "malo", les: true }, sezon: [], note: "выше замок поднимает «острог»",
  },
  {
    id: "lodka_i_kanat", name: "лодка и канат перевозу", mesto: "perevoz", dayot: { derzhit: "то, что перевоз просит: лодка и канат" },
    tsena: { ruki: "malo", les: true, serebro: -1, master: "перевозчик" }, sezon: [], kartochki: ["lodku_perevozchiku"],
  },
  {
    id: "novye_borti", name: "новые борти", mesto: "borti", dayot: { stupen: 1, stupenK: "mezhen", tolkoPochinka: true },
    tsena: { ruki: "sredne", chyi: "бортник и деревня" }, sezon: ["ledokhod", "sev", "mezhen"], sezonNote: "от весны до межени, пока рой ищет дупло",
    note: "ступень — когда пчёлы сядут: к меженю следующего года", sled: { nachata: "бортник долбит новые борти", sdelana: "новые борти стоят: ждут пчёл" },
  },
];
export const workDef = (id: string): WorkDef => {
  const w = WORKS.find((x) => x.id === id);
  if (!w) throw new Error(`Нет работы ${id}`);
  return w;
};
// Места, что стоят на вехах испытания: острог и храм. Ступень вниз у такого места — удар по испытанию.
export const MESTA_ISPYTANIYA: DeckPlace[] = ["zamok", "chasovnya"];
// Чьи руки ближе к месту (39.2; И37г1): нижняя деревня стоит у брода — её мужики ходят на перевоз, мельницу и в корчму; верхняя — у опушки:
// кромка, делянка, борти и часовня. Замок работает руками челяди; поля и угодья — руками деревни, чей староста их ведёт.
export const BLIZHNYAYA_DEREVNYA: Partial<Record<DeckPlace, "nizhnyaya" | "verkhnyaya">> = {
  perevoz: "nizhnyaya", melnitsa: "nizhnyaya", korchma: "nizhnyaya", kromka: "verkhnyaya", delyanka: "verkhnyaya", borti: "verkhnyaya", chasovnya: "verkhnyaya",
};
